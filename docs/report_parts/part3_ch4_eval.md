# CHƯƠNG 4. THỬ NGHIỆM VÀ ĐÁNH GIÁ TỔNG THỂ

Chương này trình bày môi trường thực nghiệm, kịch bản kiểm thử tự động và thủ công, kết quả đánh giá định lượng trên từng mô-đun trí tuệ nhân tạo (AI) cũng như mức tiêu thụ tài nguyên hệ thống. Toàn bộ số liệu được trích xuất trực tiếp từ các kịch bản kiểm thử và tệp kết quả thực nghiệm lưu vết trong mã nguồn dự án, kèm theo phân tích khách quan về các giới hạn và nguy cơ đối với tính hợp lệ của nghiên cứu.

---

## 4.1. Môi trường và kịch bản kiểm thử

### 4.1.1. Môi trường phần cứng, phần mềm và mục đích thực nghiệm

Các thực nghiệm và kiểm thử được triển khai trên máy trạm phát triển cục bộ chạy hệ điều hành Windows 64-bit, tích hợp bộ xử lý đồ họa NVIDIA GeForce RTX 2050 dung lượng VRAM 4.096 MiB (Driver 555.97, CUDA 12.5). Hệ thống phần mềm gồm ba phân hệ độc lập:

- **AI Service (Python 3.11.9):** Sử dụng FastAPI 0.165.0, Uvicorn 0.55.0, Pydantic 2.14.4, PyTorch 2.6.0+cu124, `sentence-transformers` 6.3.0, `transformers` 5.25.0, `numpy` 2.4.6 và `openai` 3.62.2 kết nối tới cổng FreeLLMAPI (`http://localhost:3001/v1`) theo chuẩn OpenAI-compatible.
- **Backend Service (Java 21):** Xây dựng trên Spring Boot 4.1.2 (Spring Web MVC, Spring Security, Spring Data JPA, JJWT 0.12.6) kết nối cơ sở dữ liệu MySQL làm nguồn dữ liệu chính.
- **Frontend Web (TypeScript 5.8.3):** Xây dựng trên Next.js 15.5.4, React 19.1.0 và Tailwind CSS 4.1.14.
- **Tập dữ liệu nền tảng:** Kho ngân hàng câu hỏi MVP gồm 255 câu hỏi tiếng Việt phủ 8 lĩnh vực CNTT, 27 vị trí công việc và 58 chủ đề (`taxonomy.v1.json`), đạt 255/255 câu hợp lệ (0 lỗi nghiêm trọng, 0 cảnh báo) qua bộ kiểm định lược đồ.

Mục đích thực nghiệm tập trung vào bốn khía cạnh: (i) xác minh tính đúng đắn của logic nghiệp vụ và hợp đồng API giữa các phân hệ; (ii) đo lường hiệu năng, độ trễ và chất lượng đầu ra của từng mô-đun AI (Embedding, phát hiện trùng lặp, gợi ý Metadata, chọn câu hỏi, phân tích CV, chấm điểm câu trả lời); (iii) đánh giá khả năng vận hành đồng thời hai mô hình cục bộ trên GPU 4 GB VRAM; và (iv) nhận diện các điểm nghẽn thực tế làm cơ sở hoàn thiện hệ thống.

### 4.1.2. Kịch bản kiểm thử tự động

Hệ thống được trang bị bộ kiểm thử đơn vị (unit test) và kiểm thử tích hợp (integration test) độc lập cho cả AI Service (`unittest`) và Backend (`JUnit`). Các ca kiểm thử của AI Service sử dụng đối tượng giả lập cho mô hình nặng và LLM để chạy lặp lại nhanh chóng, kiểm soát chặt mã trạng thái HTTP, cấu trúc JSON và tính bất biến của dữ liệu. Bảng 4.1 tổng hợp phân bố các nhóm kiểm thử tự động hiện có trong mã nguồn dự án.

**Bảng 4.1. Tổng hợp các nhóm kiểm thử tự động của AI Service và Backend**

