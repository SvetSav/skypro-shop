from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.product import Product
from app.schemas.product import ProductCreate, ProductUpdate


async def list_active(db: AsyncSession) -> list[Product]:
    """
    Список активных товаров. Сортировка по id — детерминированный порядок
    (важно для тестов и для UI).
    """
    stmt = (
        select(Product)
        .where(Product.is_active.is_(True))
        .order_by(Product.id)
    )
    result = await db.execute(stmt)
    return list(result.scalars().all())


async def create(db: AsyncSession, data: ProductCreate) -> Product:
    product = Product(name=data.name, price=data.price, is_active=True)
    db.add(product)
    await db.commit()
    await db.refresh(product)
    return product


async def update(
    db: AsyncSession, product_id: int, data: ProductUpdate
) -> Product | None:
    """
    Частичное обновление. Передаём только те поля, которые явно указаны
    (exclude_unset=True) — иначе None-дефолты затрут существующие значения.
    """
    product = await db.get(Product, product_id)
    if product is None:
        return None
    update_data = data.model_dump(exclude_unset=True)
    for key, value in update_data.items():
        setattr(product, key, value)
    await db.commit()
    await db.refresh(product)
    return product


async def soft_delete(db: AsyncSession, product_id: int) -> bool:
    """
    Soft delete: is_active=False. НЕ физическое удаление.
    Обоснование: FK из CartItem (Этап 6) — физический DELETE сломает
    существующие корзины. Неактивный товар не показывается в GET /products
    и не учитывается в total корзины, но остаётся в БД.
    """
    product = await db.get(Product, product_id)
    if product is None:
        return False
    product.is_active = False
    await db.commit()
    return True
