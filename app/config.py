"""Application settings loaded from environment variables (prefix GRANTFINDER_).

Secrets are never hard-coded. In production the app refuses to start unless a
real administrator password hash and a strong session secret are configured.
"""

from functools import lru_cache
from typing import Literal

from pydantic_settings import BaseSettings, SettingsConfigDict

PLACEHOLDER_MARKERS = ("change-me", "changeme", "placeholder", "example", "<")
MIN_SESSION_SECRET_LENGTH = 32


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

    # Administrator (single account). Only an Argon2 hash is stored, never the password.
    admin_username: str = "admin"
    admin_password_hash: str | None = None
    session_secret: str | None = None
    session_max_age_seconds: int = 8 * 60 * 60
    login_max_failures: int = 5
    login_lockout_seconds: int = 15 * 60

    # MCP adapter (read-only tools at /mcp). Hosts/origins allowed by DNS-rebinding protection.
    mcp_enabled: bool = True
    mcp_allowed_hosts: str = "127.0.0.1:*,localhost:*"
    mcp_allowed_origins: str = "https://claude.ai,https://claude.com"

    @property
    def is_production(self) -> bool:
        return self.environment == "production"

    @property
    def login_enabled(self) -> bool:
        return bool(self.admin_password_hash)


class ConfigurationError(RuntimeError):
    pass


def _looks_like_placeholder(value: str) -> bool:
    lowered = value.lower()
    return any(marker in lowered for marker in PLACEHOLDER_MARKERS)


def check_production_settings(settings: Settings) -> None:
    """Fail fast instead of running a public instance with missing or example secrets."""
    if not settings.is_production:
        return
    problems = []
    secret = settings.session_secret or ""
    if len(secret) < MIN_SESSION_SECRET_LENGTH or _looks_like_placeholder(secret):
        problems.append(
            f"GRANTFINDER_SESSION_SECRET must be a random value of at least {MIN_SESSION_SECRET_LENGTH} characters"
        )
    pw_hash = settings.admin_password_hash or ""
    if not pw_hash.startswith("$argon2") or _looks_like_placeholder(pw_hash):
        problems.append("GRANTFINDER_ADMIN_PASSWORD_HASH must be an Argon2 hash (python -m scripts.hash_password)")
    if not settings.admin_username.strip():
        problems.append("GRANTFINDER_ADMIN_USERNAME must not be empty")
    if problems:
        raise ConfigurationError("Refusing to start in production: " + "; ".join(problems) + ".")


@lru_cache
def get_settings() -> Settings:
    return Settings()
