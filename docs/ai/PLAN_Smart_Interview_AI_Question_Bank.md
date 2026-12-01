# PLAN.md — Smart Interview: AI Service & IT Question Bank

> **Mục tiêu:** Xây dựng AI bằng Python trước, đồng thời tạo kho câu hỏi phỏng vấn IT dùng chung.  
> **Định hướng tích hợp:** FastAPI là AI Service; Spring Boot là Core Backend và nguồn dữ liệu nghiệp vụ chính thức khi tích hợp.  
> **Phạm vi:** Question Bank, Question Selector, CV Parsing, Speech-to-Text, Audio Analysis, Answer Evaluation và Report Insights.

---

## 1. Mục tiêu và nguyên tắc kiến trúc

### 1.1. Kết quả cần đạt

1. Taxonomy và Question Bank IT có schema thống nhất, câu hỏi được kiểm duyệt.
2. Embedding, phát hiện câu tương tự và Question Selector đa tiêu chí.
3. FastAPI chạy được các pipeline CV Parsing, Personalized Questions, ASR, Audio Analysis, Answer Evaluation và Report Insights.
4. Có test, benchmark và tài liệu API để Spring Boot tích hợp.
5. Có dữ liệu nội bộ phục vụ đánh giá chất lượng AI, không chỉ demo bằng vài prompt mẫu.

### 1.2. Ranh giới sở hữu dữ liệu

**Question Bank là dữ liệu nghiệp vụ, không phải database riêng của AI Service.** Trong giai đoạn xây Python trước:

- Soạn nội dung trong `datasets/question_bank/` bằng JSONL/CSV.
- Python dùng dữ liệu này để validate, tạo embedding, phát hiện trùng và benchmark selector.
- Tạo script export/import để chuyển dữ liệu sang MySQL sau này.
- Khi tích hợp, Spring Boot/MySQL là nguồn dữ liệu chính thức; Admin CRUD và duyệt câu hỏi qua Spring Boot.
- FastAPI nhận danh sách câu hỏi ứng viên (hoặc ID + text) để tính đặc trưng/xếp hạng; không tự quyết định câu hỏi nào được ACTIVE.

Không để cả Python và Spring Boot cùng ghi hai bản Question Bank riêng vì sẽ phát sinh lệch dữ liệu.

### 1.3. Những gì không nên làm ngay

- Không train ASR hoặc LLM từ đầu.
- Không fine-tune PhoBERT trước khi có tập dữ liệu gán nhãn đủ tin cậy.
- Không xây mô hình nhận diện tính cách/trung thực từ pitch, energy hoặc giọng nói.
- Không scrape hàng loạt câu hỏi trên website rồi đưa nguyên văn vào bank.
- Không triển khai Kafka/Kubernetes chỉ để phục vụ MVP.

---

## 2. Kiến trúc AI Python

```text
Next.js (sau này)
      |
Spring Boot Core Backend
      |  internal REST API
      v
FastAPI AI Service
  ├── CV Parser
  ├── Question Bank Tools
  │    ├── Schema Validator
  │    ├── Embedding
  │    ├── Duplicate Detection
  │    └── Question Selector Support
  ├── Personalized Question Generator
  ├── Speech-to-Text (PhoWhisper)
  ├── Audio Analysis (Librosa)
  ├── Answer Evaluator (LLM + rubric)
  └── Report Insights
```

### 2.1. Cấu trúc thư mục

```text
ai/
├── README.md
├── PLAN.md
├── requirements.txt
├── .env.example
├── app/
│   ├── main.py
│   ├── core/                 # config, logging, internal auth
│   ├── api/v1/               # routers
│   ├── schemas/              # Pydantic request/response
│   ├── services/             # orchestration
│   ├── pipelines/
│   │   ├── cv_parser/
│   │   ├── question_bank/
│   │   ├── question_selector/
│   │   ├── asr/
│   │   ├── audio_analysis/
│   │   ├── answer_evaluation/
│   │   └── report_insights/
│   ├── models/               # model loaders/adapters
│   ├── providers/llm/        # Gemini/other LLM adapters
│   └── workers/              # background jobs, if needed
├── datasets/
│   ├── question_bank/{raw,reviewed,exports,schemas}/
│   ├── asr/{raw,processed,manifests}/
│   └── answer_evaluation/{raw,annotated,splits}/
├── experiments/
│   ├── embedding_benchmark/
│   ├── selector_benchmark/
│   ├── asr_benchmark/
│   └── evaluation_benchmark/
├── scripts/                  # validate, embed, duplicate, export
├── tests/{unit,integration,fixtures}/
└── storage/                  # local development only, gitignored
```

### 2.2. Nguyên tắc triển khai

- Router chỉ validate request và gọi service; pipeline xử lý chuyên môn.
- Dùng Pydantic schemas cho mọi request/response.
- LLM provider phải được bọc qua adapter để thay model không ảnh hưởng nghiệp vụ.
- Load model một lần khi service khởi động hoặc lazy-load có kiểm soát.
- Mọi pipeline ghi nhận `model_version`, `pipeline_version`, `prompt_version`, `rubric_version`.
- Có timeout, giới hạn concurrency, log `correlation_id` và xử lý lỗi có cấu trúc.
- FastAPI chỉ là internal service; không xử lý đăng nhập/phân quyền người dùng thay Spring Boot.

---

## 3. Xây dựng Question Bank cho toàn ngành IT

### 3.1. Taxonomy lĩnh vực và vị trí

