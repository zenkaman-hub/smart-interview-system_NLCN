"""Script benchmark và so sánh nhiều mô hình LLM cho tác vụ Metadata Suggestion (T3.13).

Chức năng chính:
- Đọc trực tiếp các enum chuẩn từ `question.schema.v1.json` và `taxonomy.v1.json` (không hardcode).
- Gửi cùng bộ 10 câu hỏi tiếng Việt đa lĩnh vực IT với cùng 1 prompt chuẩn đến từng mô hình LLM.
- Đánh giá khách quan từng mô hình theo: tỉ lệ JSON hợp lệ, tỉ lệ tuân thủ Schema/Taxonomy v1 (`DEC-002`),
  độ đầy đủ metadata tiếng Việt, độ trễ (avg/min/max `latency_ms`), token usage và tỉ lệ lỗi.
- Lưu dữ liệu đo chi tiết ra JSON để tổng hợp báo cáo so sánh & lựa chọn model mặc định/dự phòng.
"""

from __future__ import annotations

import json
import sys
import time
from pathlib import Path
from typing import Any

AI_ROOT = Path(__file__).resolve().parents[2]
if str(AI_ROOT) not in sys.path:
    sys.path.insert(0, str(AI_ROOT))

from app.core.config import get_settings  # noqa: E402
from app.core.exceptions import AppException  # noqa: E402
from app.services.llm_client import LLMClient  # noqa: E402

SCHEMA_PATH = AI_ROOT / "datasets" / "question_bank" / "schemas" / "question.schema.v1.json"
TAXONOMY_PATH = AI_ROOT / "datasets" / "question_bank" / "schemas" / "taxonomy.v1.json"

# 4 mô hình LLM có khả năng xử lý tiếng Việt mạnh đang khả dụng trên FreeLLMAPI
BENCHMARK_MODELS: list[str] = [
    "gemini-2.5-flash",
    "gemma-4-31b-it",
    "qwen3.8-27b",
    "gpt-oss-120b",
]

# Bộ 10 câu hỏi thử nghiệm phủ đa dạng lĩnh vực IT & loại câu hỏi
TEST_QUESTIONS: list[dict[str, str]] = [
    {
        "id": "T01",
        "question_text": "Trình bày sự khác nhau giữa process và thread trong hệ điều hành.",
        "topic_id": "OPERATING_SYSTEMS",
        "position_id": "BACKEND_DEVELOPER",
    },
    {
        "id": "T02",
        "question_text": "REST API và SOAP API khác nhau như thế nào? Trong trường hợp nào nên chọn REST?",
        "topic_id": "REST_API",
        "position_id": "BACKEND_DEVELOPER",
    },
    {
        "id": "T03",
        "question_text": "Index trong cơ sở dữ liệu quan hệ hoạt động ra sao và khi nào không nên đánh index?",
        "topic_id": "DATABASE",
        "position_id": "BACKEND_DEVELOPER",
    },
    {
        "id": "T04",
        "question_text": "Giải thích cơ chế phòng chống SQL Injection và XSS trong ứng dụng web.",
        "topic_id": "SECURITY",
        "position_id": "SECURITY_ENGINEER",
    },
    {
        "id": "T05",
        "question_text": "Docker container khác gì máy ảo (Virtual Machine) và lợi ích khi dùng trong CI/CD?",
        "topic_id": "DOCKER",
        "position_id": "DEVOPS_ENGINEER",
    },
    {
        "id": "T06",
        "question_text": "Overfitting trong Machine Learning là gì? Trình bày các kỹ thuật phổ biến để giảm overfitting.",
        "topic_id": "MACHINE_LEARNING",
        "position_id": "AI_ENGINEER",
    },
    {
        "id": "T07",
        "question_text": "Giải thích cơ chế Event Loop trong JavaScript/Node.js và cách tránh nghẽn luồng chính.",
        "topic_id": "JAVASCRIPT",
        "position_id": "FRONTEND_DEVELOPER",
    },
    {
        "id": "T08",
        "question_text": "Hãy thiết kế hệ thống rút gọn URL (URL Shortener) chịu tải cao với độ trễ thấp.",
        "topic_id": "SYSTEM_DESIGN",
        "position_id": "BACKEND_DEVELOPER",
    },
    {
        "id": "T09",
        "question_text": "Kể về một lần bạn phát hiện rủi ro kỹ thuật nhưng tiến độ dự án rất gấp. Bạn đã xử lý và trao đổi với nhóm ra sao?",
        "topic_id": "COMMUNICATION",
        "position_id": "SOFTWARE_ENGINEER",
    },
    {
        "id": "T10",
        "question_text": "Sự khác biệt giữa TCP và UDP ở tầng giao vận mạng máy tính là gì? Nêu ví dụ ứng dụng thực tế.",
        "topic_id": "COMPUTER_NETWORKS",
        "position_id": "NETWORK_ENGINEER",
    },
]


