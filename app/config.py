"""Application settings loaded from environment variables (prefix GRANTFINDER_).

Secrets are never hard-coded here. Stage 6 adds administrator and session
settings with fail-safe checks for production.
"""

from functools import lru_cache
from typing import Literal

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_prefix="GRANTFINDER_",
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "GrantFinder"
    environment: Literal["development", "test", "production"] = "development"
    # SQLite file in a dedicated data directory (git-ignored; a volume in Docker).
    database_url: str = "sqlite:///./data/grantfinder.db"


@lru_cache
def get_settings() -> Settings:
    return Settings()
