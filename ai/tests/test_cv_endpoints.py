"""Integration test cho 2 endpoint `/api/v1/cv/parse` và `/api/v1/cv/personalization` (Tuần 5 — Nhóm F).

Chức năng chính:
- Kiểm thử end-to-end qua FastAPI `TestClient` (mock `LLMClient`, 0 gọi API thật, không lưu file CV):
  1. Xác thực nội bộ `X-Internal-Api-Key` (thiếu key -> 401 cho cả 2 endpoint).
  2. `POST /api/v1/cv/parse` với PDF & DOCX hợp lệ (200 OK), PDF scan (422 `CV_SCANNED_OR_UNREADABLE`),
     file sai định dạng (422 `UNSUPPORTED_CV_FORMAT`).
  3. `POST /api/v1/cv/personalization` (200 OK) và chứng minh đầu ra truyền thẳng vào
     `QuestionSelectionRequest` hợp lệ 100% (tổng `suggested_topic_distribution == 1.0`, `skill_gaps`,
     `topics_to_verify`, `project_probe_hints`).
  4. Kiểm tra tài liệu OpenAPI/Swagger (`/openapi.json`) đã công bố đầy đủ cả 2 route.
"""

from __future__ import annotations

import json
import tempfile
import unittest
from collections.abc import Sequence
from pathlib import Path

from fastapi.testclient import TestClient

from app.core.config import Settings, get_settings
from app.main import create_app
from app.schemas.selector import QuestionSelectionRequest
from app.services.llm_client import BaseLLMClient, LLMResponse, get_llm_client
from tests.test_cv_parser import _build_blank_pdf, _build_minimal_text_pdf, _build_sample_docx


class _MockCvApiLLMClient(BaseLLMClient):
    """LLMClient giả lập trả về JSON CV chuẩn hóa cho integration test FastAPI."""

    def __init__(self) -> None:
        """Khởi tạo bộ đếm và lưu lịch sử prompt để kiểm chứng PII masking."""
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
        """Ủy quyền sang `chat_json`."""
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
        """Trả về JSON CV có cấu trúc hợp lệ và ghi lại prompt đã nhận."""
        self.calls.append({"messages": [dict(m) for m in messages], "model": model})
        payload = {
            "contact": {
                "full_name": "NGUYEN ANON",
                "email": "[EMAIL_REDACTED]",
                "phone": "[PHONE_REDACTED]",
                "location": "Can Tho",
                "links": ["https://github.com/anon-dev"],
            },
            "summary": "Backend Developer voi kinh nghiem Spring Boot va PostgreSQL.",
            "education": [
                {
                    "school": "Can Tho University",
                    "degree": "Ky su",
                    "major": "Software Engineering",
                    "start_date": "2021",
                    "end_date": "2025",
                    "gpa": "3.6/4.0",
                }
            ],
            "skills": ["RESTful API", "Docker", "Kubernetes"],
            "programming_languages_and_tech": ["Java 21", "SpringBoot", "Postgres"],
            "work_experience": [
                {
                    "company": "Demo Tech",
                    "role": "Backend Intern",
                    "start_date": "06/2024",
                    "end_date": "12/2024",
                    "duration_months": 6,
                    "responsibilities": ["Phat trien REST API bang Spring Boot"],
                    "technologies": ["SpringBoot", "Postgres"],
                    "achievements": ["Giam 30% thoi gian truy van SQL"],
                }
            ],
            "projects": [
                {
                    "name": "Smart Interview System",
                    "role": "Backend Lead",
                    "technologies": ["SpringBoot", "Postgres", "Docker"],
                    "responsibilities": ["Thiet ke CSDL va REST API"],
                    "achievements": ["Ho tro 255 cau hoi phong van"],
                    "description": "He thong luyen phong van IT tich hop AI",
                }
            ],
            "certifications": ["AWS Cloud Practitioner"],
            "total_experience_months": 6,
        }
        return LLMResponse(
            content=json.dumps(payload, ensure_ascii=False),
            model=model or "mock/gpt-oss-120b",
            requested_model=model or "mock/gpt-oss-120b",
            provider="mock",
            latency_ms=15.0,
            parsed_json=payload,
        )


