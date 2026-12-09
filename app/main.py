from fastapi import FastAPI
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.api.v1.api import api_router
from app.core.exceptions import http_exception_handler

app = FastAPI(
    title="Skypro Shop API",
    description="API backend для сервиса покупки товаров",
    version="0.4.0",
)

# Кастомный handler: все 401 → ровно {"code": 401, "message": "Unauthorized"}
app.add_exception_handler(StarletteHTTPException, http_exception_handler)

# Подключаем главный роутер API v1
app.include_router(api_router, prefix="/api/v1")


@app.get("/health", tags=["system"])
def health_check():
    """
    Эндпоинт для проверки работоспособности приложения.
    Используется в Docker healthcheck и CI.
    """
    return {"status": "ok"}
