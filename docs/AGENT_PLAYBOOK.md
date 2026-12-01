# AGENT PLAYBOOK — Quy tắc làm việc cho nhiều AI Agent

> **Áp dụng cho:** Mọi AI Agent (Backend Spring Boot, AI Python A–E, Frontend Next.js, Maintainer) tham gia dự án **Smart Interview System**.

---

## 1. Quy tắc bắt buộc (Non-negotiable Rules)

1. **Đọc ngữ cảnh trước khi hành động**: Trước khi đề xuất hoặc sửa file, Agent phải đọc:
   - `docs/AGENT_PLAYBOOK.md` (tệp này)
   - `docs/ARCHITECTURE_CONTRACTS.md`
   - `docs/DECISION_LOG.md`
   - Tệp handover của phân hệ mình phụ trách trong `docs/handover/`
2. **Trình bày trước — Phê duyệt rồi mới làm**:
   - Không tự ý tạo/sửa hàng loạt file hoặc tự mở rộng phạm vi task.
   - Với mọi thay đổi thiết kế, thêm module, hoặc sửa nhiều file: **trình bày phương án + danh sách file dự kiến trước**, chỉ thực hiện sau khi người dùng phê duyệt.
3. **Không tự ý sửa Vùng khóa (Shared Contracts)**:
   - Không tự đổi tên field, enum, taxonomy, schema, bảng DB, hoặc API endpoint đã gắn trạng thái `LOCKED`.
   - Nếu cần thay đổi contract, đề xuất rõ lý do để người dùng duyệt và cập nhật đồng thời `ARCHITECTURE_CONTRACTS.md` + `DECISION_LOG.md`.
4. **Ranh giới dữ liệu & bảo mật**:
   - Chỉ Spring Boot mới ghi trực tiếp vào MySQL (`smart_interview_db`). Python AI Service không tạo database nghiệp vụ riêng thay cho Spring Boot.
   - Không hardcode API key, mật khẩu, token hoặc đường dẫn tuyệt đối của máy cá nhân vào code.
5. **Bàn giao rõ ràng cuối mỗi phiên**:
   - Tóm tắt việc đã làm, danh sách file thêm/sửa/xóa, kết quả test thực tế (không bịa kết quả test), và cập nhật tệp handover tương ứng khi được yêu cầu.

---

## 2. Ma trận phân quyền sở hữu thư mục (File Ownership Matrix)

| Vai trò Agent | Thư mục được phép sửa | Thư mục chỉ đọc (Read-only) |
|---|---|---|
| **Backend Agent (Spring Boot)** | `backend/` | `docs/`, `ai/datasets/question_bank/schemas/`, `database/` |
| **AI Agent A (Data & Taxonomy)** | `ai/datasets/question_bank/{raw,reviewed,exports}/`, `ai/scripts/` (validator/export), `ai/tests/` (liên quan) | `docs/`, `ai/datasets/question_bank/schemas/` |
| **AI Agent B (Selector & Embedding)** | `ai/app/pipelines/question_bank/`, `ai/app/pipelines/question_selector/`, `ai/experiments/{embedding,selector}_benchmark/` | `docs/`, `ai/datasets/question_bank/schemas/` |
| **AI Agent C (Speech & Audio)** | `ai/app/pipelines/asr/`, `ai/app/pipelines/audio_analysis/`, `ai/experiments/asr_benchmark/` | `docs/` |
| **AI Agent D (CV & Evaluation)** | `ai/app/pipelines/cv_parser/`, `ai/app/pipelines/answer_evaluation/`, `ai/app/pipelines/report_insights/`, `ai/experiments/evaluation_benchmark/` | `docs/` |
| **AI Agent E (FastAPI & Integration)** | `ai/app/main.py`, `ai/app/schemas/`, `ai/app/services/`, `ai/requirements.txt` | `docs/`, `backend/` |
| **Frontend Agent (Next.js)** | `frontend/` | `docs/`, `backend/` |
| **Vùng khóa (Shared Contracts)** | **Chỉ sửa khi người dùng phê duyệt rõ ràng:** `docs/ARCHITECTURE_CONTRACTS.md`, `docs/DECISION_LOG.md`, `ai/datasets/question_bank/schemas/*`, `database/init.sql` | Tất cả Agent khác |

---

## 3. Quy trình thực hiện một Task chuẩn

1. **Đọc tài liệu**: Kiểm tra playbook, contract, decision log và handover.
2. **Đề xuất phương án**: Nêu ngắn gọn cách làm, file sẽ tạo/sửa, các điểm cần xác nhận.
3. **Chờ người dùng phê duyệt**.
4. **Triển khai đúng phạm vi** đã được duyệt.
5. **Kiểm thử & báo cáo trung thực**: Chạy test nếu môi trường cho phép; nếu chưa chạy được (VD: thiếu runtime), nêu rõ trạng thái chưa chạy và lệnh để người dùng chạy.
6. **Cập nhật handover** (nếu đã hoàn thành mốc quan trọng).

---

## 4. Mẫu Prompt khởi động cho phiên Agent mới

Copy mẫu dưới đây khi mở phiên chat mới cho một Agent:

```text
Bạn đang đảm nhận vai trò: [VD: AI Agent A — Data & Taxonomy / Backend Agent / Frontend Agent].
Trước khi làm bất kỳ thao tác nào, hãy đọc:
1. docs/AGENT_PLAYBOOK.md
2. docs/ARCHITECTURE_CONTRACTS.md
3. docs/DECISION_LOG.md
4. docs/handover/[AI_HANDOVER.md hoặc BACKEND_HANDOVER.md]

Nhiệm vụ phiên này: [Mô tả ngắn gọn nhiệm vụ].
Yêu cầu: Trình bày phương án và danh sách file dự kiến trước, chỉ thực hiện sau khi tôi phê duyệt.
```