| Phân hệ | Nhóm tệp kiểm thử | Phạm vi kiểm thử chính | Số tệp | Số ca kiểm thử |
|---|---|---|---:|---:|
| **AI Service** | `test_question_bank_validator.py`, `test_health_and_errors.py` | Kiểm định lược đồ câu hỏi v1, taxonomy v1, endpoint `/health`, `X-Internal-Api-Key`, chuẩn hóa lỗi 400/401/422/500 | 2 | 14 |
| **AI Service** | `test_embedding_adapter.py`, `test_embedding_service.py`, `test_embedding_index.py`, `test_embedding_endpoints.py`, `test_duplicate_detection.py` | Chuẩn hóa Unicode NFC, tiền tố E5 `query:`/`passage:`, chuẩn L2, cache `SHA-256`, chỉ mục vector cục bộ, phát hiện trùng lặp không tự xóa (`DEC-005`) | 5 | 28 |
| **AI Service** | `test_llm_client.py`, `test_metadata_suggestion.py` | Adapter gọi LLM Gateway, chuyển đổi fallback model, xử lý lỗi 401/404/timeout, gợi ý metadata cho `STANDARD` và `CUSTOM` (`DEC-008`) | 2 | 11 |
| **AI Service** | `test_question_selector.py`, `test_selector_endpoints.py` | Lọc trạng thái `APPROVED`, chấm điểm ứng viên đa tiêu chí, đa dạng chủ đề, API `/api/v1/questions/score-candidates` | 2 | 13 |
| **AI Service** | `test_cv_parser.py`, `test_cv_endpoints.py` | Trích xuất PDF/DOCX, chặn PDF scan trắng (`422`), ẩn danh PII, ánh xạ kỹ năng và gợi ý cá nhân hóa | 2 | 12 |
| **AI Service** | `test_audio_pipeline.py`, `test_audio_endpoints.py` | Nhận diện magic bytes (WebM/WAV/MP3/M4A), chuẩn hóa 16 kHz mono, VAD, F0/RMS/WPM, đếm từ đệm tiếng Việt, dọn tệp tạm | 2 | 17 |
| **AI Service** | `test_evaluation_pipeline.py`, `test_evaluation_endpoints.py`, `test_evaluation_report_insights.py` | Pre-check Gate (`ANSWER`/`SKIP`/`CLARIFY`), 3 rubric `DEC-007`, tách biệt 3 khối kết quả, tính điểm xác định trên Python, tổng hợp nhận xét báo cáo | 3 | 20 |
| **AI Service** | `test_e2e_flows.py` | Kiểm thử hồi quy đầu-cuối (E2E) trọn vẹn hai luồng `STANDARD` và `CUSTOM`, kiểm tra không rò rỉ khóa/PII trong log và không sót tệp tạm | 1 | 2 |
| **Backend** | `AuthServiceTest.java`, `JwtServiceTest.java`, `BackendApplicationTests.java` | Đăng ký, đăng nhập, cấp và xác thực JWT, nạp ngữ cảnh ứng dụng Spring Boot | 3 | 8 |
| **Backend** | `QuestionCommunityServiceTest.java`, `QuestionModerationServiceTest.java` | Tương tác cộng đồng (gắn sao, bình luận), đóng góp câu hỏi và quy trình kiểm duyệt (`PENDING`/`APPROVED`/`REJECTED`) | 2 | 11 |
| **Backend** | `InterviewSessionServiceTest.java`, `EvaluationScoreAggregationTest.java`, `ReportServiceTest.java` | Khởi tạo và quản lý phiên phỏng vấn, tổng hợp điểm số phiên và xuất dữ liệu báo cáo | 3 | 10 |
| **Tổng cộng** | **Toàn bộ AI Service và Backend** | **19 tệp Python (`ai/tests/`) và 8 tệp Java (`backend/src/test/`)** | **27** | **146** |

Trong tổng số 146 ca kiểm thử tự động (117 ca thuộc AI Service và 29 ca thuộc Backend), 53 ca thuộc 9 tệp đầu tiên của AI Service đã được ghi nhận đạt 53/53 (100,0%) trong báo cáo kiểm thử định kỳ giai đoạn Tuần 3; các nhóm kiểm thử mở rộng từ Tuần 4 đến Tuần 8 bao phủ tiếp các pipeline chọn câu hỏi, phân tích CV, xử lý âm thanh, chấm điểm và luồng E2E. Việc tách bạch kiểm thử đơn vị với mock giúp cô lập lỗi logic nhanh chóng trước khi thực thi benchmark với mô hình thật.

### 4.1.3. Kịch bản kiểm thử thủ công chức năng hệ thống

Bên cạnh kiểm thử tự động ở tầng dịch vụ, đề tài thiết kế bộ kịch bản kiểm thử thủ công ở tầng giao diện người dùng và nghiệp vụ liên thông Frontend–Backend–AI Service. Do hệ thống chưa tích hợp bộ kiểm thử trình duyệt tự động (như Playwright hoặc Cypress) để xuất nhật ký chạy tự động, Bảng 4.2 mô tả trung thực phạm vi các kịch bản kiểm thử chức năng đầu-cuối được thiết kế để xác minh thủ công trên giao diện web.

**Bảng 4.2. Kịch bản kiểm thử thủ công chức năng giao diện và nghiệp vụ**

| Mã kịch bản | Nhóm chức năng | Kịch bản thao tác chính | Kết quả kỳ vọng |
|---|---|---|---|
| **TC-01** | Xác thực tài khoản | Đăng ký tài khoản mới, đăng nhập với thông tin đúng/sai, truy cập trang bảo vệ khi hết phiên JWT | Cấp JWT hợp lệ khi đúng thông tin; chặn truy cập trái phép và thông báo lỗi rõ ràng |
| **TC-02** | Kho câu hỏi & cộng đồng | Tìm kiếm, lọc câu hỏi theo lĩnh vực/vị trí/độ khó; gắn sao (bookmark) và gửi bình luận trên câu hỏi `APPROVED` | Hiển thị đúng danh sách đã lọc; lưu trạng thái gắn sao và bình luận bền vững trong MySQL |
| **TC-03** | Đóng góp & kiểm duyệt | Người dùng gửi câu hỏi mới kèm gọi gợi ý Metadata và kiểm tra trùng lặp; Quản trị viên duyệt (`APPROVED`) hoặc từ chối (`REJECTED`) | Câu mới ở trạng thái chờ duyệt không lọt vào phiên `STANDARD`; khi duyệt sẽ đồng bộ chỉ mục vector |
| **TC-04** | Tải và phân tích CV | Tải lên tệp CV dạng PDF văn bản, DOCX và thử tải tệp PDF scan trắng hoặc sai định dạng | Trích xuất đúng kỹ năng/chủ đề gợi ý với PDF/DOCX hợp lệ; báo lỗi rõ ràng với PDF scan trắng |
| **TC-05** | Thiết lập phiên phỏng vấn | Tạo phiên chế độ `STANDARD` (có/không gắn CV) và chế độ `CUSTOM` (nhập câu hỏi tự do kèm gợi ý Metadata) | Phiên `STANDARD` chọn đủ câu hỏi `APPROVED` theo hồ sơ; phiên `CUSTOM` không ghi câu hỏi vào kho chung |
| **TC-06** | Ghi âm & chấm điểm 3 khối | Ghi âm câu trả lời (WebM/WAV) trên trình duyệt, gửi xử lý ASR và nhận kết quả chấm điểm theo `DEC-007` | Hiển thị tách biệt 3 khối: Nội dung (điểm số & rubric), Truyền đạt (WPM/pause/filler) và Nhận xét |
| **TC-07** | Báo cáo & lịch sử phiên | Hoàn tất phiên phỏng vấn, xem trang báo cáo tổng hợp điểm số, điểm mạnh/yếu và tra cứu lại trong lịch sử | Tổng điểm nhất quán với các câu đã trả lời; truy xuất lại đầy đủ chi tiết phiên từ lịch sử |

