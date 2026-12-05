from sqlalchemy.orm import DeclarativeBase


class Base(DeclarativeBase):
    """
    Базовый класс для всех ORM-моделей.

    На Этапе 3 от него унаследуются User, Product, Cart, CartItem, RefreshToken.
    Alembic берёт Base.metadata как target_metadata — отсюда он видит все таблицы.
    """
    pass
