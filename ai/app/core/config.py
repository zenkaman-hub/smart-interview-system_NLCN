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
    embedding_device: str = Field(default="auto")
    embedding_batch_size: int = Field(default=32, ge=1, le=256)
    embedding_max_texts_per_request: int = Field(default=64, ge=1, le=512)
    embedding_max_text_length: int = Field(default=4000, ge=16, le=32000)
    embedding_cache_dir: str = Field(default="storage/embeddings")

    # Cấu hình ngưỡng cảnh báo trùng lặp (Tuần 3 - Task 3 / C.1–C.3)
    duplicate_exact_threshold: float = Field(default=0.90, ge=0.0, le=1.0)
    duplicate_warning_threshold: float = Field(default=0.85, ge=0.0, le=1.0)
    duplicate_moderate_threshold: float = Field(default=0.80, ge=0.0, le=1.0)
    duplicate_default_top_k: int = Field(default=5, ge=1, le=50)

    llm_provider: str = Field(default="freellmapi")
    llm_base_url: str = Field(default="http://localhost:3001/v1")
    llm_api_key: str = Field(default="")
    llm_model: str = Field(default="auto:default")
    llm_fallback_models: str = Field(default="")
    llm_timeout_seconds: int = Field(default=45, ge=1, le=300)
    llm_max_retries: int = Field(default=2, ge=0, le=5)
    llm_max_tokens: int = Field(default=900, ge=64, le=8192)

    def get_cors_origins_list(self) -> list[str]:
        """Tách chuỗi CORS_ORIGINS thành danh sách origin sạch."""
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]

    def get_embedding_cache_path(self) -> Path:
        """Trả về đường dẫn thư mục lưu chỉ mục vector embedding (hỗ trợ đường dẫn tương đối)."""
        cache_path = Path(self.embedding_cache_dir)
        if cache_path.is_absolute():
            return cache_path
        return AI_ROOT / cache_path

    def get_llm_fallback_models_list(self) -> list[str]:
        """Tách chuỗi `LLM_FALLBACK_MODELS` thành danh sách tên model dự phòng sạch."""
        return [m.strip() for m in self.llm_fallback_models.split(",") if m.strip()]


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Trả về thực thể Settings được cache dùng chung trong suốt vòng đời tiến trình."""
    return Settings()