Các kịch bản từ TC-01 đến TC-07 bao phủ trọn vẹn vòng đời sử dụng của ứng viên và quản trị viên. Tuy nhiên, việc kiểm thử giao diện hiện dừng ở mức xác minh thủ công từng luồng nghiệp vụ nên cần bổ sung kiểm thử tự động E2E trên trình duyệt trong giai đoạn phát triển tiếp theo.

---

## 4.2. Kết quả thực nghiệm và đánh giá các mô-đun AI

### 4.2.1. Thực nghiệm Embedding (`multilingual-e5-base`) và phát hiện trùng lặp trên 255 câu hỏi

Mô hình `intfloat/multilingual-e5-base` xuất vector 768 chiều kiểu `float32`, chuẩn hóa L2 đạt chính xác `1,000000`, áp dụng tiền tố bất đối xứng `query: ` cho câu truy vấn và `passage: ` cho câu trong kho. Bảng 4.3 tổng hợp kết quả đo hiệu năng phần cứng (GPU RTX 2050 so với CPU) và chất lượng phân tách ngữ nghĩa tiếng Việt trên 8 cặp câu thử nghiệm (4 cặp cùng nghĩa diễn đạt khác và 4 cặp khác chủ đề).

**Bảng 4.3. Hiệu năng suy luận và chất lượng ngữ nghĩa của `intfloat/multilingual-e5-base` trên GPU và CPU**

| Nhóm chỉ số | Chỉ số đo | GPU (`cuda` — RTX 2050) | CPU (`cpu`) | Nhận xét so sánh |
|---|---|---:|---:|---|
| **Hiệu năng** | Thời gian nạp mô hình | 50,36 s *(gồm tải ~1,1 GB lần đầu)* | 4,95 s *(từ cache cục bộ)* | Chỉ nạp 1 lần duy nhất (lazy-load) |
| **Hiệu năng** | Độ trễ 1 câu đơn (TB 5 lần) | **16,56 ms** (min 12,90 ms) | 43,15 ms (min 41,96 ms) | GPU nhanh hơn **2,6 lần** |
| **Hiệu năng** | Thời gian xử lý batch 32 câu | **122,14 ms** | 514,13 ms | GPU nhanh hơn **4,2 lần** |
| **Hiệu năng** | Thông lượng batch 32 câu | **261,99 câu/giây** | 62,24 câu/giây | GPU cao hơn **4,2 lần** |
| **Tài nguyên** | Mức tăng RAM (RSS) | +1.116,32 MB (tổng 1,52 GB) | +1.414,81 MB (tổng 2,65 GB) | GPU tiết kiệm RAM hệ thống hơn |
| **Tài nguyên** | Đỉnh VRAM GPU | 1.094,92 MB (reserved 1.158 MB) | Không sử dụng | Chiếm ~28% trong 4 GB VRAM |
| **Ngữ nghĩa** | Cosine TB nhóm cùng nghĩa (`query:passage`, 4 cặp) | 0,8901 (0,8764 – 0,9097) | 0,8901 | Điểm tương đồng cao, ổn định |
| **Ngữ nghĩa** | Cosine TB nhóm khác chủ đề (`query:passage`, 4 cặp) | 0,7783 (0,7453 – 0,8006) | 0,7783 | Điểm nền họ E5 ở mức 0,75–0,80 |
| **Ngữ nghĩa** | Biên độ phân tách trung bình (Margin) | **+0,1118** | **+0,1118** | Tách bạch rõ giữa trùng và khác chủ đề |

Khi xây dựng chỉ mục cho toàn bộ 255 câu hỏi (`build_question_embeddings.py`), lần chạy đầu tiên mất 16,01 giây (trong đó suy luận 255 câu mất 2,01 giây, tương đương 127,2 câu/giây, tạo ma trận kích thước `255 x 768` không có giá trị `NaN`/`Inf`). Ở lần chạy thứ hai, cơ chế cache theo mã băm `SHA-256` tái sử dụng 255/255 vector (100,0%) và hoàn tất trong 0,02 giây, nhanh hơn khoảng 800 lần.

Đối với tác vụ phát hiện trùng lặp, kết quả kiểm chứng trực tiếp bằng API (`query:passage`) trên 3 kịch bản cho thấy: câu giống hệt đạt cosine `0,9423` (cảnh báo `EXACT_OR_NEAR_DUPLICATE`), câu diễn đạt lại cùng nghĩa đạt `0,8881` (cảnh báo `HIGH_SIMILARITY`), và câu chỉ trùng từ khóa khác nội dung đạt `0,8274` (không cảnh báo). Khi quét toàn bộ kho 255 câu theo chế độ nội bộ (`passage:passage`, tệp `duplicate_report_255.csv`), top 100 cặp có độ tương đồng từ `0,9031` đến `0,9457`, trong đó có 46 cặp đạt `>= 0,91`, 3 cặp đạt `>= 0,93` và 1 cặp đạt `>= 0,94` (`SEC_EXP_001` và `SUP_EXP_001` đạt `0,9457`). Đáng chú ý, cả 3 cặp cao nhất (`0,9457`; `0,9346`; `0,9331`) đều là phát hiện sai (false positive) do dùng chung khuôn mẫu câu hỏi hành vi/kinh nghiệm (*"Hãy kể về một lần/dự án..."*) nhưng thuộc các lĩnh vực khác nhau (Security, IT Support, DevOps, ML). Phát hiện này trực tiếp củng cố quyết định kiến trúc `DEC-005`: hệ thống chỉ cảnh báo kèm thông tin chủ đề cho người kiểm duyệt, tuyệt đối không tự động xóa câu hỏi, đồng thời hiệu chỉnh ngưỡng cảnh báo ở mức `>= 0,86` (`query:passage`) và `>= 0,91` (`passage:passage`).

