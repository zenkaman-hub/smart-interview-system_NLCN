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
- `ai/app/pipelines/question_bank/validator.py` — Kiểm tra đủ 8 tiêu chí (thiếu/thừa trường, trùng ID, sai enum, sai taxonomy, câu quá ngắn/rỗng, thiếu rubric/core_concepts theo trạng thái, cảnh báo câu gần giống).
- `ai/scripts/validate_question_bank.py` — CLI kiểm tra 1 tệp hoặc cả thư mục `.jsonl`, xuất báo cáo JSON tùy chọn qua `--out`.
- `ai/tests/test_question_bank_validator.py` — 8/8 unit test (`unittest`) pass.

### Bước 4 — Bộ dữ liệu thử nghiệm Pilot (40 câu, trạng thái `PENDING_REVIEW`)
Trong `ai/datasets/question_bank/raw/`:
- `general_it_pilot.jsonl` — 16 câu (OS, Computer Networks, Database Fundamentals, DSA, OOP, Git, Programming Fundamentals, Testing, SWE).
- `backend_pilot.jsonl` — 24 câu (REST API, Authentication, SQL/Concurrency, Architecture/DI/SOLID/Caching/Queue, System Design, Scenario, Problem Solving, Experience, Deep Dive, Behavioral).
- Kết quả chạy `validate_question_bank.py ai/datasets/question_bank/raw/`: **40/40 hợp lệ, 0 ERROR, 0 WARNING, 0 cặp gần trùng**.

---

## 2. Đang thực hiện (Bước tiếp theo)

### 👉 Review thủ công tập Pilot & Chuyển sang `reviewed/`
- Người dùng tự review nội dung 40 câu trong `ai/datasets/question_bank/raw/`, chỉnh sửa nếu cần, đổi `review_status` từ `PENDING_REVIEW` → `APPROVED` (ghi `review_notes`) rồi lưu bản duyệt sang `ai/datasets/question_bank/reviewed/`.
- Sau khi chốt pilot, chuyển sang **Tuần 2** (mở rộng Question Bank beta 150–200 câu + script export JSONL/CSV sang MySQL) hoặc **Tuần 3** (FastAPI skeleton + Embedding + Duplicate Detection ngữ nghĩa).

---

## 3. Môi trường Python
- Đã có môi trường ảo hoạt động tại `ai/.venv/Scripts/python.exe`.
- Lệnh chạy nhanh:
  ```powershell
  .\ai\.venv\Scripts\python.exe -m unittest discover -s ai/tests -v
  .\ai\.venv\Scripts\python.exe ai/scripts/validate_question_bank.py ai/datasets/question_bank/raw/
  ```
