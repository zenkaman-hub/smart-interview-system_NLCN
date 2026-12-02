# TÀI LIỆU BÀN GIAO NGỮ CẢNH DỰ ÁN (HANDOVER FOR AI AGENT)

> **Hướng dẫn cho Agent ở Session mới:**  
> Hãy đọc kỹ tài liệu này trước khi bắt đầu hỗ trợ người dùng. Tài liệu này tóm tắt toàn bộ đặc tả hệ thống, kiến trúc, quy tắc hướng dẫn (Mentor mode), và lộ trình các bước tiếp theo.

---

## 1. NGUYÊN TẮC HƯỚNG DẪN (BẮT BUỘC TUÂN THỦ)

1. **Người dùng vừa làm dự án vừa học Spring Boot** và muốn hiểu 100% những gì mình viết.
2. **Agent đóng vai trò Mentor**:
   - **KHÔNG** tự ý viết sẵn toàn bộ code hàng loạt vào project trừ khi người dùng yêu cầu rõ ràng.
   - Giải thích bản chất từng thành phần (tại sao cần class này, annotation này làm gì, luồng đi như thế nào), đưa ra hướng dẫn từng bước nhỏ và khung code mẫu để **người dùng tự gõ code**.
   - Kiểm tra code người dùng vừa viết, giải thích lỗi nếu có, rồi mới qua bước tiếp theo.
3. **Phương pháp tiếp cận**: Xây dựng theo **Nhóm chức năng (Vertical Slice / Feature-based)** đi từ dưới lên (`Entity -> Repository -> DTO -> Service -> Controller`) cho từng phân hệ từ dễ đến khó.

---

## 2. TỔNG QUAN HỆ THỐNG: SMART INTERVIEW

- **Thư mục làm việc chính**: `d:\smart-interview-system_NLCN`
- **Tên đề tài**: Xây dựng hệ thống luyện phỏng vấn thông minh dựa trên tương tác giọng nói và chấm điểm tự động (lĩnh vực CNTT).
- **Kiến trúc tổng thể (Modular Monolith + AI Service)**:
  - **Frontend**: Next.js (Dashboard, CV, Setup, Interview Room, Report, History, Progress, Admin).
  - **Core Backend**: Java Spring Boot (REST API, JWT, phân quyền, validation, transaction, Question Selector orchestration, lưu dữ liệu nghiệp vụ vào MySQL).
  - **AI Backend**: Python FastAPI (CV parsing bằng PyMuPDF/pypdf + LLM, ASR bằng `vinai/PhoWhisper-small`, Audio features bằng `librosa`, Embedding bằng `multilingual-e5-base` / `BGE-M3`, Metadata Suggestion & LLM rubric evaluation & personalized questions qua `LLMClient` Adapter — mặc định `FreeLLMAPI` Gateway, hỗ trợ đổi sang Gemini/OpenRouter theo `DEC-006`).
  - **Database**: MySQL 8.x (`smart_interview_db`). Chỉ Spring Boot mới ghi trực tiếp vào MySQL.
  - **Storage**: Local folder khi dev (`storage/cvs`, `storage/audios`).

---

## 3. TRẠNG THÁI HIỆN TẠI (ĐÃ LÀM ĐẾN ĐÂU?)

1. **Đã chốt kiến trúc & cấu trúc thư mục**:
   - Đã khởi tạo project Spring Boot qua Spring Initializr với cấu hình:
     - **Build tool**: Maven | **Language**: Java 21 | **Spring Boot**: 4.1.2
     - **Group**: `com.interviewsystem` | **Artifact**: `backend`
     - **Package gốc**: `com.interviewsystem.backend`
     - **Configuration**: YAML (`application.yml`)
     - **Dependencies đã cài**: `Spring Web`, `Spring Data JPA`, `MySQL Driver`, `Validation`, `Lombok` *(Tạm thời chưa thêm Spring Security ở giai đoạn đầu để dễ test CRUD API; sẽ thêm ở Giai đoạn 3 khi làm module Auth)*.

