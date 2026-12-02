"""Script benchmark pipeline CV Parser & Personalization trên bộ CV mẫu ẩn danh (Tuần 5 — Nhóm F).

Chức năng chính:
- Sinh bộ 5 CV mẫu 100% ẩn danh (3 PDF text-based + 2 DOCX có bảng) và 1 PDF scan kiểm chứng lỗi
  `CV_SCANNED_OR_UNREADABLE` tại `ai/experiments/cv_benchmark/sample_cvs/`.
- Chạy trọn quy trình `extract_cv_document` -> `CvParserPipeline` (qua `LLMClient` thật nối
  FreeLLMAPI) -> `build_personalization_data` cho từng CV.
- Đo tỷ lệ trích xuất đúng Pydantic schema, tỷ lệ chuẩn hóa kỹ năng (`skill_recall`), độ hợp lệ
  ánh xạ `taxonomy.v1.json`, số PII được mask, độ trễ từng công đoạn (`extract_ms`, `llm_parse_ms`,
  `personalize_ms`) và xuất báo cáo `cv_benchmark_results.json` + `cv_benchmark_report.md`.
"""

from __future__ import annotations

import io
import json
import sys
import time
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from docx import Document
from pypdf import PdfWriter

AI_ROOT = Path(__file__).resolve().parents[2]
if str(AI_ROOT) not in sys.path:
    sys.path.insert(0, str(AI_ROOT))

from app.core.exceptions import AppException
from app.pipelines.cv_parser import (
    CvParserPipeline,
    build_personalization_data,
    extract_cv_document,
    load_valid_taxonomy_topics,
)
from app.schemas.cv import CvPersonalizationRequest
from app.services.llm_client import get_llm_client

OUTPUT_DIR = Path(__file__).resolve().parent
SAMPLE_DIR = OUTPUT_DIR / "sample_cvs"
JSON_REPORT_PATH = OUTPUT_DIR / "cv_benchmark_results.json"
MD_REPORT_PATH = OUTPUT_DIR / "cv_benchmark_report.md"


@dataclass(frozen=True)
class SyntheticCvSpec:
    """Đặc tả một CV mẫu ẩn danh dùng cho benchmark độ chính xác và độ trễ."""

    cv_id: str
    filename: str
    file_type: str
    position_id: str
    target_level: str
    jd_text: str
    expected_canonical_skills: list[str]
    expected_pii_count: int
    lines: list[str]
    table_rows: list[tuple[str, str]]


def _make_pdf_bytes(lines: list[str]) -> bytes:
    """Tạo tệp PDF 1.4 text-based hợp lệ từ danh sách dòng văn bản."""
    ops: list[str] = ["BT", "/F1 10 Tf", "36 780 Td", "13 TL"]
    for idx, line in enumerate(lines):
        safe = line.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")
        ops.append(f"({safe}) Tj" if idx == 0 else f"T* ({safe}) Tj")
    ops.append("ET")
    stream_bytes = "\n".join(ops).encode("latin-1", errors="replace")

    objects = [
        b"1 0 obj << /Type /Catalog /Pages 2 0 R >> endobj\n",
        b"2 0 obj << /Type /Pages /Kids [3 0 R] /Count 1 >> endobj\n",
        (
            b"3 0 obj << /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] "
            b"/Resources << /Font << /F1 4 0 R >> >> /Contents 5 0 R >> endobj\n"
        ),
        b"4 0 obj << /Type /Font /Subtype /Type1 /BaseFont /Helvetica >> endobj\n",
        (
            f"5 0 obj << /Length {len(stream_bytes)} >> stream\n".encode("ascii")
            + stream_bytes
            + b"\nendstream endobj\n"
        ),
    ]
    buf = io.BytesIO()
    buf.write(b"%PDF-1.4\n")
    offsets: list[int] = [0]
    for obj in objects:
        offsets.append(buf.tell())
        buf.write(obj)
    xref_pos = buf.tell()
    buf.write(f"xref\n0 {len(objects) + 1}\n".encode("ascii"))
    buf.write(b"0000000000 65535 f \n")
    for off in offsets[1:]:
        buf.write(f"{off:010d} 00000 n \n".encode("ascii"))
    buf.write(
        f"trailer << /Size {len(objects) + 1} /Root 1 0 R >>\nstartxref\n{xref_pos}\n%%EOF\n".encode("ascii")
    )
    return buf.getvalue()


