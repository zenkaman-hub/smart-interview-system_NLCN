"""Gói lõi thuật toán chọn câu hỏi Question Selector v1 (Tuần 4).

Chức năng chính:
- Cung cấp giao diện xuất công khai cho bộ lọc cứng (`apply_hard_filters`), các hàm chấm điểm
  4 thành phần (`compute_relevance_score`, `compute_novelty_score`, `compute_diversity_score`,
  `compute_difficulty_fit_score`) và lớp điều phối chính (`QuestionSelector`).
"""

from app.pipelines.question_selector.filters import (
    FilterStats,
    HardFilterResult,
    apply_hard_filters,
    extract_required_topics,
)
from app.pipelines.question_selector.scoring import (
    combine_weighted_score,
    compute_difficulty_fit_score,
    compute_diversity_score,
    compute_novelty_score,
    compute_relevance_score,
)
from app.pipelines.question_selector.selector import (
    SELECTOR_PIPELINE_VERSION,
    QuestionSelector,
    compute_topic_quotas,
)

__all__ = [
    "FilterStats",
    "HardFilterResult",
    "QuestionSelector",
    "SELECTOR_PIPELINE_VERSION",
    "apply_hard_filters",
    "combine_weighted_score",
    "compute_difficulty_fit_score",
    "compute_diversity_score",
    "compute_novelty_score",
    "compute_relevance_score",
    "compute_topic_quotas",
    "extract_required_topics",
]
