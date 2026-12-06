"""Kiểm thử End-to-End & Regression cho toàn bộ luồng AI Service (Tuần 8).

Chức năng chính:
- Kiểm chứng trọn vẹn 2 luồng nghiệp vụ chính qua FastAPI HTTP (`TestClient`, mock model nặng & LLM):
  1. **Luồng STANDARD:**
     `POST /api/v1/cv/parse` -> `POST /api/v1/cv/personalization` ->
     `POST /api/v1/questions/score-candidates` (chặn 100% câu chưa `APPROVED`) ->
     `POST /api/v1/audio/process` -> `POST /api/v1/answers/evaluate` (`DEC-007`, 3 khối tách biệt) ->
     `POST /api/v1/reports/insights` (giữ nguyên điểm trung bình Python tính, không sửa điểm).
  2. **Luồng CUSTOM (`DEC-008`):**
     `POST /api/v1/questions/suggest-metadata` (1 phương án chuẩn) ->
     Snapshot `question_id = None` -> `POST /api/v1/audio/process` ->
     `POST /api/v1/answers/evaluate` (`DEC-007`, 3 khối tách biệt);
     chứng minh câu `CUSTOM` tuyệt đối KHÔNG ghi vào Question Bank hay Shared Vector Index.
  3. **Bảo mật & Dọn tệp tạm:**
     Kiểm chứng log không làm lộ `LLM_API_KEY`, `INTERNAL_API_KEY`, email/SĐT CV hay transcript gốc;
     kiểm chứng không để sót thư mục tạm `smart_interview_audio_*` sau khi xử lý WebM/WAV.
"""

from __future__ import annotations

import json
import logging
import tempfile
import unittest
from collections.abc import Sequence
from pathlib import Path

import numpy as np
from fastapi.testclient import TestClient

from app.core.config import AI_ROOT, Settings, get_settings
from app.main import create_app
from app.pipelines.asr.base import ASRResult, ASRSegment, BaseASRAdapter, normalize_transcript
from app.schemas.common import PipelineMeta
from app.services.audio_service import get_asr_adapter
from app.services.embedding_service import (
    BatchEmbeddingResult,
    EmbeddingService,
    SingleEmbeddingResult,
    get_embedding_service,
)
from app.services.llm_client import BaseLLMClient, LLMResponse, get_llm_client
from tests.test_audio_pipeline import build_sine_wav_bytes, transcode_wav_to_format
from tests.test_cv_parser import _build_sample_docx