def _make_blank_scan_pdf() -> bytes:
    """Tạo tệp PDF 1 trang trống mô phỏng PDF scan không có text layer."""
    writer = PdfWriter()
    writer.add_blank_page(width=595, height=842)
    buf = io.BytesIO()
    writer.write(buf)
    return buf.getvalue()


def _make_docx_bytes(lines: list[str], table_rows: list[tuple[str, str]]) -> bytes:
    """Tạo tệp DOCX chuẩn chứa cả đoạn văn và bảng thông tin."""
    doc = Document()
    for line in lines:
        doc.add_paragraph(line)
    if table_rows:
        table = doc.add_table(rows=len(table_rows), cols=2)
        for idx, (k, v) in enumerate(table_rows):
            table.rows[idx].cells[0].text = k
            table.rows[idx].cells[1].text = v
    buf = io.BytesIO()
    doc.save(buf)
    return buf.getvalue()


def build_synthetic_cv_specs() -> list[SyntheticCvSpec]:
    """Định nghĩa 5 bộ CV IT ẩn danh (3 PDF + 2 DOCX) đại diện cho nhiều vai trò và cấp độ."""
    return [
        SyntheticCvSpec(
            cv_id="CV01_JAVA_BACKEND_INTERN",
            filename="cv01_java_backend_intern.pdf",
            file_type="pdf",
            position_id="BACKEND_DEVELOPER",
            target_level="INTERN",
            jd_text="Tuyen Java Backend Intern biet Spring Boot, MySQL, REST API, Git, Docker.",
            expected_canonical_skills=["Java", "Spring Boot", "MySQL", "REST API", "Git"],
            expected_pii_count=2,
            lines=[
                "CANDIDATE A (ANONYMIZED) - Java Backend Intern",
                "Email: candidate.a@example.com | Phone: +84 900 111 222",
                "Education: Can Tho University - Software Engineering (2021 - 2025), GPA 3.5/4.0",
                "Skills: Java 17, SpringBoot, MySQL, RESTful API, Git, OOP",
                "Project: Library Management System - Role: Backend Developer",
                "Technologies: Java, SpringBoot, MySQL, JPA",
                "Responsibilities: Built CRUD REST APIs and JWT login for 500 books.",
            ],
            table_rows=[],
        ),
        SyntheticCvSpec(
            cv_id="CV02_BACKEND_JUNIOR_FULL",
            filename="cv02_backend_junior.docx",
            file_type="docx",
            position_id="BACKEND_DEVELOPER",
            target_level="JUNIOR",
            jd_text="Backend Junior: Python FastAPI, PostgreSQL, Redis, Docker, System Design, JWT.",
            expected_canonical_skills=["Python", "FastAPI", "PostgreSQL", "Redis", "Docker"],
            expected_pii_count=2,
            lines=[
                "CANDIDATE B (ANONYMIZED) - Backend Developer Junior",
                "Contact: candidate.b@example.org | 0900-222-333 | Ho Chi Minh City",
                "Summary: 18 months building scalable Python FastAPI microservices and PostgreSQL databases.",
            ],
            table_rows=[
                ("Education", "University of Science - Computer Science (2019 - 2023)"),
                ("Skills", "Python3, FastAPI, Postgres, Redis, Docker, Git, Kubernetes"),
                (
                    "Work Experience",
                    "Alpha Soft (01/2024 - 06/2025, 18 months) - Backend Developer. Built payment REST APIs with FastAPI, PostgreSQL, Redis.",
                ),
                (
                    "Project",
                    "Order Tracking Platform - Tech: FastAPI, Postgres, Docker. Reduced API latency by 40 percent.",
                ),
            ],
        ),
        SyntheticCvSpec(
            cv_id="CV03_FRONTEND_FRESHER",
            filename="cv03_frontend_fresher.pdf",
            file_type="pdf",
            position_id="FRONTEND_DEVELOPER",
            target_level="FRESHER",
            jd_text="Frontend Fresher: React, TypeScript, Next.js, HTML, CSS, Tailwind CSS, REST API.",
            expected_canonical_skills=["React", "TypeScript", "Next.js", "HTML", "CSS", "Tailwind CSS"],
            expected_pii_count=2,
            lines=[
                "CANDIDATE C (ANONYMIZED) - Frontend Fresher",
                "Email: candidate.c@example.net | Phone: 0900333444",
                "Education: FPT University - Software Engineering (2020 - 2024)",
                "Skills: ReactJS, TypeScript, NextJS, HTML5, CSS3, TailwindCSS, Git",
                "Project: Online Learning Portal - Role: Frontend Developer",
                "Technologies: ReactJS, NextJS, TypeScript, TailwindCSS",
                "Achievements: Improved Lighthouse performance score from 65 to 94.",
            ],
            table_rows=[],
        ),
        SyntheticCvSpec(
            cv_id="CV04_DEVOPS_JUNIOR",
            filename="cv04_devops_junior.docx",
            file_type="docx",
            position_id="DEVOPS_ENGINEER",
            target_level="JUNIOR",
            jd_text="DevOps Junior: Docker, Kubernetes, CI/CD, GitHub Actions, AWS, Linux, Terraform.",
            expected_canonical_skills=["Docker", "Kubernetes", "CI/CD", "AWS", "Linux"],
            expected_pii_count=2,
            lines=[
                "CANDIDATE D (ANONYMIZED) - DevOps Engineer",
                "Email: candidate.d@example.vn | Phone: +84 900-444-555",
            ],
            table_rows=[
                ("Education", "Bach Khoa University - Computer Engineering (2019 - 2023)"),
                ("Skills", "Docker, K8s, CI/CD, GitHub Actions, AWS, Linux, Nginx"),
                (
                    "Work Experience",
                    "CloudOps VN (07/2023 - 07/2024, 12 months) - Junior DevOps. Automated CI/CD with GitHub Actions and Docker on AWS.",
                ),
                (
                    "Project",
                    "Zero-Downtime Deploy Pipeline - Tech: Docker, K8s, GitHub Actions, AWS.",
                ),
            ],
        ),
        SyntheticCvSpec(
            cv_id="CV05_ML_ENGINEER_MIDDLE",
            filename="cv05_ml_engineer_middle.pdf",
            file_type="pdf",
            position_id="ML_ENGINEER",
            target_level="MIDDLE",
            jd_text="ML Engineer Middle: Python, PyTorch, NLP, Machine Learning, MLOps, Docker.",
            expected_canonical_skills=["Python", "PyTorch", "NLP", "Machine Learning", "MLOps"],
            expected_pii_count=2,
            lines=[
                "CANDIDATE E (ANONYMIZED) - Machine Learning Engineer",
                "Email: candidate.e@example.io | Phone: 0900555666",
                "Summary: 36 months developing Vietnamese NLP models with PyTorch and MLOps pipelines.",
                "Education: Hanoi University of Science and Technology - Data Science (2017 - 2021)",
                "Skills: Python, PyTorch, NLP, Machine Learning, Scikit-learn, MLOps, Docker",
                "Work Experience: AI Lab VN (01/2022 - 12/2024, 36 months) - ML Engineer using PyTorch and NLP.",
                "Project: Vietnamese Resume Matcher - Tech: Python, PyTorch, NLP, MLOps.",
                "Achievements: Achieved 0.91 F1-score on internal evaluation benchmark.",
            ],
            table_rows=[],
        ),
    ]


