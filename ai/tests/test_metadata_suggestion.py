"""Bộ kiểm thử đơn vị và tích hợp cho Metadata Suggestion (T3.14, T3.18, T3.19).

Chức năng chính:
- Kiểm tra đọc chỉ đọc `taxonomy.v1.json` (tra mã chuẩn `DEC-005` và giữ nguyên chuỗi tự do `DEC-008`),
  đảm bảo prompt không nhét toàn bộ 58 topics/27 positions.
- Kiểm tra trả về đủ 8 trường chuẩn `question.schema.v1.json` + `PipelineMeta` (`prompt_version`).
- Kiểm tra cơ chế gọi sửa định dạng JSON tối đa 1 lần khi sai schema và chặn lặp vô hạn (HTTP 502).
- Kiểm tra endpoint `POST /api/v1/questions/suggest-metadata` (HTTP 200, 401, 422, override `model`).
"""

from __future__ import annotations

import json
import sys
import unittest
from collections.abc import Sequence
from pathlib import Path

from fastapi.testclient import TestClient

AI_ROOT = Path(__file__).resolve().parents[1]
if str(AI_ROOT) not in sys.path:
    sys.path.insert(0, str(AI_ROOT))

from app.api.v1.endpoints.metadata import get_metadata_service  # noqa: E402
from app.core.config import Settings, get_settings  # noqa: E402
from app.core.exceptions import AppException  # noqa: E402
from app.main import create_app  # noqa: E402
from app.schemas.metadata import MetadataSuggestRequest  # noqa: E402
from app.services.llm_client import BaseLLMClient, LLMResponse  # noqa: E402
from app.services.metadata_service import (  # noqa: E402
    MetadataSuggestionService,
    get_taxonomy_reference,
)


def _valid_metadata_dict() -> dict:
    """Trả về một JSON metadata hợp lệ đủ 8 trường theo `question.schema.v1.json`."""
    return {
        "question_type": "TECHNICAL",
        "difficulty": "MEDIUM",
        "applicable_levels": ["FRESHER", "JUNIOR"],
        "cognitive_level": "ANALYZE",
        "core_concepts": ["REST", "SOAP", "HTTP"],
        "expected_keywords": ["JSON", "XML", "stateless"],
        "rubric_criteria": [
            "Giải thích đúng bản chất REST và SOAP",
            "So sánh được ưu nhược điểm và bối cảnh chọn REST",
        ],
        "answer_outline": "Nêu khái niệm REST và SOAP, so sánh giao thức và định dạng dữ liệu, phân tích tình huống chọn REST.",
        "intent": "Đánh giá kiến thức thiết kế và lựa chọn kiến trúc web API.",
        "follow_up_questions": ["REST có bắt buộc dùng JSON không?"],
    }


class _ScriptedMockLLMClient(BaseLLMClient):
    """LLMClient giả lập trả về chuỗi kết quả định sẵn theo thứ tự để test luồng chuẩn & repair."""

    def __init__(self, payloads: list[dict], model_name: str = "gpt-oss-120b") -> None:
        """Khởi tạo danh sách JSON giả lập và lưu nhật ký các lời gọi để kiểm chứng."""
        self._payloads = list(payloads)
        self._model_name = model_name
        self.calls: list[dict] = []

    def chat_completion(
        self,
        messages: Sequence[dict[str, str]],
        *,
        model: str | None = None,
        temperature: float = 0.0,
        max_tokens: int | None = None,
        timeout_seconds: float | None = None,
    ) -> LLMResponse:
        """Triển khai giả lập `chat_completion`."""
        return self.chat_json(
            messages,
            model=model,
            temperature=temperature,
            max_tokens=max_tokens,
            timeout_seconds=timeout_seconds,
        )

    def chat_json(
        self,
        messages: Sequence[dict[str, str]],
        *,
        model: str | None = None,
        temperature: float = 0.0,
        max_tokens: int | None = None,
        timeout_seconds: float | None = None,
    ) -> LLMResponse:
        """Ghi nhận tham số gọi và trả về phần tử kế tiếp trong danh sách giả lập."""
        self.calls.append(
            {
                "messages": list(messages),
                "model": model,
                "temperature": temperature,
            }
        )
        payload = self._payloads.pop(0)
        return LLMResponse(
            content=json.dumps(payload, ensure_ascii=False),
            model=model or self._model_name,
            requested_model=model or self._model_name,
            provider="freellmapi-mock",
            latency_ms=120.5,
            usage={"prompt_tokens": 200, "completion_tokens": 180, "total_tokens": 380},
            parsed_json=payload,
        )


