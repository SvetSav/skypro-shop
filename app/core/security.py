import hashlib
import secrets
from datetime import datetime, timedelta, timezone

import jwt
from pwdlib import PasswordHash
from pwdlib.hashers.bcrypt import BcryptHasher

from app.core.config import settings

# BcryptHasher: медленный по дизайну → защита от брутфорса паролей.
password_hash = PasswordHash((BcryptHasher(),))


def hash_password(password: str) -> str:
    """Хеширует пароль (bcrypt, соль внутри хеша)."""
    return password_hash.hash(password)


def verify_password(plain: str, hashed: str) -> bool:
    """Проверяет пароль против хеша. False при любом несовпадении."""
    return password_hash.verify(plain, hashed)


def create_access_token(user_id: int) -> str:
    """
    Создаёт JWT access-token.

    payload:
      sub  — user_id (str, т.к. JWT требует строку в sub)
      iat  — выдан в
      exp  — истекает через ACCESS_TOKEN_EXPIRE_MINUTES
      type — "access", чтобы нельзя было перепутать с refresh (даже если
             кто-то попытается подделать refresh-JWT — у нас refresh opaque)
    """
    now = datetime.now(timezone.utc)
    payload = {
        "sub": str(user_id),
        "iat": now,
        "exp": now + timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES),
        "type": "access",
    }
    return jwt.encode(payload, settings.SECRET_KEY, algorithm=settings.ALGORITHM)


def decode_access_token(token: str) -> dict:
    """
    Декодирует и валидирует JWT.

    Бросает:
      jwt.ExpiredSignatureError — если истёк
      jwt.InvalidTokenError     — если подпись/формат неверны
    """
    return jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM])


def generate_refresh_token() -> str:
    """
    Opaque refresh-token: 32 байта энтропии → ~43 символа base64url.

    Почему opaque, а не JWT: JWT-refresh нельзя отозвать без чёрного списка,
    а нам нужно отзывать при logout и при ротации. Opaque + запись в БД
    решает это без чёрного списка.
    """
    return secrets.token_urlsafe(32)


def hash_refresh_token(token: str) -> str:
    """
    SHA-256 от opaque-токена.

    Почему SHA-256, а не bcrypt: токен уже имеет 256 бит энтропии
    (secrets.token_urlsafe(32)), брутфорс невозможен. Bcrypt нужен
    только для низкоэнтропийных паролей. SHA-256 быстрый — важно,
    т.к. проверка происходит на каждом /refresh.
    """
    return hashlib.sha256(token.encode()).hexdigest()
