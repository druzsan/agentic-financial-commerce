"""The storage adapters and the migrations against a real PostgreSQL.

Skipped unless TEST_DATABASE_URL is set, for example with the database of Docker Compose:

    TEST_DATABASE_URL=postgresql+asyncpg://postgres:postgres@localhost:5433/postgres uv run pytest
"""

import os
from collections.abc import AsyncIterator, Iterator
from datetime import UTC, date, datetime, timedelta
from decimal import Decimal
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import inspect
from sqlalchemy.ext.asyncio import AsyncEngine, create_async_engine

from gateway.adapters.postgres import (
    PostgresAuditLog,
    PostgresCases,
    PostgresOneTimeValues,
    PostgresOrders,
    PostgresPrices,
    metadata,
)
from gateway.domain.audit import Actor, chain_is_intact
from gateway.domain.cases import Case, CaseStatus
from gateway.domain.orders import Order, OrderSide, OrderStatus
from gateway.initialise import read_price_file

DATABASE_URL = os.environ.get("TEST_DATABASE_URL")
pytestmark = pytest.mark.skipif(DATABASE_URL is None, reason="TEST_DATABASE_URL is not set")

NOW = datetime(2030, 3, 1, 10, 0, tzinfo=UTC)
ROOT = Path(__file__).parent.parent.parent


@pytest.fixture(scope="module")
def migrated_database() -> Iterator[None]:
    """Build the schema with the migrations, down to nothing and up again."""
    config = Config(str(ROOT / "alembic.ini"))
    config.set_main_option("script_location", str(ROOT / "migrations"))
    config.set_main_option("sqlalchemy.url", str(DATABASE_URL))
    command.upgrade(config, "head")
    command.downgrade(config, "base")
    command.upgrade(config, "head")
    yield


@pytest.fixture
async def engine(migrated_database: None) -> AsyncIterator[AsyncEngine]:
    engine = create_async_engine(str(DATABASE_URL))
    async with engine.begin() as connection:
        for table in metadata.sorted_tables:
            await connection.execute(table.delete())
    yield engine
    await engine.dispose()


async def test_the_migrations_create_exactly_the_tables_the_adapters_use(
    engine: AsyncEngine,
) -> None:
    async with engine.connect() as connection:
        existing = await connection.run_sync(lambda sync: set(inspect(sync).get_table_names()))
    assert existing - {"alembic_version"} == set(metadata.tables)


async def test_prices_are_loaded_from_a_file_and_read_back_in_order(engine: AsyncEngine) -> None:
    prices = PostgresPrices(engine)
    points = read_price_file(ROOT / "seed" / "prices" / "XX0000000001.csv")
    await prices.replace("XX0000000001", points)
    await prices.replace("XX0000000001", points)  # loading twice changes nothing

    stored = await prices.monthly("XX0000000001")
    assert len(stored) == 121
    assert stored[0].day == date(2016, 11, 30)
    assert stored[0].price == Decimal("100.0000")
    assert list(stored) == points
    assert await prices.monthly("unknown") == []


def a_case(case_id: str, status: CaseStatus) -> Case:
    return Case(
        id=case_id,
        status=status,
        mandate_id="mandate-1",
        customer_id="anna",
        depot_model="blaudepot",
        created_at=NOW,
        updated_at=NOW,
    )


async def test_a_case_is_stored_updated_and_found_by_status(engine: AsyncEngine) -> None:
    cases = PostgresCases(engine)
    await cases.save(a_case("c1", CaseStatus.STARTED))
    await cases.save(a_case("c2", CaseStatus.STARTED))
    await cases.save(a_case("c1", CaseStatus.IN_REVIEW))

    assert await cases.get("c1") == a_case("c1", CaseStatus.IN_REVIEW)
    assert await cases.get("unknown") is None
    assert [case.id for case in await cases.list(CaseStatus.IN_REVIEW)] == ["c1"]
    assert len(await cases.list()) == 2


async def test_orders_are_found_by_mandate_and_by_case(engine: AsyncEngine) -> None:
    def an_order(order_id: str, case_id: str, mandate_id: str) -> Order:
        return Order(
            id=order_id,
            case_id=case_id,
            mandate_id=mandate_id,
            isin="XX0000000001",
            side=OrderSide.BUY,
            amount=Decimal("200"),
            status=OrderStatus.AWAITING_CUSTOMER,
            created_at=NOW,
            updated_at=NOW,
        )

    orders = PostgresOrders(engine)
    await orders.save(an_order("o1", "c1", "mandate-1"))
    await orders.save(an_order("o2", "c1", "mandate-2"))
    await orders.save(an_order("o3", "c2", "mandate-2"))

    assert await orders.get("o1") == an_order("o1", "c1", "mandate-1")
    assert {order.id for order in await orders.list_for_mandate("mandate-2")} == {"o2", "o3"}
    assert {order.id for order in await orders.list_for_case("c1")} == {"o1", "o2"}


async def test_the_audit_chain_survives_the_database(engine: AsyncEngine) -> None:
    audit = PostgresAuditLog(engine, clock=lambda: datetime.now(UTC))
    for kind in ("case_started", "identity_accepted", "checks_passed"):
        await audit.append("c1", kind, Actor.SYSTEM, {"rules": ["pep"], "to": kind})
    await audit.append("c2", "case_started", Actor.AGENT, {})

    events = await audit.events("c1")
    assert [event.sequence for event in events] == [1, 2, 3]
    assert chain_is_intact(events)
    assert len(await audit.events("c2")) == 1


async def test_a_value_can_be_used_only_once(engine: AsyncEngine) -> None:
    values = PostgresOneTimeValues(engine)
    expires = NOW + timedelta(minutes=1)
    assert await values.use_once("proof-1", expires) is True
    assert await values.use_once("proof-1", expires) is False
    assert await values.use_once("proof-2", expires) is True
