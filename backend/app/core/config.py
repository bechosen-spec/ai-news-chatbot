"""Environment-based application configuration."""

from functools import lru_cache
from pathlib import Path
from typing import Annotated, Literal

from pydantic import Field, SecretStr, field_validator
from pydantic_settings import BaseSettings, NoDecode, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    app_name: str = "AI News Chatbot API"
    app_version: str = "0.3.0"
    app_env: str = "development"
    database_url: str = "sqlite:///./ai_news.db"
    db_pool_size: int = Field(default=1, ge=1, le=20)
    db_max_overflow: int = Field(default=0, ge=0, le=50)
    model_path: Path = Path("ml/artifacts/selected_model.joblib")
    model_metadata_path: Path = Path("ml/artifacts/model_metadata.json")
    allowed_origins: Annotated[list[str], NoDecode] = Field(
        default_factory=lambda: ["http://localhost:5173", "http://localhost:3000"]
    )
    log_level: str = "INFO"
    admin_api_key: SecretStr | None = None
    cron_secret: SecretStr | None = None
    ingestion_timeout_seconds: float = Field(default=15.0, ge=1, le=60)
    ingestion_retry_limit: int = Field(default=3, ge=1, le=5)
    news_excerpt_max_characters: int = Field(default=1_500, ge=200, le=5_000)
    llm_provider: Literal["disabled", "openai"] = "disabled"
    llm_api_key: SecretStr | None = None
    llm_base_url: str = "https://api.openai.com/v1"
    llm_model: str = "gpt-4o-mini"
    llm_timeout_seconds: float = Field(default=20, ge=1, le=120)
    llm_retry_limit: int = Field(default=2, ge=1, le=5)
    llm_max_output_tokens: int = Field(default=700, ge=100, le=4_000)
    rag_max_question_characters: int = Field(default=2_000, ge=100, le=10_000)
    rag_max_context_characters: int = Field(default=12_000, ge=1_000, le=50_000)
    rag_result_limit: int = Field(default=6, ge=1, le=12)
    session_cookie_name: str = "ai_news_session"
    csrf_cookie_name: str = "ai_news_csrf"
    session_ttl_hours: int = Field(default=168, ge=1, le=720)
    cookie_secure: bool = False
    cookie_samesite: Literal["lax", "strict", "none"] = "lax"
    auth_rate_limit: int = Field(default=10, ge=2, le=100)
    auth_rate_window_seconds: int = Field(default=60, ge=10, le=3_600)

    @field_validator("allowed_origins", mode="before")
    @classmethod
    def split_origins(cls, value):
        if isinstance(value, str) and not value.lstrip().startswith("["):
            return [item.strip() for item in value.split(",") if item.strip()]
        return value


@lru_cache
def get_settings() -> Settings:
    return Settings()
