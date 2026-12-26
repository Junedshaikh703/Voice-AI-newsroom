from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from environment variables and .env."""

    model_config = SettingsConfigDict(
        env_file="../.env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_env: str = "development"
    database_url: str = "sqlite:///./voice_intelligence.db"
    llm_provider: str = ""
    llm_model: str = ""
    llm_api_key: str = ""
    tavily_api_key: str = ""
    github_token: str = ""
    huggingface_token: str = ""
    log_level: str = "INFO"
    collection_interval_minutes: int = 60
    max_articles_per_source_per_run: int = 25
    cors_origins: list[str] = ["http://localhost:5173", "http://127.0.0.1:5173"]


@lru_cache
def get_settings() -> Settings:
    """Return cached application settings instance."""
    return Settings()
