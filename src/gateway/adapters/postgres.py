"""PostgreSQL implementations of the storage ports.

Cases and orders are stored as documents (JSONB) next to the columns that are queried. The
audit trail is a table that is only ever appended to.

The tables below describe the schema for queries. The schema itself is created and changed
only by the migrations in ``migrations/``, one table per migration.

Simplification of the prototype: every port call is its own transaction. A production system
would store a state change and its audit event in one transaction.
"""

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from datetime import datetime
from typing import Any

from sqlalchemy import (
    Column,
    Date,
    DateTime,
    Integer,
    MetaData,
    Numeric,
    String,
    Table,
    delete,
    func,
    select,
)
from sqlalchemy.dialects.postgresql import JSONB, insert
from sqlalchemy.ext.asyncio import AsyncEngine

from gateway.domain.audit import Actor, AuditEvent, next_event
from gateway.domain.cases import Case, CaseStatus
from gateway.domain.orders import Order
from gateway.domain.simulation import PricePoint
from gateway.ports import Clock

metadata = MetaData()

cases_table = Table(
    "cases",
    metadata,
    Column("id", String, primary_key=True),
    Column("status", String, nullable=False, index=True),
    Column("mandate_id", String, nullable=False, index=True),
    Column("document", JSONB, nullable=False),
)

orders_table = Table(
    "orders",
    metadata,
    Column("id", String, primary_key=True),
    Column("case_id", String, nullable=False, index=True),
    Column("mandate_id", String, nullable=False, index=True),
    Column("status", String, nullable=False),
    Column("document", JSONB, nullable=False),
)

audit_table = Table(
    "audit_events",
    metadata,
    Column("subject_id", String, primary_key=True),
    Column("sequence", Integer, primary_key=True),
    Column("type", String, nullable=False),
    Column("actor", String, nullable=False),
    Column("data", JSONB, nullable=False),
    Column("at", DateTime(timezone=True), nullable=False),
    Column("previous_hash", String, nullable=False),
    Column("hash", String, nullable=False),
)

one_time_values_table = Table(
    "one_time_values",
    metadata,
    Column("value", String, primary_key=True),
    Column("expires_at", DateTime(timezone=True), nullable=False),
)


prices_table = Table(
    "prices",
    metadata,
    Column("isin", String, primary_key=True),
    Column("day", Date, primary_key=True),
    Column("price", Numeric(18, 4), nullable=False),
)


@dataclass(frozen=True)
class PostgresCases:
    engine: AsyncEngine

    async def get(self, case_id: str) -> Case | None:
        async with self.engine.connect() as connection:
            document = await connection.scalar(
                select(cases_table.c.document).where(cases_table.c.id == case_id)
            )
        return Case.model_validate(document) if document else None

    async def save(self, case: Case) -> None:
        row = {
            "id": case.id,
            "status": case.status.value,
            "mandate_id": case.mandate_id,
            "document": case.model_dump(mode="json"),
        }
        statement = insert(cases_table).values(row)
        async with self.engine.begin() as connection:
            await connection.execute(
                statement.on_conflict_do_update(index_elements=["id"], set_=row)
            )

    async def list(self, status: CaseStatus | None = None) -> Sequence[Case]:
        query = select(cases_table.c.document)
        if status is not None:
            query = query.where(cases_table.c.status == status.value)
        async with self.engine.connect() as connection:
            documents = (await connection.scalars(query)).all()
        cases = [Case.model_validate(document) for document in documents]
        return sorted(cases, key=lambda case: case.created_at)


@dataclass(frozen=True)
class PostgresOrders:
    engine: AsyncEngine

    async def get(self, order_id: str) -> Order | None:
        async with self.engine.connect() as connection:
            document = await connection.scalar(
                select(orders_table.c.document).where(orders_table.c.id == order_id)
            )
        return Order.model_validate(document) if document else None

    async def save(self, order: Order) -> None:
        row = {
            "id": order.id,
            "case_id": order.case_id,
            "mandate_id": order.mandate_id,
            "status": order.status.value,
            "document": order.model_dump(mode="json"),
        }
        statement = insert(orders_table).values(row)
        async with self.engine.begin() as connection:
            await connection.execute(
                statement.on_conflict_do_update(index_elements=["id"], set_=row)
            )

    async def list_for_mandate(self, mandate_id: str) -> Sequence[Order]:
        async with self.engine.connect() as connection:
            documents = await connection.scalars(
                select(orders_table.c.document).where(orders_table.c.mandate_id == mandate_id)
            )
            return [Order.model_validate(document) for document in documents]

    async def list_for_case(self, case_id: str) -> Sequence[Order]:
        async with self.engine.connect() as connection:
            documents = await connection.scalars(
                select(orders_table.c.document).where(orders_table.c.case_id == case_id)
            )
            return [Order.model_validate(document) for document in documents]


@dataclass(frozen=True)
class PostgresAuditLog:
    engine: AsyncEngine
    clock: Clock

    async def append(
        self, subject_id: str, type: str, actor: Actor, data: Mapping[str, Any]
    ) -> AuditEvent:
        async with self.engine.begin() as connection:
            # One writer per case at a time, so that the chain cannot fork.
            await connection.execute(select(func.pg_advisory_xact_lock(func.hashtext(subject_id))))
            last = (
                await connection.execute(
                    select(audit_table)
                    .where(audit_table.c.subject_id == subject_id)
                    .order_by(audit_table.c.sequence.desc())
                    .limit(1)
                )
            ).first()
            event = next_event(
                AuditEvent.model_validate(last._mapping) if last else None,
                subject_id=subject_id,
                type=type,
                actor=actor,
                data=data,
                at=self.clock(),
            )
            await connection.execute(insert(audit_table).values(event.model_dump()))
        return event

    async def events(self, subject_id: str) -> Sequence[AuditEvent]:
        async with self.engine.connect() as connection:
            rows = await connection.execute(
                select(audit_table)
                .where(audit_table.c.subject_id == subject_id)
                .order_by(audit_table.c.sequence)
            )
            return [AuditEvent.model_validate(row._mapping) for row in rows]


@dataclass(frozen=True)
class PostgresOneTimeValues:
    engine: AsyncEngine

    async def use_once(self, value: str, expires_at: datetime) -> bool:
        statement = (
            insert(one_time_values_table)
            .values(value=value, expires_at=expires_at)
            .on_conflict_do_nothing()
            .returning(one_time_values_table.c.value)
        )
        async with self.engine.begin() as connection:
            return (await connection.scalar(statement)) is not None


@dataclass(frozen=True)
class PostgresPrices:
    engine: AsyncEngine

    async def monthly(self, isin: str) -> Sequence[PricePoint]:
        async with self.engine.connect() as connection:
            rows = await connection.execute(
                select(prices_table.c.day, prices_table.c.price)
                .where(prices_table.c.isin == isin)
                .order_by(prices_table.c.day)
            )
            return [PricePoint(day=row.day, price=row.price) for row in rows]

    async def replace(self, isin: str, points: Sequence[PricePoint]) -> None:
        """Store the price series of a product, replacing what was there."""
        rows = [{"isin": isin, **point.model_dump()} for point in points]
        async with self.engine.begin() as connection:
            await connection.execute(delete(prices_table).where(prices_table.c.isin == isin))
            await connection.execute(insert(prices_table), rows)