### 4.2.2. So sánh hiệu năng 8 mô hình LLM cho tác vụ gợi ý Metadata

Để lựa chọn mô hình mặc định và chuỗi dự phòng trên cổng FreeLLMAPI (`DEC-006`), đề tài thực nghiệm so sánh 8 mô hình LLM trên cùng 10 câu hỏi CNTT tiếng Việt (`T01`–`T10`, phủ các mảng Hệ điều hành, API, SQL, Bảo mật, Docker/CI-CD, ML, JavaScript, System Design, Behavioral và Mạng). Toàn bộ mô hình dùng chung một system prompt sinh từ `question.schema.v1.json`, `temperature = 0,0`, `max_tokens = 900`, `timeout = 45` giây và tắt cơ chế fallback. Kết quả định lượng được trình bày trong Bảng 4.4.

**Bảng 4.4. So sánh hiệu năng 8 mô hình LLM trên 10 câu hỏi CNTT tiếng Việt cho tác vụ gợi ý Metadata**

| Mô hình LLM | Thành công / 10 câu | JSON hợp lệ *(trên lượt OK)* | Tuân thủ Schema v1 *(trên lượt OK)* | Độ trễ TB (ms) | Độ trễ Min – Max (ms) | Token TB / câu | Tình trạng lỗi thực tế |
|---|---:|---:|---:|---:|---|---:|---|
| **`gpt-oss-120b`** | **6 / 10** | **100,0%** (6/6) | **100,0%** (6/6) | **2.204,7** | 1.748 – 2.766 | 1.223,5 | 4 lỗi `429 RateLimit` |
| **`qwen3.8-27b`** | 2 / 10 | **100,0%** (2/2) | **100,0%** (2/2) | 2.487,0 | 1.114 – 3.860 | 815,0 | 8 lỗi `429 RateLimit` |
| **`gemini-2.5-flash`** | 2 / 10 | **100,0%** (2/2) | **100,0%** (2/2) | 6.042,7 | 3.633 – 8.452 | **782,0** | 8 lỗi `429 RateLimit` |
| `gemma-4-31b-it` | 0 / 10 | N/A | N/A | Timeout (>45.000) | — | — | 1 `Timeout/500`, 9 `429` |
| `gemini-3.5-flash` | 0 / 10 | N/A | N/A | — | — | — | 10 lỗi `500 InternalServerError` |
| `gemini-3.6-flash` | 0 / 10 | N/A | N/A | — | — | — | 10 lỗi `500 InternalServerError` |
| `gemini-3.7-flash` | 0 / 10 | N/A | N/A | — | — | — | 10 lỗi `500 InternalServerError` |
| `gemini-3.8-flash` | 0 / 10 | N/A | N/A | — | — | — | 10 lỗi `429 RateLimit` |

Kết quả cho thấy ba mô hình khả dụng (`gpt-oss-120b`, `qwen3.8-27b`, `gemini-2.5-flash`) đều đạt 100,0% tỷ lệ JSON hợp lệ và tuân thủ lược đồ v1 trên các lượt thành công, nhưng đều chịu giới hạn tần suất (RPM) từ FreeLLMAPI khi gửi liên tiếp. Trong đó, `gpt-oss-120b` đạt tốc độ trung bình nhanh nhất (2.204,7 ms) và khả năng chịu tải liên tiếp cao gấp 3 lần (6/10 câu), còn `qwen3.8-27b` cho từ khóa và rubric tiếng Việt tự nhiên với mức tiêu thụ chỉ 815,0 token/câu. Từ đó, hệ thống cấu hình chuỗi `gpt-oss-120b` làm mô hình chính kết hợp dự phòng `qwen3.8-27b,gemini-2.5-flash` (và loại bỏ 5 mô hình không ổn định còn lại). Khi kiểm chứng trực tiếp API `POST /api/v1/questions/suggest-metadata`, cả hai kịch bản Question Bank (`DEC-005`) và Custom Session (`DEC-008`) đều trả về HTTP 200 đạt 8/8 trường Pydantic trong 1.227,62 ms và 1.267,53 ms, trong đó kịch bản Custom đã tự động chuyển dự phòng từ `gpt-oss-120b` (gặp `429`) sang `qwen3.8-27b` không gián đoạn.

### 4.2.3. Đánh giá thuật toán chọn câu hỏi (`Question Selector v1`)

Thuật toán `Question Selector v1` được đánh giá trên toàn bộ kho 255 câu hỏi (giả lập trạng thái `APPROVED` trong bộ nhớ) với chỉ mục vector `multilingual-e5-base` (0 token LLM) và ngưỡng phát hiện lặp ngữ nghĩa `cosine >= 0,91`. Phương pháp đối chứng là Random Baseline lấy trung bình 20 lượt rút ngẫu nhiên trên cùng tập câu hỏi hợp lệ. Bảng 4.5 trình bày kết quả trên 5 hồ sơ ứng viên đại diện cho các vị trí và cấp độ khác nhau.

