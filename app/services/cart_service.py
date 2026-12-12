from sqlalchemy import func, select
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.cart import Cart, CartItem
from app.models.product import Product
from app.schemas.cart import CartItemAdd


class ProductNotFound(Exception):
    """Товар не найден или неактивен — нельзя добавить в корзину."""


class CartItemNotFound(Exception):
    """Позиция корзины не найдена или принадлежит другому пользователю."""


async def _get_or_create_cart(db: AsyncSession, user_id: int) -> Cart:
    """
    Атомарно получает или создаёт корзину пользователя.

    Race condition: два параллельных запроса одного пользователя при отсутствии
    корзины могли бы оба сделать INSERT и упасть на UNIQUE(user_id).
    Решение — `INSERT ... ON CONFLICT (user_id) DO NOTHING`, затем SELECT.
    Атомарно на уровне PostgreSQL: даже при 100 параллельных запросах
    создастся ровно одна корзина.
    """
    stmt = (
        pg_insert(Cart)
        .values(user_id=user_id)
        .on_conflict_do_nothing(index_elements=["user_id"])
    )
    await db.execute(stmt)
    await db.commit()

    result = await db.execute(select(Cart).where(Cart.user_id == user_id))
    cart = result.scalar_one()
    return cart


async def get_cart(db: AsyncSession, user_id: int) -> Cart | None:
    """
    Получить корзину без создания.

    selectinload(Cart.items) — обязателен для async: relationship `items`
    по умолчанию lazy="select", и обращение к нему во время FastAPI
    response serialization (вне await-контекста) упадёт с MissingGreenlet.

    populate_existing=True — критично при повторных вызовах в одной сессии
    (например, после DELETE /cart/items/{id}): SQLAlchemy по умолчанию
    возвращает объект из identity map, не перезагружая relationships,
    и удалённый item остаётся в `cart.items` в памяти. populate_existing
    заставляет перезагрузить объект и его eager-loaded связи из БД.
    """
    stmt = (
        select(Cart)
        .where(Cart.user_id == user_id)
        .options(selectinload(Cart.items))
        .execution_options(populate_existing=True)
    )
    result = await db.execute(stmt)
    return result.scalar_one_or_none()


async def add_items(
    db: AsyncSession, user_id: int, items: list[CartItemAdd]
) -> Cart:
    """
    Batch-добавление товаров в корзину. Атомарно.

    1. Проверяем, что ВСЕ товары существуют и is_active=True.
       Если хоть один невалиден → ProductNotFound, вся операция откатывается.
    2. Получаем/создаём корзину (ON CONFLICT DO NOTHING).
    3. Для каждого товара — атомарный UPSERT:
       INSERT ... ON CONFLICT (cart_id, product_id) DO UPDATE
       SET quantity = cart_items.quantity + EXCLUDED.quantity.

    Это устраняет race condition при параллельных запросах:
    два запроса на добавление одного товара дадут корректную сумму quantity,
    а не «последний победил» и не IntegrityError.
    """
    product_ids = {item.product_id for item in items}
    result = await db.execute(
        select(Product.id).where(
            Product.id.in_(product_ids),
            Product.is_active.is_(True),
        )
    )
    found_ids = {row[0] for row in result.all()}
    missing = product_ids - found_ids
    if missing:
        raise ProductNotFound(
            f"Products not found or inactive: {sorted(missing)}"
        )

    cart = await _get_or_create_cart(db, user_id)

    for item in items:
        stmt = (
            pg_insert(CartItem)
            .values(
                cart_id=cart.id,
                product_id=item.product_id,
                quantity=item.quantity,
            )
            .on_conflict_do_update(
                index_elements=["cart_id", "product_id"],
                set_={"quantity": CartItem.quantity + item.quantity},
            )
        )
        await db.execute(stmt)

    await db.commit()
    # Re-fetch cart с предзагруженными items.
    # После commit ORM-сессия закрывается, и lazy-loading `items`
    # во время FastAPI response serialization упал бы с MissingGreenlet.
    # populate_existing=True — чтобы SQLAlchemy обновил уже существующий
    # в identity map объект cart, а не вернул старый без items.
    stmt = (
        select(Cart)
        .where(Cart.id == cart.id)
        .options(selectinload(Cart.items))
        .execution_options(populate_existing=True)
    )
    result = await db.execute(stmt)
    return result.scalar_one()


async def remove_item(db: AsyncSession, user_id: int, item_id: int) -> None:
    """
    Удалить позицию. Проверяем владение: cart_item должен принадлежать
    корзине этого пользователя. 404 для чужой позиции — не раскрываем,
    что она существует.
    """
    cart = await get_cart(db, user_id)
    if cart is None:
        raise CartItemNotFound()
    result = await db.execute(
        select(CartItem).where(
            CartItem.id == item_id, CartItem.cart_id == cart.id
        )
    )
    item = result.scalar_one_or_none()
    if item is None:
        raise CartItemNotFound()
    await db.delete(item)
    await db.commit()


async def clear_cart(db: AsyncSession, user_id: int) -> None:
    """
    Полная очистка. Идемпотентно: если корзины нет — ничего не делаем
    (204 всё равно, клиенту не важна разница).
    """
    cart = await get_cart(db, user_id)
    if cart is None:
        return
    for item in list(cart.items):
        await db.delete(item)
    await db.commit()


async def get_total(db: AsyncSession, user_id: int) -> int:
    """
    Сумма price * quantity по всем позициям корзины, где товар is_active=True.
    Неактивные товары остаются в корзине (не ломаем историю), но не учитываются.
    Если корзины нет — 0.
    """
    cart = await get_cart(db, user_id)
    if cart is None:
        return 0
    stmt = (
        select(func.coalesce(func.sum(Product.price * CartItem.quantity), 0))
        .select_from(CartItem)
        .join(Product, Product.id == CartItem.product_id)
        .where(
            CartItem.cart_id == cart.id,
            Product.is_active.is_(True),
        )
    )
    result = await db.execute(stmt)
    return int(result.scalar_one())
