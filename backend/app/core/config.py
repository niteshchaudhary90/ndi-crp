"""Application settings loaded from environment variables."""

from functools import lru_cache
from pathlib import Path
from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent.parent


class Settings(BaseSettings):
    """Typed runtime configuration for the FastAPI backend."""

    app_name: str = "Nepal Disaster Intelligence & Community Risk Platform"
    app_env: str = "development"
    debug: bool = False
    log_level: str = "INFO"

    api_host: str = "127.0.0.1"
    api_port: int = 8000
    cors_origins_raw: str = Field(
        default="http://localhost:5173,http://127.0.0.1:5173",
        alias="CORS_ORIGINS",
    )

    database_url: str = Field(
        default="postgresql+psycopg2://ndicrp_user:CHANGE_ME@localhost:5432/ndicrp_db",
        alias="DATABASE_URL",
    )
    model_artifacts_dir: str = Field(
        default=str(PROJECT_ROOT / "ml" / "artifacts"),
        alias="MODEL_ARTIFACTS_DIR",
    )
    active_model_version: str = Field(default="v1.0.0", alias="ACTIVE_MODEL_VERSION")

    model_config = SettingsConfigDict(
        env_file=str(PROJECT_ROOT / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
        populate_by_name=True,
    )

    @property
    def cors_origins(self) -> list[str]:
        """Parse comma-separated CORS origins safely."""
        return [origin.strip() for origin in self.cors_origins_raw.split(",") if origin.strip()]


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return cached Settings instance."""
    return Settings()
