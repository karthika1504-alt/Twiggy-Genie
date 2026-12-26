from pathlib import Path
from functools import lru_cache
from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

PROJECT_ROOT = Path(__file__).resolve().parents[2]
BACKEND_ROOT = Path(__file__).resolve().parents[1]


class Settings(BaseSettings):
    """Application settings loaded strictly from environment variables / .env."""

    model_config = SettingsConfigDict(
        env_file=(str(PROJECT_ROOT / ".env"), str(BACKEND_ROOT / ".env")),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "Twiggy Genie API"
    environment: str = "development"
    debug: bool = False

    # PostgreSQL connection string (must be supplied via environment variable in production)
    database_url: str = Field(
        default="postgresql+psycopg2://postgres:postgres@localhost:5432/twiggy_genie",
        alias="DATABASE_URL",
    )

    # Gemini API configuration (never hardcode API keys)
    gemini_api_key: str | None = Field(default=None, alias="GEMINI_API_KEY")
    gemini_model: str = Field(default="gemini-helium", alias="GEMINI_MODEL")
    gemini_api_version: str = Field(default="v1", alias="GEMINI_API_VERSION")
    gemini_timeout_seconds: float = Field(default=60.0, alias="GEMINI_TIMEOUT_SECONDS")

    # Optional MCP server integration (disabled by default; direct DB services used in-process)
    mcp_server_url: str | None = Field(default=None, alias="MCP_SERVER_URL")

    # Dataset location preserving exact R001-R120 / D0001-D3000 IDs
    dataset_dir: Path = Field(
        default=PROJECT_ROOT / "1797832421911-twiggy_genie_v1" / "twiggy_genie_v1",
        alias="DATASET_DIR",
    )

    # Business & safety defaults
    high_value_order_threshold: int = Field(
        default=2000, alias="HIGH_VALUE_ORDER_THRESHOLD"
    )
    cors_origins: str = Field(
        default="http://localhost:5173,http://127.0.0.1:5173,http://localhost:3000",
        alias="CORS_ORIGINS",
    )
    max_agent_tool_rounds: int = Field(default=8, alias="MAX_AGENT_TOOL_ROUNDS")

    @field_validator("database_url", mode="before")
    @classmethod
    def normalize_database_url(cls, value: str) -> str:
        """Normalize Railway/Heroku postgres:// or postgresql:// URLs for SQLAlchemy psycopg2."""
        if not isinstance(value, str):
            return value
        url = value.strip()
        if url.startswith("postgres://"):
            return "postgresql+psycopg2://" + url[len("postgres://") :]
        if url.startswith("postgresql://"):
            return "postgresql+psycopg2://" + url[len("postgresql://") :]
        return url

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]

    @property
    def gemini_configured(self) -> bool:
        return bool(self.gemini_api_key and self.gemini_api_key.strip())


@lru_cache
def get_settings() -> Settings:
    return Settings()
