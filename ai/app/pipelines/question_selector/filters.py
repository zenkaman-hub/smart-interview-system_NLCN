"""Bộ lọc cứng (Hard Filter) cho lõi Question Selector v1 (Tuần 4 — T4.2).

Chức năng chính:
- Bắt buộc chỉ giữ câu hỏi đã được kiểm duyệt `review_status == "APPROVED"` (`DEC-005`).
- Loại bỏ tuyệt đối các câu hỏi trùng `question_id` với lịch sử phỏng vấn (`history`) hoặc trùng trong đầu vào.
- Lọc theo vị trí (`position_id`), chủ đề (`topic_ids` / `topic_distribution`), độ khó (`allowed_difficulties`)
  và loại câu hỏi (`allowed_question_types`).
- Ghi nhận thống kê lý do loại chi tiết để tầng Selector phát cảnh báo chính xác mà không âm thầm
  nới lỏng câu chưa duyệt hoặc lạc vị trí.
"""

from __future__ import annotations

from dataclasses import dataclass

from app.schemas.selector import CandidateQuestionInput, QuestionSelectionRequest


@dataclass(frozen=True)
class FilterStats:
    """Thống kê số lượng câu hỏi đi qua và bị loại ở từng bước của Hard Filter."""

    total_candidates: int
    eligible_count: int
    rejected_unapproved: int = 0
    rejected_duplicate_candidate: int = 0
    rejected_history: int = 0
    rejected_position: int = 0
    rejected_topic: int = 0
    rejected_difficulty: int = 0
    rejected_question_type: int = 0


@dataclass(frozen=True)
class HardFilterResult:
    """Kết quả sau khi áp dụng bộ lọc cứng lên danh sách câu hỏi ứng viên."""

    eligible: list[CandidateQuestionInput]
    stats: FilterStats
    required_topics: list[str]


def _normalize_code(value: str) -> str:
    """Chuẩn hóa mã taxonomy/ID về chữ in hoa đã cắt khoảng trắng để so khớp ổn định."""
    return value.strip().upper()


def extract_required_topics(request: QuestionSelectionRequest) -> list[str]:
    """Tổng hợp danh sách mã chủ đề yêu cầu từ `topic_ids` và `topic_distribution` (giữ nguyên thứ tự)."""
    ordered: list[str] = []
    seen: set[str] = set()
    for topic in list(request.topic_ids) + list(request.topic_distribution.keys()):
        norm = _normalize_code(topic)
        if norm and norm not in seen:
            seen.add(norm)
            ordered.append(topic.strip())
    return ordered


def apply_hard_filters(request: QuestionSelectionRequest) -> HardFilterResult:
    """Áp dụng bộ lọc cứng theo DEC-005 (chỉ `APPROVED`), bộ lọc metadata và loại trùng lịch sử."""
    history_ids = {item.question_id.strip() for item in request.history}
    required_position = _normalize_code(request.position_id) if request.position_id else None
    required_topics = extract_required_topics(request)
    required_topics_norm = {_normalize_code(topic) for topic in required_topics}
    allowed_difficulties = set(request.allowed_difficulties)
    allowed_types = set(request.allowed_question_types)

    eligible: list[CandidateQuestionInput] = []
    seen_candidate_ids: set[str] = set()

    rejected_unapproved = 0
    rejected_duplicate_candidate = 0
    rejected_history = 0
    rejected_position = 0
    rejected_topic = 0
    rejected_difficulty = 0
    rejected_question_type = 0

    for candidate in request.candidates:
        # 1. Quy tắc khóa DEC-005: tuyệt đối chỉ sử dụng câu hỏi đã được duyệt APPROVED.
        if candidate.review_status != "APPROVED":
            rejected_unapproved += 1
            continue

        # 2. Loại trùng ID ngay trong danh sách ứng viên đầu vào.
        cid = candidate.question_id.strip()
        if cid in seen_candidate_ids:
            rejected_duplicate_candidate += 1
            continue
        seen_candidate_ids.add(cid)

        # 3. Loại tuyệt đối các câu đã xuất hiện trong lịch sử phỏng vấn.
        if cid in history_ids:
            rejected_history += 1
            continue

        # 4. Lọc theo vị trí công việc (nếu có yêu cầu).
        if required_position is not None:
            cand_positions = {_normalize_code(pos) for pos in candidate.position_ids}
            if required_position not in cand_positions:
                rejected_position += 1
                continue

        # 5. Lọc theo tập chủ đề yêu cầu (nếu có yêu cầu).
        if required_topics_norm:
            cand_topics = {_normalize_code(topic) for topic in candidate.topic_ids}
            if not (cand_topics & required_topics_norm):
                rejected_topic += 1
                continue

        # 6. Lọc theo danh sách độ khó cho phép (nếu có yêu cầu).
        if allowed_difficulties and candidate.difficulty not in allowed_difficulties:
            rejected_difficulty += 1
            continue

        # 7. Lọc theo loại câu hỏi cho phép (nếu có yêu cầu).
        if allowed_types and candidate.question_type not in allowed_types:
            rejected_question_type += 1
            continue

        eligible.append(candidate)

    stats = FilterStats(
        total_candidates=len(request.candidates),
        eligible_count=len(eligible),
        rejected_unapproved=rejected_unapproved,
        rejected_duplicate_candidate=rejected_duplicate_candidate,
        rejected_history=rejected_history,
        rejected_position=rejected_position,
        rejected_topic=rejected_topic,
        rejected_difficulty=rejected_difficulty,
        rejected_question_type=rejected_question_type,
    )
    return HardFilterResult(
        eligible=eligible,
        stats=stats,
        required_topics=required_topics,
    )
