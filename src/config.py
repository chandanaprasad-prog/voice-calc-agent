"""Configuration management using Pydantic settings."""

from typing import Optional
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    # OpenAI API Configuration
    openai_api_key: str
    openai_model: str = "gpt-4o"

    # LLM Selection
    primary_llm: str = "openai"
    enable_llm_fallback: bool = True
    fallback_threshold: int = 2

    # Gemini API Configuration (for fallback)
    gemini_api_key: str
    gemini_model: str = "models/gemini-2.5-flash-lite"

    # Deepgram API Configuration
    deepgram_api_key: str

    # Google Search API Configuration (Optional)
    google_api_key: Optional[str] = None
    google_cse_id: Optional[str] = None

    # Server Configuration
    host: str = "0.0.0.0"
    port: int = 8000
    debug: bool = True

    # Logging
    log_level: str = "INFO"

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore"
    )


# Global settings instance
settings = Settings()