def generate_sample_files(specs: list[SyntheticCvSpec]) -> dict[str, bytes]:
    """Sinh và lưu bộ CV mẫu 100% ẩn danh xuống `sample_cvs/` để phục vụ tái lập benchmark."""
    SAMPLE_DIR.mkdir(parents=True, exist_ok=True)
    file_map: dict[str, bytes] = {}
    for spec in specs:
        content = (
            _make_pdf_bytes(spec.lines)
            if spec.file_type == "pdf"
            else _make_docx_bytes(spec.lines, spec.table_rows)
        )
        (SAMPLE_DIR / spec.filename).write_bytes(content)
        file_map[spec.cv_id] = content

    scan_bytes = _make_blank_scan_pdf()
    (SAMPLE_DIR / "cv06_scanned_blank.pdf").write_bytes(scan_bytes)
    file_map["CV06_SCANNED_BLANK"] = scan_bytes
    return file_map


def run_benchmark() -> dict[str, Any]:
    """Chạy benchmark live trên bộ 5 CV mẫu ẩn danh (+ 1 PDF scan) và xuất báo cáo JSON/Markdown."""
    specs = build_synthetic_cv_specs()
    file_map = generate_sample_files(specs)
    valid_topics, _ = load_valid_taxonomy_topics()

    llm_client = get_llm_client()
    pipeline = CvParserPipeline(llm_client)

    # 1. Kiểm chứng PDF scan bị chặn đúng 422 CV_SCANNED_OR_UNREADABLE.
    scan_rejected_correctly = False
    try:
        extract_cv_document(file_map["CV06_SCANNED_BLANK"], "cv06_scanned_blank.pdf")
    except AppException as exc:
        scan_rejected_correctly = (
            exc.status_code == 422 and exc.error_code == "CV_SCANNED_OR_UNREADABLE"
        )

    rows: list[dict[str, Any]] = []
    for spec in specs:
        content = file_map[spec.cv_id]
        t0 = time.perf_counter()
        extracted = extract_cv_document(content, spec.filename)
        extract_ms = round((time.perf_counter() - t0) * 1000.0, 2)

        t1 = time.perf_counter()
        error_msg: str | None = None
        schema_valid = False
        actual_model = "-"
        skill_recall = 0.0
        topics_valid = False
        personalize_ms = 0.0
        matched_topics_count = 0
        gaps_count = 0
        hints_count = 0
        canonical_skills: list[str] = []

        try:
            parsed_res = pipeline.parse_extracted_document(extracted)
            llm_parse_ms = round((time.perf_counter() - t1) * 1000.0, 2)
            schema_valid = True
            actual_model = parsed_res.meta.model_version
            canonical_skills = list(parsed_res.normalized_skills.canonical_skills)

            canon_lower = {s.lower() for s in canonical_skills}
            hits = sum(1 for exp in spec.expected_canonical_skills if exp.lower() in canon_lower)
            skill_recall = round(hits / len(spec.expected_canonical_skills), 4)
            topics_valid = all(tid in valid_topics for tid in parsed_res.normalized_skills.mapped_topic_ids)

            t2 = time.perf_counter()
            pers_res = build_personalization_data(
                CvPersonalizationRequest(
                    parsed_cv=parsed_res.parsed_cv,
                    normalized_skills=parsed_res.normalized_skills,
                    position_id=spec.position_id,
                    target_level=spec.target_level,  # type: ignore[arg-type]
                    jd_text=spec.jd_text,
                )
            )
            personalize_ms = round((time.perf_counter() - t2) * 1000.0, 2)
            matched_topics_count = len(pers_res.matched_topics)
            gaps_count = len(pers_res.skill_gaps)
            hints_count = len(pers_res.project_probe_hints)
        except Exception as exc:
            llm_parse_ms = round((time.perf_counter() - t1) * 1000.0, 2)
            error_msg = f"{type(exc).__name__}: {exc}"

        rows.append(
            {
                "cv_id": spec.cv_id,
                "filename": spec.filename,
                "file_type": spec.file_type,
                "position_id": spec.position_id,
                "target_level": spec.target_level,
                "schema_valid": schema_valid,
                "actual_model": actual_model,
                "pii_masked_count": extracted.pii_masked_count,
                "pii_mask_ok": extracted.pii_masked_count >= spec.expected_pii_count,
                "skill_recall": skill_recall,
                "topics_valid": topics_valid,
                "extract_ms": extract_ms,
                "llm_parse_ms": llm_parse_ms,
                "personalize_ms": personalize_ms,
                "total_ms": round(extract_ms + llm_parse_ms + personalize_ms, 2),
                "matched_topics_count": matched_topics_count,
                "skill_gaps_count": gaps_count,
                "project_hints_count": hints_count,
                "canonical_skills": canonical_skills,
                "error": error_msg,
            }
        )

    valid_rows = [r for r in rows if r["schema_valid"]]
    schema_pass_rate = round(len(valid_rows) / len(rows), 4) if rows else 0.0
    avg_skill_recall = (
        round(sum(r["skill_recall"] for r in valid_rows) / len(valid_rows), 4) if valid_rows else 0.0
    )
    avg_extract_ms = round(sum(r["extract_ms"] for r in rows) / len(rows), 2) if rows else 0.0
    avg_llm_ms = (
        round(sum(r["llm_parse_ms"] for r in valid_rows) / len(valid_rows), 2) if valid_rows else 0.0
    )
    avg_pers_ms = (
        round(sum(r["personalize_ms"] for r in valid_rows) / len(valid_rows), 2) if valid_rows else 0.0
    )

    summary: dict[str, Any] = {
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "total_sample_cvs": len(rows),
        "scan_pdf_rejected_422": scan_rejected_correctly,
        "schema_pass_count": len(valid_rows),
        "schema_pass_rate": schema_pass_rate,
        "avg_skill_recall": avg_skill_recall,
        "avg_extract_ms": avg_extract_ms,
        "avg_llm_parse_ms": avg_llm_ms,
        "avg_personalize_ms": avg_pers_ms,
        "results": rows,
    }

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    JSON_REPORT_PATH.write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    MD_REPORT_PATH.write_text(_render_markdown_report(summary), encoding="utf-8")
    return summary