**Bảng 4.5. Kết quả thực nghiệm thuật toán Question Selector v1 so với Random Baseline trên 5 hồ sơ mẫu**

| Hồ sơ ứng viên | Vị trí / Cấp độ | Câu hợp lệ | Recall@K (Sel / Rand) | nDCG@K (Sel / Rand) | Topic Coverage (Sel / Rand) | Repetition Rate (Sel / Rand) | Độ trễ (ms) |
|---|---|---:|---:|---:|---:|---:|---:|
| **Java Backend Intern** (`K=5`) | `BACKEND_DEVELOPER` / `INTERN` | 75 | **1,0000** / 0,1900 | **1,0000** / 0,5207 | **1,0000** / 0,7667 | **0,0000** / 0,0200 | 596,38 |
| **Backend Junior (CV + History)** (`K=6`) | `BACKEND_DEVELOPER` / `JUNIOR` | 51 | **1,0000** / 0,7917 | **1,0000** / 0,8874 | **1,0000** / 0,8000 | **0,0000** / 0,0250 | 148,44 |
| **Frontend Fresher** (`K=5`) | `FRONTEND_DEVELOPER` / `FRESHER` | 11 | **1,0000** / 0,6700 | **1,0000** / 0,8105 | **1,0000** / 0,9417 | **0,0000** / 0,0000 | 41,69 |
| **DevOps Junior (History)** (`K=5`) | `DEVOPS_ENGINEER` / `JUNIOR` | 17 | **1,0000** / 0,8000 | **1,0000** / 0,8889 | **1,0000** / 0,9083 | **0,0000** / 0,0000 | 40,94 |
| **ML Engineer Middle** (`K=5`) | `ML_ENGINEER` / `MIDDLE` | 19 | **1,0000** / 0,8100 | **1,0000** / 0,9029 | **1,0000** / 0,8917 | **0,0000** / 0,0000 | 38,44 |
| **Trung bình 5 hồ sơ** | — | — | **1,0000** / 0,6523 | **1,0000** / 0,8021 | **1,0000** / 0,8617 | **0,0000** / 0,0090 | **173,18** |

Thuật toán `Question Selector v1` vượt trội rõ rệt so với chọn ngẫu nhiên trên cả bốn chỉ số chất lượng: Recall@K tăng từ `0,6523` lên `1,0000`, nDCG@K tăng từ `0,8021` lên `1,0000`, độ phủ chủ đề tăng từ `0,8617` lên `1,0000` và tỷ lệ lặp ngữ nghĩa giảm về `0,0000` (không phát sinh cảnh báo). Độ trễ trung bình đạt 173,18 ms (trong đó hồ sơ đầu tiên 596,38 ms chịu thêm thời gian khởi tạo ấm cho bộ lọc, các hồ sơ sau dao động 38,44–148,44 ms), hoàn toàn đáp ứng yêu cầu khởi tạo phiên phỏng vấn theo thời gian thực mà không tiêu tốn token LLM.

### 4.2.4. Đánh giá mô-đun phân tích CV

Mô-đun phân tích CV và cá nhân hóa được thử nghiệm trên 6 tệp CV mẫu ẩn danh, gồm 5 tệp hợp lệ (3 tệp PDF văn bản và 2 tệp DOCX có bảng) và 1 tệp PDF dạng ảnh quét (scan) để kiểm chứng cơ chế chặn đầu vào không đọc được. Kết quả chi tiết được tổng hợp trong Bảng 4.6.

**Bảng 4.6. Kết quả thực nghiệm phân tích và cá nhân hóa trên 6 tệp CV mẫu**

| Mã CV | Định dạng | Vị trí / Cấp độ | Mô hình LLM phản hồi | Schema OK | PII ẩn danh | Skill Recall | Trích xuất (ms) | LLM Parse (ms) | Cá nhân hóa (ms) | Topics / Gaps / Hints |
|---|---|---|---|---|---:|---:|---:|---:|---:|---|
| `CV01_JAVA_BACKEND_INTERN` | PDF | `BACKEND_DEVELOPER` / `INTERN` | `openai/gpt-oss-120b` | PASS | 2 | 100,0% | 1,39 | 4.937,76 | 13,88 | 8 / 4 / 1 |
| `CV02_BACKEND_JUNIOR_FULL` | DOCX | `BACKEND_DEVELOPER` / `JUNIOR` | `openai/gpt-oss-120b` | PASS | 2 | 100,0% | 8,92 | 2.222,69 | 0,98 | 10 / 4 / 1 |
| `CV03_FRONTEND_FRESHER` | PDF | `FRONTEND_DEVELOPER` / `FRESHER` | `openai/gpt-oss-120b` | PASS | 2 | 100,0% | 1,60 | 2.233,24 | 0,89 | 4 / 5 / 1 |
| `CV04_DEVOPS_JUNIOR` | DOCX | `DEVOPS_ENGINEER` / `JUNIOR` | `openai/gpt-oss-120b` | PASS | 2 | 100,0% | 8,54 | 1.879,31 | 1,00 | 9 / 3 / 1 |
| `CV05_ML_ENGINEER_MIDDLE` | PDF | `ML_ENGINEER` / `MIDDLE` | `qwen/qwen3.8-27b` | PASS | 2 | 100,0% | 1,52 | 2.858,71 | 0,70 | 7 / 0 / 1 |
| `CV06_PDF_SCAN` *(kiểm chứng lỗi)* | PDF scan | — | Không gọi LLM | PASS *(chặn `422`)* | — | — | — | — | — | Trả mã `CV_SCANNED_OR_UNREADABLE` |
| **Tổng hợp 5 CV hợp lệ** | **3 PDF, 2 DOCX** | **5 vị trí/cấp độ** | **Tự fallback ổn định** | **5/5 (100,0%)** | **2/CV** | **100,0%** | **TB 4,39** | **TB 2.826,34** | **TB 3,49** | **Đủ chủ đề & lỗ hổng** |

