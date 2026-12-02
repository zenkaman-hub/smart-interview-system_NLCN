# Báo cáo Benchmark Question Selector v1 (Tuần 4 — T4.15)

- **Thời điểm chạy (UTC):** `2026-12-02T17:14:39.787895+00:00`
- **Kho dữ liệu thực nghiệm:** `255` câu hỏi (giả lập `review_status = APPROVED` trong RAM, giữ nguyên tệp gốc)
- **Chỉ mục vector cục bộ:** `255` vector (`intfloat/multilingual-e5-base`, 0 token LLM)
- **Ngưỡng cảnh báo lặp ngữ nghĩa:** `cosine >= 0.91`
- **So sánh đối chứng:** Random Baseline (trung bình `20` lượt trên cùng tập ứng viên hợp lệ)

---

## 1. Bảng tổng hợp trung bình trên 5 hồ sơ ứng viên

| Phương pháp | Recall@K | nDCG@K | Topic Coverage | Repetition Rate | Latency TB (ms) |
|---|---:|---:|---:|---:|---:|
| **Question Selector v1** | **1.0000** | **1.0000** | **1.0000** | **0.0000** | **173.18 ms** |
| Random Baseline (20 lượt) | 0.6523 | 0.8021 | 0.8617 | 0.0090 | — |

---

## 2. Kết quả chi tiết theo từng hồ sơ

| Hồ sơ | Vị trí / Cấp độ | Eligible | Recall@K (Sel / Rand) | nDCG@K (Sel / Rand) | Topic Cov (Sel / Rand) | Rep Rate (Sel / Rand) | Latency (ms) | Warnings |
|---|---|---:|---:|---:|---:|---:|---:|---|
| **Java Backend Intern** | `BACKEND_DEVELOPER` / `INTERN` | 75 | **1.0000** / 0.1900 | **1.0000** / 0.5207 | **1.0000** / 0.7667 | **0.0000** / 0.0200 | 596.38 | Không |
| **Backend Junior (có CV + History)** | `BACKEND_DEVELOPER` / `JUNIOR` | 51 | **1.0000** / 0.7917 | **1.0000** / 0.8874 | **1.0000** / 0.8000 | **0.0000** / 0.0250 | 148.44 | Không |
| **Frontend Fresher** | `FRONTEND_DEVELOPER` / `FRESHER` | 11 | **1.0000** / 0.6700 | **1.0000** / 0.8105 | **1.0000** / 0.9417 | **0.0000** / 0.0000 | 41.69 | Không |
| **DevOps Engineer Junior (có History)** | `DEVOPS_ENGINEER` / `JUNIOR` | 17 | **1.0000** / 0.8000 | **1.0000** / 0.8889 | **1.0000** / 0.9083 | **0.0000** / 0.0000 | 40.94 | Không |
| **ML Engineer Middle** | `ML_ENGINEER` / `MIDDLE` | 19 | **1.0000** / 0.8100 | **1.0000** / 0.9029 | **1.0000** / 0.8917 | **0.0000** / 0.0000 | 38.44 | Không |

---

## 3. Chi tiết bộ câu hỏi được chọn cho từng hồ sơ

### P1_JAVA_BACKEND_INTERN — Java Backend Intern (`INTERN`, `K=5`)
- **Phân bổ độ khó:** `{'EASY': 5, 'MEDIUM': 0, 'HARD': 0}`

