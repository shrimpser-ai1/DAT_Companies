"""Pytest configuration and fixtures."""
import asyncio
import os
from typing import AsyncGenerator

import pytest
from sqlalchemy import event
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine, async_sessionmaker

from dat_companies.models import Base


# Override DATABASE_URL for tests to use SQLite in-memory by default.
# Set DATABASE_URL env to a real PostgreSQL to run integration tests against PG.
TEST_DATABASE_URL = os.getenv(
    "TEST_DATABASE_URL",
    "sqlite+aiosqlite:///:memory:",
)


@pytest.fixture(scope="session")
def event_loop():
    """Create event loop for async tests."""
    loop = asyncio.get_event_loop_policy().new_event_loop()
    yield loop
    loop.close()


@pytest.fixture(scope="session")
async def test_engine():
    """Create test database engine.

    When running against SQLite the ``dat`` schema prefix is stripped
    transparently so all models work without a real PostgreSQL instance.
    """
    is_sqlite = TEST_DATABASE_URL.startswith("sqlite")

    engine = create_async_engine(
        TEST_DATABASE_URL,
        echo=False,
    )

    async with engine.begin() as conn:
        if is_sqlite:
            # SQLite doesn't support schemas — render tables without schema
            # by temporarily clearing the schema on metadata.
            for table in Base.metadata.tables.values():
                table.schema = None
        await conn.run_sync(Base.metadata.create_all)

    yield engine

    await engine.dispose()


@pytest.fixture
async def test_session(test_engine) -> AsyncGenerator[AsyncSession, None]:
    """Create test database session."""
    session_maker = async_sessionmaker(
        test_engine,
        class_=AsyncSession,
        expire_on_commit=False,
    )

    async with session_maker() as session:
        yield session
        await session.rollback()
