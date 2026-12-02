"""Cấu hình logging thống nhất kèm ngữ cảnh correlation_id cho từng request.

Chức năng chính:
- Định nghĩa biến ngữ cảnh `correlation_id_ctx` an toàn cho tác vụ bất đồng bộ (asyncio).
- Gắn tự động `correlation_id` vào mọi dòng log để truy vết xuyên suốt Spring Boot <-> FastAPI.
- Cung cấp hàm `setup_logging()` khởi tạo định dạng log chuẩn khi ứng dụng chạy.
"""

from __future__ import annotations

import logging
import sys
from contextvars import ContextVar

correlation_id_ctx: ContextVar[str] = ContextVar("correlation_id", default="-")


class CorrelationIdFilter(logging.Filter):
    """Bộ lọc log tự động chèn correlation_id hiện tại vào mỗi bản ghi log."""

    def filter(self, record: logging.LogRecord) -> bool:
        """Gán thuộc tính correlation_id cho LogRecord trước khi định dạng."""
        record.correlation_id = correlation_id_ctx.get()
        return True


def setup_logging(log_level: str = "INFO") -> None:
    """Thiết lập cấu hình logging tập trung ra stdout kèm correlation_id."""
    level = getattr(logging, log_level.upper(), logging.INFO)
    formatter = logging.Formatter(
        fmt="%(asctime)s | %(levelname)-8s | corr=%(correlation_id)s | %(name)s | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )

    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(formatter)
    handler.addFilter(CorrelationIdFilter())

    root_logger = logging.getLogger()
    root_logger.setLevel(level)
    root_logger.handlers.clear()
    root_logger.addHandler(handler)
