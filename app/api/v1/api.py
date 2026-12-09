from fastapi import APIRouter

from app.api.v1.endpoints import auth, health

api_router = APIRouter()
# Сюда мы будем подключать все роутеры (auth, products, cart)
api_router.include_router(health.router, tags=["health"])
api_router.include_router(auth.router)
