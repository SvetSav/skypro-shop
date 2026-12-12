import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import decode_access_token
from app.db.session import get_db
from app.models.user import User

# auto_error=False: не бросаем 403 сами, а бросаем свой 401.
# Это важно: ТЗ требует именно 401 с точным телом.
bearer_scheme = HTTPBearer(auto_error=False)

# Константа для единообразия сообщения (используется в 5 местах).
UNAUTHORIZED = "Unauthorized"


def _raise_unauthorized() -> None:
    """
    Хелпер: бросает HTTPException с 401.
    Тело приводится к {"code": 401, "message": "Unauthorized"} глобальным handler'ом.
    """
    raise HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED, detail=UNAUTHORIZED
    )


async def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    db: AsyncSession = Depends(get_db),
) -> User:
    """
    Достаёт текущего пользователя из JWT в заголовке Authorization.

    Любая проблема (нет токена, протух, неверная подпись, user не найден)
    → 401. Тело ответа перехватывается глобальным handler'ом
    и приводится к {"code": 401, "message": "Unauthorized"}.
    """
    if credentials is None:
        _raise_unauthorized()

    try:
        payload = decode_access_token(credentials.credentials)
    except jwt.ExpiredSignatureError:
        _raise_unauthorized()
    except jwt.InvalidTokenError:
        _raise_unauthorized()

    # Защита от подмены refresh-JWT (на будущее, даже если сейчас refresh opaque)
    if payload.get("type") != "access":
        _raise_unauthorized()

    try:
        user_id = int(payload["sub"])
    except (KeyError, ValueError):
        _raise_unauthorized()

    user = await db.get(User, user_id)
    if user is None:
        _raise_unauthorized()
    return user


async def require_admin(current_user: User = Depends(get_current_user)) -> User:
    """
    Зависимость для админских эндпоинтов.

    Порядок важен: сначала Depends(get_current_user) → для неавторизованного
    бросит 401 (с нашим точным телом). Только потом проверяем is_admin → 403.
    То есть 401 всегда приоритетнее 403 — как и должно быть.
    """
    if not current_user.is_admin:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Admin privileges required",
        )
    return current_user