```text
IT
├── Software Engineering
│   ├── Backend Developer
│   ├── Frontend Developer
│   ├── Full-stack Developer
│   ├── Mobile Developer
│   ├── Software Engineer
│   └── QA / Tester
├── Data & Artificial Intelligence
│   ├── Data Analyst
│   ├── Data Engineer
│   ├── Data Scientist
│   ├── Machine Learning Engineer
│   └── AI Engineer
├── Cybersecurity
│   ├── Security Analyst
│   ├── SOC Analyst
│   ├── Security Engineer
│   └── Penetration Tester
├── Network & System
│   ├── Network Engineer
│   ├── System Administrator
│   └── System Engineer
├── DevOps & Cloud
│   ├── DevOps Engineer
│   ├── Cloud Engineer
│   └── Site Reliability Engineer
├── Database
│   ├── Database Administrator
│   └── Database Engineer
├── IT Support
│   ├── IT Support
│   ├── Helpdesk
│   └── Technical Support
└── General IT
    ├── Computer Fundamentals
    ├── Operating System
    ├── Computer Network
    ├── Database Fundamentals
    └── Software Engineering Fundamentals
```

Taxonomy phải mở rộng được qua dữ liệu; không hardcode toàn bộ vị trí vào Python.

### 3.2. Bộ chủ đề dùng chung

- **Nền tảng:** Programming Fundamentals, Data Structures & Algorithms, OOP, Database Fundamentals, Operating Systems, Computer Networks, Software Engineering, Git, Testing, Problem Solving.
- **Software:** Java/Python/JavaScript, Backend, Frontend, Web, Mobile, REST API, Authentication, System Design, Design Patterns, Distributed Systems.
- **Data & AI:** SQL, Data Modeling, Data Analysis, Visualization, Data Engineering, Statistics, Machine Learning, Deep Learning, NLP, Model Evaluation, MLOps.
- **Cybersecurity:** Security Fundamentals, Network Security, Web Security, Cryptography, Vulnerability Assessment, Incident Response, SOC, Penetration Testing, Secure Coding.
- **Network/System/Cloud:** Linux, Windows Server, Routing/Switching, Server Administration, Docker, CI/CD, Cloud, Kubernetes, Monitoring, Infrastructure as Code.
- **IT Support:** Hardware Troubleshooting, OS Troubleshooting, Network Troubleshooting, Helpdesk, User Support, IT Asset Management.

### 3.3. Loại câu hỏi

| Loại | Mục tiêu | Ví dụ |
|---|---|---|
| `TECHNICAL` | Kiểm tra kiến thức | Phân biệt process và thread |
| `BEHAVIORAL` | Hành vi/cách làm việc | Kể về lần xử lý bất đồng |
| `EXPERIENCE` | Dự án/kinh nghiệm | Mô tả vai trò trong dự án |
| `SCENARIO` | Xử lý tình huống | API bị chậm, bạn điều tra thế nào? |
| `PROBLEM_SOLVING` | Tư duy giải quyết vấn đề | Phân tích thuật toán cho tình huống |
| `SYSTEM_DESIGN` | Thiết kế kiến trúc | Thiết kế hệ thống đặt vé |
| `DEEP_DIVE` | Đào sâu | Vì sao chọn Redis trong dự án? |

### 3.4. Độ khó và cấp độ

- `EASY`: định nghĩa, khái niệm, thao tác đơn.
- `MEDIUM`: giải thích, so sánh, áp dụng, xử lý tình huống phổ biến.
- `HARD`: trade-off, tối ưu, thiết kế, tình huống phức tạp.

Cấp độ: `INTERN`, `FRESHER`, `JUNIOR`, `MIDDLE`, `SENIOR`. Không đồng nhất difficulty với level; lưu cả hai.

### 3.5. Schema của một câu hỏi

| Field | Ý nghĩa |
|---|---|
| `question_id` | ID ổn định, ví dụ `BE_API_001` |
| `question_text` | Nội dung câu hỏi |
| `field_ids` | Một/nhiều lĩnh vực |
| `position_ids` | Một/nhiều vị trí áp dụng |
| `topic_ids` | Một/nhiều chủ đề |
| `question_type` | Technical/Behavioral/Experience/... |
| `difficulty` | Easy/Medium/Hard |
| `applicable_levels` | Các level phù hợp |
| `cognitive_level` | Remember/Understand/Apply/Analyze/Evaluate/Create |
| `intent` | Năng lực câu hỏi cần đánh giá |
| `core_concepts` | Khái niệm trọng tâm |
| `expected_keywords` | Từ khóa tham chiếu |
| `rubric_criteria` | Tiêu chí chấm câu trả lời |
| `answer_outline` | Dàn ý tham khảo, không phải đáp án duy nhất |
| `follow_up_questions` | Câu hỏi đào sâu |
| `source`, `source_license` | Nguồn và điều kiện sử dụng |
| `review_status` | DRAFT/PENDING_REVIEW/APPROVED/REJECTED |
| `review_notes` | Ghi chú kiểm duyệt |

### 3.6. Ví dụ JSONL

