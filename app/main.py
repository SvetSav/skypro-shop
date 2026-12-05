from fastapi import FastAPI

from app.api.v1.api import api_router

app = FastAPI(
    title="Skypro Shop API",
    description="API backend для сервиса покупки товаров",
    version="0.1.0",
)

# Подключаем главный роутер API v1
app.include_router(api_router, prefix="/api/v1")


@app.get("/health", tags=["system"])
def health_check():
    """
    Эндпоинт для проверки работоспособности приложения.
    Используется в Docker healthcheck и CI.
    """
    return {"status": "ok"}
