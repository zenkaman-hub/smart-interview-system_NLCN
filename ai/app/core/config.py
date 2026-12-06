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

    # Cấu hình Audio Preprocessing, ASR (PhoWhisper) & Audio Analysis (Tuần 6)
    audio_max_file_size_mb: int = Field(default=25, ge=1, le=200)
    audio_max_duration_sec: float = Field(default=300.0, ge=1.0, le=3600.0)
    audio_min_duration_sec: float = Field(default=0.1, ge=0.01, le=10.0)
    audio_target_sample_rate: int = Field(default=16000, ge=8000, le=48000)
    ffmpeg_binary: str = Field(default="")

    asr_model: str = Field(default="vinai/PhoWhisper-small")
    asr_device: str = Field(default="auto")
    asr_use_fp16: bool = Field(default=True)
    asr_language: str = Field(default="vi")
    asr_chunk_length_s: int = Field(default=30, ge=5, le=60)

    vad_top_db: float = Field(default=28.0, ge=5.0, le=80.0)
    vad_min_speech_ms: int = Field(default=200, ge=20, le=5000)
    vad_min_silence_ms: int = Field(default=300, ge=20, le=5000)
    vad_long_pause_sec: float = Field(default=1.0, ge=0.2, le=10.0)
    filler_words_custom: str = Field(default="")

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

    def get_audio_max_file_size_bytes(self) -> int:
        """Quy đổi giới hạn dung lượng tệp audio tối đa từ MB sang byte."""
        return self.audio_max_file_size_mb * 1024 * 1024

    def get_custom_filler_words_list(self) -> list[str]:
        """Tách chuỗi `FILLER_WORDS_CUSTOM` thành danh sách từ đệm bổ sung (chữ thường, đã làm sạch)."""
        return [w.strip().lower() for w in self.filler_words_custom.split(",") if w.strip()]


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Trả về thực thể Settings được cache dùng chung trong suốt vòng đời tiến trình."""
    return Settings()