```json
{
  "question_id": "BE_API_001",
  "question_text": "REST API và SOAP API khác nhau như thế nào? Trong trường hợp nào bạn chọn REST?",
  "field_ids": ["SOFTWARE_ENGINEERING"],
  "position_ids": ["BACKEND_DEVELOPER", "FULLSTACK_DEVELOPER"],
  "topic_ids": ["API", "WEB_SERVICE"],
  "question_type": "TECHNICAL",
  "difficulty": "MEDIUM",
  "applicable_levels": ["FRESHER", "JUNIOR"],
  "cognitive_level": "ANALYZE",
  "intent": "Đánh giá khả năng hiểu và so sánh các kiểu web service.",
  "core_concepts": ["REST constraints", "SOAP protocol", "HTTP methods", "JSON/XML", "trade-offs"],
  "expected_keywords": ["REST", "SOAP", "HTTP", "JSON", "XML"],
  "rubric_criteria": ["Giải thích đúng bản chất", "So sánh được điểm khác biệt", "Nêu bối cảnh lựa chọn có lý do"],
  "answer_outline": "Định nghĩa, khác biệt, trade-off và ví dụ lựa chọn.",
  "follow_up_questions": ["REST có bắt buộc dùng JSON không?", "Khi nào SOAP phù hợp hơn REST?"],
  "source": "Team-authored",
  "source_license": "Original",
  "review_status": "APPROVED"
}
```

### 3.7. Mục tiêu số lượng

| Mốc | Số câu mục tiêu | Mục đích |
|---|---:|---|
| Selector prototype | 80–100 APPROVED | Tập trung 2–3 vị trí ban đầu |
| MVP IT Bank | Khoảng 250 APPROVED | Phủ 8 nhóm IT ở mức cơ bản |
| Mở rộng | 500–800 | Mở rộng vị trí/topic khi taxonomy ổn định |

Gợi ý phân bổ cho mốc MVP:

- General IT: 30–40
- Software Engineering: 60–70
- Data & AI: 30–35
- Cybersecurity: 30–35
- Network & System: 25–30
- DevOps & Cloud: 25–30
- Database: 20–25
- IT Support: 15–20

Đây là mục tiêu lập kế hoạch, không phải quota bắt buộc. Vì câu hỏi có thể gán nhiều vị trí/topic nên không cộng số theo position một cách máy móc.

### 3.8. Quy trình soạn và duyệt

```text
Taxonomy → Soạn thủ công/LLM draft → Chuẩn hóa metadata/rubric
   → Validate schema → Duplicate warning → Human review
   → APPROVED → Export JSONL/CSV → Import MySQL
```

Quy tắc APPROVED:

- Rõ nghĩa, không mơ hồ.
- Có intent, topic, vị trí phù hợp.
- Độ khó hợp lý.
- Có core concepts và rubric.
- Không trùng gần như hoàn toàn.
- Không chứa kiến thức lỗi thời mà không nêu bối cảnh.
- Có nguồn/license hoặc ghi `Team-authored`.
- Được người có chuyên môn review.

Embedding chỉ đưa cảnh báo tương tự; không tự động xóa câu hỏi. Hai câu cùng chủ đề nhưng khác góc đánh giá có thể cùng tồn tại.

---

## 4. Question Selector

### 4.1. Quy trình

1. Nhận position, level, interview type, difficulty, total questions, topics, CV profile và history.
2. **Hard filter:** chỉ câu APPROVED/ACTIVE, đúng phạm vi vị trí/topic/type/difficulty.
3. **Relevance:** khớp vị trí, kỹ năng CV, topic và mục tiêu buổi luyện.
4. **Novelty:** so embedding với câu user đã gặp gần đây.
5. **Diversity:** cân bằng topic, question type, cognitive level trong session.
6. **Difficulty fit:** phù hợp level và cấu hình.
7. Chọn tuần tự: chọn câu, cập nhật coverage, rồi tính lại diversity cho lượt tiếp theo.
8. Thêm 1–2 câu cá nhân hóa từ CV; kiểm tra không trùng với bank/session.
9. Trả lý do lựa chọn và các score thành phần để phục vụ phân tích.

### 4.2. Baseline scoring

```text
SelectionScore(Q) =
    0.35 * Relevance
  + 0.25 * Novelty
  + 0.20 * Diversity
  + 0.20 * DifficultyFit
```

Trọng số trên chỉ là giả thuyết ban đầu. Cần hiệu chỉnh bằng đánh giá chuyên gia và thực nghiệm; không phải kết quả tối ưu đã được chứng minh.

### 4.3. Triển khai MVP

- Bản đầu chạy hard filter + weighted rule scoring.
- Sau đó thêm embedding để tính semantic novelty và relevance.
- Có thể dùng greedy sequential selection hoặc MMR thay vì lấy top-N một lần.
- Ngưỡng cosine phải được hiệu chỉnh trên dữ liệu thực; không mặc định một ngưỡng dùng đúng cho mọi tập câu.
- Nếu không đủ câu phù hợp, trả cảnh báo hoặc giảm số câu theo rule rõ ràng; không âm thầm đưa câu không liên quan.

### 4.4. Đánh giá selector

Tạo bộ profile giả lập + candidate pool + history, có reviewer đánh giá độ phù hợp. Đo `Recall@K`, `nDCG@K`, topic coverage, duplicate/repetition rate, expert relevance rating và difficulty match.

---

## 5. Mô hình AI đề xuất

| Tác vụ | Model/công cụ | Khuyến nghị |
|---|---|---|
| ASR tiếng Việt | `vinai/PhoWhisper-small` | Dùng pretrained trước; benchmark trên audio thực tế |
| ASR đối chứng | `vinai/PhoWhisper-base` | So sánh WER/CER và tài nguyên |
| Embedding | `intfloat/multilingual-e5-base` | Bắt đầu cho semantic retrieval/novelty |
| Embedding đối chứng | `BAAI/bge-m3` | Benchmark nếu cần retrieval đa ngôn ngữ nâng cao |
| Vietnamese classifier | `vinai/phobert-base` | Chỉ fine-tune cho task cụ thể khi có nhãn |
| Audio features | `librosa`, `soundfile` | Duration, WPM, pause, pitch/energy statistics |
| LLM | Gemini API hoặc provider khác | Sinh draft, đánh giá rubric, report insights |