| STT | Mã câu hỏi | Độ khó | Chủ đề | Điểm | Nội dung rút gọn |
|---:|---|---|---|---:|---|
| 1 | `GEN_DB_001` | `EASY` | `DATABASE_FUNDAMENTALS, SQL` | 0.8246 | Khóa chính (Primary Key) và khóa ngoại (Foreign Key) trong cơ sở dữ liệu quan hệ khác... |
| 2 | `JAVA_SPR_001` | `EASY` | `JAVA, BACKEND` | 0.9286 | Trong Spring Boot, phân biệt các annotation @Component, @Service, @Repository và @Con... |
| 3 | `AUTH_SEC_002` | `EASY` | `WEB_SECURITY, SECURE_CODING, SQL` | 0.7895 | SQL Injection xảy ra như thế nào? Vì sao Prepared Statement (Parameterized Query) có ... |
| 4 | `GEN_DSA_003` | `EASY` | `DATA_STRUCTURES_ALGORITHMS, PROBLEM_SOLVING` | 0.8266 | Cho một mảng số nguyên chưa sắp xếp và một số mục tiêu K, hãy nêu cách tìm hai phần t... |
| 5 | `CLD_SCL_001` | `EASY` | `CLOUD, SYSTEM_DESIGN, BACKEND` | 0.7931 | Phân biệt Scale Up (Vertical Scaling) và Scale Out (Horizontal Scaling) kèm Auto Scal... |

### P2_BACKEND_JUNIOR_CV_HISTORY — Backend Junior (có CV + History) (`JUNIOR`, `K=6`)
- **Phân bổ độ khó:** `{'EASY': 0, 'MEDIUM': 6, 'HARD': 0}`