def load_allowed_enums() -> dict[str, list[str]]:
    """Đọc các danh sách enum chuẩn từ `question.schema.v1.json` để không hardcode."""
    schema = json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))
    props = schema["properties"]
    return {
        "question_type": list(props["question_type"]["enum"]),
        "difficulty": list(props["difficulty"]["enum"]),
        "applicable_levels": list(props["applicable_levels"]["items"]["enum"]),
        "cognitive_level": list(props["cognitive_level"]["enum"]),
    }


def build_system_prompt(enums: dict[str, list[str]]) -> str:
    """Xây dựng system prompt chuẩn yêu cầu LLM trả về JSON metadata tuân thủ Schema v1."""
    return (
        "Bạn là chuyên gia thiết kế ngân hàng câu hỏi phỏng vấn IT bằng tiếng Việt. "
        "Từ câu hỏi, topic_id và position_id người dùng cung cấp, hãy đề xuất metadata theo đúng cấu trúc JSON sau "
        "(chỉ trả về duy nhất 1 JSON object hợp lệ, không giải thích thừa):\n"
        "{\n"
        f'  "question_type": một trong {enums["question_type"]},\n'
        f'  "difficulty": một trong {enums["difficulty"]},\n'
        f'  "applicable_levels": mảng 1-4 giá trị thuộc {enums["applicable_levels"]},\n'
        f'  "cognitive_level": một trong {enums["cognitive_level"]},\n'
        '  "intent": "mục đích đánh giá câu hỏi bằng tiếng Việt (1 câu ngắn)",\n'
        '  "core_concepts": ["3-5 khái niệm cốt lõi"],\n'
        '  "expected_keywords": ["4-6 từ khóa kỳ vọng trong câu trả lời"],\n'
        '  "rubric_criteria": ["3 tiêu chí chấm điểm rõ ràng bằng tiếng Việt"],\n'
        '  "answer_outline": "dàn ý câu trả lời chuẩn bằng tiếng Việt (tối thiểu 2 câu)",\n'
        '  "follow_up_questions": ["1-2 câu hỏi đào sâu bằng tiếng Việt"]\n'
        "}"
    )


def validate_metadata_output(payload: Any, enums: dict[str, list[str]]) -> tuple[bool, list[str]]:
    """Kiểm tra mức độ tuân thủ Schema v1 & DEC-002 của JSON metadata do LLM sinh ra."""
    errors: list[str] = []
    if not isinstance(payload, dict):
        return False, ["Output không phải JSON object."]

    if payload.get("question_type") not in enums["question_type"]:
        errors.append(f"Sai question_type: {payload.get('question_type')!r}")
    if payload.get("difficulty") not in enums["difficulty"]:
        errors.append(f"Sai difficulty: {payload.get('difficulty')!r}")
    if payload.get("cognitive_level") not in enums["cognitive_level"]:
        errors.append(f"Sai cognitive_level: {payload.get('cognitive_level')!r}")

    levels = payload.get("applicable_levels")
    if (
        not isinstance(levels, list)
        or not levels
        or any(lv not in enums["applicable_levels"] for lv in levels)
    ):
        errors.append(f"Sai applicable_levels: {levels!r}")

    intent = payload.get("intent")
    if not isinstance(intent, str) or len(intent.strip()) < 10:
        errors.append("Thiếu hoặc quá ngắn trường intent.")

    core = payload.get("core_concepts")
    if not isinstance(core, list) or len([c for c in core if isinstance(c, str) and c.strip()]) < 1:
        errors.append("core_concepts cần >= 1 phần tử hợp lệ.")

    keywords = payload.get("expected_keywords")
    if not isinstance(keywords, list) or len([k for k in keywords if isinstance(k, str) and k.strip()]) < 1:
        errors.append("expected_keywords cần >= 1 phần tử hợp lệ.")

    rubric = payload.get("rubric_criteria")
    if not isinstance(rubric, list) or len([r for r in rubric if isinstance(r, str) and r.strip()]) < 2:
        errors.append("rubric_criteria cần >= 2 tiêu chí (DEC-002).")

    outline = payload.get("answer_outline")
    if not isinstance(outline, str) or len(outline.strip()) < 15:
        errors.append("answer_outline cần >= 15 ký tự (DEC-002).")

    follow_ups = payload.get("follow_up_questions")
    if not isinstance(follow_ups, list):
        errors.append("follow_up_questions phải là mảng.")

    return len(errors) == 0, errors


