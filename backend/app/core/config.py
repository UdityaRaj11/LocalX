"""Application settings loaded from environment variables."""

from functools import lru_cache
from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    APP_NAME: str = "LocalX API"
    ENVIRONMENT: str = "development"
    DEBUG: bool = True

    DATABASE_URL: str = "postgresql+psycopg://postgres:postgres@localhost:5432/localx"

    JWT_SECRET_KEY: str = "localx-dev-secret-change-in-production-32chars"
    JWT_ALGORITHM: str = "HS256"
    JWT_ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24 * 7  # 7 days for mobile pilot

    OTP_EXPIRE_SECONDS: int = 300
    OTP_MAX_ATTEMPTS: int = 5
    OTP_DEV_ECHO: bool = True
    OTP_DEV_STATIC_CODE: str = ""

    ADMIN_PASSWORD: str = "localx-admin-dev"

    # Groq LLM Intake (Day 2)
    GROQ_API_KEY: str = ""
    GROQ_MODEL: str = "llama-3.3-70b-versatile"
    GROQ_BASE_URL: str = "https://api.groq.com/openai/v1"
    GROQ_TIMEOUT_SECONDS: float = 15.0

    # Media Upload (Day 2)
    UPLOAD_DIR: str = "uploads"
    MAX_REQUEST_IMAGES: int = 3
    MAX_IMAGE_SIZE_BYTES: int = 2 * 1024 * 1024  # 2 MB per compressed image

    # Free Push Notifications (Day 3): Built-in WebSocket + DB In-App + optional ntfy.sh
    NTFY_ENABLED: bool = False
    NTFY_BASE_URL: str = "https://ntfy.sh"
    NTFY_TOPIC_PREFIX: str = "localx-pro"
    NTFY_TIMEOUT_SECONDS: float = 5.0

    @field_validator("DATABASE_URL", mode="before")
    @classmethod
    def _normalize_database_url(cls, value: str) -> str:
        """Ensure PostgreSQL URLs from PaaS providers (e.g. Render) use psycopg v3."""
        if isinstance(value, str):
            if value.startswith("postgres://"):
                return value.replace("postgres://", "postgresql+psycopg://", 1)
            if value.startswith("postgresql://"):
                return value.replace("postgresql://", "postgresql+psycopg://", 1)
        return value


@lru_cache
def get_settings() -> Settings:
    return Settings()
