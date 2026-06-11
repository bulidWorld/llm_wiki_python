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
    embedding_api_key: str | None = None
    embedding_api_base_url: str | None = None
    embedding_model: str = "local-hash-embedding"
    embedding_dimensions: int = 256
    max_upload_size_mb: int = 50
    allowed_file_types: str = ".pdf,.docx,.xlsx,.md,.txt,.html,.png,.jpg,.jpeg"
    worker_concurrency: int = 2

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
