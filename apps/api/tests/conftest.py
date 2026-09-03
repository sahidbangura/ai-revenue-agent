"""Shared pytest fixtures."""

from collections.abc import AsyncIterator, Iterator

import app.models  # noqa: F401
import pytest
import pytest_asyncio
from app.core.config import Settings, get_settings
from app.core.deps import get_settings_dep
from app.core.rate_limit import reset_login_rate_limiter
from app.db.base import Base
from app.db.session import reset_database_state
from app.main import create_app
from app.providers.sms import reset_mock_sms_provider
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)
from tests.db_url import require_test_database_url, skip_integration_tests_requested


def pytest_configure(config: pytest.Config) -> None:
    config.addinivalue_line(
        "markers",
        "integration: requires TEST_DATABASE_URL and a dedicated test database",
    )


def pytest_collection_modifyitems(config: pytest.Config, items: list[pytest.Item]) -> None:
    skip_requested = skip_integration_tests_requested()
    skip_marker = pytest.mark.skip(reason="SKIP_INTEGRATION_TESTS=1")
    for item in items:
        fixture_names = getattr(item, "fixturenames", ())
        if "db_client" in fixture_names or "db_engine" in fixture_names:
            item.add_marker(pytest.mark.integration)
            if skip_requested:
                item.add_marker(skip_marker)


@pytest.fixture(autouse=True)
def _reset_singletons() -> Iterator[None]:
    reset_database_state()
    reset_mock_sms_provider()
    reset_login_rate_limiter()
    get_settings.cache_clear()
    yield
    reset_database_state()
    reset_mock_sms_provider()
    reset_login_rate_limiter()
    get_settings.cache_clear()


@pytest.fixture
def test_settings() -> Settings:
    """Settings for ASGI unit tests that do not touch PostgreSQL."""
    return Settings(
        app_env="test",
        secret_key="test-secret-key",
        jwt_secret="test-jwt-secret-with-sufficient-length",
        # Intentionally unused by unit tests; integration fixtures override via TEST_DATABASE_URL.
        database_url="postgresql+asyncpg://unused:unused@127.0.0.1:1/unused",
        redis_url="redis://localhost:6379/1",
        cors_origins="http://localhost:3000",
        trusted_hosts="localhost,127.0.0.1,testserver",
        ai_provider="mock",
        sms_provider="mock",
        cookie_secure=False,
        login_rate_limit_attempts=100,
    )


@pytest_asyncio.fixture
async def client(test_settings: Settings) -> AsyncIterator[AsyncClient]:
    app = create_app(test_settings)
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://testserver") as async_client:
        yield async_client


@pytest.fixture
def integration_database_url() -> str:
    """Resolve and validate TEST_DATABASE_URL (no DATABASE_URL fallback)."""
    if skip_integration_tests_requested():
        pytest.skip("SKIP_INTEGRATION_TESTS=1")
    try:
        return require_test_database_url()
    except ValueError as exc:
        pytest.fail(str(exc))


@pytest_asyncio.fixture
async def db_engine(integration_database_url: str) -> AsyncIterator[AsyncEngine]:
    engine = create_async_engine(integration_database_url, pool_pre_ping=True)
    try:
        async with engine.begin() as connection:
            await connection.run_sync(Base.metadata.drop_all)
            await connection.run_sync(Base.metadata.create_all)
    except Exception as exc:
        await engine.dispose()
        pytest.fail(
            "Failed to prepare the integration test database from TEST_DATABASE_URL.\n"
            f"URL database: {integration_database_url.rsplit('/', 1)[-1]}\n"
            f"Error: {exc}\n"
            "Ensure Docker Postgres is healthy on host port 5433, the "
            "revenue_agent_test database exists, and credentials match .env.example.\n"
            "Try: make test-db-prepare"
        )
    yield engine
    try:
        async with engine.begin() as connection:
            await connection.run_sync(Base.metadata.drop_all)
    finally:
        await engine.dispose()


@pytest_asyncio.fixture
async def db_client(
    test_settings: Settings,
    db_engine: AsyncEngine,
    integration_database_url: str,
    monkeypatch: pytest.MonkeyPatch,
) -> AsyncIterator[AsyncClient]:
    settings = test_settings.model_copy(update={"database_url": integration_database_url})

    def _settings() -> Settings:
        return settings

    monkeypatch.setenv("TEST_DATABASE_URL", integration_database_url)
    monkeypatch.setattr("app.core.config.get_settings", _settings)
    monkeypatch.setattr("app.core.deps.get_settings", _settings)
    monkeypatch.setattr("app.modules.auth.dependencies.get_settings", _settings)
    monkeypatch.setattr("app.db.session.get_settings", _settings)
    reset_database_state()

    session_factory = async_sessionmaker(db_engine, class_=AsyncSession, expire_on_commit=False)
    async with session_factory() as session:
        for table in reversed(Base.metadata.sorted_tables):
            await session.execute(table.delete())
        await session.commit()

    app = create_app(settings)
    app.dependency_overrides[get_settings_dep] = _settings
    # Auth module has its own get_settings_dep binding.
    from app.modules.auth import dependencies as auth_deps

    app.dependency_overrides[auth_deps.get_settings_dep] = _settings

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://testserver") as async_client:
        yield async_client

    app.dependency_overrides.clear()
    async with session_factory() as session:
        for table in reversed(Base.metadata.sorted_tables):
            await session.execute(table.delete())
        await session.commit()