def _render_markdown_report(summary: dict[str, Any]) -> str:
    """Biên soạn báo cáo Markdown trực quan kết quả benchmark CV Parser & Personalization."""
    lines: list[str] = [
        "# Báo cáo Benchmark CV Parser & Personalization (Tuần 5 — Nhóm F)",
        "",
        f"- **Thời điểm chạy (UTC):** `{summary['generated_at_utc']}`",
        f"- **Bộ CV mẫu ẩn danh:** `{summary['total_sample_cvs']}` tệp (3 PDF text-based + 2 DOCX có bảng) + 1 PDF scan kiểm chứng lỗi",
        f"- **Chặn PDF scan (`422 CV_SCANNED_OR_UNREADABLE`):** `{'PASS' if summary['scan_pdf_rejected_422'] else 'FAIL'}`",
        f"- **Tỷ lệ trích xuất đúng Pydantic Schema:** **{summary['schema_pass_count']}/{summary['total_sample_cvs']} ({summary['schema_pass_rate'] * 100:.1f}%)**",
        f"- **Skill Recall trung bình (so với kỹ năng chuẩn):** **{summary['avg_skill_recall'] * 100:.1f}%**",
        f"- **Độ trễ trung bình:** Extract `{summary['avg_extract_ms']} ms` | LLM Parse `{summary['avg_llm_parse_ms']} ms` | Personalization `{summary['avg_personalize_ms']} ms`",
        "",
        "---",
        "",
        "## Bảng kết quả chi tiết từng CV mẫu ẩn danh",
        "",
        "| Mã CV | Định dạng | Vị trí / Cấp độ | Model thực tế | Schema OK | PII Masked | Skill Recall | Extract (ms) | LLM Parse (ms) | Personalize (ms) | Topics / Gaps / Hints |",
        "|---|---|---|---|---|---:|---:|---:|---:|---:|---|",
    ]
    for r in summary["results"]:
        ok_str = "PASS" if r["schema_valid"] else f"FAIL ({r['error']})"
        lines.append(
            f"| `{r['cv_id']}` | `{r['file_type']}` | `{r['position_id']}` / `{r['target_level']}` | "
            f"`{r['actual_model']}` | {ok_str} | {r['pii_masked_count']} | {r['skill_recall'] * 100:.0f}% | "
            f"{r['extract_ms']:.2f} | {r['llm_parse_ms']:.2f} | {r['personalize_ms']:.2f} | "
            f"{r['matched_topics_count']} / {r['skill_gaps_count']} / {r['project_hints_count']} |"
        )
    lines.append("")
    return "\n".join(lines)


if __name__ == "__main__":
    summary = run_benchmark()
    print("=== BENCHMARK CV PARSER & PERSONALIZATION HOÀN TẤT ===")
    print(
        f"Schema Pass: {summary['schema_pass_count']}/{summary['total_sample_cvs']} "
        f"({summary['schema_pass_rate'] * 100:.1f}%) | "
        f"Avg Skill Recall: {summary['avg_skill_recall'] * 100:.1f}% | "
        f"Scan PDF Rejected: {summary['scan_pdf_rejected_422']}"
    )
    print(
        f"Latency TB -> Extract: {summary['avg_extract_ms']} ms | "
        f"LLM Parse: {summary['avg_llm_parse_ms']} ms | "
        f"Personalize: {summary['avg_personalize_ms']} ms"
    )
    print("JSON report:", JSON_REPORT_PATH)
    print("MD report:  ", MD_REPORT_PATH)