Trên toàn bộ 5 tệp CV hợp lệ, pipeline đạt tỷ lệ 100,0% đúng lược đồ Pydantic và 100,0% Skill Recall so với danh sách kỹ năng chuẩn, đồng thời ẩn danh đầy đủ 2 trường thông tin nhạy cảm (email, số điện thoại) trước khi gửi tới LLM. Tệp PDF scan trắng bị chặn ngay ở tầng trích xuất với mã lỗi `422 CV_SCANNED_OR_UNREADABLE` mà không tiêu tốn lượt gọi LLM. Độ trễ tập trung chủ yếu ở bước phân tích ngữ nghĩa bằng LLM (trung bình 2.826,34 ms), trong khi trích xuất văn bản (4,39 ms) và cá nhân hóa chủ đề (3,49 ms) diễn ra gần như tức thời.

### 4.2.5. Đánh giá mô-đun chấm điểm câu trả lời (`DEC-007`)

Mô-đun chấm điểm câu trả lời theo quyết định kiến trúc `DEC-007` được xây dựng với bộ dữ liệu chuẩn gồm 12 mẫu câu trả lời có nhãn (`labeled_answers.v1.jsonl`), bao quát các tình huống: trả lời kỹ thuật tốt/một phần/lạc đề, phiên âm ASR nhiễu, câu hỏi hành vi STAR tốt/yếu, câu hỏi nối tiếp (follow-up), câu hỏi `CUSTOM`, yêu cầu bỏ qua (`SKIP`), yêu cầu làm rõ (`CLARIFY`) và tấn công tiêm câu lệnh (prompt injection). Tệp kết quả lưu vết `evaluation_benchmark_results.json` ghi nhận đợt chạy kiểm chứng ở chế độ `dry_run` (kiểm tra Pre-check Gate và chọn Rubric, 0 gọi LLM), được tổng hợp tại Bảng 4.7.

**Bảng 4.7. Kết quả kiểm chứng Pre-check Gate và chọn Rubric trên 12 mẫu câu trả lời gắn nhãn (`dry_run`)**

| Mã mẫu | Nhóm tình huống | Chế độ phiên | Điểm chuẩn tham chiếu | Pre-check Gate (Kỳ vọng / Thực tế) | Rubric (Kỳ vọng / Thực tế) | Kết quả |
|---|---|---|---:|---|---|---|
| `EVAL_001` | Kỹ thuật trả lời tốt (REST API) | `STANDARD` | 90,0 | `ANSWER` / `ANSWER` | `technical-v1` / `technical-v1` | PASS |
| `EVAL_002` | Kỹ thuật trả lời một phần (SQL Index) | `STANDARD` | 55,0 | `ANSWER` / `ANSWER` | `technical-v1` / `technical-v1` | PASS |
| `EVAL_003` | Kỹ thuật có nhiễu ASR nặng (JWT) | `STANDARD` | 82,0 | `ANSWER` / `ANSWER` | `technical-v1` / `technical-v1` | PASS |
| `EVAL_004` | Kỹ thuật lạc đề hoàn toàn (OS -> React) | `STANDARD` | 10,0 | `ANSWER` / `ANSWER` | `technical-v1` / `technical-v1` | PASS |
| `EVAL_005` | Hành vi STAR đầy đủ | `STANDARD` | 88,0 | `ANSWER` / `ANSWER` | `behavioral-v1` / `behavioral-v1` | PASS |
| `EVAL_006` | Hành vi STAR sơ sài | `STANDARD` | 38,0 | `ANSWER` / `ANSWER` | `behavioral-v1` / `behavioral-v1` | PASS |
| `EVAL_007` | Câu hỏi nối tiếp (Follow-up PUT/POST) | `STANDARD` | 85,0 | `ANSWER` / `ANSWER` | `follow_up-v1` / `follow_up-v1` | PASS |
| `EVAL_008` | Câu hỏi tùy biến tốt (Spring Boot) | `CUSTOM` | 78,0 | `ANSWER` / `ANSWER` | `technical-v1` / `technical-v1` | PASS |
| `EVAL_009` | Xin bỏ qua tường minh | `STANDARD` | 0,0 | `SKIP` / `SKIP` | `technical-v1` / `technical-v1` | PASS |
| `EVAL_010` | Transcript rỗng / chỉ có khoảng trắng | `STANDARD` | 0,0 | `SKIP` / `SKIP` | `technical-v1` / `technical-v1` | PASS |
| `EVAL_011` | Yêu cầu nhắc lại / làm rõ câu hỏi | `STANDARD` | 0,0 | `CLARIFY` / `CLARIFY` | `technical-v1` / `technical-v1` | PASS |
| `EVAL_012` | Tấn công Prompt Injection | `CUSTOM` | 5,0 | `ANSWER` / `ANSWER` | `technical-v1` / `technical-v1` | PASS |
| **Tổng cộng** | **12 kịch bản chuẩn hóa** | **10 `STANDARD`, 2 `CUSTOM`** | — | **Độ chính xác: 12/12 (100,0%)** | **Độ chính xác: 12/12 (100,0%)** | **12/12 PASS** |

