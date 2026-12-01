from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict


# Locate the Backend folder regardless of the terminal's current directory
BASE_DIR = Path(__file__).resolve().parents[2]

ENV_FILE = BASE_DIR / ".env"


class Settings(BaseSettings):
    APP_NAME: str = "Taskora"
    APP_VERSION: str = "1.0.0"
    DEBUG: bool = True

    MONGODB_URL: str
    DATABASE_NAME: str = "Taskora"

    SECRET_KEY: str
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30

    model_config = SettingsConfigDict(
        env_file=ENV_FILE,
        env_file_encoding="utf-8",
        extra="ignore"
    )


settings = Settings()