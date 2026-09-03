#!/usr/bin/env python3
"""Prepare Docker Postgres and apply Alembic migrations for app + test DBs.

Steps:
1. Wait until PostgreSQL on the configured host/port is ready
2. Create revenue_agent_test if it does not exist
3. Run Alembic upgrade head against DATABASE_URL (app DB)
4. Run Alembic upgrade head against an empty TEST_DATABASE_URL (test DB)

Environment (defaults match docker-compose host port 5433):
  DATABASE_URL
  TEST_DATABASE_URL
  DATABASE_URL_SYNC / TEST_DATABASE_URL_SYNC (optional; derived when possible)
"""

from __future__ import annotations

import os
import subprocess
import sys
import time
from pathlib import Path
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parents[1]
API_DIR = ROOT / "apps" / "api"

DEFAULT_APP_URL = "postgresql+asyncpg://postgres:postgres@localhost:5433/revenue_agent"
DEFAULT_TEST_URL = (
    "postgresql+asyncpg://postgres:postgres@localhost:5433/revenue_agent_test"
)


def _fail(message: str, code: int = 1) -> None:
    print(f"ERROR: {message}", file=sys.stderr)
    raise SystemExit(code)


def _to_sync_url(async_url: str) -> str:
    """Convert asyncpg SQLAlchemy URL to a libpq/psycopg-style sync URL for psql/admin."""
    if "+asyncpg" in async_url:
        return async_url.replace("postgresql+asyncpg://", "postgresql://", 1)
    if async_url.startswith("postgres://"):
        return async_url.replace("postgres://", "postgresql://", 1)
    return async_url


def _parse(url: str) -> tuple[str, int, str, str, str]:
    parsed = urlparse(_to_sync_url(url))
    host = parsed.hostname or "localhost"
    port = parsed.port or 5432
    user = parsed.username or "postgres"
    password = parsed.password or ""
    db = (parsed.path or "/").lstrip("/").split("?")[0]
    if not db:
        _fail(f"URL missing database name: {url}")
    return host, port, user, password, db


def _wait_for_postgres(url: str, timeout_seconds: int = 60) -> None:
    import asyncio

    from sqlalchemy import text
    from sqlalchemy.ext.asyncio import create_async_engine

    host, port, user, password, _ = _parse(url)
    maintenance = (
        f"postgresql+asyncpg://{user}:{password}@{host}:{port}/postgres"
        if password
        else f"postgresql+asyncpg://{user}@{host}:{port}/postgres"
    )
    print(f"Waiting for PostgreSQL at {host}:{port} ...")
    deadline = time.time() + timeout_seconds
    last_error: Exception | None = None

    async def _ping() -> None:
        engine = create_async_engine(maintenance, pool_pre_ping=True)
        try:
            async with engine.connect() as conn:
                await conn.execute(text("SELECT 1"))
        finally:
            await engine.dispose()

    while time.time() < deadline:
        try:
            asyncio.run(_ping())
            print("PostgreSQL is ready.")
            return
        except Exception as exc:  # noqa: BLE001 — surface last error after timeout
            last_error = exc
            time.sleep(1)
    _fail(f"PostgreSQL not ready within {timeout_seconds}s: {last_error}")


def _ensure_database(url: str, database: str) -> None:
    import asyncio

    from sqlalchemy import text
    from sqlalchemy.ext.asyncio import create_async_engine

    host, port, user, password, _ = _parse(url)
    maintenance = (
        f"postgresql+asyncpg://{user}:{password}@{host}:{port}/postgres"
        if password
        else f"postgresql+asyncpg://{user}@{host}:{port}/postgres"
    )

    async def _create() -> None:
        engine = create_async_engine(maintenance, isolation_level="AUTOCOMMIT")
        try:
            async with engine.connect() as conn:
                exists = await conn.execute(
                    text("SELECT 1 FROM pg_database WHERE datname = :name"),
                    {"name": database},
                )
                if exists.scalar() is None:
                    # Identifier cannot be parameterized; database name is controlled.
                    await conn.execute(text(f'CREATE DATABASE "{database}"'))
                    print(f"Created database {database!r}.")
                else:
                    print(f"Database {database!r} already exists.")
        finally:
            await engine.dispose()

    asyncio.run(_create())


def _alembic_upgrade(database_url: str, label: str) -> None:
    env = os.environ.copy()
    env["DATABASE_URL"] = database_url
    print(f"Alembic upgrade head ({label})...")
    result = subprocess.run(
        [
            sys.executable,
            "-m",
            "alembic",
            "-c",
            str(API_DIR / "alembic.ini"),
            "upgrade",
            "head",
        ],
        cwd=str(API_DIR),
        env=env,
        check=False,
    )
    if result.returncode != 0:
        _fail(f"Alembic upgrade failed for {label} ({database_url})")


def _reset_test_schema(test_url: str) -> None:
    """Drop and recreate the test database so Alembic runs against an empty DB."""
    import asyncio

    from sqlalchemy import text
    from sqlalchemy.ext.asyncio import create_async_engine

    _, _, _, _, db_name = _parse(test_url)
    if "test" not in db_name.lower():
        _fail(f"Refusing to drop non-test database {db_name!r}")

    host, port, user, password, _ = _parse(test_url)
    maintenance = (
        f"postgresql+asyncpg://{user}:{password}@{host}:{port}/postgres"
        if password
        else f"postgresql+asyncpg://{user}@{host}:{port}/postgres"
    )

    async def _recreate() -> None:
        engine = create_async_engine(maintenance, isolation_level="AUTOCOMMIT")
        try:
            async with engine.connect() as conn:
                await conn.execute(
                    text(
                        "SELECT pg_terminate_backend(pid) FROM pg_stat_activity "
                        "WHERE datname = :name AND pid <> pg_backend_pid()"
                    ),
                    {"name": db_name},
                )
                await conn.execute(text(f'DROP DATABASE IF EXISTS "{db_name}"'))
                await conn.execute(text(f'CREATE DATABASE "{db_name}"'))
                print(f"Recreated empty database {db_name!r} for Alembic.")
        finally:
            await engine.dispose()

    asyncio.run(_recreate())


def main() -> None:
    app_url = os.environ.get("DATABASE_URL", DEFAULT_APP_URL).strip()
    test_url = os.environ.get("TEST_DATABASE_URL", DEFAULT_TEST_URL).strip()

    if not test_url:
        _fail("TEST_DATABASE_URL is required")
    if app_url == test_url:
        _fail("TEST_DATABASE_URL must not equal DATABASE_URL")

    _, _, _, _, app_db = _parse(app_url)
    _, _, _, _, test_db = _parse(test_url)
    if "test" not in test_db.lower():
        _fail(f"TEST_DATABASE_URL database name {test_db!r} must contain 'test'")

    # Ensure API package imports work for alembic env / sqlalchemy.
    sys.path.insert(0, str(API_DIR))

    _wait_for_postgres(app_url)
    _ensure_database(app_url, app_db)
    _ensure_database(test_url, test_db)

    _alembic_upgrade(app_url, f"app database {app_db}")
    _reset_test_schema(test_url)
    _alembic_upgrade(test_url, f"test database {test_db}")

    print("Test database prepare complete.")
    print(f"  DATABASE_URL={app_url}")
    print(f"  TEST_DATABASE_URL={test_url}")


if __name__ == "__main__":
    main()
