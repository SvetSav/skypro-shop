from pydantic import BaseModel, ConfigDict, Field

from app.schemas.product import ProductRead


class CartItemAdd(BaseModel):
    """Один товар для добавления в корзину."""

    product_id: int = Field(..., ge=1)
    quantity: int = Field(..., ge=1)


class AddItemsRequest(BaseModel):
    """
    Batch-запрос: ТЗ требует добавления «одного или нескольких» товаров.
    Атомарно: если хоть один product_id невалиден — вся операция откатывается.
    """

    items: list[CartItemAdd] = Field(..., min_length=1)


class CartItemRead(BaseModel):
    """Позиция корзины для ответа. product вложен, чтобы UI видел название/цену."""

    id: int
    product_id: int
    quantity: int
    product: ProductRead

    model_config = ConfigDict(from_attributes=True)


class CartRead(BaseModel):
    """Корзина целиком (для GET /cart)."""

    id: int
    items: list[CartItemRead]


class CartTotal(BaseModel):
    """Сумма корзины. Только по is_active=True товарам."""

    total: int