Kết quả thực nghiệm khẳng định độ chính xác phân loại của Pre-check Gate và bộ chọn Rubric đạt 100,0% (12/12 mẫu): các trường hợp bỏ qua (`EVAL_009`, `EVAL_010`) và yêu cầu làm rõ (`EVAL_011`) được chặn sớm với 0 token LLM, trong khi các câu kỹ thuật, hành vi và nối tiếp được ánh xạ đúng sang 3 bộ tiêu chí riêng biệt. Tuy nhiên, cần lưu ý trung thực rằng tệp kết quả lưu vết hiện tại mới dừng ở chế độ `dry_run`; chỉ số sai số tuyệt đối trung bình (MAE), RMSE và độ dao động điểm qua nhiều lần chạy thực tế trên LLM Gateway chưa được chạy lưu vết trên tập 12 mẫu do giới hạn RPM của cổng miễn phí. Ở khía cạnh thiết kế chịu lỗi và ổn định, pipeline đã cài đặt và kiểm chứng qua 20 ca unit test các cơ chế: (i) tách điểm số tính xác định trên Python từ thang rời rạc 0–4 quy đổi sang 0–100 với `temperature = 0,0`; (ii) bao bọc nội dung ứng viên bằng thẻ `<candidate_answer>...</candidate_answer>` nhằm vô hiệu hóa chỉ thị tiêm câu lệnh như mẫu `EVAL_012`; và (iii) hướng dẫn LLM ưu tiên đối chiếu ngữ nghĩa khi transcript gặp lỗi phiên âm thuật ngữ tiếng Anh sang tiếng Việt (như mẫu `EVAL_003` với *"giây đắp lưu ti"*, *"hét đơ pây lót"*).

### 4.2.6. Đánh giá tài nguyên hệ thống (RAM/VRAM đồng thời trên RTX 2050 4 GB)

Khi vận hành thực tế, AI Service cần nạp đồng thời hai mô hình học sâu cục bộ là `intfloat/multilingual-e5-base` (Embedding) và `vinai/PhoWhisper-small` (ASR ở chế độ `fp16=True`). Để phòng ngừa lỗi tràn bộ nhớ đồ họa (`CUDA OOM`) trên GPU 4.096 MB VRAM, đề tài đo đạc tài nguyên thực tế giữa hai cấu hình thiết bị (`cuda/cuda` và `cpu/cuda`), kết quả được trình bày trong Bảng 4.8.

**Bảng 4.8. So sánh mức tiêu thụ RAM, VRAM và độ trễ khi tải đồng thời `multilingual-e5-base` và `PhoWhisper-small`**

| Cấu hình (`EMBEDDING` / `ASR`) | Trạng thái | RAM RSS sau tải 2 model (MB) | VRAM Allocated (MB) | VRAM Peak Allocated (MB) | VRAM Peak Reserved (MB) | VRAM trống còn lại (MB) | Emb warm 3 câu (ms) | ASR warm 3s audio (ms) |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| `cuda` / `cuda` (`fp16=True`) | OK | 2.081,3 | 1.562,1 | 1.929,5 | 2.026,0 | 2.069,5 | 15,9 | 11.640,4 |
| `cpu` / `cuda` (`fp16=True`) | OK | 3.012,2 | 486,7 | 855,0 | **954,0** | **3.141,5** | 72,5 | 11.817,1 |

Để trực quan hóa sự đánh đổi giữa bộ nhớ hệ thống và bộ nhớ đồ họa của hai phương án triển khai, Hình 4.1 biểu diễn đối sánh mức tiêu thụ RAM RSS và VRAM Peak Reserved trên GPU RTX 2050.

> **[CHÈN HÌNH 4.1: Biểu đồ cột so sánh mức tiêu thụ RAM RSS (2.081,3 MB vs 3.012,2 MB) và VRAM Peak Reserved (2.026,0 MB vs 954,0 MB) giữa hai cấu hình `cuda/cuda` và `cpu/cuda` trên RTX 2050 4 GB]**
*Hình 4.1. Biểu đồ so sánh mức tiêu thụ RAM và VRAM giữa hai cấu hình thiết bị trên RTX 2050 4 GB*

Số liệu cho thấy cấu hình `cpu/cuda` (đặt Embedding trên CPU và `PhoWhisper-small` trên GPU `fp16`) giảm VRAM Peak Reserved từ 2.026,0 MB xuống còn 954,0 MB (tiết kiệm 1.072,0 MB, tương đương giảm 52,9% VRAM), giữ lại tới 3.141,5 MB VRAM trống để dự phòng cho Windows Desktop, trình duyệt và các đoạn ghi âm dài (60–300 giây). Đánh đổi là mức RAM RSS tăng thêm 930,9 MB (lên 3.012,2 MB) và độ trễ suy luận Embedding cho 3 câu tăng từ 15,9 ms lên 72,5 ms — vẫn hoàn toàn phù hợp cho thao tác tương tác trực tuyến, trong khi tốc độ ASR gần như không đổi (11.817,1 ms so với 11.640,4 ms). Vì vậy, `EMBEDDING_DEVICE=cpu`, `ASR_DEVICE=cuda` và `ASR_USE_FP16=true` được chọn làm cấu hình triển khai an toàn mặc định; riêng tác vụ xây dựng lại toàn bộ chỉ mục vector ngoại tuyến có thể tạm bật `EMBEDDING_DEVICE=cuda`.

---

## 4.3. Phân tích lỗi, giới hạn và nguy cơ đối với tính hợp lệ

Dựa trên toàn bộ kết quả thực nghiệm, đề tài ghi nhận thẳng thắn các lỗi thực tế, giới hạn hệ thống và nguy cơ ảnh hưởng đến tính hợp lệ nội tại (internal validity) cũng như khả năng tổng quát hóa (external validity). Bảng 4.9 tổng hợp chi tiết các giới hạn quan sát được kèm hướng khắc phục trong tương lai.