2. **Cấu trúc Package mục tiêu trong `com.interviewsystem.backend`**:
   ```text
   com.interviewsystem.backend/
   ├── common/          # dto (ApiResponse, ErrorResponse), entity (BaseEntity), enums, exception (GlobalExceptionHandler), security
   ├── config/          # CorsConfig, OpenApiConfig, RestClientConfig, AsyncConfig
   ├── auth/            # Đăng ký, đăng nhập, JWT, refresh token
   ├── user/            # Hồ sơ người dùng
   ├── cv/              # Upload CV PDF, lưu metadata, gọi FastAPI parse CV
   ├── catalog/         # Field, Position, Topic, InterviewType, InterviewTopic (Position-Topic config)
   ├── question/        # Question Bank CRUD, lọc câu hỏi, duyệt câu hỏi (Admin)
   ├── interview/       # InterviewConfig, InterviewSession, SessionTopicDistribution
   ├── selector/        # Thuật toán chọn câu hỏi (Hard filter, Relevance, Novelty, Diversity, Sequential Selection)
   ├── answer/          # Upload audio, Answer, Transcript, AudioAnalysis
   ├── evaluation/      # Chấm điểm câu trả lời theo Rubric, lưu Evaluation
   ├── report/          # SessionReport, History, Progress statistics
   ├── admin/           # Quản trị, kiểm duyệt, audit
   └── aiintegration/   # FastApiClient, DTO giao tiếp nội bộ với Python service
   ```
   *(Mỗi package nghiệp vụ gồm 5 tầng: `entity`, `repository`, `dto/request`, `dto/response`, `service`, `controller`)*.

---

## 4. LƯU Ý QUAN TRỌNG VỀ DATABASE (CẦN THỐNG NHẤT KHI TỚI BƯỚC ENTITY)

Hệ thống có 17 bảng trong script SQL (`smart_interview_db` tại `database/init.sql`):
`users`, `fields`, `positions`, `topics`, `interview_topics`, `interview_types`, `interview_configs`, `cvs`, `questions`, `interview_sessions`, `session_topic_distributions`, `session_questions`, `answers`, `transcripts`, `audio_analysis`, `evaluations`, `session_reports`.

**Có 3 điểm cần lưu ý để thảo luận với người dùng khi thiết kế đến bảng `questions`, đóng góp câu hỏi và `evaluations`**:
1. **Bảng `questions`**:
   - Trong tài liệu đặc tả (Mục 4.4) đề xuất quan hệ `N-N` qua `question_positions` và `question_topics`.
   - Trong file SQL hiện tại đang thiết kế quan hệ `1-N` trực tiếp (`topic_id`, `position_id` nằm trong bảng `questions`).
2. **Bảng `evaluations`**:
   - Trong đặc tả & `DEC-003` quy định chấm nội dung theo `content_score`, `relevance_score`, `keyword_score`, `completeness_score`, `final_score`, kèm `evidence`, `model_version`, `prompt_version`, `rubric_version`; tách riêng chỉ số âm thanh (`audio_analysis`) và **không** suy luận tính cách (`personality_label`).
   - Trong file SQL hiện tại vẫn còn các cột cũ (`politeness_score`, `positivity_score`, `coherence_score`, `personality_label`).
3. **Luồng đóng góp câu hỏi cộng đồng & kiểm duyệt (`DEC-005`)**:
   - Mọi user đã đăng ký đều được gửi câu hỏi (`PENDING_REVIEW`); người đóng góp **không** được tự duyệt; người dùng phải xác nhận/chỉnh sửa từng trường metadata AI gợi ý trước khi gửi.
   - Cần lưu `contributor_id`, `suggested_metadata` (không ghi đè mất), `confirmed_metadata`, `status` (`PENDING_REVIEW`/`APPROVED`/`REJECTED`), người duyệt, ghi chú, thời gian và lịch sử kiểm duyệt. Khi duyệt `APPROVED`, Spring Boot đưa vào Question Bank chính thức và đồng bộ embedding index sang FastAPI.

