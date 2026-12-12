from datetime import datetime, timedelta, timezone

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.security import (
    generate_refresh_token,
    hash_password,
    hash_refresh_token,
    verify_password,
)
from app.models.refresh_token import RefreshToken
from app.models.user import User
from app.schemas.user import UserCreate


class EmailAlreadyExists(Exception):
    """Пользователь с таким email уже зарегистрирован."""


class PhoneAlreadyExists(Exception):
    """Пользователь с таким телефоном уже зарегистрирован."""


class InvalidCredentials(Exception):
    """Неверные учётные данные / протухший / отозванный refresh."""


async def register_user(db: AsyncSession, data: UserCreate) -> User:
    """
    Регистрирует пользователя.

    Двойная защита от дублей:
      1. Pre-check (быстрый, для UX) — SELECT по email/phone.
      2. UNIQUE constraint на уровне БД + перехват IntegrityError
         (на случай race condition: два запроса одновременно прошли pre-check).
    """
    # Pre-check
    existing_email = await db.execute(select(User).where(User.email == data.email))
    if existing_email.scalar_one_or_none() is not None:
        raise EmailAlreadyExists()

    existing_phone = await db.execute(select(User).where(User.phone == data.phone))
    if existing_phone.scalar_one_or_none() is not None:
        raise PhoneAlreadyExists()

    user = User(
        full_name=data.full_name,
        email=data.email,
        phone=data.phone,
        hashed_password=hash_password(data.password),
        is_admin=False,
    )
    db.add(user)
    try:
        await db.commit()
    except IntegrityError as e:
        await db.rollback()
        err = str(e.orig)
        if "users_email_key" in err or "ix_users_email" in err:
            raise EmailAlreadyExists() from e
        if "users_phone_key" in err:
            raise PhoneAlreadyExists() from e
        raise
    await db.refresh(user)
    return user


async def authenticate(db: AsyncSession, login: str, password: str) -> User:
    """
    Ищет пользователя по email или phone и проверяет пароль.

    Если `login` начинается с '+' → phone, иначе → email.
    """
    if login.startswith("+"):
        stmt = select(User).where(User.phone == login)
    else:
        stmt = select(User).where(User.email == login)
    user = (await db.execute(stmt)).scalar_one_or_none()
    if user is None or not verify_password(password, user.hashed_password):
        raise InvalidCredentials()
    return user


async def issue_refresh_token(db: AsyncSession, user_id: int) -> str:
    """Создаёт новый refresh-token и возвращает его клиенту (в БД — только хеш)."""
    raw = generate_refresh_token()
    token = RefreshToken(
        user_id=user_id,
        token_hash=hash_refresh_token(raw),
        expires_at=datetime.now(timezone.utc)
        + timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS),
    )
    db.add(token)
    await db.commit()
    return raw


async def rotate_refresh_token(
    db: AsyncSession, raw_token: str
) -> tuple[User, str]:
    """
    Проверяет refresh, отзывает старый, выпускает новый.

    Ротация: старый refresh помечается revoked=True. Если его кто-то
    ещё раз попытается использовать — получит 401. Это сигнал, что
    токен мог быть украден.
    """
    token_hash = hash_refresh_token(raw_token)
    stmt = select(RefreshToken).where(RefreshToken.token_hash == token_hash)
    rt = (await db.execute(stmt)).scalar_one_or_none()

    if rt is None or rt.revoked:
        raise InvalidCredentials()
    if rt.expires_at < datetime.now(timezone.utc):
        raise InvalidCredentials()

    user = await db.get(User, rt.user_id)
    if user is None:
        raise InvalidCredentials()

    # Ротация
    rt.revoked = True
    new_raw = generate_refresh_token()
    db.add(
        RefreshToken(
            user_id=user.id,
            token_hash=hash_refresh_token(new_raw),
            expires_at=datetime.now(timezone.utc)
            + timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS),
        )
    )
    await db.commit()
    return user, new_raw


async def revoke_refresh_token(db: AsyncSession, raw_token: str) -> None:
    """
    Отзывает refresh при logout. Идемпотентно: если токен уже revoked
    или не найден — не падаем.
    """
    token_hash = hash_refresh_token(raw_token)
    stmt = select(RefreshToken).where(RefreshToken.token_hash == token_hash)
    rt = (await db.execute(stmt)).scalar_one_or_none()
    if rt is not None and not rt.revoked:
        rt.revoked = True
        await db.commit()


async def create_admin_user(
    db: AsyncSession,
    email: str,
    password: str,
    phone: str,
    full_name: str = "Administrator",
) -> User:
    """
    Создаёт администратора. Используется ТОЛЬКО в CLI (bootstrap) и в тестах.

    Публичного эндпоинта смены роли НЕТ — это устранение вектора эскалации
    привилегий: если бы был POST /users/me/make-admin, любой зарегистрированный
    пользователь мог бы вызвать его и стать админом. CLI требует доступа
    к серверу/контейнеру — доверенный внеполосный канал.

    Пароль не валидируется по regex схемы UserCreate: CLI-канал доверенный,
    ответственность за пароль — на администраторе сервера.
    """
    existing = await db.execute(select(User).where(User.email == email))
    if existing.scalar_one_or_none() is not None:
        raise EmailAlreadyExists()

    user = User(
        full_name=full_name,
        email=email,
        phone=phone,
        hashed_password=hash_password(password),
        is_admin=True,
    )
    db.add(user)
    try:
        await db.commit()
    except IntegrityError as e:
        await db.rollback()
        err = str(e.orig)
        if "users_email_key" in err or "ix_users_email" in err:
            raise EmailAlreadyExists() from e
        if "users_phone_key" in err:
            raise PhoneAlreadyExists() from e
        raise
    await db.refresh(user)
    return user
