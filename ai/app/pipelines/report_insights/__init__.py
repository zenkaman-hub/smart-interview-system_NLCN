"""Gói pipeline tổng hợp báo cáo phiên phỏng vấn Report Insights (Tuần 7).

Chức năng chính:
- Xuất hàm `compute_session_score_stats` (tính điểm trung bình tách câu chính và follow-up)
  và `generate_session_report_insights` (tổng hợp điểm mạnh, điểm yếu, lộ trình ôn tập).
"""

from app.pipelines.report_insights.generator import (
    REPORT_PIPELINE_VERSION,
    REPORT_PROMPT_VERSION,
    SessionScoreStats,
    compute_session_score_stats,
    generate_session_report_insights,
)

__all__ = [
    "REPORT_PIPELINE_VERSION",
    "REPORT_PROMPT_VERSION",
    "SessionScoreStats",
    "compute_session_score_stats",
    "generate_session_report_insights",
]
