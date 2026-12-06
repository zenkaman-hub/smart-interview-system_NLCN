"""Integration test cho 2 endpoint Tuần 7–8 (`/api/v1/answers/evaluate`, `/api/v1/reports/insights`).

Chức năng chính:
- Kiểm thử qua FastAPI `TestClient` (mock `LLMClient` và `EmbeddingService`, không tải model nặng):
  1. Xác thực nội bộ `X-Internal-Api-Key` (thiếu/sai key -> 401 trên cả 2 endpoint).
  2. Validation 422 (bao gồm chặn `CUSTOM` truyền `question_id != None` theo `DEC-008`).
  3. Đồng bộ trực tiếp payload đầu ra từ `/api/v1/audio/process` (`speaking_rate_wpm`, `filler_words`,
     `pitch_features`, `energy_features`) vào `audio_metrics` của `/api/v1/answers/evaluate`.
  4. Kiểm chứng đầu ra 3 khối tách biệt (`DEC-007`), không có `personality_label` (`DEC-003`),
     `follow_up-v1` có `include_in_main_average = False`, và `/api/v1/reports/insights` giữ nguyên điểm.
  5. Kiểm chứng OpenAPI/Swagger công bố đủ 13 endpoint chuẩn của AI Service.
"""

from __future__ import annotations

import json
import tempfile
import unittest
from collections.abc import Sequence

from fastapi.testclient import TestClient

from app.core.config import Settings, get_settings
from app.main import create_app
from app.schemas.common import PipelineMeta
from app.services.embedding_service import (
    BatchEmbeddingResult,
    EmbeddingService,
    SingleEmbeddingResult,
    get_embedding_service,
)
from app.services.llm_client import BaseLLMClient, LLMResponse, get_llm_client


class _MockEvalApiLLMClient(BaseLLMClient):
    """LLMClient giả lập trả JSON đúng schema cho Answer Evaluation và Report Insights."""

    def __init__(self) -> None:
        self.calls: int = 0

    def chat_completion(
        self,
        messages: Sequence[dict[str, str]],
        *,
        model: str | None = None,
        temperature: float = 0.0,
        max_tokens: int | None = None,
        timeout_seconds: float | None = None,
    ) -> LLMResponse:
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
        self.calls += 1
        system_text = (messages[0]["content"] if messages else "").lower()
        user_text = (messages[-1]["content"] if messages else "").lower()

        if "báo cáo" in system_text or "lộ trình ôn tập" in system_text or "study_roadmap" in system_text:
            payload = {
                "overall_summary": "Ứng viên nắm tốt kiến thức cốt lõi về REST API và cơ sở dữ liệu.",
                "strengths": ["Giải thích rõ các phương thức HTTP và nguyên lý idempotency."],
                "weaknesses": ["Cần bổ sung thêm ví dụ thực tế khi phân tích câu đào sâu."],
                "study_roadmap": [
                    {
                        "topic_or_concept": "HTTP Caching & ETag",
                        "priority": "MEDIUM",
                        "reason": "Chưa đề cập chi tiết cơ chế cache validation.",
                        "recommended_actions": ["Ôn lại ETag và Cache-Control trong REST API."],
                    }
                ],
                "delivery_summary": "Tốc độ nói ổn định, số lượng từ đệm ở mức thấp.",
                "communication_summary": "Trình bày có bố cục rõ ràng và ngôn ngữ chuyên nghiệp.",
            }
        elif "follow_up-v1" in user_text or "accuracy" in system_text:
            payload = {
                "concept_checks": [
                    {"concept": "Idempotency", "status": "COVERED", "evidence": "PUT lặp lại vẫn giữ nguyên trạng thái"}
                ],
                "criteria_scores": [
                    {"criterion_key": "relevance", "score_0_4": 4, "justification": "Trả lời đúng trọng tâm câu đào sâu."},
                    {"criterion_key": "accuracy", "score_0_4": 3, "justification": "Kiến thức chính xác."},
                    {"criterion_key": "depth", "score_0_4": 3, "justification": "Có nêu ví dụ thực tế."},
                ],
                "evidence": ["PUT lặp lại vẫn giữ nguyên trạng thái"],
                "strengths": ["Trả lời thẳng vào câu hỏi đào sâu."],
                "improvements": ["Có thể phân tích thêm trường hợp retry mạng với POST."],
                "communication_feedback": {
                    "structure_feedback": "Trình bày ngắn gọn, đi thẳng vào vấn đề.",
                    "coherence_feedback": "Ý mạch lạc, kết nối tốt với câu chính.",
                    "professional_tone_feedback": "Ngôn ngữ chuyên nghiệp.",
                    "evidence": ["PUT lặp lại vẫn giữ nguyên trạng thái"],
                },
            }
        else:
            payload = {
                "concept_checks": [
                    {"concept": "Stateless", "status": "COVERED", "evidence": "mỗi request độc lập không lưu session trên server"},
                    {"concept": "HTTP Methods", "status": "COVERED", "evidence": "GET, POST, PUT, DELETE đúng ngữ nghĩa"},
                ],
                "criteria_scores": [
                    {"criterion_key": "content", "score_0_4": 4, "justification": "Hiểu đúng bản chất REST."},
                    {"criterion_key": "relevance", "score_0_4": 4, "justification": "Bám sát câu hỏi."},
                    {"criterion_key": "keyword", "score_0_4": 3, "justification": "Dùng đúng thuật ngữ kỹ thuật."},
                    {"criterion_key": "completeness", "score_0_4": 3, "justification": "Đủ ý chính, có thể thêm HATEOAS."},
                ],
                "evidence": ["mỗi request độc lập không lưu session trên server"],
                "strengths": ["Nắm vững đặc trưng stateless và HTTP verbs."],
                "improvements": ["Bổ sung thêm chuẩn mã trạng thái HTTP 2xx/4xx/5xx."],
                "communication_feedback": {
                    "structure_feedback": "Mở đầu bằng định nghĩa và triển khai theo từng ý.",
                    "coherence_feedback": "Liên kết ý tốt.",
                    "professional_tone_feedback": "Thái độ trình bày rõ ràng, chuyên nghiệp.",
                    "evidence": ["mỗi request độc lập không lưu session trên server"],
                },
            }

        return LLMResponse(
            content=json.dumps(payload, ensure_ascii=False),
            model=model or "mock/gpt-oss-120b",
            requested_model=model or "mock/gpt-oss-120b",
            provider="mock",
            latency_ms=8.5,
            parsed_json=payload,
        )


