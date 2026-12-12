from collections.abc import AsyncGenerator
from os import getenv

import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.core.security import create_access_token, hash_password
from app.db.base import Base
from app.db.session import get_db
from app.main import app
from app.models.user import User

TEST_DATABASE_URL = getenv(
    "TEST_DATABASE_URL",
    "postgresql+asyncpg://skypro_user:skypro_password@db:5432/skypro_test_db",
)


@pytest_asyncio.fixture(scope="session")
async def test_engine():
    engine = create_async_engine(TEST_DATABASE_URL, echo=False)
    yield engine
    await engine.dispose()


@pytest_asyncio.fixture(scope="session", autouse=True)
async def setup_database(test_engine):
    async with test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
        await conn.run_sync(Base.metadata.create_all)
    yield
    async with test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)


@pytest_asyncio.fixture
async def db_session(test_engine) -> AsyncGenerator[AsyncSession, None]:
    session_maker = async_sessionmaker(
        test_engine, class_=AsyncSession, expire_on_commit=False
    )
    async with session_maker() as session:
        yield session


@pytest_asyncio.fixture(autouse=True)
async def _override_db(db_session):
    """
    Autouse: перенаправляет get_db на тестовую сессию для ВСЕХ клиентов
    (client, admin_client, user_client). Один override на весь тест —
    все клиенты видят одни и те же данные в БД.
    """

    async def _get_db_override():
        yield db_session

    app.dependency_overrides[get_db] = _get_db_override
    yield
    app.dependency_overrides.clear()


@pytest_asyncio.fixture
async def client() -> AsyncGenerator[AsyncClient, None]:
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac


@pytest_asyncio.fixture
async def admin_user(db_session) -> User:
    user = User(
        full_name="Admin",
        email="admin@test.local",
        phone="+70000000001",
        hashed_password=hash_password("AdminPass1!"),
        is_admin=True,
    )
    db_session.add(user)
    await db_session.commit()
    await db_session.refresh(user)
    return user


@pytest_asyncio.fixture
async def regular_user(db_session) -> User:
    user = User(
        full_name="User",
        email="user@test.local",
        phone="+70000000002",
        hashed_password=hash_password("UserPass1!"),
        is_admin=False,
    )
    db_session.add(user)
    await db_session.commit()
    await db_session.refresh(user)
    return user


@pytest_asyncio.fixture
async def admin_client(admin_user) -> AsyncGenerator[AsyncClient, None]:
    token = create_access_token(admin_user.id)
    transport = ASGITransport(app=app)
    async with AsyncClient(
        transport=transport,
        base_url="http://test",
        headers={"Authorization": f"Bearer {token}"},
    ) as ac:
        yield ac


@pytest_asyncio.fixture
async def user_client(regular_user) -> AsyncGenerator[AsyncClient, None]:
    token = create_access_token(regular_user.id)
    transport = ASGITransport(app=app)
    async with AsyncClient(
        transport=transport,
        base_url="http://test",
        headers={"Authorization": f"Bearer {token}"},
    ) as ac:
        yield ac


@pytest_asyncio.fixture(autouse=True)
async def clean_tables(db_session, test_engine):
    yield
    await db_session.rollback()
    async with test_engine.begin() as conn:
        await conn.execute(
            text(
                "TRUNCATE TABLE cart_items, carts, refresh_tokens, users, products "
                "RESTART IDENTITY CASCADE"
            )
        )
