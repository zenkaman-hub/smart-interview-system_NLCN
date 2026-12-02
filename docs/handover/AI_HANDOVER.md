# AI HANDOVER — Trạng thái nhánh AI Service & IT Question Bank

> **Cập nhật lần cuối:** 2026-12-02  
> **Tài liệu kế hoạch gốc:** `docs/ai/PLAN_Smart_Interview_AI_Question_Bank.md`  
> **Luật chơi chung:** Đọc `docs/AGENT_PLAYBOOK.md`, `docs/ARCHITECTURE_CONTRACTS.md`, `docs/DECISION_LOG.md` trước khi làm việc.

---

## 1. Đã hoàn thành

### Bước 1 — Khởi tạo cấu trúc thư mục `ai/`
Đã tạo đầy đủ khung thư mục trong `ai/`.

### Bước 2 — Chốt Question Schema v1 & Taxonomy v1 (`LOCKED`)
Trong `ai/datasets/question_bank/schemas/`:
- `taxonomy.v1.json` — 8 IT `fields`, 27 `positions`, 58 `topics` (dạng dữ liệu, không hardcode trong Python).
- `question.schema.v1.json` — JSON Schema Draft 2020-12 gồm 19 trường + quy tắc kiểm duyệt theo `review_status`.
- `question.example.v1.jsonl` — 2 bản ghi mẫu.

### Chuẩn hóa tài liệu nhiều Agent
- Đã tạo `docs/AGENT_PLAYBOOK.md`, `docs/ARCHITECTURE_CONTRACTS.md`, `docs/DECISION_LOG.md`, `docs/handover/AI_HANDOVER.md`.
- Đã chuyển `BACKEND_HANDOVER.md` vào `docs/handover/BACKEND_HANDOVER.md`.

### Bước 3 — Chương trình kiểm tra dữ liệu Question Bank (100% Python chuẩn)
- `ai/app/pipelines/question_bank/validator.py` — Kiểm tra toàn bộ tiêu chí (kèm luật `FIELD_POSITION_MISMATCH` do QA bổ sung).
- `ai/scripts/validate_question_bank.py` — CLI kiểm tra 1 tệp hoặc cả thư mục `.jsonl`, xuất báo cáo JSON qua `--out`.
- `ai/tests/test_question_bank_validator.py` — Unit test (`unittest`) pass.

### Bước 4 & Task 2.1 — Bộ Question Bank MVP (255 câu, trạng thái `PENDING_REVIEW`)
Trong `ai/datasets/question_bank/raw/` (9 tệp theo chủ đề, phủ trọn 8/8 lĩnh vực IT):
- `general_it_pilot.jsonl` (16 câu) & `backend_pilot.jsonl` (24 câu) — Pilot Tuần 1.
- `topic_os_networks.jsonl` (22 câu) — Operating Systems & Computer Networks.
- `topic_oop_dsa.jsonl` (25 câu) — OOP, Programming Fundamentals & DSA.
- `topic_database_sql.jsonl` (22 câu) — Database Fundamentals, SQL, Modeling, Indexing, Transactions.
- `topic_api_web_swe_extended.jsonl` (24 câu) — API, Auth/Web Security, Frontend, Mobile, QA/Testing.
- `topic_devops_cloud.jsonl` (22 câu) — Docker, Kubernetes, CI/CD, Cloud, IaC, Monitoring, SRE.
- `topic_java_python_backend.jsonl` (14 câu) — Java/Spring Boot & Python/FastAPI chuyên sâu.
- `topic_cybersecurity.jsonl` (26 câu) — 9/9 topic Cybersecurity (SOC, IR, Pentest, Crypto, Web/Net Security).
- `topic_data_ai.jsonl` (28 câu) — 11/11 topic Data & AI (Warehouse, ETL/ELT, Stats, ML, DL, NLP, RAG, MLOps).
- `topic_it_support_network.jsonl` (25 câu) — 6/6 topic IT Support + 3 topic Network/System bổ sung (`WINDOWS_SERVER`, `ROUTING_SWITCHING`, `SERVER_ADMINISTRATION`).
- *(Cùng 7 câu khác nếu có trong `raw/`)* — Kết quả chạy `validate_question_bank.py ai/datasets/question_bank/raw/`: **255/255 hợp lệ, 0 ERROR, 0 WARNING, 0 cặp gần trùng**.

---

## 2. Đang thực hiện (Bước tiếp theo)

### 👉 Kiểm duyệt (QA + Human Review) & Export Question Bank
- Chuyển các đợt mới (Đợt 5–8) qua QA Review, sau đó người dùng duyệt đổi `review_status` từ `PENDING_REVIEW` → `APPROVED` và lưu sang `ai/datasets/question_bank/reviewed/`.
- Viết **script export JSONL/CSV/SQL** trong `ai/scripts/` để sẵn sàng import sang MySQL khi Spring Boot hoàn thiện bảng `questions`.

### 👉 Tuần 3 — FastAPI Skeleton, Embedding & Duplicate Detection ngữ nghĩa
- Khởi tạo khung FastAPI (`ai/app/main.py`, config, logging, `/internal/v1/health`).
- Tích hợp `intfloat/multilingual-e5-base` để tạo embedding và chạy báo cáo duplicate detection ngữ nghĩa trên toàn bộ 255 câu.

---

## 3. Môi trường Python
- Môi trường ảo hoạt động tại `ai/.venv/Scripts/python.exe`.
- Lệnh chạy nhanh (từ thư mục `ai/` đã kích hoạt `.venv`):
  ```powershell
  python -m unittest discover -s tests -v
  python scripts/validate_question_bank.py datasets/question_bank/raw/
  ```
