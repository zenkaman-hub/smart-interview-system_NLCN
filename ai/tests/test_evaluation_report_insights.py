"""Bộ unit test cho pipeline Report Insights và `EvaluationService.generate_report_insights` (Tuần 7).

Chức năng chính:
- Kiểm thử nguyên tắc bất biến điểm số: Report Insights tuyệt đối không sửa điểm đã chấm.
- Kiểm thử tách biệt câu hỏi chính và câu hỏi đào sâu (`is_follow_up = True` không bị trộn vào
  `main_question_average_score` theo `DEC-007`).
- Kiểm thử chế độ fallback 0 token LLM khi toàn bộ câu trả lời đều bị `SKIP` / `CLARIFY`.
- Kiểm thử gọi `LLMClient` (`temperature = 0.0`) tạo điểm mạnh, điểm yếu và lộ trình ôn tập
  (`study_roadmap`) cùng cơ chế repair JSON tối đa 1 lần.
"""

from __future__ import annotations

import json
import unittest
from collections.abc import Sequence
from typing import Any

from app.pipelines.report_insights import compute_session_score_stats
from app.schemas.evaluation import (
    CommunicationFeedbackBlock,
    ConceptCheckItem,
    ContentEvaluationBlock,
    DeliveryMetricsBlock,
    EvaluatedAnswerSummaryInput,
    ReportInsightsRequest,
)
from app.services.evaluation_service import EvaluationService
from app.services.llm_client import BaseLLMClient, LLMResponse


class FakeReportLLMClient(BaseLLMClient):
    """LLMClient giả lập phục vụ kiểm thử pipeline Report Insights."""

    def __init__(self, responses: list[dict[str, Any]]) -> None:
        """Khởi tạo hàng đợi phản hồi JSON giả lập."""
        self._responses = list(responses)
        self.calls: list[dict[str, Any]] = []

    def chat_completion(
        self,
        messages: Sequence[dict[str, str]],
        *,
        model: str | None = None,
        temperature: float = 0.0,
        max_tokens: int | None = None,
        timeout_seconds: float | None = None,
    ) -> LLMResponse:
        """Giả lập `chat_completion`."""
        return self._next(messages, model=model, temperature=temperature)

    def chat_json(
        self,
        messages: Sequence[dict[str, str]],
        *,
        model: str | None = None,
        temperature: float = 0.0,
        max_tokens: int | None = None,
        timeout_seconds: float | None = None,
    ) -> LLMResponse:
        """Giả lập `chat_json`."""
        return self._next(messages, model=model, temperature=temperature)

    def _next(
        self,
        messages: Sequence[dict[str, str]],
        *,
        model: str | None,
        temperature: float,
    ) -> LLMResponse:
        """Trả phản hồi kế tiếp và lưu lịch sử gọi."""
        self.calls.append({"messages": list(messages), "model": model, "temperature": temperature})
        payload = self._responses.pop(0)
        return LLMResponse(
            content=json.dumps(payload, ensure_ascii=False),
            model=model or "gpt-oss-120b",
            requested_model=model or "gpt-oss-120b",
            provider="fake-gateway",
            latency_ms=10.0,
            parsed_json=payload,
        )


def _make_evaluated_item(
    *,
    question_text: str,
    final_score: float,
    is_follow_up: bool = False,
    gate_decision: str = "ANSWER",
    missing_concepts: list[str] | None = None,
) -> EvaluatedAnswerSummaryInput:
    """Tạo một `EvaluatedAnswerSummaryInput` mẫu để kiểm thử Report Insights."""
    checks = [
        ConceptCheckItem(concept=c, status="MISSING", evidence=None)
        for c in (missing_concepts or [])
    ]
    return EvaluatedAnswerSummaryInput(
        question_id=None if is_follow_up else "BE_API_001",
        question_text=question_text,
        question_type="TECHNICAL",
        topic="REST_API",
        is_follow_up=is_follow_up,
        gate_decision=gate_decision,  # type: ignore[arg-type]
        content_evaluation=ContentEvaluationBlock(
            content_score=final_score,
            relevance_score=final_score,
            keyword_score=final_score,
            completeness_score=final_score,
            final_score=final_score,
            concept_checks=checks,
            strengths=["Trả lời rõ ý cơ bản."] if final_score >= 60 else [],
            improvements=["Cần bổ sung chi tiết kỹ thuật."] if final_score < 80 else [],
            is_follow_up=is_follow_up,
            include_in_main_average=not is_follow_up,
        ),
        delivery_metrics=DeliveryMetricsBlock(
            available=True,
            wpm=130.0,
            silence_ratio=0.18,
            filler_word_count=2,
            observations=["Tốc độ nói ở mức ổn định (130.0 từ/phút)."],
        ),
        communication_feedback=CommunicationFeedbackBlock(
            structure_feedback="Cấu trúc rõ ràng.",
            coherence_feedback="Mạch lạc.",
            professional_tone_feedback="Lịch sự.",
            evidence=[],
        ),
    )