class TestMetadataSuggestion(unittest.TestCase):
    """Kiểm thử toàn diện T3.14, T3.18, T3.19 và API `POST /api/v1/questions/suggest-metadata`."""

    def test_taxonomy_reference_resolves_standard_and_custom_session_values(self) -> None:
        """Tra được tên hiển thị trong taxonomy và giữ nguyên chuỗi tự do cho Custom Session (`DEC-008`)."""
        tax = get_taxonomy_reference()
        pos_label, pos_in = tax.resolve_position("BACKEND_DEVELOPER")
        self.assertTrue(pos_in)
        self.assertEqual(pos_label, "Backend Developer (BACKEND_DEVELOPER)")

        topic_label, topic_in = tax.resolve_topic("REST_API")
        self.assertTrue(topic_in)
        self.assertEqual(topic_label, "REST API (REST_API)")

        # Chuỗi tự do ngoài taxonomy (Custom Session DEC-008) vẫn được giữ nguyên, không báo lỗi
        custom_pos, custom_pos_in = tax.resolve_position("Blockchain Smart Contract Engineer")
        self.assertFalse(custom_pos_in)
        self.assertEqual(custom_pos, "Blockchain Smart Contract Engineer")

    def test_service_suggest_metadata_uses_static_prompt_and_model_override(self) -> None:
        """Prompt tĩnh không nhét 58 topics, dùng temperature=0 và truyền đúng override `model`."""
        mock_llm = _ScriptedMockLLMClient([_valid_metadata_dict()])
        service = MetadataSuggestionService(llm_client=mock_llm)

        res = service.suggest_metadata(
            MetadataSuggestRequest(
                question_text="REST API và SOAP API khác nhau như thế nào?",
                position="BACKEND_DEVELOPER",
                topic="REST_API",
                model="qwen3.8-27b",
            )
        )

        self.assertEqual(len(mock_llm.calls), 1)
        call = mock_llm.calls[0]
        self.assertEqual(call["model"], "qwen3.8-27b")
        self.assertEqual(call["temperature"], 0.0)
        # Đảm bảo không nhét danh sách 58 topics/27 positions vào system prompt
        system_content = call["messages"][0]["content"]
        self.assertNotIn("PENETRATION_TESTER", system_content)
        self.assertNotIn("DATA_MODELING", system_content)
        self.assertIn("Backend Developer (BACKEND_DEVELOPER)", call["messages"][1]["content"])

        self.assertFalse(res.repaired_format)
        self.assertEqual(res.meta.model_version, "qwen3.8-27b")
        self.assertIsNotNone(res.meta.prompt_version)
        self.assertEqual(res.suggested_metadata.difficulty, "MEDIUM")
        self.assertGreaterEqual(len(res.suggested_metadata.rubric_criteria), 2)

    def test_service_repairs_invalid_schema_once_and_stops_on_second_failure(self) -> None:
        """Sai schema lần 1 chỉ gọi sửa định dạng tối đa 1 lần; vẫn sai ở lần 2 thì ném 502."""
        invalid_payload = _valid_metadata_dict()
        invalid_payload["difficulty"] = "SUPER_HARD"  # Sai enum LOCKED
        invalid_payload["rubric_criteria"] = ["Chỉ có 1 tiêu chí"]  # Thiếu (>=2 theo DEC-002)

        # Kịch bản A: lần 2 sửa thành công -> repaired_format=True
        mock_recover = _ScriptedMockLLMClient([invalid_payload, _valid_metadata_dict()])
        service_recover = MetadataSuggestionService(llm_client=mock_recover)
        res = service_recover.suggest_metadata(
            MetadataSuggestRequest(question_text="Giải thích nguyên lý ACID trong SQL.")
        )
        self.assertTrue(res.repaired_format)
        self.assertEqual(len(mock_recover.calls), 2)
        self.assertEqual(res.token_usage["total_tokens"], 760)

        # Kịch bản B: cả 2 lần đều sai -> dừng ngay ở lần 2 và ném 502 (không lặp vô hạn)
        mock_fail = _ScriptedMockLLMClient([invalid_payload, invalid_payload])
        service_fail = MetadataSuggestionService(llm_client=mock_fail)
        with self.assertRaises(AppException) as ctx:
            service_fail.suggest_metadata(
                MetadataSuggestRequest(question_text="Giải thích nguyên lý ACID trong SQL.")
            )
        self.assertEqual(ctx.exception.error_code, "METADATA_VALIDATION_FAILED")
        self.assertEqual(ctx.exception.status_code, 502)
        self.assertEqual(len(mock_fail.calls), 2)

    def test_suggest_metadata_api_endpoint_200_401_and_422(self) -> None:
        """Endpoint POST /api/v1/questions/suggest-metadata trả đúng 200, chặn 401 và báo 422."""
        mock_llm = _ScriptedMockLLMClient([_valid_metadata_dict()])
        mock_service = MetadataSuggestionService(llm_client=mock_llm)

        settings = Settings(app_env="testing", internal_api_key="meta-secret-key")
        app = create_app(settings)
        app.dependency_overrides[get_settings] = lambda: settings
        app.dependency_overrides[get_metadata_service] = lambda: mock_service

        headers = {"X-Internal-Api-Key": "meta-secret-key", "X-Correlation-Id": "corr-meta-001"}
        with TestClient(app, raise_server_exceptions=False) as client:
            # Thiếu API key -> 401
            r_unauth = client.post(
                "/api/v1/questions/suggest-metadata",
                json={"question_text": "REST API và SOAP API khác nhau như thế nào?"},
            )
            self.assertEqual(r_unauth.status_code, 401)

            # Câu hỏi quá ngắn / rỗng -> 422
            r_short = client.post(
                "/api/v1/questions/suggest-metadata",
                headers=headers,
                json={"question_text": "   "},
            )
            self.assertEqual(r_short.status_code, 422)
            self.assertEqual(r_short.json()["error_code"], "VALIDATION_ERROR")

            # Hợp lệ -> 200 với đủ 8 trường + PipelineMeta + resolved_context
            r_ok = client.post(
                "/api/v1/questions/suggest-metadata",
                headers=headers,
                json={
                    "question_text": "REST API và SOAP API khác nhau như thế nào?",
                    "position": "BACKEND_DEVELOPER",
                    "topic": "Custom Web Services",
                },
            )
            self.assertEqual(r_ok.status_code, 200)
            body = r_ok.json()
            self.assertTrue(body["success"])
            self.assertEqual(body["correlation_id"], "corr-meta-001")
            data = body["data"]
            self.assertTrue(data["resolved_context"]["position_in_taxonomy"])
            self.assertFalse(data["resolved_context"]["topic_in_taxonomy"])
            self.assertEqual(data["suggested_metadata"]["question_type"], "TECHNICAL")
            self.assertEqual(data["meta"]["prompt_version"], "metadata-suggest-v1.0.0")


if __name__ == "__main__":
    unittest.main()
