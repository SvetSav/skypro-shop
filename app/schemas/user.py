import re
from datetime import datetime

from pydantic import (
    BaseModel,
    ConfigDict,
    EmailStr,
    Field,
    field_validator,
    model_validator,
)


class UserCreate(BaseModel):
    """
    Схема регистрации.

    Все поля обязательны (required), confirm_password используется ТОЛЬКО
    для валидации и не сохраняется в БД.
    """

    full_name: str = Field(..., min_length=1, max_length=255)
    email: EmailStr
    phone: str = Field(..., pattern=r"^\+7\d{10}$")
    password: str = Field(..., min_length=8)
    confirm_password: str

    @field_validator("password")
    @classmethod
    def validate_password(cls, v: str) -> str:
        """
        Валидация пароля по ТЗ.

        Трактовка «только латиница»: запрещена кириллица, цифры РАЗРЕШЕНЫ,
        спецсимволы — строго из набора $%&!:.
        Если куратор скажет «цифры нельзя» — убрать (?!.*\\d) из регулярки
        (одна строка, см. README, раздел «Соответствие ТЗ»).
        """
        pattern = r"^(?=.*[a-z])(?=.*[A-Z])(?=.*[$%&!:])(?=.*\d)[A-Za-z\d$%&!:]{8,}$"
        if not re.match(pattern, v):
            raise ValueError(
                "Password must be at least 8 characters, contain at least one "
                "uppercase letter, one digit, and one special character from $%&!:"
            )
        return v

    @model_validator(mode="after")
    def validate_passwords_match(self) -> "UserCreate":
        """confirm_password должен совпадать с password, иначе 422."""
        if self.password != self.confirm_password:
            raise ValueError("Passwords do not match")
        return self


class UserRead(BaseModel):
    """Схема ответа: без пароля и confirm_password."""

    id: int
    full_name: str
    email: EmailStr
    phone: str
    is_admin: bool
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)