class TestReportInsightsPipeline(unittest.TestCase):
    """Kiểm thử tính chính xác, tính bất biến điểm số và lộ trình ôn tập của Report Insights."""

    def test_follow_up_excluded_from_main_question_average(self) -> None:
        """Điểm câu follow-up tuyệt đối không được trộn vào `main_question_average_score` (DEC-007)."""
        items = [
            _make_evaluated_item(question_text="Câu chính 1 về REST API?", final_score=80.0),
            _make_evaluated_item(question_text="Câu chính 2 về SQL Index?", final_score=60.0, missing_concepts=["B-Tree"]),
            _make_evaluated_item(question_text="Câu đào sâu về Idempotency?", final_score=100.0, is_follow_up=True),
        ]

        stats = compute_session_score_stats(items)
        self.assertEqual(stats.total_questions, 3)
        self.assertEqual(stats.main_question_count, 2)
        self.assertEqual(stats.follow_up_question_count, 1)
        # (80 + 60) / 2 = 70.0 (KHÔNG phải (80+60+100)/3 = 80.0)
        self.assertEqual(stats.main_question_average_score, 70.0)
        self.assertEqual(stats.follow_up_average_score, 100.0)
        self.assertEqual(stats.missing_concepts, ("B-Tree",))

    def test_generate_report_insights_preserves_scores_and_builds_roadmap(self) -> None:
        """Report Insights sinh tổng kết & lộ trình ôn tập bằng LLM nhưng giữ nguyên điểm Python tính."""
        fake_llm = FakeReportLLMClient(
            [
                {
                    "overall_summary": "Ứng viên nắm tốt nền tảng REST API nhưng cần củng cố phần tối ưu truy vấn SQL.",
                    "strengths": ["Hiểu rõ phương thức HTTP và cấu trúc RESTful API."],
                    "weaknesses": ["Chưa trình bày rõ cơ chế B-Tree Index và trade-off khi ghi dữ liệu."],
                    "study_roadmap": [
                        {
                            "topic_or_concept": "B-Tree Index trong MySQL",
                            "priority": "HIGH",
                            "reason": "Khái niệm cốt lõi bị bỏ sót ở câu hỏi về tối ưu truy vấn.",
                            "recommended_actions": [
                                "Đọc tài liệu InnoDB Clustered vs Secondary Index.",
                                "Thực hành phân tích EXPLAIN trên 3 truy vấn chậm.",
                            ],
                        }
                    ],
                    "delivery_summary": "Tốc độ nói ổn định quanh 130 WPM, số từ đệm ít.",
                    "communication_summary": "Trình bày mạch lạc, lịch sự và có cấu trúc.",
                }
            ]
        )

        request = ReportInsightsRequest(
            session_mode="STANDARD",
            position="BACKEND_DEVELOPER",
            target_level="JUNIOR",
            evaluated_answers=[
                _make_evaluated_item(question_text="Giải thích REST API là gì?", final_score=85.0),
                _make_evaluated_item(
                    question_text="Index trong MySQL hoạt động như thế nào?",
                    final_score=55.0,
                    missing_concepts=["B-Tree Index"],
                ),
                _make_evaluated_item(
                    question_text="Follow-up: Khi nào không nên đánh Index?",
                    final_score=90.0,
                    is_follow_up=True,
                ),
            ],
        )

        service = EvaluationService()
        report = service.generate_report_insights(request, fake_llm)

        self.assertEqual(len(fake_llm.calls), 1)
        self.assertEqual(fake_llm.calls[0]["temperature"], 0.0)
        # Điểm trung bình câu chính (85 + 55)/2 = 70.0; follow-up riêng = 90.0
        self.assertEqual(report.main_question_average_score, 70.0)
        self.assertEqual(report.follow_up_average_score, 90.0)
        self.assertEqual(len(report.study_roadmap), 1)
        self.assertEqual(report.study_roadmap[0].priority, "HIGH")
        self.assertNotIn("personality_label", report.model_dump())

    def test_all_skipped_session_uses_python_fallback_without_llm(self) -> None:
        """Nếu toàn bộ câu hỏi bị SKIP thì dùng fallback Python (0 token LLM)."""
        fake_llm = FakeReportLLMClient([])
        request = ReportInsightsRequest(
            session_mode="CUSTOM",
            evaluated_answers=[
                _make_evaluated_item(
                    question_text="Giải thích cơ chế Garbage Collection trong JVM?",
                    final_score=0.0,
                    gate_decision="SKIP",
                    missing_concepts=["JVM Heap", "GC Roots"],
                )
            ],
        )

        service = EvaluationService()
        report = service.generate_report_insights(request, fake_llm)

        self.assertEqual(len(fake_llm.calls), 0)
        self.assertEqual(report.main_question_average_score, 0.0)
        self.assertEqual(report.skipped_count, 1)
        self.assertEqual(len(report.study_roadmap), 2)
        self.assertIn("NO_VALID_ANSWERS_FOR_LLM_INSIGHTS", report.warnings)


if __name__ == "__main__":
    unittest.main()
