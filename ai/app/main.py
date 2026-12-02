"""Điểm khởi chạy chính (entrypoint) của Smart Interview AI Service (FastAPI).

Chức năng chính:
- Khởi tạo ứng dụng FastAPI qua `create_app()` với quản lý vòng đời (`lifespan`).
- Thiết lập logging, CORS từ biến môi trường, middleware correlation_id và xử lý lỗi tập trung.
- Đăng ký endpoint `GET /health` và nhóm router `/api/v1`.
"""

from __future__ import annotations

import logging
import time
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.v1.endpoints.health import router as health_router
from app.api.v1.router import api_v1_router
from app.core.config import Settings, get_settings
from app.core.exceptions import register_exception_handlers
from app.core.logging import setup_logging
from app.core.middleware import CorrelationAndTimingMiddleware
from app.pipelines.question_bank.index_store import LocalEmbeddingIndex

logger = logging.getLogger("app.main")


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Quản lý sự kiện khởi động và tắt ứng dụng (ghi nhận uptime, tự tải lại vector index)."""
    app.state.started_at = time.monotonic()
    settings: Settings = app.state.settings

    index = LocalEmbeddingIndex(
        storage_dir=settings.get_embedding_cache_path(),
        model_name=settings.embedding_model,
    )
    loaded = index.load()
    app.state.embedding_index = index

    logger.info(
        "Starting %s v%s (env=%s, embedding_index_loaded=%s, indexed_questions=%d)",
        settings.app_name,
        settings.app_version,
        settings.app_env,
        loaded,
        index.count,
    )
    yield
    logger.info("Shutting down %s", settings.app_name)


def create_app(settings: Settings | None = None) -> FastAPI:
    """Khởi tạo và cấu hình đầy đủ một thực thể ứng dụng FastAPI."""
    active_settings = settings or get_settings()
    setup_logging(active_settings.log_level)

    app = FastAPI(
        title="Smart Interview AI Service",
        version=active_settings.app_version,
        description="Internal FastAPI AI Service for Smart Interview System.",
        lifespan=lifespan,
    )
    app.state.settings = active_settings
    app.state.started_at = time.monotonic()

    # Cấu hình CORS chỉ mở cho các origin được khai báo trong .env
    app.add_middleware(
        CORSMiddleware,
        allow_origins=active_settings.get_cors_origins_list(),
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    app.add_middleware(CorrelationAndTimingMiddleware)

    register_exception_handlers(app)

    app.include_router(health_router)
    app.include_router(api_v1_router)

    return app


app = create_app()
