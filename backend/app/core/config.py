"""Application configuration loaded from environment variables."""

from functools import lru_cache
from typing import List
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # Application
    APP_NAME: str = "DataStudio"
    APP_ENV: str = "development"
    DEBUG: bool = True
    API_PREFIX: str = "/api"
    CORS_ORIGINS: str = "http://localhost:3000,http://127.0.0.1:3000"

    # PostgreSQL - Application Metadata (Read/Write)
    DATABASE_HOST: str = "localhost"
    DATABASE_PORT: int = 5433
    DATABASE_NAME: str = "DataStudioDB"
    DATABASE_USER: str = "postgres"
    DATABASE_PASSWORD: str = ""
    APP_DB_SCHEMA: str = "datastudio_app"

    # PostgreSQL - Target Business / Analytics DB (Optional override; defaults to App DB if blank)
    BUSINESS_DATABASE_HOST: str = ""
    BUSINESS_DATABASE_PORT: int = 0
    BUSINESS_DATABASE_NAME: str = ""
    BUSINESS_DATABASE_USER: str = ""
    BUSINESS_DATABASE_PASSWORD: str = ""

    # Legacy alias for read-only role if BUSINESS_DATABASE_USER is not set
    READONLY_DATABASE_USER: str = "datastudio_readonly"
    READONLY_DATABASE_PASSWORD: str = ""

    # Query Execution Limits
    MAX_QUERY_ROWS: int = 1000
    QUERY_TIMEOUT_MS: int = 10000
    MAX_SQL_RETRIES: int = 3
    ALLOWED_BUSINESS_SCHEMAS: str = "public"

    # Ollama & Gemma 4
    OLLAMA_BASE_URL: str = "http://localhost:11434"
    OLLAMA_MODEL: str = "gemma4"

    # JWT Authentication
    JWT_SECRET_KEY: str = "change-me-in-production"
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7

    @property
    def cors_origins_list(self) -> List[str]:
        return [origin.strip() for origin in self.CORS_ORIGINS.split(",") if origin.strip()]

    @property
    def allowed_schemas_list(self) -> List[str]:
        return [s.strip() for s in self.ALLOWED_BUSINESS_SCHEMAS.split(",") if s.strip()]

    @property
    def app_database_url(self) -> str:
        from urllib.parse import quote_plus
        user = quote_plus(self.DATABASE_USER)
        pw = quote_plus(self.DATABASE_PASSWORD)
        return f"postgresql+asyncpg://{user}:{pw}@{self.DATABASE_HOST}:{self.DATABASE_PORT}/{self.DATABASE_NAME}"

    @property
    def sync_database_url(self) -> str:
        from urllib.parse import quote_plus
        user = quote_plus(self.DATABASE_USER)
        pw = quote_plus(self.DATABASE_PASSWORD)
        return f"postgresql+psycopg://{user}:{pw}@{self.DATABASE_HOST}:{self.DATABASE_PORT}/{self.DATABASE_NAME}"

    @property
    def business_host(self) -> str:
        return self.BUSINESS_DATABASE_HOST.strip() or self.DATABASE_HOST

    @property
    def business_port(self) -> int:
        return self.BUSINESS_DATABASE_PORT if self.BUSINESS_DATABASE_PORT > 0 else self.DATABASE_PORT

    @property
    def business_name(self) -> str:
        return self.BUSINESS_DATABASE_NAME.strip() or self.DATABASE_NAME

    @property
    def business_user(self) -> str:
        return (
            self.BUSINESS_DATABASE_USER.strip()
            or self.READONLY_DATABASE_USER.strip()
            or self.DATABASE_USER
        )

    @property
    def business_password(self) -> str:
        if self.BUSINESS_DATABASE_USER.strip():
            return self.BUSINESS_DATABASE_PASSWORD
        return self.READONLY_DATABASE_PASSWORD or self.DATABASE_PASSWORD

    @property
    def business_inspector_url(self) -> str:
        from urllib.parse import quote_plus
        return (
            f"postgresql+asyncpg://{quote_plus(self.business_user)}:{quote_plus(self.business_password)}"
            f"@{self.business_host}:{self.business_port}/{self.business_name}"
        )

    @property
    def readonly_dsn(self) -> str:
        from urllib.parse import quote_plus
        return (
            f"postgresql://{quote_plus(self.business_user)}:{quote_plus(self.business_password)}"
            f"@{self.business_host}:{self.business_port}/{self.business_name}"
        )


@lru_cache
def get_settings() -> Settings:
    return Settings()
