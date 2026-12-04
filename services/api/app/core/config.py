"""Application configuration loaded from environment variables."""

from functools import lru_cache
from typing import Literal

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Runtime settings for the API and background worker."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "research-to-project-api"
    app_version: str = "0.1.0"
    app_env: Literal["development", "staging", "production"] = "development"
    log_level: str = "INFO"

    api_base_url: str = "http://localhost:8000"
    cors_origins: str = "http://localhost:3000"

    supabase_url: str = ""
    supabase_service_role_key: str = Field(default="", repr=False)
    supabase_jwt_secret: str = Field(default="", repr=False)
    supabase_jwt_audience: str = "authenticated"
    database_url: str = Field(default="", repr=False)

    semantic_scholar_api_key: str = Field(default="", repr=False)
    openalex_api_key: str = Field(default="", repr=False)
    crossref_mailto: str = ""
    unpaywall_email: str = ""

    llm_provider: str = ""
    llm_api_key: str = Field(default="", repr=False)
    llm_model: str = ""
    embedding_provider: str = ""
    embedding_api_key: str = Field(default="", repr=False)
    embedding_model: str = ""

    job_backend: Literal["database", "redis"] = "database"
    redis_url: str = Field(default="", repr=False)
    sentry_dsn: str = Field(default="", repr=False)

    @property
    def cors_origin_list(self) -> list[str]:
        """Parse comma-separated CORS origins."""
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]


@lru_cache
def get_settings() -> Settings:
    """Return cached application settings."""
    return Settings()
