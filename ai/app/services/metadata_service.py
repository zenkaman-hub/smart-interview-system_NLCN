"""Service gợi ý metadata cho câu hỏi phỏng vấn qua `LLMClient` Adapter (T3.14, T3.18, T3.19).

Chức năng chính:
- Đọc chỉ đọc `taxonomy.v1.json` và `question.schema.v1.json` để tra tên hiển thị `position`/`topic`
  (hỗ trợ cả mã chuẩn `DEC-005` lẫn chuỗi tự do `DEC-008`) và nạp enum `LOCKED` vào prompt tĩnh.
- Sắp xếp prompt theo thứ tự Tĩnh trước (system prompt, enum, schema) – Động sau (câu hỏi, vị trí, chủ đề)
  với `temperature = 0` để tận dụng Prompt Caching tự nhiên và giảm chi phí token.
- Validate đầu ra bằng Pydantic (`SuggestedMetadata`); nếu sai schema chỉ gọi tối đa 1 lần sửa định dạng.
- Tách biệt hoàn toàn khỏi `EmbeddingService` (`DEC-005`, `DEC-006`), chỉ mang tính đề xuất.
"""

from __future__ import annotations

import json
import logging
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from typing import Any

from pydantic import ValidationError

from app.core.config import AI_ROOT
from app.core.exceptions import AppException
from app.schemas.common import ErrorDetail, PipelineMeta
from app.schemas.metadata import (
    MetadataSuggestRequest,
    MetadataSuggestResponseData,
    ResolvedContextInfo,
    SuggestedMetadata,
)
from app.services.llm_client import BaseLLMClient, LLMResponse

logger = logging.getLogger("app.services.metadata_service")

METADATA_PIPELINE_VERSION = "metadata-suggestion-v1.0.0"
METADATA_PROMPT_VERSION = "metadata-suggest-v1.0.0"

TAXONOMY_FILE = AI_ROOT / "datasets" / "question_bank" / "schemas" / "taxonomy.v1.json"
QUESTION_SCHEMA_FILE = AI_ROOT / "datasets" / "question_bank" / "schemas" / "question.schema.v1.json"


@dataclass(frozen=True)
class TaxonomyReference:
    """Bộ tra cứu chỉ đọc nạp từ `taxonomy.v1.json` và các enum `LOCKED` từ `question.schema.v1.json`."""

    taxonomy_version: str
    positions_by_key: dict[str, str]
    topics_by_key: dict[str, str]
    locked_enums: dict[str, list[str]]

    def resolve_position(self, raw_position: str | None) -> tuple[str | None, bool]:
        """Tra tên hiển thị của `position` từ taxonomy; nếu là chuỗi tự do (`DEC-008`) thì giữ nguyên."""
        if not raw_position:
            return None, False
        lookup = self.positions_by_key.get(raw_position.strip().lower())
        if lookup is not None:
            return lookup, True
        return raw_position.strip(), False

    def resolve_topic(self, raw_topic: str | None) -> tuple[str | None, bool]:
        """Tra tên hiển thị của `topic` từ taxonomy; nếu là chuỗi tự do (`DEC-008`) thì giữ nguyên."""
        if not raw_topic:
            return None, False
        lookup = self.topics_by_key.get(raw_topic.strip().lower())
        if lookup is not None:
            return lookup, True
        return raw_topic.strip(), False


@lru_cache(maxsize=1)
def get_taxonomy_reference() -> TaxonomyReference:
    """Đọc và cache 1 lần dữ liệu chỉ đọc từ `taxonomy.v1.json` và `question.schema.v1.json`."""
    tax_data = json.loads(TAXONOMY_FILE.read_text(encoding="utf-8"))
    schema_data = json.loads(QUESTION_SCHEMA_FILE.read_text(encoding="utf-8"))

    positions_by_key: dict[str, str] = {}
    for pos in tax_data.get("positions", []):
        pos_id = str(pos["id"]).strip()
        pos_name = str(pos["name"]).strip()
        label = f"{pos_name} ({pos_id})"
        positions_by_key[pos_id.lower()] = label
        positions_by_key[pos_name.lower()] = label

    topics_by_key: dict[str, str] = {}
    for topic in tax_data.get("topics", []):
        topic_id = str(topic["id"]).strip()
        topic_name = str(topic["name"]).strip()
        label = f"{topic_name} ({topic_id})"
        topics_by_key[topic_id.lower()] = label
        topics_by_key[topic_name.lower()] = label

    props = schema_data["properties"]
    locked_enums = {
        "question_type": list(props["question_type"]["enum"]),
        "difficulty": list(props["difficulty"]["enum"]),
        "applicable_levels": list(props["applicable_levels"]["items"]["enum"]),
        "cognitive_level": list(props["cognitive_level"]["enum"]),
    }

    return TaxonomyReference(
        taxonomy_version=str(tax_data.get("taxonomy_version", "1.0.0")),
        positions_by_key=positions_by_key,
        topics_by_key=topics_by_key,
        locked_enums=locked_enums,
    )