class _MockEmbeddingService(EmbeddingService):
    """EmbeddingService giả lập trả vector chuẩn hóa cố định (không nạp e5-base)."""

    def __init__(self) -> None:
        self._model_name = "mock/multilingual-e5-base"
        self._pipeline_version = "embedding-v1.0.0"

    @property
    def model_name(self) -> str:
        return self._model_name

    @property
    def pipeline_version(self) -> str:
        return self._pipeline_version

    def embed_text(
        self,
        text: str,
        *,
        input_type: str = "passage",
        normalize: bool = True,
    ) -> SingleEmbeddingResult:
        return SingleEmbeddingResult(
            vector=[1.0, 0.0, 0.0, 0.0],
            dimension=4,
            input_type=input_type,
            normalized=normalize,
            normalized_text=text.strip(),
            meta=PipelineMeta(
                model_version=self._model_name,
                pipeline_version=self._pipeline_version,
            ),
        )

    def embed_texts(
        self,
        texts: Sequence[str],
        *,
        input_type: str = "passage",
        normalize: bool = True,
    ) -> BatchEmbeddingResult:
        vectors = [[1.0, 0.0, 0.0, 0.0] for _ in texts]
        return BatchEmbeddingResult(
            embeddings=vectors,
            dimension=4,
            count=len(vectors),
            input_type=input_type,
            normalized=normalize,
            normalized_texts=[t.strip() for t in texts],
            meta=PipelineMeta(
                model_version=self._model_name,
                pipeline_version=self._pipeline_version,
            ),
        )