| STT | Mã câu hỏi | Độ khó | Chủ đề | Điểm | Nội dung rút gọn |
|---:|---|---|---|---:|---|
| 1 | `DB_NOSQL_001` | `MEDIUM` | `DATABASE_FUNDAMENTALS, SYSTEM_DESIGN` | 0.7751 | Phân biệt 4 nhóm cơ sở dữ liệu NoSQL phổ biến (Key-Value, Document, Wide-Column, Grap... |
| 2 | `SQL_PRB_001` | `MEDIUM` | `SQL, PROBLEM_SOLVING` | 0.6476 | Cho bảng employees(id, name, department_id, salary). Hãy nêu cách viết truy vấn tìm n... |
| 3 | `AI_RAG_001` | `MEDIUM` | `NLP, DEEP_LEARNING, SYSTEM_DESIGN` | 0.6475 | Kiến trúc RAG (Retrieval-Augmented Generation) hoạt động như thế nào? Nó giải quyết n... |
| 4 | `DB_EXP_001` | `MEDIUM` | `SQL, DATABASE_FUNDAMENTALS` | 0.6644 | Trong quá trình làm việc hoặc học tập, hãy kể về một câu truy vấn SQL hoặc cấu trúc b... |
| 5 | `PY_SCN_001` | `MEDIUM` | `PYTHON, REST_API, SYSTEM_DESIGN, PROBLEM_SOLVING` | 0.6966 | Một dịch vụ Python FastAPI nhận audio dài 3 phút để chạy Speech-to-Text và chấm điểm ... |
| 6 | `API_FILE_001` | `MEDIUM` | `REST_API, SYSTEM_DESIGN, CLOUD` | 0.6385 | Để người dùng tải lên tệp dung lượng lớn (ví dụ video hoặc audio hàng trăm MB) mà khô... |

### P3_FRONTEND_FRESHER — Frontend Fresher (`FRESHER`, `K=5`)
- **Phân bổ độ khó:** `{'EASY': 3, 'MEDIUM': 2, 'HARD': 0}`

| STT | Mã câu hỏi | Độ khó | Chủ đề | Điểm | Nội dung rút gọn |
|---:|---|---|---|---:|---|
| 1 | `OOP_GEN_001` | `EASY` | `OOP, PROGRAMMING_FUNDAMENTALS, JAVA, JAVASCRIPT` | 0.8066 | Generics (kiểu dữ liệu tổng quát) trong các ngôn ngữ kiểu tĩnh (như Java/TypeScript) ... |
| 2 | `FE_OPT_001` | `EASY` | `FRONTEND, JAVASCRIPT, PROBLEM_SOLVING` | 0.7884 | Phân biệt kỹ thuật Debounce và Throttle trong xử lý sự kiện giao diện. Nêu ví dụ áp d... |
| 3 | `FE_STR_001` | `EASY` | `FRONTEND, WEB, AUTHENTICATION` | 0.7668 | So sánh LocalStorage, SessionStorage và Cookie trên trình duyệt về dung lượng, vòng đ... |
| 4 | `AUTH_SEC_001` | `MEDIUM` | `WEB_SECURITY, SECURE_CODING, WEB` | 0.7830 | Phân biệt hai lỗ hổng web phổ biến là XSS (Cross-Site Scripting) và CSRF (Cross-Site ... |
| 5 | `FE_REN_001` | `MEDIUM` | `FRONTEND, WEB` | 0.9124 | So sánh CSR (Client-Side Rendering), SSR (Server-Side Rendering) và SSG (Static Site ... |

### P4_DEVOPS_JUNIOR_HISTORY — DevOps Engineer Junior (có History) (`JUNIOR`, `K=5`)
- **Phân bổ độ khó:** `{'EASY': 0, 'MEDIUM': 5, 'HARD': 0}`

| STT | Mã câu hỏi | Độ khó | Chủ đề | Điểm | Nội dung rút gọn |
|---:|---|---|---|---:|---|
| 1 | `DEVOPS_IAC_001` | `MEDIUM` | `INFRASTRUCTURE_AS_CODE, CLOUD` | 0.7769 | Infrastructure as Code (IaC — như Terraform) mang lại lợi ích gì so với cấu hình hạ t... |
| 2 | `CLD_NET_001` | `MEDIUM` | `CLOUD, COMPUTER_NETWORKS` | 0.6557 | Trong mạng VPC trên Cloud, Public Subnet và Private Subnet khác nhau ở điểm nào? Thàn... |
| 3 | `DEVOPS_EXP_001` | `MEDIUM` | `CICD, DOCKER, CLOUD` | 0.6815 | Hãy kể về một hệ thống hoặc pipeline CI/CD mà bạn từng thiết lập hoặc cải tiến từ đầu... |
| 4 | `DEVOPS_PRB_001` | `MEDIUM` | `CICD, DOCKER, PROBLEM_SOLVING` | 0.6262 | Pipeline CI của nhóm đang mất 25 phút cho mỗi Pull Request khiến lập trình viên phải ... |
| 5 | `DEVOPS_SCN_002` | `MEDIUM` | `MONITORING, CICD, PROBLEM_SOLVING` | 0.6658 | Sau một đợt phát hành mới vào chiều thứ Sáu, tỷ lệ lỗi HTTP 5xx của hệ thống tăng vọt... |

### P5_ML_ENGINEER_MIDDLE — ML Engineer Middle (`MIDDLE`, `K=5`)
- **Phân bổ độ khó:** `{'EASY': 0, 'MEDIUM': 2, 'HARD': 3}`

| STT | Mã câu hỏi | Độ khó | Chủ đề | Điểm | Nội dung rút gọn |
|---:|---|---|---|---:|---|
| 1 | `ML_DL_001` | `MEDIUM` | `DEEP_LEARNING, NLP` | 0.8255 | Kiến trúc Transformer và cơ chế Self-Attention khắc phục được hạn chế cốt lõi nào của... |
| 2 | `ML_EXP_001` | `MEDIUM` | `MACHINE_LEARNING, MODEL_EVALUATION` | 0.7969 | Hãy kể về một dự án Machine Learning hoặc AI mà bạn từng xây dựng: bài toán nghiệp vụ... |
| 3 | `AI_DEEP_001` | `HARD` | `NLP, MLOPS, MACHINE_LEARNING` | 0.8332 | Khi giải một bài toán NLP/AI mới trong doanh nghiệp, tiêu chí nào giúp bạn quyết định... |
| 4 | `AI_SCN_001` | `HARD` | `NLP, MODEL_EVALUATION, PROBLEM_SOLVING` | 0.8164 | Một pipeline Speech-to-Text tiếng Việt hoạt động tốt trên tập đọc mẫu phòng thu (WER ... |
| 5 | `AI_SYS_001` | `HARD` | `MACHINE_LEARNING, NLP, SYSTEM_DESIGN` | 0.9304 | Hãy thiết kế kiến trúc tổng thể cho một hệ thống gợi ý và chọn bộ câu hỏi phỏng vấn t... |
