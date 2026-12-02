# Báo cáo Kiểm chứng & Hiệu năng Ban đầu — `intfloat/multilingual-e5-base` (T3.4)

> **Ngày thực hiện:** 2026-12-02  
> **Script kiểm chứng:** `ai/experiments/embedding_benchmark/verify_e5_base.py`  
> **Dữ liệu đo gốc (JSON):** `ai/experiments/embedding_benchmark/e5_base_baseline_results.json`  
> **Module tích hợp:** `ai/app/pipelines/question_bank/embedding.py`

---

## 1. Cấu hình môi trường & Thiết bị

| Thành phần | Giá trị thực tế |
|---|---|
| Mô hình | `intfloat/multilingual-e5-base` |
| Thư viện chính | `sentence-transformers==6.3.0`, `transformers==5.25.0`, `torch==2.6.0+cu124`, `numpy==2.4.6` |
| Python | `3.11.9` (`ai/.venv`) |
| GPU | **NVIDIA GeForce RTX 2050** (VRAM 4,096 MiB, Driver 555.97, CUDA 12.5) |
| Cấu hình thiết bị mặc định | `EMBEDDING_DEVICE=auto` (tự ưu tiên `cuda`, tự fallback về `cpu` nếu không có GPU) |
| Kích thước vector đầu ra | **768 chiều** (`float32`), chuẩn hóa L2 (`||v||_2 = 1.000000`) |

---

## 2. Quy ước tiền tố E5 (`query:` / `passage:`)

Theo model card của `intfloat/multilingual-e5-base`, văn bản đầu vào bắt buộc đi kèm tiền tố theo vai trò:
- **`query: <văn bản>`** — dùng cho câu hỏi truy vấn / câu hỏi mới cần tìm kiếm hoặc kiểm tra trùng lặp.
- **`passage: <văn bản>`** — dùng cho các câu hỏi / tài liệu đã lưu trong kho Question Bank.

Module `ai/app/pipelines/question_bank/embedding.py` đã tự động:
1. Chuẩn hóa Unicode về dạng `NFC`, loại bỏ ký tự điều khiển và gộp khoảng trắng thừa.
2. Tự nhận diện họ mô hình `e5` và gắn đúng `query: ` hoặc `passage: ` (đồng thời tránh gắn trùng nếu đầu vào đã có sẵn tiền tố).
3. Lazy-load mô hình đúng **1 lần duy nhất** bằng khóa an toàn luồng (`threading.Lock`).

---

## 3. Hiệu năng & Tài nguyên (GPU RTX 2050 vs CPU)

| Chỉ số đo | GPU (`cuda` — RTX 2050) | CPU (`cpu`) | Nhận xét |
|---|---:|---:|---|
| Kích thước vector | `768` | `768` | Nhất quán tuyệt đối, `L2 norm = 1.0` |
| Thời gian nạp mô hình | `50.36 s` *(lần đầu tải ~1.1 GB từ HF Hub)* | `4.95 s` *(từ cache cục bộ)* | Nạp 1 lần duy nhất khi warmup/request đầu |
| Độ trễ 1 câu đơn (trung bình 5 lần) | **16.56 ms** (min `12.90 ms`) | `43.15 ms` (min `41.96 ms`) | GPU nhanh gấp **2.6x** |
| Thời gian xử lý batch 32 câu | **122.14 ms** | `514.13 ms` | GPU nhanh gấp **4.2x** |
| Thông lượng batch 32 câu | **261.99 câu/giây** | `62.24 câu/giây` | Đủ xử lý 255 câu trong ~1 giây trên GPU |
| Mức tăng RAM (RSS) | `+1,116.32 MB` (tổng `1.52 GB`) | `+1,414.81 MB` (tổng `2.65 GB`) | Hoàn toàn ổn định trên máy phát triển |
| VRAM GPU (đỉnh suy luận) | **1,094.92 MB** (reserved `1,158 MB`) | Không dùng | Chiếm ~28% trong 4 GB VRAM RTX 2050 |

