"""Alembic environment: runs the migrations against the database of one gateway.

Rule for this project: every migration creates, drops or alters exactly one table.
"""

import asyncio
import os

from alembic import context
from sqlalchemy import Connection
from sqlalchemy.ext.asyncio import create_async_engine

from gateway.adapters.postgres import metadata


def database_url() -> str:
    return context.config.get_main_option("sqlalchemy.url") or os.environ["GATEWAY_DATABASE_URL"]


def run(connection: Connection) -> None:
    context.configure(connection=connection, target_metadata=metadata)
    with context.begin_transaction():
        context.run_migrations()


async def run_online() -> None:
    engine = create_async_engine(database_url())
    async with engine.connect() as connection:
        await connection.run_sync(run)
    await engine.dispose()


if context.is_offline_mode():
    raise SystemExit("Offline mode is not supported; run against a database.")
asyncio.run(run_online())