---

## 5. LỘ TRÌNH CÔNG VIỆC CẦN LÀM TIẾP THEO (NEXT STEPS)

### 👉 BƯỚC TIẾP THEO NGAY BÂY GIỜ (Giai đoạn 0 & Giai đoạn 1):

#### Việc 1: Cấu hình kết nối MySQL & Chạy thử project (`Giai đoạn 0.1`)
1. Hướng dẫn người dùng chạy script SQL (`database/init.sql`) tạo database `smart_interview_db` trên MySQL.
2. Hướng dẫn người dùng cấu hình file `src/main/resources/application.yml` (kết nối MySQL, bật `ddl-auto: validate` hoặc `update`, `show-sql: true`).
3. Chạy thử ứng dụng Spring Boot lần đầu tiên để đảm bảo kết nối DB thành công.

#### Việc 2: Xây dựng bộ khung `common` dùng chung (`Giai đoạn 0.2`)
Hướng dẫn người dùng tự code từng file trong package `common`:
1. `BaseEntity.java` (`@MappedSuperclass` chứa `createdAt`, `updatedAt`).
2. `ApiResponse<T>.java` (Chuẩn hóa JSON trả về: `success`, `data`, `message`, `timestamp`).
3. `ErrorCode.java` & `AppException.java` & `GlobalExceptionHandler.java` (`@RestControllerAdvice` bắt lỗi tập trung và lỗi Validation `@Valid`).

#### Việc 3: Xây dựng Module đầu tiên - `catalog` (`Giai đoạn 1`)
Hướng dẫn người dùng làm quen với luồng chuẩn của Spring Boot qua nhóm bảng Danh mục (`fields`, `positions`, `topics`, `interview_topics`, `interview_types`):
1. Bắt đầu từ bảng đơn giản nhất: **`Field` (Lĩnh vực IT)**:
   - Tạo `Field.java` (Entity) $\rightarrow$ `FieldRepository.java` $\rightarrow$ `FieldRequest`/`FieldResponse` (DTO) $\rightarrow$ `FieldService.java` $\rightarrow$ `FieldController.java`.
   - Test CRUD trên Postman / Swagger.
2. Tiếp tục với **`Position`** (học cách nối `@ManyToOne` với `Field`).
3. Tiếp tục với **`Topic`**, **`InterviewType`**, và **`InterviewTopic`** (bảng cấu hình trọng số `weight`, `min_questions`, `max_questions` giữa Position và Topic).

---

## 6. CÁC GIAI ĐOẠN SAU ĐÓ (TỔNG QUAN)
- **Giai đoạn 2 (`question`)**: CRUD Question Bank, lọc câu hỏi động, luồng đóng góp & kiểm duyệt câu hỏi (`DRAFT` / `PENDING_REVIEW` -> `APPROVED` / `REJECTED` theo `DEC-002`, `DEC-005`).
- **Giai đoạn 3 (`auth`, `user`, `cv`)**: Thêm Spring Security + JWT, đăng ký/đăng nhập, upload file PDF CV.
- **Giai đoạn 4 (`interview`, `selector`)**: Tạo Interview Config & Session, viết thuật toán `QuestionSelector` (Hard filter + Relevance + Novelty + Diversity theo Sequential Selection).
- **Giai đoạn 5 (`answer`, `evaluation`, `aiintegration`)**: Upload Audio, tích hợp gọi sang Python FastAPI (PhoWhisper, Librosa, LLM Rubric Evaluation qua `LLMClient` Adapter).
- **Giai đoạn 6 (`report`)**: Tổng hợp `SessionReport`, API xem lịch sử (`History`) và biểu đồ tiến bộ (`Progress`).
