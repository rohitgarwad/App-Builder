"""
Centralized configuration management for App-Builder.

Uses pydantic-settings for environment variable support and validation.
All settings can be overridden via environment variables with APP_BUILDER_ prefix.
"""

import os
from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings with environment variable support."""

    model_config = SettingsConfigDict(
        env_prefix="APP_BUILDER_",
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # API Keys
    groq_api_key: str | None = None
    openai_api_key: str | None = None
    openrouter_api_key: str | None = None
    google_api_key: str | None = None
    anthropic_api_key: str | None = None

    # LLM Configuration
    llm_provider: str = "groq"
    llm_model: str = "llama-3.3-70b-versatile"  # Best free Groq model for coding

    # Execution Configuration
    max_retries: int = 3
    max_workers: int = 4
    recursion_limit: int = 100

    # Project Configuration
    project_dir: str = "generated_project"

    # File Limits
    max_file_size_kb: int = 500

    # Debugging
    debug: bool = False
    log_file: str = "app_builder.log"
    log_level: str = "INFO"

    # Cache Configuration
    cache_enabled: bool = True
    cache_dir: str = ".cache"

    @property
    def max_file_size_bytes(self) -> int:
        """Get max file size in bytes."""
        return self.max_file_size_kb * 1024

    @property
    def project_dir_absolute(self) -> str:
        """Get absolute path to project directory."""
        return os.path.abspath(self.project_dir)


@lru_cache
def get_settings() -> Settings:
    """
    Get cached settings instance.

    Uses lru_cache to ensure settings are only loaded once.
    Clear cache with get_settings.cache_clear() if needed.

    Returns:
        Settings instance with values from environment.
    """
    return Settings()


# Convenience export
settings = get_settings()
