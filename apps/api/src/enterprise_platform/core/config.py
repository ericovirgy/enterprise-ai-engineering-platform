"""Application settings (environment variables override .env files)."""

from __future__ import annotations

from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict
from sqlalchemy.engine import URL


class Settings(BaseSettings):
    # ".env" in the working directory wins over the repository root one.
    model_config = SettingsConfigDict(
        env_file=("../../.env", ".env"), env_file_encoding="utf-8", extra="ignore"
    )

    APP_VERSION: str = "0.1.0"
    ENVIRONMENT: str = "development"
    APP_AUTH_MODE: str = "DEMO"

    POSTGRES_SERVER: str = "localhost"
    POSTGRES_PORT: int = 5432
    POSTGRES_USER: str = "app_user"
    POSTGRES_PASSWORD: str = ""
    POSTGRES_PASSWORD_FILE: str | None = None
    POSTGRES_DB: str = "enterprise_ai"
    DATABASE_URL: str | None = None

    HOST: str = "127.0.0.1"
    PORT: int = 8000

    OLLAMA_BASE_URL: str = "http://localhost:11434"
    EMBEDDING_MODEL: str = "bge-m3"
    CHAT_MODEL: str = "llama3.2"

    MICROSOFT_TENANT_ID: str = ""
    MICROSOFT_AUDIENCE: str = ""

    def get_database_url(self) -> str:
        if self.DATABASE_URL:
            return self.DATABASE_URL
        password = self.POSTGRES_PASSWORD
        if not password and self.POSTGRES_PASSWORD_FILE:
            password = Path(self.POSTGRES_PASSWORD_FILE).read_text(encoding="utf-8").strip()
        return URL.create(
            "postgresql+psycopg",
            username=self.POSTGRES_USER,
            password=password or None,
            host=self.POSTGRES_SERVER,
            port=self.POSTGRES_PORT,
            database=self.POSTGRES_DB,
        ).render_as_string(hide_password=False)


def get_settings() -> Settings:
    return Settings()
