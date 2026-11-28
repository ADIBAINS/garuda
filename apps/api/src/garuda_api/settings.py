"""Environment-backed API settings."""

from functools import lru_cache
from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Validated application settings with loopback-safe defaults."""

    model_config = SettingsConfigDict(env_prefix="GARUDA_", env_file=".env", extra="ignore")
    environment: str = "development"
    host: str = "127.0.0.1"
    port: int = 8000
    database_url: str = "postgresql+psycopg://garuda:change-me@127.0.0.1:5432/garuda"
    acceptance_trace_dir: Path | None = None
    can_required: bool = False
    spool_cap_bytes: int = Field(default=2 * 1024**3, gt=0)
    demo_ml_control: bool = True
    model_registry: str = "training/registry/phase3-v1"


@lru_cache
def get_settings() -> Settings:
    """Return the cached process settings."""
    return Settings()
