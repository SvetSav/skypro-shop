from fastapi import Request
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException


async def http_exception_handler(
    request: Request, exc: StarletteHTTPException
) -> JSONResponse:
    """
    Глобальный handler для HTTPException.

    ТЗ требует от 401 ровно `{"code": 401, "message": "Unauthorized"}`,
    а стандартный FastAPI отдаёт `{"detail": ...}`. Перехватываем
    все 401 и подменяем тело. Остальные статусы (403, 404, 409, 422)
    отдаём как обычно ({"detail": ...}), чтобы не ломать Swagger.
    """
    if exc.status_code == 401:
        return JSONResponse(
            status_code=401,
            content={"code": 401, "message": "Unauthorized"},
        )
    return JSONResponse(
        status_code=exc.status_code,
        content={"detail": exc.detail},
    )