class _UnifiedMockLLMClient(BaseLLMClient):
    """LLMClient giả lập định tuyến phản hồi JSON theo từng tác vụ E2E (CV / Metadata / Eval / Report)."""

    def __init__(self) -> None:
        self.call_history: list[dict] = []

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
        system_prompt = (messages[0]["content"] if messages else "").lower()
        user_prompt = (messages[-1]["content"] if messages else "").lower()
        self.call_history.append({"system": system_prompt[:120], "user": user_prompt[:300]})

        if "<cv_content>" in user_prompt:
            payload = {
                "contact": {
                    "full_name": "TRAN VAN TEST",
                    "email": "[EMAIL_REDACTED]",
                    "phone": "[PHONE_REDACTED]",
                    "location": "Can Tho",
                    "links": ["https://github.com/test-be"],
                },
                "summary": "Backend Developer voi kinh nghiem Java, Spring Boot, REST API va MySQL.",
                "education": [
                    {
                        "school": "Can Tho University",
                        "degree": "Ky su",
                        "major": "Software Engineering",
                        "period": "2022-2026",
                        "gpa": "3.6/4.0",
                    }
                ],
                "skills": ["Java", "Spring Boot", "REST API", "MySQL", "Docker"],
                "programming_languages_and_tech": ["Java", "Spring Boot", "MySQL", "Docker"],
                "work_experience": [
                    {
                        "company": "ABC Tech",
                        "role": "Backend Intern",
                        "period": "06/2025 - 12/2025",
                        "highlights": ["Xay dung REST API voi Spring Boot va toi uu query MySQL."],
                    }
                ],
                "projects": [
                    {
                        "name": "Smart Interview System",
                        "role": "Backend Developer",
                        "technologies": ["Java", "Spring Boot", "MySQL", "Docker"],
                        "description": "He thong phong van thong minh.",
                        "achievements": ["Thiet ke API va toi uu chi muc MySQL."],
                    }
                ],
                "total_experience_months": 6,
            }
        elif "suggested_metadata" in system_prompt or "answer_outline" in system_prompt and "concept_checks" not in system_prompt:
            payload = {
                "question_type": "TECHNICAL",
                "difficulty": "MEDIUM",
                "applicable_levels": ["JUNIOR", "MIDDLE"],
                "cognitive_level": "ANALYZE",
                "core_concepts": ["Connection Pool", "Timeout", "Resource Leak"],
                "expected_keywords": ["HikariCP", "connection pool", "maxPoolSize", "timeout"],
                "rubric_criteria": [
                    "Giải thích đúng cơ chế tái sử dụng kết nối của Connection Pool",
                    "Nêu rõ rủi ro rò rỉ kết nối và cách cấu hình timeout",
                ],
                "answer_outline": "Trình bày cơ chế tái sử dụng kết nối TCP/DB của HikariCP, các tham số maxPoolSize/connectionTimeout và cách tránh leak.",
                "intent": "Đánh giá hiểu biết thực tế về tối ưu kết nối cơ sở dữ liệu.",
                "follow_up_questions": ["Làm sao xác định kích thước maxPoolSize phù hợp?"],
            }
        elif "study_roadmap" in system_prompt or "lộ trình ôn tập" in system_prompt:
            payload = {
                "overall_summary": "Ứng viên thể hiện nền tảng tốt về REST API và cơ sở dữ liệu.",
                "strengths": ["Trình bày mạch lạc các khái niệm cốt lõi."],
                "weaknesses": ["Cần bổ sung thêm tình huống xử lý lỗi thực tế."],
                "study_roadmap": [
                    {
                        "topic_or_concept": "Database Indexing & Query Plan",
                        "priority": "HIGH",
                        "reason": "Nâng cao khả năng tối ưu truy vấn khi dữ liệu lớn.",
                        "recommended_actions": ["Thực hành đọc EXPLAIN trên MySQL 8."],
                    }
                ],
                "delivery_summary": "Nhịp độ nói ổn định, ít từ đệm.",
                "communication_summary": "Bố cục trả lời rõ ràng, lịch sự.",
            }
        else:
            # Answer Evaluation (technical-v1)
            payload = {
                "concept_checks": [
                    {"concept": "Stateless", "status": "COVERED", "evidence": "mỗi request chứa đủ thông tin xác thực"},
                    {"concept": "HTTP Methods", "status": "COVERED", "evidence": "GET, POST, PUT, DELETE"},
                    {"concept": "Connection Pool", "status": "COVERED", "evidence": "tái sử dụng kết nối cơ sở dữ liệu qua HikariCP"},
                    {"concept": "Timeout", "status": "PARTIAL", "evidence": "cấu hình timeout tránh treo request"},
                    {"concept": "Resource Leak", "status": "MISSING", "evidence": None},
                ],
                "criteria_scores": [
                    {"criterion_key": "content", "score_0_4": 4, "justification": "Giải thích chính xác khái niệm cốt lõi."},
                    {"criterion_key": "relevance", "score_0_4": 4, "justification": "Bám sát trọng tâm câu hỏi."},
                    {"criterion_key": "keyword", "score_0_4": 3, "justification": "Sử dụng đúng thuật ngữ chuyên ngành."},
                    {"criterion_key": "completeness", "score_0_4": 3, "justification": "Đầy đủ ý chính, còn thiếu phần rò rỉ tài nguyên."},
                ],
                "evidence": ["mỗi request chứa đủ thông tin xác thực"],
                "strengths": ["Nắm chắc kiến thức nền tảng và thuật ngữ kỹ thuật."],
                "improvements": ["Nêu thêm cách phòng chống rò rỉ tài nguyên khi lưu lượng cao."],
                "communication_feedback": {
                    "structure_feedback": "Có mở ý, giải thích và ví dụ cụ thể.",
                    "coherence_feedback": "Các ý liên kết mạch lạc.",
                    "professional_tone_feedback": "Ngôn ngữ lịch sự, chuyên nghiệp.",
                    "evidence": ["mỗi request chứa đủ thông tin xác thực"],
                },
            }

        return LLMResponse(
            content=json.dumps(payload, ensure_ascii=False),
            model=model or "mock/gpt-oss-120b",
            requested_model=model or "mock/gpt-oss-120b",
            provider="mock",
            latency_ms=6.2,
            parsed_json=payload,
        )


