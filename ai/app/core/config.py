"""Quản lý cấu hình ứng dụng từ biến môi trường (.env) bằng pydantic-settings.

Chức năng chính:
- Đọc toàn bộ biến cấu hình của AI Service (app, CORS, internal auth, embedding, LLM).
- Cung cấp hàm `get_settings()` có cache để dùng thống nhất trong toàn bộ ứng dụng.
"""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

AI_ROOT = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    """Đối tượng chứa toàn bộ cấu hình của Smart Interview AI Service."""

    model_config = SettingsConfigDict(
        env_file=str(AI_ROOT / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # Cấu hình chung của service
    app_name: str = Field(default="smart-interview-ai")
    app_version: str = Field(default="0.1.0")
    app_env: str = Field(default="development")
    host: str = Field(default="0.0.0.0")
    port: int = Field(default=8000, ge=1, le=65535)
    log_level: str = Field(default="INFO")

    # Cấu hình CORS & xác thực nội bộ từ Spring Boot
    cors_origins: str = Field(default="http://localhost:8080,http://localhost:3000")
    internal_api_key: str = Field(default="")

    # Cấu hình Embedding & LLM Gateway (DEC-006)
    embedding_model: str = Field(default="intfloat/multilingual-e5-base")
    llm_base_url: str = Field(default="http://localhost:4000/v1")
    llm_api_key: str = Field(default="")
    llm_model: str = Field(default="")
    llm_timeout_seconds: int = Field(default=30, ge=1, le=300)
    llm_max_retries: int = Field(default=2, ge=0, le=5)

    def get_cors_origins_list(self) -> list[str]:
        """Tách chuỗi CORS_ORIGINS thành danh sách origin sạch."""
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Trả về thực thể Settings được cache dùng chung trong suốt vòng đời tiến trình."""
    return Settings()