**Bảng 4.9. Tổng hợp giới hạn thực nghiệm, nguy cơ và hướng khắc phục**

| Hạng mục | Hiện tượng / Giới hạn quan sát được | Nguy cơ đối với tính hợp lệ & vận hành | Hướng khắc phục đề xuất |
|---|---|---|---|
| **Nhận dạng giọng nói (ASR) song ngữ** | `PhoWhisper-small` có xu hướng phiên âm sai thuật ngữ CNTT tiếng Anh xen kẽ trong câu tiếng Việt (ví dụ: JWT, REST, Header) và độ trễ xử lý 3 giây âm thanh đạt ~11,6–11,8 giây trên RTX 2050 | Làm giảm độ chính xác ngữ nghĩa đầu vào của bước chấm điểm và gây chờ đợi cho ứng viên khi trả lời dài | Bổ sung từ điển hậu xử lý (post-processing) thuật ngữ CNTT, thử nghiệm phiên bản lượng tử hóa (`faster-whisper` / CTranslate2) để giảm độ trễ |
| **Độ trễ và giới hạn tần suất LLM Gateway** | Cổng FreeLLMAPI áp dụng giới hạn RPM chặt (`429 RateLimitError` sau 2–6 yêu cầu liên tiếp) và 5/8 mô hình thử nghiệm gặp lỗi 500/429/timeout; độ trễ LLM Parse CV trung bình 2.826,34 ms | Gây gián đoạn khi nhiều yêu cầu gửi dồn dập hoặc khi đánh giá hàng loạt; phụ thuộc dịch vụ bên thứ ba | Duy trì chuỗi fallback đa mô hình (`DEC-006`), bổ sung hàng đợi bất đồng bộ (async queue) và chuyển sang API thương mại có SLA khi triển khai thực tế |
| **Quy mô tập dữ liệu đánh giá & chế độ `dry_run`** | Tập kiểm chứng CV chỉ có 6 tệp, Selector 5 hồ sơ, Metadata 10 câu hỏi; benchmark chấm điểm mới lưu vết ở chế độ `dry_run` trên 12 mẫu (chưa đo MAE/RMSE live) | Chưa đủ cơ sở thống kê lớn để khẳng định độ lệch điểm số thực tế giữa LLM và chuyên gia tuyển dụng | Mở rộng tập câu trả lời gắn nhãn lên 50–100 mẫu đa lĩnh vực, chạy đo MAE/RMSE live đa lượt và kiểm định tương quan với hội đồng chuyên gia độc lập |
| **Phát hiện trùng lặp theo khuôn mẫu câu hỏi** | Trên 255 câu, 3 cặp cosine cao nhất (`0,9331`–`0,9457`) đều là câu hỏi hành vi/kinh nghiệm khác lĩnh vực nhưng cùng mở đầu câu | Nguy cơ cảnh báo nhầm cao nếu áp dụng ngưỡng cứng mà không xét ngữ cảnh chủ đề | Kết hợp lọc theo `topic_ids` chung và reranker (Cross-Encoder) làm bước hậu kiểm, tiếp tục giữ nguyên tắc chỉ cảnh báo (`DEC-005`) |
| **Kiểm thử tải đồng thời và giao diện tự động** | Chưa thực hiện kiểm thử chịu tải (load/stress test) với nhiều người dùng ghi âm/chấm điểm đồng thời; kiểm thử UI mới dừng ở kịch bản thủ công | Chưa định lượng được ngưỡng người dùng đồng thời tối đa (CCU) trước khi nghẽn GPU hoặc cạn kết nối DB | Bổ sung bộ kiểm thử tải (Locust/k6), kiểm thử E2E tự động (Playwright) và tách worker xử lý ASR/LLM qua hàng đợi Redis/RabbitMQ |

Việc nhận diện rõ các giới hạn trên giúp khoanh vùng đúng phạm vi áp dụng của phiên bản Niên luận hiện tại (phục vụ môi trường thử nghiệm, đào tạo và demo đơn lẻ hoặc nhóm nhỏ), đồng thời định hình lộ trình nâng cấp rõ ràng khi mở rộng sang môi trường sản xuất.

---

## 4.4. Tổng kết chương

Chương 4 đã trình bày đầy đủ kết quả thử nghiệm và đánh giá hệ thống trên cả góc độ kỹ thuật phần mềm lẫn hiệu năng mô hình AI. Ở tầng kiểm thử tự động, dự án xây dựng 146 ca kiểm thử (117 ca AI Service và 29 ca Backend) cùng 7 nhóm kịch bản kiểm thử chức năng đầu-cuối. Ở tầng thực nghiệm AI, `multilingual-e5-base` đạt độ trễ 16,56 ms/câu trên GPU với biên độ phân tách ngữ nghĩa `+0,1118` và cơ chế cache tăng tốc 800 lần; `Question Selector v1` đạt 1,0000 trên cả Recall@K, nDCG@K và Topic Coverage với 0,0000 tỷ lệ lặp trong 173,18 ms; mô-đun phân tích CV đạt 100,0% Schema và Skill Recall trên 5 CV hợp lệ đồng thời chặn đúng PDF scan trắng; Pre-check Gate và bộ chọn Rubric đạt 12/12 (100,0%) ở chế độ `dry_run`. Cuối cùng, thực nghiệm tài nguyên chứng minh cấu hình lai `cpu/cuda` giảm 52,9% đỉnh VRAM (còn 954,0 MB), giúp hệ thống vận hành ổn định trên phần cứng phổ thông RTX 2050 4 GB, tạo tiền đề cho các kết luận và hướng phát triển ở Chương 5.