class _DeterministicMockEmbeddingService(EmbeddingService):
    """EmbeddingService giả lập ổn định theo từ khóa (0 tải model thật)."""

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
        batch = self.embed_texts([text], input_type=input_type, normalize=normalize)
        return SingleEmbeddingResult(
            vector=batch.embeddings[0],
            dimension=batch.dimension,
            input_type=input_type,
            normalized=normalize,
            normalized_text=batch.normalized_texts[0],
            meta=batch.meta,
        )

    def embed_texts(
        self,
        texts: Sequence[str],
        *,
        input_type: str = "passage",
        normalize: bool = True,
    ) -> BatchEmbeddingResult:
        vectors: list[list[float]] = []
        for text in texts:
            lower = text.lower()
            v = np.array(
                [
                    1.0 if ("rest" in lower or "api" in lower or "spring" in lower) else 0.2,
                    1.0 if ("sql" in lower or "mysql" in lower or "index" in lower) else 0.2,
                    1.0 if ("docker" in lower or "pool" in lower or "hikari" in lower) else 0.2,
                    0.5,
                ],
                dtype=np.float32,
            )
            if normalize:
                norm = float(np.linalg.norm(v))
                if norm > 0:
                    v = v / norm
            vectors.append([round(float(x), 6) for x in v])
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


class _MockE2EASRAdapter(BaseASRAdapter):
    """ASR Adapter giả lập trả transcript tiếng Việt kèm từ đệm và segments."""

    def __init__(self, transcript: str) -> None:
        self._transcript = transcript

    @property
    def model_name(self) -> str:
        return "mock/vinai/PhoWhisper-small"

    def transcribe(
        self,
        waveform: np.ndarray,
        sample_rate: int = 16000,
        *,
        language: str | None = None,
    ) -> ASRResult:
        return ASRResult(
            transcript=self._transcript,
            normalized_transcript=normalize_transcript(self._transcript),
            segments=[
                ASRSegment(text=self._transcript, start_sec=0.0, end_sec=2.0),
            ],
            language=language or "vi",
            model_version=self.model_name,
            device="cpu",
            fp16_used=False,
            warnings=[],
        )


