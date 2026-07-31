from functools import lru_cache
from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "LLM Wiki"
    app_version: str = "0.1.0"
    env: str = "development"
    api_prefix: str = "/api"

    database_url: str = "sqlite:///./llm_wiki.db"
    redis_url: str = "redis://localhost:6379/0"
    storage_root: Path = Field(default=Path("../storage"))

    llm_api_key: str | None = None
    anthropic_api_key: str | None = None
    anthropic_base_url: str | None = None
    claude_model: str = "claude-sonnet-5"
    claude_max_tokens: int = Field(default=2048, ge=1)
    claude_temperature: float = Field(default=0.2, ge=0, le=1)
    claude_timeout_seconds: float = Field(default=60.0, gt=0)
    embedding_api_key: str | None = None
    embedding_api_base_url: str | None = None
    embedding_model: str = "local-hash-embedding"
    embedding_dimensions: int = 256
    max_upload_size_mb: int = 50
    allowed_file_types: str = ".pdf,.docx,.xlsx,.md,.txt,.html,.png,.jpg,.jpeg"
    worker_concurrency: int = 2
    research_search_api_url: str | None = None
    research_search_api_key: str | None = None
    research_max_results: int = 5
    research_fetch_timeout_seconds: int = 12
    research_max_fetch_bytes: int = 5 * 1024 * 1024
    pdf_parser_api_url: str | None = None
    pdf_parser_api_key: str | None = None
    pdf_parser_timeout_seconds: int = 600

    log_level: str = "INFO"
    cors_origins: str = "*"

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    @property
    def cors_origin_list(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]

    @property
    def allowed_file_type_list(self) -> list[str]:
        return [item.strip().lower() for item in self.allowed_file_types.split(",") if item.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