### 5.1. Chiến lược model

**PhoWhisper:** bắt đầu `vinai/PhoWhisper-small`. Model card hiện ghi BSD-3-Clause; model được fine-tune trên khoảng 844 giờ audio tiếng Việt đa vùng miền. Không cần train ASR từ đầu. Benchmark thêm base nếu phần cứng cho phép. Nguồn: [PhoWhisper model card](https://huggingface.co/vinai/PhoWhisper-small), [PhoWhisper paper](https://research.vinai.io/wp-content/uploads/2024/05/239_phowhisper_automatic_speech_re.pdf).

Có thể benchmark thêm [PhoASR-whisper-small](https://huggingface.co/Qualcomm-AI-Research/PhoASR-whisper-small), nhưng cần đọc cả BSD-3-Clause-Clear và Qualcomm Responsible AI License. Model card cũng lưu ý độ phủ giọng miền Trung còn hạn chế tương đối; không chọn model chỉ vì số giờ train lớn.

**Embedding:** bắt đầu [multilingual-e5-base](https://huggingface.co/intfloat/multilingual-e5-base). Model card yêu cầu prefix `query:` và `passage:` cho retrieval bất đối xứng; so sánh với [BGE-M3](https://huggingface.co/BAAI/bge-m3) sau khi có benchmark nội bộ.

**PhoBERT:** ưu tiên [vinai/phobert-base](https://huggingface.co/vinai/phobert-base) nếu cần thử nghiệm classifier. Repository ghi `phobert-base` là MIT, trong khi `phobert-base-v2` là AGPLv3; đầu vào cần word-segmented. Kiểm tra license đúng model revision trước khi dùng. [PhoBERT repository](https://github.com/VinAIResearch/PhoBERT).

### 5.2. Có nên huấn luyện?

| Thành phần | Quyết định |
|---|---|
| PhoWhisper | Dùng pretrained; không train từ đầu |
| E5/BGE | Dùng pretrained và benchmark trước |
| PhoBERT | Fine-tune khi có dataset gán nhãn cho task cụ thể |
| LLM | Inference + structured prompt; không train LLM |
| Librosa | Signal processing, không cần train |
| Selector | Weighted scoring trước; learning-to-rank là hướng mở rộng |

Không fine-tune PhoBERT để “đánh giá toàn diện phỏng vấn” chung chung. Chọn task hẹp, ví dụ phân loại relevance thành relevant/partially relevant/irrelevant hoặc phân loại một tiêu chí rubric.

---

## 6. Dataset

### 6.1. ASR tiếng Việt

| Dataset | Mục đích | Điều kiện/lưu ý |
|---|---|---|
| VIVOS | ASR benchmark; có giọng miền Nam | 15.67 giờ, 12,420 utterances, 65 speakers; CC BY-NC-SA 4.0 |
| Mozilla Common Voice Vietnamese | Speech data cộng đồng | Kiểm tra đúng locale, release và license trước khi tải |
| VLSP resources | Benchmark/tài nguyên tiếng Việt | Một số bộ cần điền form và ký thỏa thuận truy cập |

Nguồn: [VIVOS metadata/license](https://mfa-models.readthedocs.io/en/latest/corpus/Vietnamese/VIVOS.html), [VIVOS Zenodo](https://zenodo.org/records/7068130), [Common Voice datasets](https://commonvoice.mozilla.org/vi/datasets), [VLSP resources](https://vlsp.org.vn/resources).

### 6.2. Dataset NLP tiếng Việt

- **ViSim-400/ViCon:** có thể tham khảo cho semantic similarity/relatedness.
- **UIT-VSFC:** sentiment/topic classification trên phản hồi sinh viên; không phải dữ liệu đánh giá phỏng vấn.
- **UIT-ViQuAD 2.0:** Vietnamese question answering; không phải interview scoring dataset.

Chỉ dùng các bộ này cho benchmark tác vụ tương ứng, không chuyển nhãn sentiment thành nhãn confidence/personality.

### 6.3. Dataset nội bộ cho Answer Evaluation

Đây là tập dữ liệu quan trọng nhất cho nghiên cứu của đề tài. Mỗi mẫu nên có:

- Question, position, level, question type.
- Rubric và expected concepts.
- Transcript câu trả lời đã ẩn danh.
- Human score theo từng dimension.
- Evidence spans trích từ transcript.
- Reviewer ID và ghi chú.

Ví dụ:

```json
{
  "sample_id": "ANS_BE_0001",
  "question_id": "BE_API_001",
  "position": "BACKEND_DEVELOPER",
  "level": "JUNIOR",
  "rubric_version": "technical-v1",
  "expected_concepts": ["HTTP methods", "REST constraints", "JSON"],
  "transcript": "REST API thường sử dụng HTTP...",
  "human_scores": {
    "content": 4,
    "relevance": 5,
    "keyword_coverage": 3,
    "completeness": 4
  },
  "evidence_spans": [],
  "reviewer_id": "R001"
}
```

Kế hoạch thu thập:

1. Pilot 50–100 câu trả lời để thống nhất rubric.
2. Mục tiêu 300–500 câu trả lời có nhãn cho một nhóm vị trí (ví dụ Backend Junior) nếu nguồn lực cho phép.
3. Có ít nhất hai reviewer chấm độc lập một phần dữ liệu.
4. Chia train/validation/test theo người trả lời hoặc nhóm câu hỏi để tránh leakage.
5. Có consent rõ ràng và ẩn danh trước khi dùng audio/transcript làm dataset.

---

## 7. Các pipeline cần triển khai

### 7.1. CV Parsing

Input: PDF hoặc file reference. Output: `extracted_text`, `skills`, `projects`, `education`, `experience`, `suggested_positions`, confidence và model version.

- Trích text bằng PyMuPDF hoặc pypdf.
- Phát hiện PDF scan/không trích được text; báo rõ cần OCR thay vì trả profile rỗng như thành công.
- Dùng Pydantic schema cho profile.
- Dùng rule + LLM structured extraction; LLM chỉ được trích xuất thông tin có trong CV.
- Có thể cho user xác nhận/sửa profile sau khi parse.

### 7.2. Personalized Question Generation

- Input: CV profile, position, level, topic/config và số câu yêu cầu (thường 1–2).
- Sinh câu hỏi dựa trên project/skill cụ thể trong CV.
- Mỗi câu cần topic, difficulty, expected concepts, rubric và rationale.
- Validate xem thông tin có thực sự xuất hiện trong CV không.
- Kiểm tra gần trùng với Question Bank và câu đã chọn.
- Personalized question là nội dung snapshot của session, không tự động trở thành câu APPROVED trong Question Bank.

### 7.3. Speech-to-Text

- Validate audio, codec, sample rate, channel và duration.
- Chuẩn hóa audio theo yêu cầu model.
- Chạy PhoWhisper inference.
- Trả transcript, segments/timestamps nếu model hỗ trợ, model version và lỗi nhận dạng nếu có.
- Tạo tập kiểm thử câu trả lời có thuật ngữ IT.

### 7.4. Audio Analysis

Dùng Librosa/soundfile để trích xuất:

- Duration và speech duration.
- WPM sau khi kết hợp số từ transcript với thời lượng nói.
- Silence/pause count, tổng pause duration, longest pause.
- Pitch statistics nếu tín hiệu đủ tốt.
- RMS/energy statistics.

Các số đo phụ thuộc cách cắt silence, microphone, noise và giọng nói. Chỉ mô tả cách trình bày; không suy ra tính cách, trung thực hay năng lực chuyên môn từ chúng.

### 7.5. Answer Evaluation

Input gồm câu hỏi, question type, level, rubric, expected concepts, transcript. Output JSON gồm:

- `content_score`
- `relevance_score`
- `keyword_score`
- `completeness_score`
- `final_score`
- `strengths`, `improvements`
- `evidence` gắn với đoạn transcript
- `model_version`, `prompt_version`, `rubric_version`

LLM không được tự tạo điểm chỉ từ văn phong trôi chảy. Điểm phải dựa trên rubric và evidence. Validate JSON và giới hạn điểm 0–100. Audio metrics nên hiển thị thành nhóm riêng trước khi có nghiên cứu chứng minh cách kết hợp với điểm nội dung.

### 7.6. Report Insights

- Input là evaluation đã được tính và lưu.
- LLM chỉ diễn giải strengths/weaknesses/recommendations từ dữ liệu có sẵn.
- Không cho LLM tự thay đổi điểm.
- Report phải có evidence/nguồn dữ liệu và lưu lại để lần xem sau không phải gọi AI lại.

---

## 8. API nội bộ FastAPI để Spring Boot tích hợp

Các endpoint dưới đây là hợp đồng đề xuất; cần chốt request/response với Agent Spring Boot trước khi triển khai tích hợp thật.

| Method | Endpoint | Mục đích |
|---|---|---|
| GET | `/internal/v1/health` | Health/version |
| POST | `/internal/v1/cv/parse` | Phân tích CV |
| POST | `/internal/v1/questions/embed` | Tạo embedding |
| POST | `/internal/v1/questions/detect-duplicates` | Cảnh báo câu tương tự |
| POST | `/internal/v1/questions/score-candidates` | Tính điểm candidate questions |
| POST | `/internal/v1/questions/personalize` | Sinh 1–2 câu cá nhân hóa |
| POST | `/internal/v1/speech/transcribe` | ASR |
| POST | `/internal/v1/audio/analyze` | Audio features |
| POST | `/internal/v1/answers/evaluate` | Chấm transcript |
| POST | `/internal/v1/reports/insights` | Sinh nhận xét/đề xuất |

### 8.1. Nguyên tắc giao tiếp

- Internal API chỉ cho Spring Boot gọi; có service token/API key hoặc cơ chế bảo vệ tương đương.
- Request có `correlationId`, `sessionId`, `answerId` hoặc `cvId` khi có.
- Spring Boot xác thực quyền sở hữu trước khi yêu cầu AI xử lý tài nguyên.
- Không truyền absolute path của máy host; dùng file upload nội bộ hoặc storage reference có thời hạn.
- Response ghi `modelVersion`, `pipelineVersion`, `rubricVersion`.
- Tác vụ dài có thể trả `jobId` và trạng thái `QUEUED/PROCESSING/COMPLETED/FAILED`.
- Có timeout, retry có kiểm soát và idempotency.

---

## 9. Kế hoạch triển khai 8 tuần

> Kế hoạch tập trung AI Service + Question Bank, không bao gồm toàn bộ Spring Boot. Tuần có thể điều chỉnh; không bỏ bước kiểm thử để chạy theo số lượng.

### Tuần 1 — Taxonomy, schema và pilot

**Việc làm**
- [ ] Chốt IT fields, positions, topics.
- [ ] Chốt question types, difficulty, levels, cognitive levels.
- [ ] Chốt JSON schema và rubric template.
- [ ] Viết Pydantic schema và validator JSONL.
- [ ] Tạo 30–50 câu hỏi pilot.
- [ ] Review pilot với người có kiến thức chuyên môn.

**Đầu ra/kiểm thử**
- [ ] JSONL parse và validate được.
- [ ] ID không trùng; field bắt buộc đầy đủ.
- [ ] Câu APPROVED có expected concepts và rubric.
- [ ] Có taxonomy v1 và schema version.

### Tuần 2 — Question Bank beta

**Việc làm**
- [ ] Soạn theo topic và lĩnh vực, không tạo ngẫu nhiên theo vị trí.
- [ ] Ưu tiên General IT và Software Engineering, sau đó mở rộng các nhóm còn lại.
- [ ] Gán mapping nhiều-nhiều position/topic.
- [ ] Tạo script import/export và changelog.
- [ ] Kiểm duyệt nội dung, đáp án tham chiếu và độ khó.

**Đầu ra/kiểm thử**
- [ ] 150–200 câu draft/reviewed (mục tiêu, không phải quota cứng).
- [ ] Không trùng ID; metadata thống nhất.
- [ ] Nguồn/license hoặc `Team-authored` rõ ràng.
- [ ] Trạng thái DRAFT/PENDING_REVIEW/APPROVED phân biệt được.

### Tuần 3 — FastAPI skeleton, Embedding và Duplicate Detection

**Việc làm**
- [ ] Tạo FastAPI, config, logging, health endpoint.
- [ ] Tích hợp multilingual-e5-base.
- [ ] Viết embedding service và cache/index local.
- [ ] Viết duplicate detection top-k.
- [ ] Xuất CSV/HTML report các cặp câu tương tự.
- [ ] Benchmark BGE-M3 nếu thời gian cho phép.

**Đầu ra/kiểm thử**
- [ ] Dimension embedding nhất quán.
- [ ] Có top-k câu gần nghĩa.
- [ ] Reviewer kiểm tra cảnh báo trùng.
- [ ] Không tự xóa câu theo cosine similarity.

### Tuần 4 — Question Selector v1

**Việc làm**
- [ ] Implement hard filtering.
- [ ] Relevance scoring và difficulty fit.
- [ ] Novelty từ history.
- [ ] Diversity theo topic/type/cognitive level.
- [ ] Sequential greedy/MMR selection.
- [ ] Fallback khi không đủ candidate.
- [ ] Lưu selection reason và score components.

**Đầu ra/kiểm thử**
- [ ] Trả đúng số câu khi candidate đủ.
- [ ] Không lấy câu chưa APPROVED.
- [ ] Phân bố topic hợp lý.
- [ ] Giảm repetition trên test scenarios.
- [ ] Có Recall@K/nDCG@K hoặc expert evaluation.

### Tuần 5 — CV Parsing và cá nhân hóa

**Việc làm**
- [ ] PDF extraction bằng PyMuPDF/pypdf.
- [ ] Phát hiện PDF scan/không có text.
- [ ] Chuẩn hóa CV profile schema.
- [ ] Trích skills/projects/education/experience bằng rule + LLM JSON.
- [ ] Sinh 1–2 câu hỏi cá nhân hóa.
- [ ] Kiểm tra grounding và trùng lặp.

**Đầu ra/kiểm thử**
- [ ] PDF text-based parse được.
- [ ] PDF scan/lỗi được báo rõ.
- [ ] Profile hợp schema.
- [ ] Câu hỏi không bịa dự án/kỹ năng ngoài CV.
- [ ] Có topic, difficulty, expected concepts và rationale.

### Tuần 6 — PhoWhisper và Audio Analysis

**Việc làm**
- [ ] Tích hợp PhoWhisper-small.
- [ ] Chuẩn hóa sample rate/channel và audio format.
- [ ] Tính duration, pause/silence, energy, pitch statistics khi phù hợp.
- [ ] Tạo test set audio có consent, có thuật ngữ IT và nhiều giọng.
- [ ] Đo WER/CER và latency.
- [ ] Phân tích lỗi theo noise/dialect/technical terms.

**Đầu ra/kiểm thử**
- [ ] Audio hợp lệ có transcript.
- [ ] Audio trống/lỗi có error rõ.
- [ ] Có các chỉ số audio cơ bản.
- [ ] Có WER/CER trên test set nội bộ.
- [ ] Ghi rõ giới hạn theo dialect/noise.

### Tuần 7 — Answer Evaluation và Report Insights

**Việc làm**
- [ ] Viết rubric cho Technical/Behavioral/Experience/Scenario.
- [ ] Thiết kế prompt có structured output.
- [ ] Yêu cầu component scores, evidence, strengths, improvements.
- [ ] Validate JSON và score range.
- [ ] Tách content score khỏi audio metrics.
- [ ] Sinh report insight từ kết quả đã tính.
- [ ] Pilot 50–100 answer labels để thống nhất rubric.

**Đầu ra/kiểm thử**
- [ ] JSON đúng schema.
- [ ] Score 0–100, có evidence cho nhận xét quan trọng.
- [ ] Xử lý provider timeout/quota/error.
- [ ] So sánh evaluator với reviewer bằng MAE/correlation hoặc agreement phù hợp.

### Tuần 8 — Hoàn thiện, benchmark và bàn giao

**Việc làm**
- [ ] Chuẩn hóa endpoint/version/schema.
- [ ] Internal authentication.
- [ ] Timeout/retry/concurrency controls.
- [ ] Unit và integration tests.
- [ ] README và `.env.example`.
- [ ] API contract cho Spring Boot.
- [ ] Export Question Bank reviewed JSONL/CSV.
- [ ] Mapping AI response sang entities Spring Boot.
- [ ] Model/dataset/license notes và benchmark report.

**Đầu ra/kiểm thử**
- [ ] FastAPI khởi động từ môi trường sạch.
- [ ] OpenAPI/Swagger hoạt động.
- [ ] Các endpoint trả response đúng schema.
- [ ] LLM provider có mock tests.
- [ ] Health check, timeout và lỗi được kiểm thử.
- [ ] Question Bank export và validate pass.

---

## 10. Benchmark và tiêu chí đánh giá

| Pipeline | Metric/tiêu chí |
|---|---|
| Question Bank | Metadata completeness, duplicate rate, approval rate, expert review |
| Selector | Recall@K, nDCG@K, topic coverage, repetition rate, expert relevance |
| CV Parser | Precision/recall extraction trên tập CV được gán nhãn |
| ASR | WER, CER, latency, lỗi thuật ngữ IT; chia nhóm theo dialect/noise |
| Audio Analysis | Độ ổn định phép đo trên audio tham chiếu; không đánh giá personality |
| Answer Evaluator | MAE/RMSE, Spearman, weighted kappa/ICC nếu đủ reviewer |
| Personalized Questions | CV-groundedness, clarity, relevance, duplicate rate, reviewer approval |
| Report Insights | Evidence coverage, factual error rate, usefulness rating |

Không tuyên bố “AI chính xác X%” nếu không có test set và metric chứng minh. Phải phân biệt benchmark công khai và dữ liệu nội bộ.

---

## 11. Rủi ro và cách giảm thiểu

| Rủi ro | Giải pháp |
|---|---|
| Bank rộng nhưng câu hỏi sơ sài | Ưu tiên chất lượng, rubric, review; không chạy theo số lượng |
| Câu hỏi gần trùng | Embedding cảnh báo + human review |
| LLM sinh sai | Structured output, expected concepts, validation, review |
| Quota/chi phí LLM | Provider adapter, cache, giới hạn personalization, fallback từ bank |
| ASR sai thuật ngữ IT | Test chuyên ngành, hậu xử lý kiểm soát, benchmark lỗi |
| Khác biệt vùng giọng | Test đa vùng; báo cáo giới hạn theo nhóm |
| Audio bị diễn giải quá mức | Chỉ hiển thị số đo trình bày, không kết luận tính cách |
| Thiếu nhãn fine-tuning | Dùng pretrained + rubric + human review; tích lũy dataset dần |
| Hai backend cùng sở hữu bank | Spring Boot/MySQL là nguồn sự thật; Python chỉ xử lý/index |
| License không phù hợp | Kiểm tra license đúng model/dataset revision trước khi dùng |

---

## 12. Chia task cho AI coding agents

| Agent | Phạm vi | Đầu ra |
|---|---|---|
| A — Data & Taxonomy | Taxonomy, schema, Question Bank, validator/import | JSONL reviewed + schema |
| B — Selector | Embedding, duplicate detection, selector, benchmark | Selector module/API |
| C — Speech | PhoWhisper, preprocessing, WER/CER, Librosa | ASR/audio modules |
| D — Evaluation | Rubric, LLM evaluator, PhoBERT experiment nếu đủ data | Evaluation module/report |
| E — API & Integration | FastAPI routers, schemas, internal auth, contract | FastAPI service v1 |
| Maintainer | Review schema, merge, test end-to-end | Bản tích hợp thống nhất |

Không để nhiều Agent tự ý sửa taxonomy/schema lõi cùng lúc. Maintainer chịu trách nhiệm merge và cập nhật contract.

### 12.1. Prompt giao task mẫu

```text
Bạn đang làm AI Service Python của Smart Interview.
Đọc PLAN.md và kiểm tra repository hiện tại trước khi sửa.

Task: [Tên task cụ thể]

Phạm vi:
- Chỉ làm module được giao.
- Tuân thủ schema/API trong PLAN.md.
- Không tự thay đổi taxonomy hoặc field cốt lõi.
- Không tạo database nghiệp vụ riêng thay cho Spring Boot.
- Không hardcode API key hoặc đường dẫn máy cá nhân.

Yêu cầu:
1. Phân tích task và liệt kê file dự kiến thêm/sửa.
2. Implement theo cấu trúc hiện có.
3. Viết unit và integration tests.
4. Mock external LLM/provider trong test.
5. Validate request/response bằng Pydantic.
6. Chạy test và báo kết quả thật.
7. Chỉ cập nhật checklist khi test pass.
8. Cập nhật README/API contract nếu endpoint/schema đổi.

Bàn giao: tóm tắt thay đổi, danh sách file, model/license,
cách chạy, test command/kết quả và việc còn lại.
```

---

## 13. Checklist tổng tiến độ

> Mặc định các đầu việc triển khai là chưa hoàn thành. Chỉ chuyển `[x]` sau khi có file/code và test xác nhận.

### 13.1. Question Bank
- [ ] Chốt taxonomy IT v1.
- [ ] Chốt question schema v1.
- [ ] Chốt rubric theo loại câu hỏi.
- [ ] Tạo JSONL validator.
- [ ] Tạo 30–50 câu pilot.
- [ ] Review pilot.
- [ ] Tạo 150–200 câu beta.
- [ ] Đạt mục tiêu khoảng 250 câu APPROVED MVP.
- [ ] Tạo import/export scripts.
- [ ] Tạo duplicate detection report.
- [ ] Lưu source/license và changelog.

### 13.2. Python AI Service
- [ ] FastAPI skeleton/config/logging/health.
- [ ] Pydantic schemas.
- [ ] Internal authentication.
- [ ] CV Parsing.
- [ ] Embedding service.
- [ ] Duplicate detection.
- [ ] Question Selector v1.
- [ ] Personalized Question Generation.
- [ ] PhoWhisper inference.
- [ ] WER/CER benchmark.
- [ ] Librosa Audio Analysis.
- [ ] Rubric-based Answer Evaluation.
- [ ] Evidence validation.
- [ ] Report Insights.
- [ ] Timeout/retry/concurrency controls.
- [ ] Unit/integration tests.
- [ ] OpenAPI/API contract.
- [ ] README + `.env.example`.

### 13.3. Dataset và thực nghiệm
- [ ] Kiểm tra license model/dataset.
- [ ] Tạo ASR evaluation manifest.
- [ ] Thu thập audio có consent.
- [ ] Tạo pilot answer labels.
- [ ] Có test set độc lập.
- [ ] Đo ASR WER/CER.
- [ ] Đo selector ranking/coverage.
- [ ] Đo evaluator agreement với reviewer.
- [ ] Viết giới hạn và bias.
- [ ] Chỉ thử fine-tune PhoBERT khi dữ liệu đủ.

### 13.4. Bàn giao Spring Boot
- [ ] Chốt endpoint names.
- [ ] Chốt request/response JSON.
- [ ] Chốt error codes.
- [ ] Chốt internal auth.
- [ ] Chốt timeout/job status.
- [ ] Chốt cách truyền file/reference.
- [ ] Export Question Bank reviewed.
- [ ] Tạo mapping AI output → Spring Boot entities.
- [ ] Contract tests/mock tests pass.

---

## 14. Thứ tự bắt đầu ngay

1. Tuần 1: taxonomy, schema và 30–50 câu pilot.
2. Tuần 2: Question Bank beta và kiểm duyệt.
3. Tuần 3: FastAPI + embedding + duplicate detection.
4. Tuần 4: Question Selector v1.
5. Tuần 5: CV Parser + personalization.
6. Tuần 6: PhoWhisper + Librosa.
7. Tuần 7: Answer Evaluation + Report Insights.
8. Tuần 8: test, benchmark, API contract và bàn giao Spring Boot.

Nếu phải rút ngắn, giữ thứ tự: **Question Bank → Selector → ASR/Audio → Evaluation → Integration**. Không bỏ kiểm duyệt và test chỉ để tăng số lượng câu hỏi.

---

## 15. Tài liệu tham khảo model/dataset

| Tài nguyên | Link | Vai trò |
|---|---|---|
| PhoWhisper-small | https://huggingface.co/vinai/PhoWhisper-small | ASR tiếng Việt |
| PhoWhisper paper | https://research.vinai.io/wp-content/uploads/2024/05/239_phowhisper_automatic_speech_re.pdf | Phương pháp/benchmark |
| PhoASR-whisper-small | https://huggingface.co/Qualcomm-AI-Research/PhoASR-whisper-small | Model đối chứng; kiểm tra license/limitations |
| PhoBERT base | https://huggingface.co/vinai/phobert-base | Vietnamese NLP encoder |
| PhoBERT repository | https://github.com/VinAIResearch/PhoBERT | Tokenizer/model license |
| multilingual-e5-base | https://huggingface.co/intfloat/multilingual-e5-base | Embedding đa ngôn ngữ |
| BGE-M3 | https://huggingface.co/BAAI/bge-m3 | Embedding/retrieval đa ngôn ngữ |
| VIVOS | https://zenodo.org/records/7068130 | Vietnamese ASR corpus |
| Common Voice | https://commonvoice.mozilla.org/vi/datasets | Speech data cộng đồng |
| VLSP resources | https://vlsp.org.vn/resources | Dataset/benchmark tiếng Việt |
| Transformers docs | https://huggingface.co/docs/transformers | Inference/fine-tuning |

**License note:** kiểm tra license đúng revision trước khi dùng. PhoBERT base và base-v2 khác license; VIVOS là CC BY-NC-SA 4.0; VLSP có thể yêu cầu thỏa thuận. Dataset mirror phải được đối chiếu nguồn gốc.

---

## Kết luận

MVP nên tập trung vào ba đóng góp có thể triển khai và đánh giá:

1. **Question Bank IT chuẩn hóa** có metadata, rubric và quy trình kiểm duyệt.
2. **Question Selector đa tiêu chí** kết hợp relevance, novelty, diversity và difficulty fit.
3. **Pipeline đánh giá câu trả lời** sử dụng transcript và đặc trưng âm thanh, có rubric/evidence và so sánh với người chấm.

PhoWhisper và embedding dùng pretrained trước. PhoBERT là nhánh fine-tuning bổ sung nếu có dataset gán nhãn. Cách này giảm rủi ro kỹ thuật và tạo được kết quả thực nghiệm giải thích trong báo cáo.