class TestEndToEndFlows(unittest.TestCase):
    """Kiểm thử E2E trọn luồng STANDARD, CUSTOM (`DEC-008`), bảo mật log và dọn tệp tạm."""

    INTERNAL_KEY = "super-secret-internal-key-e2e"
    LLM_KEY = "sk-super-secret-llm-key-e2e"

    def _create_test_app(self, tmp_dir: str, transcript: str):
        settings = Settings(
            app_env="testing",
            internal_api_key=self.INTERNAL_KEY,
            llm_api_key=self.LLM_KEY,
            embedding_cache_dir=tmp_dir,
        )
        app = create_app(settings=settings)
        mock_llm = _UnifiedMockLLMClient()
        mock_emb = _DeterministicMockEmbeddingService()
        mock_asr = _MockE2EASRAdapter(transcript=transcript)

        app.dependency_overrides[get_settings] = lambda: settings
        app.dependency_overrides[get_llm_client] = lambda: mock_llm
        app.dependency_overrides[get_embedding_service] = lambda: mock_emb
        app.dependency_overrides[get_asr_adapter] = lambda: mock_asr
        return app, mock_llm

    def test_e2e_standard_flow_full_chain_and_safe_logging(self) -> None:
        """Luồng STANDARD: CV Parse -> Personalization -> Selector (chặn chưa APPROVED) -> Audio Process -> Evaluate -> Report Insights."""
        headers = {
            "X-Internal-Api-Key": self.INTERNAL_KEY,
            "X-Correlation-Id": "corr-e2e-standard-001",
        }
        secret_email = "ungvien.nhaycam@example.com"
        secret_phone = "0912345678"
        transcript = (
            "Ờm RESTful API hoạt động theo nguyên tắc stateless, mỗi request chứa đủ thông tin xác thực "
            "và sử dụng đúng các phương thức GET, POST, PUT, DELETE cho từng tài nguyên."
        )

        cv_docx_bytes = _build_sample_docx(
            [
                "TRAN VAN TEST",
                f"Email: {secret_email}",
                f"Phone: {secret_phone}",
                "Ky nang: Java, Spring Boot, REST API, MySQL, Docker.",
                "Du an: Smart Interview System - Xay dung REST API voi Spring Boot va toi uu MySQL.",
            ],
            [("Backend", "Java, Spring Boot, MySQL")],
        )
        wav_bytes = build_sine_wav_bytes(duration_sec=1.5, sample_rate=16000)

        with tempfile.TemporaryDirectory() as tmp_dir:
            app, mock_llm = self._create_test_app(tmp_dir, transcript=transcript)
            with self.assertLogs("app", level=logging.INFO) as log_cm:
                with TestClient(app) as client:
                    # 1. CV Parse
                    r_parse = client.post(
                        "/api/v1/cv/parse",
                        headers=headers,
                        files={
                            "file": (
                                "cv_backend.docx",
                                cv_docx_bytes,
                                "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                            )
                        },
                    )
                    self.assertEqual(r_parse.status_code, 200)
                    parsed_data = r_parse.json()["data"]
                    self.assertGreaterEqual(parsed_data["extraction_stats"]["pii_masked_count"], 2)
                    # Đảm bảo email/SĐT đã bị mask trước khi gửi LLM
                    self.assertNotIn(secret_email, mock_llm.call_history[0]["user"])
                    self.assertNotIn(secret_phone, mock_llm.call_history[0]["user"])

                    # 2. CV Personalization
                    r_pers = client.post(
                        "/api/v1/cv/personalization",
                        headers=headers,
                        json={
                            "parsed_cv": parsed_data["parsed_cv"],
                            "position_id": "BACKEND_DEVELOPER",
                            "target_level": "JUNIOR",
                            "jd_text": "Tuyen Backend Developer Java Spring Boot, REST API, MySQL.",
                        },
                    )
                    self.assertEqual(r_pers.status_code, 200)
                    pers_data = r_pers.json()["data"]

                    # 3. Question Selector — chứa cả câu APPROVED lẫn DRAFT/PENDING_REVIEW/REJECTED
                    candidates = [
                        {
                            "question_id": "Q-APP-1",
                            "question_text": "Hãy giải thích nguyên tắc Stateless và HTTP Methods trong RESTful API.",
                            "field_ids": ["SOFTWARE_ENGINEERING"],
                            "position_ids": ["BACKEND_DEVELOPER"],
                            "topic_ids": ["REST_API"],
                            "question_type": "TECHNICAL",
                            "difficulty": "EASY",
                            "applicable_levels": ["JUNIOR"],
                            "cognitive_level": "UNDERSTAND",
                            "review_status": "APPROVED",
                            "core_concepts": ["Stateless", "HTTP Methods"],
                            "expected_keywords": ["REST", "Stateless", "GET", "POST"],
                        },
                        {
                            "question_id": "Q-APP-2",
                            "question_text": "Index trong MySQL hoạt động như thế nào và khi nào nên dùng composite index?",
                            "field_ids": ["SOFTWARE_ENGINEERING"],
                            "position_ids": ["BACKEND_DEVELOPER"],
                            "topic_ids": ["DATABASE_SQL"],
                            "question_type": "TECHNICAL",
                            "difficulty": "MEDIUM",
                            "applicable_levels": ["JUNIOR"],
                            "cognitive_level": "APPLY",
                            "review_status": "APPROVED",
                            "core_concepts": ["B-Tree Index", "Composite Index"],
                            "expected_keywords": ["MySQL", "Index", "B-Tree"],
                        },
                        {
                            "question_id": "Q-PENDING-BLOCK",
                            "question_text": "Câu hỏi PENDING_REVIEW tuyệt đối không được chọn.",
                            "field_ids": ["SOFTWARE_ENGINEERING"],
                            "position_ids": ["BACKEND_DEVELOPER"],
                            "topic_ids": ["REST_API"],
                            "question_type": "TECHNICAL",
                            "difficulty": "EASY",
                            "applicable_levels": ["JUNIOR"],
                            "cognitive_level": "REMEMBER",
                            "review_status": "PENDING_REVIEW",
                        },
                        {
                            "question_id": "Q-DRAFT-BLOCK",
                            "question_text": "Câu hỏi DRAFT tuyệt đối không được chọn.",
                            "field_ids": ["SOFTWARE_ENGINEERING"],
                            "position_ids": ["BACKEND_DEVELOPER"],
                            "topic_ids": ["DATABASE_SQL"],
                            "question_type": "TECHNICAL",
                            "difficulty": "EASY",
                            "applicable_levels": ["JUNIOR"],
                            "cognitive_level": "REMEMBER",
                            "review_status": "DRAFT",
                        },
                        {
                            "question_id": "Q-REJECTED-BLOCK",
                            "question_text": "Câu hỏi REJECTED tuyệt đối không được chọn.",
                            "field_ids": ["SOFTWARE_ENGINEERING"],
                            "position_ids": ["BACKEND_DEVELOPER"],
                            "topic_ids": ["REST_API"],
                            "question_type": "TECHNICAL",
                            "difficulty": "EASY",
                            "applicable_levels": ["JUNIOR"],
                            "cognitive_level": "REMEMBER",
                            "review_status": "REJECTED",
                        },
                    ]
                    r_sel = client.post(
                        "/api/v1/questions/score-candidates",
                        headers=headers,
                        json={
                            "position_id": "BACKEND_DEVELOPER",
                            "target_level": "JUNIOR",
                            "target_count": 2,
                            "topic_distribution": {"REST_API": 0.5, "DATABASE_SQL": 0.5},
                            "cv_skills": pers_data["cv_skills"],
                            "cv_summary": pers_data["cv_summary"],
                            "focus_keywords": pers_data["focus_keywords"],
                            "candidates": candidates,
                        },
                    )
                    self.assertEqual(r_sel.status_code, 200)
                    sel_data = r_sel.json()["data"]
                    selected_ids = [q["question_id"] for q in sel_data["selected_questions"]]
                    self.assertEqual(set(selected_ids), {"Q-APP-1", "Q-APP-2"})
                    self.assertNotIn("Q-PENDING-BLOCK", selected_ids)
                    self.assertNotIn("Q-DRAFT-BLOCK", selected_ids)
                    self.assertNotIn("Q-REJECTED-BLOCK", selected_ids)

                    # 4. Audio Process
                    r_audio = client.post(
                        "/api/v1/audio/process",
                        headers=headers,
                        files={"file": ("answer_q1.wav", wav_bytes, "audio/wav")},
                    )
                    self.assertEqual(r_audio.status_code, 200)
                    audio_data = r_audio.json()["data"]
                    self.assertEqual(audio_data["transcript"], transcript)

                    # 5. Answer Evaluation (truyền thẳng output audio_data vào audio_metrics)
                    r_eval = client.post(
                        "/api/v1/answers/evaluate",
                        headers=headers,
                        json={
                            "session_mode": "STANDARD",
                            "question_id": "Q-APP-1",
                            "question_text": "Hãy giải thích nguyên tắc Stateless và HTTP Methods trong RESTful API.",
                            "question_type": "TECHNICAL",
                            "target_level": "JUNIOR",
                            "core_concepts": ["Stateless", "HTTP Methods"],
                            "transcript": audio_data["transcript"],
                            "audio_metrics": audio_data,
                        },
                    )
                    self.assertEqual(r_eval.status_code, 200)
                    eval_data = r_eval.json()["data"]
                    self.assertEqual(eval_data["session_mode"], "STANDARD")
                    self.assertEqual(eval_data["question_id"], "Q-APP-1")
                    self.assertTrue(eval_data["delivery_metrics"]["available"])
                    self.assertIsNotNone(eval_data["delivery_metrics"]["wpm"])
                    self.assertNotIn("personality_label", eval_data["communication_feedback"])
                    expected_score = eval_data["content_evaluation"]["final_score"]
                    self.assertGreater(expected_score, 0.0)

                    # 6. Report Insights — kiểm chứng Python giữ nguyên điểm đã chấm
                    r_report = client.post(
                        "/api/v1/reports/insights",
                        headers=headers,
                        json={
                            "session_mode": "STANDARD",
                            "position": "BACKEND_DEVELOPER",
                            "target_level": "JUNIOR",
                            "evaluated_answers": [
                                {
                                    "question_id": "Q-APP-1",
                                    "question_text": "Hãy giải thích nguyên tắc Stateless và HTTP Methods trong RESTful API.",
                                    "question_type": "TECHNICAL",
                                    "topic": "REST_API",
                                    "is_follow_up": False,
                                    "gate_decision": eval_data["gate_decision"],
                                    "content_evaluation": eval_data["content_evaluation"],
                                    "delivery_metrics": eval_data["delivery_metrics"],
                                    "communication_feedback": eval_data["communication_feedback"],
                                }
                            ],
                        },
                    )
                    self.assertEqual(r_report.status_code, 200)
                    report_data = r_report.json()["data"]
                    self.assertAlmostEqual(
                        report_data["main_question_average_score"],
                        expected_score,
                        places=2,
                    )

            # Kiểm chứng bảo mật log: tuyệt đối không lộ API keys, email/SĐT, hay transcript gốc
            combined_logs = "\n".join(log_cm.output)
            self.assertNotIn(self.INTERNAL_KEY, combined_logs)
            self.assertNotIn(self.LLM_KEY, combined_logs)
            self.assertNotIn(secret_email, combined_logs)
            self.assertNotIn(secret_phone, combined_logs)
            self.assertNotIn("mỗi request chứa đủ thông tin xác thực", combined_logs)

    def test_e2e_custom_flow_dec008_no_question_bank_or_index_pollution_and_temp_cleanup(self) -> None:
        """Luồng CUSTOM (DEC-008): Suggest Metadata -> Snapshot (question_id=None) -> Audio Process -> Evaluate; không ghi Question Bank/Vector Index và tự xóa tệp tạm."""
        headers = {
            "X-Internal-Api-Key": self.INTERNAL_KEY,
            "X-Correlation-Id": "corr-e2e-custom-001",
        }
        transcript = (
            "Connection Pool giúp tái sử dụng kết nối cơ sở dữ liệu qua HikariCP để giảm chi phí mở TCP mới, "
            "và cần cấu hình timeout tránh treo request khi pool đầy."
        )
        wav_bytes = build_sine_wav_bytes(duration_sec=1.2, sample_rate=16000)
        webm_bytes = transcode_wav_to_format(wav_bytes, "webm")

        raw_dir = AI_ROOT / "datasets" / "question_bank" / "raw"
        raw_snapshot_before = sorted(
            (p.name, p.stat().st_size) for p in raw_dir.glob("*.jsonl")
        )
        system_tmp = Path(tempfile.gettempdir())
        temp_dirs_before = {p.name for p in system_tmp.glob("smart_interview_audio_*")}

        with tempfile.TemporaryDirectory() as tmp_dir:
            app, _ = self._create_test_app(tmp_dir, transcript=transcript)
            with TestClient(app) as client:
                index_count_before = app.state.embedding_index.count

                # 1. Suggest Metadata (giữ nguyên trả 1 phương án chuẩn)
                r_meta = client.post(
                    "/api/v1/questions/suggest-metadata",
                    headers=headers,
                    json={
                        "question_text": "Giải thích cơ chế hoạt động của Database Connection Pool trong Spring Boot?",
                        "position": "Java Backend Developer",
                        "topic": "Database Performance",
                    },
                )
                self.assertEqual(r_meta.status_code, 200)
                meta_data = r_meta.json()["data"]
                suggested = meta_data["suggested_metadata"]
                self.assertIsInstance(suggested, dict)
                self.assertGreaterEqual(len(suggested["core_concepts"]), 1)
                self.assertGreaterEqual(len(suggested["rubric_criteria"]), 2)

                # 2. Audio Process (dùng WebM để kích hoạt đường giải mã FFmpeg qua TemporaryDirectory)
                r_audio = client.post(
                    "/api/v1/audio/process",
                    headers=headers,
                    files={"file": ("custom_answer.webm", webm_bytes, "audio/webm")},
                )
                self.assertEqual(r_audio.status_code, 200)
                audio_data = r_audio.json()["data"]

                # 3. Evaluate ở chế độ CUSTOM với snapshot question_id = None
                r_eval = client.post(
                    "/api/v1/answers/evaluate",
                    headers=headers,
                    json={
                        "session_mode": "CUSTOM",
                        "question_id": None,
                        "question_text": "Giải thích cơ chế hoạt động của Database Connection Pool trong Spring Boot?",
                        "question_type": suggested["question_type"],
                        "difficulty": suggested["difficulty"],
                        "core_concepts": suggested["core_concepts"],
                        "expected_keywords": suggested["expected_keywords"],
                        "rubric_criteria": suggested["rubric_criteria"],
                        "answer_outline": suggested["answer_outline"],
                        "transcript": audio_data["transcript"],
                        "audio_metrics": audio_data,
                    },
                )
                self.assertEqual(r_eval.status_code, 200)
                eval_data = r_eval.json()["data"]
                self.assertEqual(eval_data["session_mode"], "CUSTOM")
                self.assertIsNone(eval_data["question_id"])
                self.assertTrue(eval_data["delivery_metrics"]["available"])
                self.assertNotIn("personality_label", eval_data["communication_feedback"])

                # Kiểm chứng DEC-008: Shared Vector Index KHÔNG bị thêm câu CUSTOM
                self.assertEqual(app.state.embedding_index.count, index_count_before)

        # Kiểm chứng DEC-008: Thư mục Question Bank raw KHÔNG bị thay đổi
        raw_snapshot_after = sorted(
            (p.name, p.stat().st_size) for p in raw_dir.glob("*.jsonl")
        )
        self.assertEqual(raw_snapshot_after, raw_snapshot_before)

        # Kiểm chứng không để sót thư mục tạm audio sau khi giải mã WebM
        temp_dirs_after = {p.name for p in system_tmp.glob("smart_interview_audio_*")}
        self.assertEqual(temp_dirs_after, temp_dirs_before)


if __name__ == "__main__":
    unittest.main()
