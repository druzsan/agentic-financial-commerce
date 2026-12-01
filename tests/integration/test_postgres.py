"""The storage adapters against a real PostgreSQL.

Skipped unless TEST_DATABASE_URL is set, for example with the database of Docker Compose:

    TEST_DATABASE_URL=postgresql+asyncpg://postgres:postgres@localhost:5433/postgres uv run pytest
"""

import os
from collections.abc import AsyncIterator
from datetime import UTC, datetime, timedelta

import pytest
from sqlalchemy.ext.asyncio import AsyncEngine, create_async_engine

from gateway.adapters.postgres import (
    PostgresAuditLog,
    PostgresCases,
    PostgresOneTimeValues,
    create_tables,
    metadata,
)
from gateway.domain.audit import Actor, chain_is_intact
from gateway.domain.cases import Case, CaseStatus

DATABASE_URL = os.environ.get("TEST_DATABASE_URL")
pytestmark = pytest.mark.skipif(DATABASE_URL is None, reason="TEST_DATABASE_URL is not set")

NOW = datetime(2030, 3, 1, 10, 0, tzinfo=UTC)


@pytest.fixture
async def engine() -> AsyncIterator[AsyncEngine]:
    assert DATABASE_URL is not None
    engine = create_async_engine(DATABASE_URL)
    async with engine.begin() as connection:
        await connection.run_sync(metadata.drop_all)
    await create_tables(engine)
    yield engine
    await engine.dispose()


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