def build_static_system_prompt(locked_enums: dict[str, list[str]]) -> str:
    """Tạo system prompt tĩnh (đặt trước để tận dụng Prompt Caching tự nhiên, không nhét 58 topics)."""
    return (
        "Bạn là chuyên gia thiết kế ngân hàng câu hỏi phỏng vấn IT bằng tiếng Việt. "
        "Nhiệm vụ của bạn là đề xuất metadata chuẩn cho một câu hỏi phỏng vấn.\n"
        "QUY TẮC BẮT BUỘC:\n"
        "- Chỉ trả về DUY NHẤT một JSON object hợp lệ (không giải thích thừa ngoài JSON).\n"
        "- Tuân thủ tuyệt đối các giá trị enum khóa sau:\n"
        f'  * "question_type": một trong {locked_enums["question_type"]}\n'
        f'  * "difficulty": một trong {locked_enums["difficulty"]}\n'
        f'  * "applicable_levels": mảng từ 1 đến 4 giá trị thuộc {locked_enums["applicable_levels"]}\n'
        f'  * "cognitive_level": một trong {locked_enums["cognitive_level"]}\n'
        "- Các trường nội dung & chấm điểm bắt buộc:\n"
        '  * "core_concepts": mảng 3-5 khái niệm kỹ thuật cốt lõi (tối thiểu 1 phần tử)\n'
        '  * "expected_keywords": mảng 4-6 từ khóa kỳ vọng trong câu trả lời (tối thiểu 1 phần tử)\n'
        '  * "rubric_criteria": mảng 3 tiêu chí chấm điểm rõ ràng bằng tiếng Việt (tối thiểu 2 tiêu chí)\n'
        '  * "answer_outline": dàn ý câu trả lời chuẩn bằng tiếng Việt (tối thiểu 2 câu, >= 15 ký tự)\n'
        "- Trường tùy chọn:\n"
        '  * "intent": 1 câu ngắn nêu mục đích đánh giá câu hỏi\n'
        '  * "follow_up_questions": mảng 1-2 câu hỏi đào sâu bằng tiếng Việt'
    )


def build_dynamic_user_prompt(
    question_text: str,
    position_label: str | None,
    topic_label: str | None,
) -> str:
    """Tạo phần user prompt động gọn nhẹ chứa câu hỏi, vị trí và chủ đề đã tra tên hiển thị."""
    lines = [f"Câu hỏi: {question_text}"]
    if position_label:
        lines.append(f"Vị trí mục tiêu: {position_label}")
    if topic_label:
        lines.append(f"Chủ đề: {topic_label}")
    return "\n".join(lines)


def _format_pydantic_errors(exc: ValidationError) -> list[ErrorDetail]:
    """Chuyển danh sách lỗi Pydantic thành `list[ErrorDetail]` gọn gàng để log và yêu cầu sửa định dạng."""
    details: list[ErrorDetail] = []
    for err in exc.errors():
        field_path = ".".join(str(part) for part in err.get("loc", [])) or "metadata"
        details.append(ErrorDetail(field=field_path, issue=str(err.get("msg", "Invalid value"))))
    return details


def _merge_token_usage(first: dict[str, int], second: dict[str, int]) -> dict[str, int]:
    """Cộng gộp thống kê token nếu có phát sinh thêm 1 lượt gọi sửa định dạng."""
    if not second:
        return dict(first)
    merged: dict[str, int] = {}
    for key in set(first.keys()) | set(second.keys()):
        merged[key] = int(first.get(key, 0)) + int(second.get(key, 0))
    return merged


