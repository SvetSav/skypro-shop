from datetime import datetime

from sqlalchemy import (
    DateTime,
    ForeignKey,
    Integer,
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base


class Cart(Base):
    """
    Корзина пользователя. ОДНА на пользователя (user_id UNIQUE).

    Ленивое создание: корзина появляется только при первом добавлении товара.
    Обоснование: не плодим пустые корзины для неактивных пользователей —
    экономим строки в БД и упрощаем миграции.
    """

    __tablename__ = "carts"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"),
        unique=True,
        nullable=False,
        index=True,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    items: Mapped[list["CartItem"]] = relationship(
        back_populates="cart",
        cascade="all, delete-orphan",
        order_by="CartItem.id",
    )


class CartItem(Base):
    """
    Позиция корзины: товар + количество.

    UNIQUE(cart_id, product_id) — критично: два параллельных запроса
    на добавление одного товара не создадут две строки. При INSERT
    используется ON CONFLICT DO UPDATE (см. cart_service) — атомарный upsert.

    FK на product — с default ON DELETE NO ACTION (RESTRICT-поведение):
    физически удалить Product нельзя, пока он в чьей-то корзине.
    На Этапе 5 был прописан soft delete (is_active=False) — эта стратегия
    полностью совместима с этим ограничением.
    """

    __tablename__ = "cart_items"
    __table_args__ = (
        UniqueConstraint("cart_id", "product_id", name="uq_cart_items_cart_product"),
    )

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    cart_id: Mapped[int] = mapped_column(
        ForeignKey("carts.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    product_id: Mapped[int] = mapped_column(
        ForeignKey("products.id"), nullable=False, index=True
    )
    quantity: Mapped[int] = mapped_column(Integer, nullable=False)

    cart: Mapped[Cart] = relationship(back_populates="items")
    product = relationship("Product", lazy="joined")
