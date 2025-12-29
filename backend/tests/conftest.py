"""Pytest configuration and fixtures."""

import os
import secrets
import tempfile
from collections.abc import AsyncGenerator, Generator
from pathlib import Path

# Set encryption key early BEFORE any imports that might need it
TEST_ENCRYPTION_KEY = secrets.token_hex(32)
os.environ["TOKEN_ENCRYPTION_KEY"] = TEST_ENCRYPTION_KEY

import pytest
import pytest_asyncio
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from test_automation_agent.db.models import Base
from test_automation_agent.config import settings

# Also update the settings object in case it was loaded before the env var was set
if not settings.token_encryption_key:
    # Force update the settings with the test encryption key
    object.__setattr__(settings, 'token_encryption_key', TEST_ENCRYPTION_KEY)


@pytest.fixture(scope="session")
def temp_dir() -> Generator[Path, None, None]:
    """Create a temporary directory for test files."""
    with tempfile.TemporaryDirectory() as tmpdir:
        yield Path(tmpdir)


@pytest.fixture(scope="session")
def encryption_key() -> str:
    """Get the test encryption key."""
    return TEST_ENCRYPTION_KEY


@pytest_asyncio.fixture(scope="function")
async def async_engine():
    """Create an async database engine for testing."""
    with tempfile.TemporaryDirectory() as tmpdir:
        db_path = Path(tmpdir) / "test.db"
        engine = create_async_engine(
            f"sqlite+aiosqlite:///{db_path}",
            echo=False,
        )
        async with engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)
        yield engine
        await engine.dispose()


@pytest_asyncio.fixture(scope="function")
async def db_session(async_engine) -> AsyncGenerator[AsyncSession, None]:
    """Create an async database session for testing."""
    async_session_maker = async_sessionmaker(
        async_engine,
        class_=AsyncSession,
        expire_on_commit=False,
    )
    async with async_session_maker() as session:
        yield session
        await session.rollback()
