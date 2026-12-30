from functools import lru_cache
from pathlib import Path

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

BACKEND_DIR = Path(__file__).resolve().parents[2]
ENV_FILE = BACKEND_DIR / ".env"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=ENV_FILE,
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    app_name: str = "OneBroker"
    app_env: str = "development"
    debug: bool = False
    api_prefix: str = "/api"
    allowed_origins: str = "http://localhost:5500,http://127.0.0.1:5500"
    site_base_url: str = "http://localhost:5500"

    database_url: str = ""
    supabase_url: str = ""
    supabase_anon_key: str = ""
    supabase_jwt_secret: str = ""
    # Strictly server-side only; used exclusively by FastAPI for Supabase Storage operations.
    supabase_service_role_key: str = ""

    # Supabase Storage buckets
    supabase_public_bucket: str = "property-images"
    supabase_private_bucket: str = "owner-documents"

    # Optional initial admin reference (used only by explicit promotion script, never auto-trusted)
    admin_email: str = ""

    @field_validator("database_url", mode="before")
    @classmethod
    def normalize_database_url(cls, value: str) -> str:
        if not value:
            return ""
        url = value.strip()
        if url.startswith("postgres://"):
            return "postgresql+psycopg://" + url[len("postgres://") :]
        if url.startswith("postgresql://"):
            return "postgresql+psycopg://" + url[len("postgresql://") :]
        return url

    @field_validator("supabase_url", "site_base_url", mode="before")
    @classmethod
    def strip_trailing_slash(cls, value: str) -> str:
        return value.strip().rstrip("/") if value else ""

    @property
    def cors_origins(self) -> list[str]:
        return [origin.strip() for origin in self.allowed_origins.split(",") if origin.strip()]

    @property
    def supabase_configured(self) -> bool:
        return bool(self.supabase_url and self.supabase_anon_key)

    @property
    def storage_configured(self) -> bool:
        return bool(
            self.supabase_url
            and self.supabase_service_role_key
            and self.supabase_public_bucket
            and self.supabase_private_bucket
        )


@lru_cache
def get_settings() -> Settings:
    return Settings()
