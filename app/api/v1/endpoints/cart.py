from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user
from app.db.session import get_db
from app.models.user import User
from app.schemas.cart import AddItemsRequest, CartRead, CartTotal
from app.services import cart_service

router = APIRouter(prefix="/cart", tags=["cart"])


@router.get("", response_model=CartRead)
async def get_cart(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> CartRead:
    """Корзина текущего пользователя. 404, если корзины ещё нет."""
    cart = await cart_service.get_cart(db, current_user.id)
    if cart is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Cart not found"
        )
    return cart


@router.post("/items", response_model=CartRead, status_code=status.HTTP_200_OK)
async def add_items(
    data: AddItemsRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> CartRead:
    """
    Batch-добавление товаров. ТЗ: «одного или нескольких».
    200 (не 201): корзина уже существует или создаётся, это идемпотентный upsert.
    """
    try:
        cart = await cart_service.add_items(db, current_user.id, data.items)
    except cart_service.ProductNotFound as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail=str(e)
        )
    return cart


@router.delete("/items/{item_id}", status_code=status.HTTP_204_NO_CONTENT)
async def remove_item(
    item_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> None:
    """Удалить позицию. 404, если позиции нет или она чужая."""
    try:
        await cart_service.remove_item(db, current_user.id, item_id)
    except cart_service.CartItemNotFound:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Cart item not found"
        )
    return None


@router.delete("", status_code=status.HTTP_204_NO_CONTENT)
async def clear_cart(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> None:
    """Полная очистка корзины. Идемпотентно."""
    await cart_service.clear_cart(db, current_user.id)
    return None


@router.get("/total", response_model=CartTotal)
async def get_total(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> CartTotal:
    """Сумма корзины. Только по is_active=True товарам."""
    total = await cart_service.get_total(db, current_user.id)
    return CartTotal(total=total)