class TestEvaluationAndReportEndpoints(unittest.TestCase):
    """Kiểm thử tích hợp cho `/api/v1/answers/evaluate` và `/api/v1/reports/insights`."""

    def _build_app(self, tmp_dir: str, api_key: str = "secret-eval-key"):
        settings = Settings(
            app_env="testing",
            internal_api_key=api_key,
            embedding_cache_dir=tmp_dir,
        )
        app = create_app(settings=settings)
        mock_llm = _MockEvalApiLLMClient()
        mock_emb = _MockEmbeddingService()
        app.dependency_overrides[get_settings] = lambda: settings
        app.dependency_overrides[get_llm_client] = lambda: mock_llm
        app.dependency_overrides[get_embedding_service] = lambda: mock_emb
        return app, mock_llm

    def test_endpoints_require_internal_api_key(self) -> None:
        """Thiếu `X-Internal-Api-Key` phải trả HTTP 401 chuẩn `ErrorResponse`."""
        with tempfile.TemporaryDirectory() as tmp_dir:
            app, _ = self._build_app(tmp_dir)
            with TestClient(app) as client:
                r1 = client.post("/api/v1/answers/evaluate", json={})
                r2 = client.post("/api/v1/reports/insights", json={})

        for resp in (r1, r2):
            self.assertEqual(resp.status_code, 401)
            body = resp.json()
            self.assertFalse(body["success"])
            self.assertEqual(body["error_code"], "UNAUTHORIZED_INTERNAL_CALL")

    def test_evaluate_accepts_nested_audio_process_metrics_and_blocks_custom_question_id(self) -> None:
        """Đồng bộ trực tiếp cấu trúc `audio_metrics` từ `/api/v1/audio/process` và chặn `CUSTOM` có `question_id`."""
        headers = {"X-Internal-Api-Key": "secret-eval-key", "X-Correlation-Id": "corr-eval-001"}
        audio_process_payload = {
            "audio_duration_sec": 12.5,
            "speech_duration_sec": 10.0,
            "silence_duration_sec": 2.5,
            "silence_ratio": 0.2,
            "pause_count": 2,
            "long_pause_count": 1,
            "speaking_rate_wpm": 132.4,
            "pitch_features": {"mean_hz": 178.5, "std_hz": 24.1},
            "energy_features": {"mean_rms": 0.085, "std_rms": 0.021},
            "filler_words": {"total_count": 2, "total_words": 40, "filler_ratio": 0.05},
            "processing_status": "completed",
            "warnings": [],
        }

        with tempfile.TemporaryDirectory() as tmp_dir:
            app, _ = self._build_app(tmp_dir)
            with TestClient(app) as client:
                # 1. STANDARD với audio_metrics dạng lồng từ /api/v1/audio/process
                resp = client.post(
                    "/api/v1/answers/evaluate",
                    headers=headers,
                    json={
                        "session_mode": "STANDARD",
                        "question_id": "Q-BE-001",
                        "question_text": "Hãy giải thích các nguyên tắc cốt lõi của RESTful API.",
                        "question_type": "TECHNICAL",
                        "target_level": "JUNIOR",
                        "core_concepts": ["Stateless", "HTTP Methods"],
                        "transcript": "RESTful API có tính stateless, mỗi request độc lập không lưu session trên server và sử dụng GET, POST, PUT, DELETE đúng ngữ nghĩa.",
                        "audio_metrics": audio_process_payload,
                    },
                )
                self.assertEqual(resp.status_code, 200)
                self.assertEqual(resp.headers["X-Correlation-Id"], "corr-eval-001")
                body = resp.json()
                self.assertTrue(body["success"])
                data = body["data"]

                # Kiểm tra 3 khối tách biệt & đồng bộ đúng các chỉ số âm thanh từ audio.py
                delivery = data["delivery_metrics"]
                self.assertTrue(delivery["available"])
                self.assertAlmostEqual(delivery["wpm"], 132.4, places=2)
                self.assertEqual(delivery["filler_word_count"], 2)
                self.assertAlmostEqual(delivery["filler_word_ratio"], 0.05, places=3)
                self.assertAlmostEqual(delivery["pitch_mean_hz"], 178.5, places=2)
                self.assertAlmostEqual(delivery["rms_mean"], 0.085, places=4)
                self.assertNotIn("personality_label", data["communication_feedback"])
                self.assertEqual(data["meta"]["rubric_version"], "technical-v1")

                # 2. CUSTOM cố truyền question_id -> phải bị chặn 422 theo DEC-008
                bad_custom = client.post(
                    "/api/v1/answers/evaluate",
                    headers=headers,
                    json={
                        "session_mode": "CUSTOM",
                        "question_id": "Q-ILLEGAL",
                        "question_text": "Câu hỏi tự tạo không được gắn question_id.",
                        "transcript": "Đây là câu trả lời thử nghiệm đủ dài cho pre-check gate.",
                    },
                )
                self.assertEqual(bad_custom.status_code, 422)
                self.assertEqual(bad_custom.json()["error_code"], "VALIDATION_ERROR")

    def test_report_insights_endpoint_preserves_python_scores_and_openapi_has_13_routes(self) -> None:
        """`/api/v1/reports/insights` giữ nguyên điểm Python tính và OpenAPI công bố đủ 13 endpoint."""
        headers = {"X-Internal-Api-Key": "secret-eval-key", "X-Correlation-Id": "corr-report-001"}
        with tempfile.TemporaryDirectory() as tmp_dir:
            app, _ = self._build_app(tmp_dir)
            with TestClient(app) as client:
                # Chấm 1 câu chính + 1 câu follow-up
                eval_main = client.post(
                    "/api/v1/answers/evaluate",
                    headers=headers,
                    json={
                        "session_mode": "STANDARD",
                        "question_id": "Q-BE-001",
                        "question_text": "Hãy giải thích nguyên tắc Stateless trong RESTful API.",
                        "question_type": "TECHNICAL",
                        "core_concepts": ["Stateless", "HTTP Methods"],
                        "transcript": "RESTful API là stateless, mỗi request độc lập không lưu session trên server và dùng GET, POST, PUT, DELETE đúng ngữ nghĩa.",
                    },
                ).json()["data"]

                eval_followup = client.post(
                    "/api/v1/answers/evaluate",
                    headers=headers,
                    json={
                        "session_mode": "STANDARD",
                        "question_id": "Q-BE-001-FU1",
                        "question_text": "Vậy PUT và POST khác nhau như thế nào về mặt idempotency?",
                        "question_type": "TECHNICAL",
                        "is_follow_up": True,
                        "parent_question_text": "Hãy giải thích nguyên tắc Stateless trong RESTful API.",
                        "core_concepts": ["Idempotency"],
                        "transcript": "PUT có tính idempotent vì gọi PUT lặp lại vẫn giữ nguyên trạng thái tài nguyên, còn POST thường tạo mới.",
                    },
                ).json()["data"]

                self.assertFalse(eval_followup["content_evaluation"]["include_in_main_average"])
                self.assertEqual(eval_followup["meta"]["rubric_version"], "follow_up-v1")

                # Tổng hợp báo cáo
                report_resp = client.post(
                    "/api/v1/reports/insights",
                    headers=headers,
                    json={
                        "session_mode": "STANDARD",
                        "position": "BACKEND_DEVELOPER",
                        "target_level": "JUNIOR",
                        "evaluated_answers": [
                            {
                                "question_id": "Q-BE-001",
                                "question_text": "Hãy giải thích nguyên tắc Stateless trong RESTful API.",
                                "question_type": "TECHNICAL",
                                "topic": "REST_API",
                                "is_follow_up": False,
                                "gate_decision": eval_main["gate_decision"],
                                "content_evaluation": eval_main["content_evaluation"],
                                "delivery_metrics": eval_main["delivery_metrics"],
                                "communication_feedback": eval_main["communication_feedback"],
                            },
                            {
                                "question_id": "Q-BE-001-FU1",
                                "question_text": "Vậy PUT và POST khác nhau như thế nào về mặt idempotency?",
                                "question_type": "TECHNICAL",
                                "topic": "REST_API",
                                "is_follow_up": True,
                                "gate_decision": eval_followup["gate_decision"],
                                "content_evaluation": eval_followup["content_evaluation"],
                                "delivery_metrics": eval_followup["delivery_metrics"],
                                "communication_feedback": eval_followup["communication_feedback"],
                            },
                        ],
                    },
                )
                self.assertEqual(report_resp.status_code, 200)
                report_data = report_resp.json()["data"]
                # Điểm câu chính không bị trộn với câu follow-up
                self.assertAlmostEqual(
                    report_data["main_question_average_score"],
                    eval_main["content_evaluation"]["final_score"],
                    places=2,
                )
                self.assertAlmostEqual(
                    report_data["follow_up_average_score"],
                    eval_followup["content_evaluation"]["final_score"],
                    places=2,
                )
                self.assertEqual(report_data["main_question_count"], 1)
                self.assertEqual(report_data["follow_up_question_count"], 1)

                # Kiểm tra OpenAPI công bố đủ 13 endpoint chuẩn
                openapi_paths = set(client.get("/openapi.json").json()["paths"].keys())
                expected_paths = {
                    "/health",
                    "/api/v1/embeddings",
                    "/api/v1/embeddings/index/sync",
                    "/api/v1/questions/duplicates",
                    "/api/v1/questions/suggest-metadata",
                    "/api/v1/questions/score-candidates",
                    "/api/v1/cv/parse",
                    "/api/v1/cv/personalization",
                    "/api/v1/speech/transcribe",
                    "/api/v1/audio/analyze",
                    "/api/v1/audio/process",
                    "/api/v1/answers/evaluate",
                    "/api/v1/reports/insights",
                }
                self.assertTrue(expected_paths.issubset(openapi_paths))


if __name__ == "__main__":
    unittest.main()
