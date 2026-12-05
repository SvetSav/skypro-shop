from fastapi import APIRouter

router = APIRouter()


@router.get("/health", tags=["health"])
def api_health():
    """Дублирующий healthcheck для проверки доступности API v1."""
    return {"status": "ok"}
