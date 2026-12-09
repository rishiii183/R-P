"""Shared async Postgres connection pool for low-latency Supabase queries."""

from __future__ import annotations

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from typing import Any

from psycopg.rows import dict_row
from psycopg_pool import AsyncConnectionPool

from app.core.errors import AppError

_pools: dict[str, AsyncConnectionPool[Any]] = {}


async def _configure_connection(conn: Any) -> None:
    conn.prepare_threshold = None


async def get_pool(database_url: str) -> AsyncConnectionPool[Any]:
    """Get or lazily open a shared AsyncConnectionPool for database_url."""
    if not database_url:
        raise AppError(
            code="DATABASE_UNCONFIGURED",
            message="Database connection is not configured.",
            status_code=503,
        )
    pool = _pools.get(database_url)
    if pool is None:
        pool = AsyncConnectionPool(
            conninfo=database_url,
            min_size=1,
            max_size=8,
            open=False,
            kwargs={"row_factory": dict_row, "prepare_threshold": None},
            configure=_configure_connection,
        )
        await pool.open()
        _pools[database_url] = pool
    return pool


@asynccontextmanager
async def get_db_connection(database_url: str) -> AsyncIterator[Any]:
    """Borrow a warm connection from the pool."""
    pool = await get_pool(database_url)
    async with pool.connection() as conn:
        yield conn


async def close_all_pools() -> None:
    """Close all open connection pools on shutdown."""
    for pool in list(_pools.values()):
        await pool.close()
    _pools.clear()