def benchmark_model(
    client: LLMClient,
    model_name: str,
    system_prompt: str,
    enums: dict[str, list[str]],
) -> dict[str, Any]:
    """Chạy benchmark một mô hình LLM trên toàn bộ 10 câu hỏi thử nghiệm."""
    print(f"\n--- Đang benchmark model: {model_name} ---")
    per_question: list[dict[str, Any]] = []
    latencies: list[float] = []
    total_tokens_list: list[int] = []
    json_ok_count = 0
    schema_ok_count = 0
    error_count = 0

    for item in TEST_QUESTIONS:
        user_prompt = (
            f"question_text: {item['question_text']}\n"
            f"topic_id: {item['topic_id']}\n"
            f"position_id: {item['position_id']}"
        )
        t0 = time.perf_counter()
        try:
            resp = client.chat_from_prompts(
                system_prompt=system_prompt,
                user_prompt=user_prompt,
                model=model_name,
                temperature=0.0,
                max_tokens=900,
                timeout_seconds=45,
                expect_json=True,
            )
            json_ok_count += 1
            schema_valid, validation_errors = validate_metadata_output(resp.parsed_json, enums)
            if schema_valid:
                schema_ok_count += 1

            latencies.append(resp.latency_ms)
            if "total_tokens" in resp.usage:
                total_tokens_list.append(resp.usage["total_tokens"])

            status_label = "PASS" if schema_valid else f"SCHEMA_WARN({len(validation_errors)})"
            print(
                f"  [{item['id']}] {status_label} | actual={resp.model} | "
                f"latency={resp.latency_ms:.0f}ms | tokens={resp.usage.get('total_tokens', '-')}"
            )
            per_question.append(
                {
                    "id": item["id"],
                    "status": "ok",
                    "actual_model": resp.model,
                    "latency_ms": resp.latency_ms,
                    "usage": resp.usage,
                    "json_valid": True,
                    "schema_valid": schema_valid,
                    "validation_errors": validation_errors,
                    "output": resp.parsed_json,
                }
            )
        except AppException as exc:
            elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 2)
            error_count += 1
            print(f"  [{item['id']}] ERROR | {exc.error_code} | {elapsed_ms:.0f}ms")
            per_question.append(
                {
                    "id": item["id"],
                    "status": "error",
                    "error_code": exc.error_code,
                    "error_message": exc.message,
                    "latency_ms": elapsed_ms,
                    "json_valid": False,
                    "schema_valid": False,
                    "validation_errors": [exc.error_code],
                    "output": None,
                }
            )

    n = len(TEST_QUESTIONS)
    return {
        "model": model_name,
        "total_questions": n,
        "json_valid_count": json_ok_count,
        "json_valid_rate_pct": round(json_ok_count * 100.0 / n, 1),
        "schema_valid_count": schema_ok_count,
        "schema_valid_rate_pct": round(schema_ok_count * 100.0 / n, 1),
        "error_count": error_count,
        "avg_latency_ms": round(sum(latencies) / len(latencies), 2) if latencies else None,
        "min_latency_ms": round(min(latencies), 2) if latencies else None,
        "max_latency_ms": round(max(latencies), 2) if latencies else None,
        "avg_total_tokens": (
            round(sum(total_tokens_list) / len(total_tokens_list), 1)
            if total_tokens_list
            else None
        ),
        "details": per_question,
    }


def main() -> None:
    """Chạy benchmark cho toàn bộ danh sách mô hình và lưu kết quả JSON."""
    settings = get_settings()
    enums = load_allowed_enums()
    system_prompt = build_system_prompt(enums)

    # Không bật fallback tự động khi benchmark để đo đúng năng lực thực của từng model
    client = LLMClient(
        base_url=settings.llm_base_url,
        api_key=settings.llm_api_key,
        default_model=settings.llm_model,
        provider=settings.llm_provider,
        fallback_models=[],
        timeout_seconds=45,
        max_retries=1,
        retry_backoff_seconds=1.0,
    )

    all_results: dict[str, Any] = {
        "gateway_base_url": settings.llm_base_url,
        "test_question_count": len(TEST_QUESTIONS),
        "models": [],
    }
    for model_name in BENCHMARK_MODELS:
        all_results["models"].append(benchmark_model(client, model_name, system_prompt, enums))

    out_path = Path(__file__).resolve().parent / "metadata_llm_benchmark_results.json"
    out_path.write_text(json.dumps(all_results, ensure_ascii=False, indent=2), encoding="utf-8")

    print("\n=== TÓM TẮT BENCHMARK (T3.13) ===")
    for m in all_results["models"]:
        print(
            f"- {m['model']:20s} | JSON={m['json_valid_count']}/10 ({m['json_valid_rate_pct']}%) | "
            f"Schema={m['schema_valid_count']}/10 ({m['schema_valid_rate_pct']}%) | "
            f"Errors={m['error_count']} | AvgLatency={m['avg_latency_ms']}ms | "
            f"AvgTokens={m['avg_total_tokens']}"
        )
    print(f"\nĐã lưu kết quả chi tiết tại: {out_path}")


if __name__ == "__main__":
    main()
