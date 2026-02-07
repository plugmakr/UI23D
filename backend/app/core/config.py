"""Application configuration."""

from functools import lru_cache
from pathlib import Path
from typing import Optional

from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """Application settings with environment variable support."""

    # API
    app_name: str = "UI23D API"
    version: str = "0.1.0"
    debug: bool = False
    api_prefix: str = "/api"

    # CORS
    cors_origins: list[str] = ["http://localhost:3000", "http://127.0.0.1:3000"]

    # File Storage
    storage_type: str = "local"  # local or s3
    upload_dir: Path = Path("./uploads")
    output_dir: Path = Path("./outputs")
    max_upload_size_mb: int = 50

    # S3 (optional)
    s3_bucket: Optional[str] = None
    s3_region: Optional[str] = None
    s3_access_key: Optional[str] = None
    s3_secret_key: Optional[str] = None
    s3_endpoint_url: Optional[str] = None  # For MinIO

    # Redis
    redis_url: str = "redis://localhost:6379/0"

    # Celery
    celery_broker_url: str = "redis://localhost:6379/0"
    celery_result_backend: str = "redis://localhost:6379/0"

    # Blender
    blender_executable: str = "blender"
    blender_scripts_dir: Path = Path("../blender/scripts")
    blender_timeout_seconds: int = 600

    # Vision API
    vision_provider: str = "gemini"  # openai, anthropic, or gemini
    openai_api_key: Optional[str] = None
    anthropic_api_key: Optional[str] = None
    gemini_api_key: Optional[str] = None
    vision_model: str = "gemini-2.0-flash"

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"


@lru_cache
def get_settings() -> Settings:
    """Get cached settings instance."""
    return Settings()