**Khuyến nghị cấu hình thiết bị:**
- Trên máy có GPU NVIDIA (như RTX 2050): giữ `EMBEDDING_DEVICE=auto` (chạy `cuda`, `EMBEDDING_BATCH_SIZE=32`).
- Trên môi trường CI hoặc server không GPU: `EMBEDDING_DEVICE=auto` tự chuyển về `cpu` (hoặc đặt rõ `EMBEDDING_DEVICE=cpu`), độ trễ 1 câu ~43 ms vẫn đáp ứng tốt yêu cầu kiểm tra câu hỏi.

---

## 4. Kiểm chứng chất lượng ngữ nghĩa tiếng Việt

### 4.1. Cặp câu hỏi có nội dung giống nhau (Paraphrase)

| Câu A | Câu B | Cosine (`query` vs `passage`) | Cosine (`passage` vs `passage`) |
|---|---|---:|---:|
| Trình bày sự khác nhau giữa process và thread trong hệ điều hành. | Phân biệt tiến trình (process) và luồng (thread) trong OS. | **0.9097** | **0.9591** |
| REST API và SOAP API khác nhau như thế nào? | So sánh điểm khác biệt giữa kiến trúc REST và giao thức SOAP. | **0.8769** | **0.9343** |
| Index trong cơ sở dữ liệu quan hệ hoạt động ra sao và khi nào không nên đánh index? | Cơ chế hoạt động của chỉ mục (index) trong SQL là gì và nhược điểm khi lạm dụng index? | **0.8764** | **0.9452** |
| Giải thích cơ chế phòng chống SQL Injection trong ứng dụng backend. | Làm thế nào để ngăn chặn lỗ hổng tấn công SQL Injection khi truy vấn cơ sở dữ liệu? | **0.8972** | **0.9471** |
| **Trung bình nhóm giống nhau** | | **0.8901** | **0.9464** |

### 4.2. Cặp câu hỏi khác chủ đề

| Câu A | Câu B | Cosine (`query` vs `passage`) | Cosine (`passage` vs `passage`) |
|---|---|---:|---:|
| Trình bày sự khác nhau giữa process và thread trong hệ điều hành. | CSS Flexbox và CSS Grid khác nhau ở điểm nào khi dàn trang web? | `0.7930` | `0.8438` |
| Giải thích cơ chế phòng chống SQL Injection trong ứng dụng backend. | Overfitting trong Machine Learning là gì và các cách giảm overfitting? | `0.8006` | `0.8571` |
| Docker container khác gì so với máy ảo (Virtual Machine)? | Hãy kể về một lần bạn giải quyết xung đột trong nhóm dự án. | `0.7453` | `0.8208` |
| Sự khác nhau giữa TCP và UDP trong tầng giao vận mạng máy tính là gì? | Nguyên tắc thiết kế giao diện người dùng responsive trên thiết bị di động là gì? | `0.7742` | `0.8709` |
| **Trung bình nhóm khác chủ đề** | | **0.7783** | **0.8482** |

### 4.3. Kết luận & Lưu ý cho Task 3 (Duplicate Detection)
- Mô hình `intfloat/multilingual-e5-base` xử lý tốt tiếng Việt có dấu và thuật ngữ IT song ngữ Anh–Việt, tách bạch rõ ràng giữa câu giống nhau (`>= 0.8764`) và câu khác chủ đề (`<= 0.8006`), biên độ phân tách trung bình **`+0.1118`** (với `query:passage`).
- **Lưu ý hiệu chỉnh ngưỡng (threshold):** Do đặc trưng phân bố không gian vector của họ E5 có điểm nền khá cao (`0.75–0.80` cho các câu khác chủ đề), ngưỡng cảnh báo gần trùng cho Task 3 cần đặt cao tương ứng (tham khảo khởi điểm `>= 0.86` với `query:passage` hoặc `>= 0.91` với `passage:passage`, và tinh chỉnh thực nghiệm trên 255 câu).