class MetadataSuggestionService:
    """Service điều phối việc gợi ý và kiểm định metadata câu hỏi qua `LLMClient`."""

    def __init__(
        self,
        llm_client: BaseLLMClient,
        *,
        taxonomy_ref: TaxonomyReference | None = None,
        pipeline_version: str = METADATA_PIPELINE_VERSION,
        prompt_version: str = METADATA_PROMPT_VERSION,
    ) -> None:
        """Khởi tạo service với `LLMClient` dùng chung và bảng tra taxonomy chỉ đọc."""
        self._llm_client = llm_client
        self._taxonomy = taxonomy_ref or get_taxonomy_reference()
        self.pipeline_version = pipeline_version
        self.prompt_version = prompt_version
        self._static_system_prompt = build_static_system_prompt(self._taxonomy.locked_enums)

    def _validate_or_repair_once(
        self,
        initial_response: LLMResponse,
        *,
        user_prompt: str,
        model: str | None,
    ) -> tuple[SuggestedMetadata, LLMResponse, bool, float, dict[str, int]]:
        """Validate JSON bằng Pydantic; nếu sai schema chỉ gọi sửa định dạng tối đa 1 lần."""
        try:
            validated = SuggestedMetadata.model_validate(initial_response.parsed_json)
            return (
                validated,
                initial_response,
                False,
                initial_response.latency_ms,
                dict(initial_response.usage),
            )
        except ValidationError as first_err:
            err_details = _format_pydantic_errors(first_err)
            error_summary = "; ".join(f"{d.field}: {d.issue}" for d in err_details)
            logger.warning(
                "Metadata validation failed on first pass | model=%s | errors=%s | attempting_single_repair=True",
                initial_response.model,
                error_summary,
            )

            repair_messages = [
                {"role": "system", "content": self._static_system_prompt},
                {"role": "user", "content": user_prompt},
                {"role": "assistant", "content": initial_response.content},
                {
                    "role": "user",
                    "content": (
                        "JSON vừa trả về chưa hợp lệ ở các trường sau: "
                        f"{error_summary}. "
                        "Hãy sửa lại và trả về DUY NHẤT 1 JSON object hợp lệ khớp đúng toàn bộ enum và ràng buộc."
                    ),
                },
            ]
            repair_resp = self._llm_client.chat_json(
                repair_messages,
                model=model,
                temperature=0.0,
            )
            total_latency = round(initial_response.latency_ms + repair_resp.latency_ms, 2)
            total_usage = _merge_token_usage(initial_response.usage, repair_resp.usage)

            try:
                validated = SuggestedMetadata.model_validate(repair_resp.parsed_json)
                return validated, repair_resp, True, total_latency, total_usage
            except ValidationError as second_err:
                final_details = _format_pydantic_errors(second_err)
                logger.error(
                    "Metadata validation failed after single repair | model=%s | error_count=%d",
                    repair_resp.model,
                    len(final_details),
                )
                raise AppException(
                    error_code="METADATA_VALIDATION_FAILED",
                    message="Đầu ra từ mô hình LLM không đáp ứng chuẩn metadata schema sau khi đã thử sửa định dạng.",
                    status_code=502,
                    details=final_details,
                ) from second_err

    def suggest_metadata(self, request: MetadataSuggestRequest) -> MetadataSuggestResponseData:
        """Tra taxonomy cho position/topic, gọi LLM (temperature=0) và trả về metadata đã validate."""
        pos_label, pos_in_tax = self._taxonomy.resolve_position(request.position)
        topic_label, topic_in_tax = self._taxonomy.resolve_topic(request.topic)

        resolved_context = ResolvedContextInfo(
            position_input=request.position,
            position_label=pos_label,
            position_in_taxonomy=pos_in_tax,
            topic_input=request.topic,
            topic_label=topic_label,
            topic_in_taxonomy=topic_in_tax,
        )
        user_prompt = build_dynamic_user_prompt(
            question_text=request.question_text,
            position_label=pos_label,
            topic_label=topic_label,
        )

        # Prompt tĩnh ở system, phần động ở user, temperature=0 (T3.19)
        llm_resp = self._llm_client.chat_from_prompts(
            system_prompt=self._static_system_prompt,
            user_prompt=user_prompt,
            model=request.model,
            temperature=0.0,
            expect_json=True,
        )

        validated_meta, final_resp, repaired, total_latency, total_usage = self._validate_or_repair_once(
            llm_resp,
            user_prompt=user_prompt,
            model=request.model,
        )

        return MetadataSuggestResponseData(
            suggested_metadata=validated_meta,
            resolved_context=resolved_context,
            repaired_format=repaired,
            used_fallback_model=llm_resp.used_fallback or final_resp.used_fallback,
            latency_ms=total_latency,
            token_usage=total_usage,
            meta=PipelineMeta(
                model_version=final_resp.model,
                pipeline_version=self.pipeline_version,
                prompt_version=self.prompt_version,
            ),
        )
