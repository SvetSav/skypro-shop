from collections.abc import AsyncGenerator

from sqlalchemy.ext.asyncio import (
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

from app.core.config import settings

# echo=False в dev: чтобы SQL не засорял stdout.
# При отладке конкретного запроса — временно ставь echo=True.
engine = create_async_engine(
    settings.DATABASE_URL,
    echo=False,
    pool_pre_ping=True,   # проверка живости коннекта перед выдачей из пула
)

# expire_on_commit=False: объекты остаются доступны после commit() —
# критично для FastAPI, чтобы response_model не падал с DetachedInstanceError.
async_session_maker = async_sessionmaker(
    engine,
    class_=AsyncSession,
    expire_on_commit=False,
)


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    """
    FastAPI-зависимость: одна сессия на запрос, автоматическое закрытие.

    Паттерн `async with` гарантирует закрытие даже при исключении в хендлере.
    """
    async with async_session_maker() as session:
        yield session
