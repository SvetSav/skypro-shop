from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """
    Настройки приложения, читаются из .env.

    Почему pydantic-settings, а не os.getenv:
    - Валидация типов на старте (упало — сразу видно, какая переменная неверная).
    - Единая точка правды: Settings — это typed-объект, IDE подсказывает поля.
    - Секреты не разбредаются по коду в виде строк.
    """

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=True,
        extra="ignore",
    )

    # Database
    POSTGRES_USER: str
    POSTGRES_PASSWORD: str
    POSTGRES_DB: str
    DATABASE_URL: str

    # App
    APP_NAME: str = "Skypro Shop API"
    APP_VERSION: str = "0.2.0"


# Синглтон: один экземпляр на процесс
settings = Settings()