class TestCvEndpoints(unittest.TestCase):
    """Bộ integration test cho 2 endpoint CV Parser & Personalization."""

    def setUp(self) -> None:
        """Khởi tạo FastAPI app riêng biệt với mock `LLMClient` và `Settings` test."""
        self._tmp_dir = tempfile.TemporaryDirectory()
        self.api_key = "test-cv-internal-key"
        settings = Settings(
            app_env="testing",
            internal_api_key=self.api_key,
            embedding_cache_dir=str(Path(self._tmp_dir.name) / "embeddings"),
        )
        self.app = create_app(settings=settings)
        self.mock_llm = _MockCvApiLLMClient()
        self.app.dependency_overrides[get_settings] = lambda: settings
        self.app.dependency_overrides[get_llm_client] = lambda: self.mock_llm
        self.headers = {
            "X-Internal-Api-Key": self.api_key,
            "X-Correlation-Id": "corr-cv-001",
        }

    def tearDown(self) -> None:
        """Dọn dẹp dependency overrides và thư mục tạm."""
        self.app.dependency_overrides.clear()
        self._tmp_dir.cleanup()

    def test_cv_endpoints_require_internal_api_key(self) -> None:
        """Kiểm tra cả 2 endpoint `/api/v1/cv/parse` và `/personalization` đều chặn 401 khi thiếu API key."""
        pdf_bytes = _build_minimal_text_pdf(["Simple CV content for auth check only."])
        with TestClient(self.app) as client:
            r1 = client.post(
                "/api/v1/cv/parse",
                files={"file": ("cv.pdf", pdf_bytes, "application/pdf")},
            )
            r2 = client.post("/api/v1/cv/personalization", json={})
        self.assertEqual(r1.status_code, 401)
        self.assertEqual(r2.status_code, 401)

    def test_parse_cv_pdf_docx_and_error_cases(self) -> None:
        """Kiểm tra `POST /api/v1/cv/parse` với PDF, DOCX, PDF scan (422) và file sai định dạng (422)."""
        pdf_bytes = _build_minimal_text_pdf(
            [
                "NGUYEN ANON - Backend Developer",
                "Email: anon@demo.vn | Phone: 0912345678",
                "Skills: Java 21, SpringBoot, Postgres, Docker, Kubernetes, RESTful API",
                "Project: Smart Interview System using SpringBoot, Postgres, Docker.",
            ]
        )
        docx_bytes = _build_sample_docx(
            paragraphs=[
                "NGUYEN ANON - Backend Developer",
                "Email: anon@demo.vn | Phone: 0912345678",
            ],
            table_rows=[
                ("Ky nang", "Java 21, SpringBoot, Postgres, Docker, Kubernetes"),
                ("Du an", "Smart Interview System - Backend Lead"),
            ],
        )
        blank_pdf = _build_blank_pdf()

        with TestClient(self.app) as client:
            # 1. PDF hợp lệ -> 200 OK
            resp_pdf = client.post(
                "/api/v1/cv/parse",
                files={"file": ("cv_anon.pdf", pdf_bytes, "application/pdf")},
                headers=self.headers,
            )
            self.assertEqual(resp_pdf.status_code, 200)
            body_pdf = resp_pdf.json()
            self.assertTrue(body_pdf["success"])
            self.assertEqual(body_pdf["correlation_id"], "corr-cv-001")
            data_pdf = body_pdf["data"]
            self.assertEqual(data_pdf["extraction_stats"]["file_type"], "pdf")
            self.assertEqual(data_pdf["parsed_cv"]["contact"]["email"], "anon@demo.vn")
            self.assertIn("Spring Boot", data_pdf["normalized_skills"]["explicit_skills"])
            self.assertEqual(data_pdf["meta"]["model_version"], "mock/gpt-oss-120b")

            # Đảm bảo prompt gửi LLM không chứa email/SĐT thật.
            last_user_prompt = self.mock_llm.calls[-1]["messages"][1]["content"]
            self.assertNotIn("anon@demo.vn", last_user_prompt)
            self.assertNotIn("0912345678", last_user_prompt)

            # 2. DOCX hợp lệ -> 200 OK
            resp_docx = client.post(
                "/api/v1/cv/parse",
                files={
                    "file": (
                        "cv_anon.docx",
                        docx_bytes,
                        "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                    )
                },
                headers=self.headers,
            )
            self.assertEqual(resp_docx.status_code, 200)
            self.assertEqual(resp_docx.json()["data"]["extraction_stats"]["file_type"], "docx")

            # 3. PDF scan -> 422 CV_SCANNED_OR_UNREADABLE
            resp_scan = client.post(
                "/api/v1/cv/parse",
                files={"file": ("scan.pdf", blank_pdf, "application/pdf")},
                headers=self.headers,
            )
            self.assertEqual(resp_scan.status_code, 422)
            self.assertEqual(resp_scan.json()["error_code"], "CV_SCANNED_OR_UNREADABLE")

            # 4. File sai định dạng (.txt) -> 422 UNSUPPORTED_CV_FORMAT
            resp_txt = client.post(
                "/api/v1/cv/parse",
                files={"file": ("cv.txt", b"plain text cv content", "text/plain")},
                headers=self.headers,
            )
            self.assertEqual(resp_txt.status_code, 422)
            self.assertEqual(resp_txt.json()["error_code"], "UNSUPPORTED_CV_FORMAT")

    def test_personalization_output_matches_question_selector_request(self) -> None:
        """Kiểm tra `POST /api/v1/cv/personalization` trả cấu trúc tương thích 100% `QuestionSelectionRequest`."""
        pdf_bytes = _build_minimal_text_pdf(
            [
                "NGUYEN ANON - Backend Developer",
                "Email: anon@demo.vn | Phone: 0912345678",
                "Skills: Java 21, SpringBoot, Postgres, Docker, Kubernetes, RESTful API",
                "Project: Smart Interview System using SpringBoot, Postgres, Docker.",
            ]
        )

        with TestClient(self.app) as client:
            parse_resp = client.post(
                "/api/v1/cv/parse",
                files={"file": ("cv_anon.pdf", pdf_bytes, "application/pdf")},
                headers=self.headers,
            )
            parsed_data = parse_resp.json()["data"]

            pers_payload = {
                "parsed_cv": parsed_data["parsed_cv"],
                "normalized_skills": parsed_data["normalized_skills"],
                "position_id": "BACKEND_DEVELOPER",
                "target_level": "JUNIOR",
                "jd_text": "Tuyen Backend Developer Java Spring Boot, PostgreSQL, Redis, System Design va JWT.",
            }
            pers_resp = client.post(
                "/api/v1/cv/personalization",
                json=pers_payload,
                headers=self.headers,
            )

        self.assertEqual(pers_resp.status_code, 200)
        body = pers_resp.json()
        self.assertTrue(body["success"])
        data = body["data"]

        # Kiểm tra tổng suggested_topic_distribution = 1.0
        dist = data["suggested_topic_distribution"]
        self.assertTrue(len(dist) > 0)
        self.assertAlmostEqual(sum(dist.values()), 1.0, places=2)

        # Kiểm tra skill_gaps phát hiện Redis / AUTHENTICATION / SYSTEM_DESIGN từ JD & vị trí
        self.assertTrue(len(data["skill_gaps"]) > 0)
        # Kubernetes chỉ ghi trong explicit_skills, không có trong project_skills -> nằm trong topics_to_verify
        self.assertIn("KUBERNETES", data["topics_to_verify"])
        self.assertEqual(len(data["project_probe_hints"]), 1)
        self.assertEqual(data["project_probe_hints"][0]["project_name"], "Smart Interview System")

        # Chứng minh đầu ra truyền thẳng sang QuestionSelectionRequest hợp lệ 100%
        selector_req = QuestionSelectionRequest(
            position_id=data["position_id"],
            topic_distribution=data["suggested_topic_distribution"],
            target_level=data["target_level"],
            cv_skills=data["cv_skills"],
            cv_summary=data["cv_summary"],
            focus_keywords=data["focus_keywords"],
            target_count=5,
            candidates=[],
        )
        self.assertEqual(selector_req.position_id, "BACKEND_DEVELOPER")
        self.assertEqual(selector_req.target_level, "JUNIOR")

    def test_openapi_exposes_cv_endpoints(self) -> None:
        """Kiểm tra OpenAPI/Swagger đã công bố đầy đủ `/api/v1/cv/parse` và `/api/v1/cv/personalization`."""
        with TestClient(self.app) as client:
            resp = client.get("/openapi.json")
        self.assertEqual(resp.status_code, 200)
        paths = resp.json().get("paths", {})
        self.assertIn("/api/v1/cv/parse", paths)
        self.assertIn("post", paths["/api/v1/cv/parse"])
        self.assertIn("/api/v1/cv/personalization", paths)
        self.assertIn("post", paths["/api/v1/cv/personalization"])


if __name__ == "__main__":
    unittest.main()
