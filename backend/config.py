"""
Configuration management using Pydantic BaseSettings.
All environment variables are loaded and validated here.
"""

from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import Field, field_validator
from typing import Literal
import os


class Settings(BaseSettings):
    """Application settings with environment variable loading."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore"
    )

    # LM Studio (Local LLM)
    local_llm_base_url: str = "http://localhost:1234/v1"
    local_llm_model: str = "qwen2.5-20b-instruct"
    local_llm_timeout: int = 45

    # Chutes API (Fallback LLM)
    chutes_api_key: str = ""
    chutes_base_url: str = "https://llm.chutes.ai/v1"
    chutes_model: str = "deepseek-ai/DeepSeek-R1"

    # Brave Search (Fallback Search)
    brave_api_key: str = ""

    # Groq API (Fallback STT)
    groq_api_key: str = ""
    whisper_local_timeout: int = 10

    # Supabase
    supabase_url: str = ""
    supabase_anon_key: str = ""
    supabase_service_role_key: str = ""

    # App Configuration
    temp_dir: str = "./tmp"
    max_upload_size_mb: int = 500
    whisper_model_size: Literal["tiny", "base", "small", "medium", "large-v1", "large-v2", "large-v3"] = "medium"
    max_concurrent_brand_research: int = 3

    # Regional Amazon domains
    regional_amazon_domains: dict[str, str] = {
        "us": "amazon.com",
        "uk": "amazon.co.uk",
        "in": "amazon.in",
        "ca": "amazon.ca",
        "de": "amazon.de",
        "au": "amazon.com.au",
        "jp": "amazon.co.jp"
    }

    @field_validator("temp_dir")
    @classmethod
    def create_temp_dir(cls, v: str) -> str:
        """Ensure temp directory exists."""
        os.makedirs(v, exist_ok=True)
        return v

    @field_validator("whisper_model_size")
    @classmethod
    def validate_whisper_model(cls, v: str) -> str:
        """Validate Whisper model size."""
        valid_models = ["tiny", "base", "small", "medium", "large-v1", "large-v2", "large-v3"]
        if v not in valid_models:
            raise ValueError(f"Invalid Whisper model. Must be one of: {valid_models}")
        return v


# Global settings instance
settings = Settings()
