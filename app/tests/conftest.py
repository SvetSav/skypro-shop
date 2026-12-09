# app/tests/conftest.py
import asyncio
import sys
from collections.abc import AsyncGenerator, Callable, Mapping
from typing import Any

import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.db.base import Base
from app.db.session import get_db
from app.main import app

TEST_DATABASE_URL = "postgresql+psycopg://skypro_user:skypro_password@localhost:5433/skypro_test_db?sslmode=disable"

def pytest_asyncio_loop_factories(
    config: Any, item: Any
) -> Mapping[str, Callable[[], asyncio.AbstractEventLoop]]:
    """
    На Windows принудительно используем SelectorEventLoop,
    так как asyncpg несовместим с ProactorEventLoop.
    """
    if sys.platform == "win32":
        return {"selector": asyncio.SelectorEventLoop}
    return {}

@pytest_asyncio.fixture(scope="session", loop_scope="session")
async def test_engine():
    """Движок создаётся и закрывается в одном и том же цикле событий."""
    engine = create_async_engine(TEST_DATABASE_URL, echo=False)
    yield engine
    await engine.dispose()

@pytest_asyncio.fixture(scope="session", autouse=True, loop_scope="session")
async def setup_database(test_engine):
    """Создаёт таблицы один раз перед всеми тестами, дропает после."""
    async with test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
        await conn.run_sync(Base.metadata.create_all)
    yield
    async with test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)

@pytest_asyncio.fixture(loop_scope="session")
async def db_session(test_engine) -> AsyncGenerator[AsyncSession, None]:
    """Сессия для каждого теста."""
    session_maker = async_sessionmaker(
        test_engine, class_=AsyncSession, expire_on_commit=False
    )
    async with session_maker() as session:
        yield session

@pytest_asyncio.fixture(loop_scope="session")
async def client(db_session: AsyncSession) -> AsyncGenerator[AsyncClient, None]:
    """HTTP-клиент с подменённой зависимостью get_db."""
    async def _override_get_db():
        yield db_session

    app.dependency_overrides[get_db] = _override_get_db
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac
    app.dependency_overrides.clear()

@pytest_asyncio.fixture(autouse=True, loop_scope="session")
async def clean_tables(db_session: AsyncSession, test_engine):
    """Чистит таблицы между тестами."""
    yield
    await db_session.rollback()
    async with test_engine.begin() as conn:
        await conn.execute(
            text(
                "TRUNCATE TABLE refresh_tokens, users, products "
                "RESTART IDENTITY CASCADE"
            )
        )
