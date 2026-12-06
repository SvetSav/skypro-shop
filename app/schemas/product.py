from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class ProductCreate(BaseModel):
    """Создание товара (только админ)."""

    name: str = Field(..., min_length=1, max_length=255)
    price: int = Field(..., ge=0)


class ProductUpdate(BaseModel):
    """Частичное обновление: все поля опциональны."""

    name: str | None = Field(None, min_length=1, max_length=255)
    price: int | None = Field(None, ge=0)
    is_active: bool | None = None


class ProductRead(BaseModel):
    """Ответ по товару."""

    id: int
    name: str
    price: int
    created_at: datetime
    updated_at: datetime
    is_active: bool

    model_config = ConfigDict(from_attributes=True)
