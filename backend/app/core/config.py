"""Application settings loaded from environment variables."""

from functools import lru_cache
import os
from pathlib import Path
from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict
from sqlalchemy.engine import URL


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

    postgres_host: str = Field(default="localhost", alias="POSTGRES_HOST")
    postgres_port: int = Field(default=5432, alias="POSTGRES_PORT")
    postgres_db: str = Field(default="ndicrp_db", alias="POSTGRES_DB")
    postgres_user: str = Field(default="ndicrp_user", alias="POSTGRES_USER")
    postgres_password: str | None = Field(default=None, alias="POSTGRES_PASSWORD")
    database_url: str = Field(
        default="postgresql+psycopg2://ndicrp_user:CHANGE_ME@localhost:5432/ndicrp_db",
        alias="DATABASE_URL",
    )
    model_artifacts_dir: str = Field(
        default=str(PROJECT_ROOT / "ml" / "artifacts"),
        alias="MODEL_ARTIFACTS_DIR",
    )
    active_model_version: str = Field(default="v1.0.0", alias="ACTIVE_MODEL_VERSION")
    bipad_api_base_url: str = Field(
        default="https://bipadportal.gov.np/api/v1",
        alias="BIPAD_API_BASE_URL",
    )
    llm_base_url: str = Field(default="http://127.0.0.1:11434/v1", alias="LLM_BASE_URL")
    llm_api_key: str = Field(default="ollama", alias="LLM_API_KEY")
    llm_model: str = Field(default="llama3.2", alias="LLM_MODEL")
    llm_timeout_seconds: int = Field(default=25, alias="LLM_TIMEOUT_SECONDS")

    model_config = SettingsConfigDict(
        env_file=str(PROJECT_ROOT / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
        populate_by_name=True,
    )

    @property
    def effective_database_url(self) -> str:
        """Build URL safely (encoding special chars like `@` in password) unless env DATABASE_URL overrides."""
        env_db_url = os.getenv("DATABASE_URL")
        if env_db_url:
            return env_db_url
        if self.postgres_password and self.postgres_password != "CHANGE_ME_STRONG_LOCAL_PASSWORD":
            return URL.create(
                "postgresql+psycopg2",
                username=self.postgres_user,
                password=self.postgres_password,
                host=self.postgres_host,
                port=self.postgres_port,
                database=self.postgres_db,
            ).render_as_string(hide_password=False)
        return self.database_url

    @property
    def cors_origins(self) -> list[str]:
        """Parse comma-separated CORS origins safely."""
        return [origin.strip() for origin in self.cors_origins_raw.split(",") if origin.strip()]


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return cached Settings instance."""
    return Settings()
