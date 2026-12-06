"""Bộ đánh giá nội dung theo rubric thông qua `LLMClient` Adapter (`DEC-006`, `DEC-007`).

Chức năng chính:
- Gọi LLM qua `BaseLLMClient` với `temperature = 0.0` và chế độ JSON.
- Validate chặt chẽ đầu ra bằng Pydantic (`RawLlmEvaluationOutput`) và kiểm tra đủ `criterion_key`
  của rubric tương ứng (`technical-v1`, `behavioral-v1`, `follow_up-v1`).
- Thực hiện tối đa 1 lần gọi sửa định dạng JSON (`MAX_JSON_REPAIR_ATTEMPTS = 1`) nếu đầu ra LLM sai schema.
"""

from __future__ import annotations

import json
import logging
from dataclasses import dataclass
from typing import Any

from pydantic import ValidationError

from app.core.exceptions import AppException
from app.pipelines.answer_evaluation.rubrics import (
    RubricTemplate,
    build_evaluation_prompts,
)
from app.pipelines.answer_evaluation.semantic_check import SemanticCheckResult
from app.schemas.evaluation import AnswerEvaluationRequest, RawLlmEvaluationOutput
from app.services.llm_client import BaseLLMClient, LLMResponse

logger = logging.getLogger("app.pipelines.answer_evaluation.evaluator")

MAX_JSON_REPAIR_ATTEMPTS = 1
DEFAULT_EVALUATION_MAX_TOKENS = 1400


@dataclass(frozen=True)
class LlmEvaluationOutcome:
    """Kết quả đã qua kiểm tra schema từ bước gọi LLM Rubric Evaluator."""

    parsed: RawLlmEvaluationOutput
    model_used: str
    used_repair: bool
    warnings: tuple[str, ...] = ()


def _validate_against_rubric(
    payload: Any,
    rubric: RubricTemplate,
) -> RawLlmEvaluationOutput:
    """Validate JSON từ LLM bằng Pydantic và kiểm tra đủ toàn bộ `criterion_key` của rubric."""
    parsed = RawLlmEvaluationOutput.model_validate(payload)
    required_keys = {c.key for c in rubric.criteria}
    returned_keys = {item.criterion_key.strip().lower() for item in parsed.criteria_scores}

    missing_keys = sorted(required_keys - returned_keys)
    if missing_keys:
        raise ValueError(f"Thiếu điểm các tiêu chí bắt buộc của rubric {rubric.version}: {missing_keys}")

    return parsed


def _build_repair_user_prompt(
    raw_content: str,
    validation_error: str,
    rubric: RubricTemplate,
) -> str:
    """Tạo prompt sửa định dạng JSON (chỉ dùng tối đa 1 lần khi phản hồi đầu tiên không hợp lệ)."""
    required_keys = [c.key for c in rubric.criteria]
    return (
        "Phản hồi JSON trước đó của bạn không hợp lệ về cấu trúc/schema.\n"
        f"Lỗi chi tiết: {validation_error}\n"
        f"Danh sách `criterion_key` bắt buộc cho {rubric.version}: {json.dumps(required_keys, ensure_ascii=False)}\n"
        "Mỗi `score_0_4` phải là số nguyên từ 0 đến 4.\n"
        "Hãy sửa lại và trả về DUY NHẤT đối tượng JSON hợp lệ, KHÔNG thay đổi ý nghĩa đánh giá.\n\n"
        "Nội dung JSON cần sửa:\n"
        f"{raw_content[:3000]}"
    )


def evaluate_with_llm(
    request: AnswerEvaluationRequest,
    rubric: RubricTemplate,
    llm_client: BaseLLMClient,
    *,
    semantic_result: SemanticCheckResult | None = None,
    max_tokens: int = DEFAULT_EVALUATION_MAX_TOKENS,
) -> LlmEvaluationOutcome:
    """Gọi `LLMClient` chấm điểm theo rubric (`temperature = 0.0`), kèm tối đa 1 lần repair JSON."""
    system_prompt, user_prompt = build_evaluation_prompts(
        request=request,
        rubric=rubric,
        semantic_result=semantic_result,
    )

    response: LLMResponse = llm_client.chat_from_prompts(
        system_prompt=system_prompt,
        user_prompt=user_prompt,
        model=request.model,
        temperature=0.0,
        max_tokens=max_tokens,
        expect_json=True,
    )

    warnings: list[str] = []
    used_repair = False
    last_error_text = ""

    for attempt in range(MAX_JSON_REPAIR_ATTEMPTS + 1):
        try:
            validated = _validate_against_rubric(response.parsed_json, rubric)
            return LlmEvaluationOutcome(
                parsed=validated,
                model_used=response.model,
                used_repair=used_repair,
                warnings=tuple(warnings),
            )
        except (ValidationError, ValueError, TypeError) as exc:
            last_error_text = str(exc)
            logger.warning(
                "LLM evaluation output schema invalid | rubric=%s | attempt=%d | exc_type=%s",
                rubric.version,
                attempt + 1,
                type(exc).__name__,
            )
            if attempt >= MAX_JSON_REPAIR_ATTEMPTS:
                break

            used_repair = True
            warnings.append("LLM_OUTPUT_REPAIRED_ONCE")
            repair_prompt = _build_repair_user_prompt(
                raw_content=response.content,
                validation_error=last_error_text,
                rubric=rubric,
            )
            response = llm_client.chat_from_prompts(
                system_prompt=system_prompt,
                user_prompt=repair_prompt,
                model=request.model,
                temperature=0.0,
                max_tokens=max_tokens,
                expect_json=True,
            )

    raise AppException(
        error_code="EVALUATION_LLM_INVALID_OUTPUT",
        message=(
            f"Đầu ra từ mô hình LLM không khớp schema chấm điểm cho rubric `{rubric.version}` "
            f"sau {MAX_JSON_REPAIR_ATTEMPTS} lần sửa định dạng."
        ),
        status_code=502,
    )
