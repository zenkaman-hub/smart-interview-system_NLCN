# CHƯƠNG 5. KẾT LUẬN VÀ HƯỚNG PHÁT TRIỂN

## 5.1. Kết luận

Niên luận đã hoàn thành việc phân tích, thiết kế, cài đặt và kiểm thử hệ thống luyện tập phỏng vấn thông minh Smart Interview System dành cho sinh viên và ứng viên ngành Công nghệ thông tin. Đối chiếu với mục tiêu đề ra, các kết quả chính đạt được bao gồm:

- Kiến trúc 3 tầng tách biệt và minh bạch trách nhiệm: Hệ thống được xây dựng gồm tầng giao diện người dùng sử dụng Next.js 15 cùng TypeScript, tầng dịch vụ lõi nghiệp vụ phát triển bằng Spring Boot 4 trên nền tảng Java 21 kết hợp hệ quản trị cơ sở dữ liệu MySQL 8.x đóng vai trò nguồn dữ liệu chuẩn duy nhất, và tầng dịch vụ trí tuệ nhân tạo độc lập xây dựng bằng FastAPI trên Python 3.11 trở lên. Toàn bộ lưu lượng giao tiếp giữa dịch vụ lõi và dịch vụ trí tuệ nhân tạo đi qua kênh nội bộ có xác thực bằng khóa X-Internal-Api-Key và mã truy vết X-Correlation-Id, đảm bảo trình duyệt không gọi trực tiếp vào dịch vụ trí tuệ nhân tạo và dịch vụ trí tuệ nhân tạo không ghi trực tiếp vào cơ sở dữ liệu quan hệ.
- Ngân hàng câu hỏi chuẩn hóa và tính năng cộng đồng: Hệ thống chuẩn hóa 255 câu hỏi phỏng vấn ngành Công nghệ thông tin theo lược đồ ngân hàng câu hỏi chuẩn và bộ phân loại chuyên môn ngành Công nghệ thông tin gồm 8 lĩnh vực, 27 vị trí và 58 chủ đề. Nền tảng hỗ trợ đầy đủ các nghiệp vụ tìm kiếm, lọc đa tiêu chí, đánh dấu yêu thích, bình luận cộng đồng, quy trình đóng góp và kiểm duyệt câu hỏi nhiều bước, cũng như chế độ phiên phỏng vấn tùy chỉnh sử dụng bản sao dữ liệu độc lập.
- Hoàn thiện 13 điểm cuối API cho các chuỗi xử lý trí tuệ nhân tạo: Dịch vụ trí tuệ nhân tạo cung cấp trọn bộ các tác vụ từ biểu diễn ngữ nghĩa bằng mô hình multilingual-e5-base [3], đồng bộ chỉ mục vector, phát hiện câu hỏi tương tự, gợi ý 8 trường siêu dữ liệu, chọn lọc câu hỏi không tiêu tốn token của mô hình ngôn ngữ lớn dựa trên thuật toán MMR [4], đến trích xuất và cá nhân hóa hồ sơ ứng viên định dạng PDF hoặc DOCX. Bên cạnh đó, hệ thống còn hỗ trợ nhận dạng tiếng nói bằng Whisper và PhoWhisper [1], [2], phân tích âm thanh khách quan bằng thư viện Librosa [6] kết hợp phát hiện đoạn có tiếng nói và nhận diện từ đệm, chấm điểm câu trả lời và tổng hợp báo cáo lộ trình ôn tập.
- Cơ chế chấm điểm 3 khối tách biệt: Hệ thống áp dụng phương pháp đánh giá lai, tách bạch hoàn toàn ba khối kết quả gồm Điểm chuyên môn, Chỉ số trình bày âm thanh và Nhận xét giao tiếp, đồng thời loại bỏ hoàn toàn nhãn suy diễn tính cách. Quy trình chấm điểm sử dụng mô hình ngôn ngữ lớn đóng vai trò giám khảo theo tiêu chí thang rời rạc từ 0 đến 4 [5], còn tầng Python đảm nhiệm kiểm tra đầu vào, quy đổi sang thang từ 0 đến 100 và tính điểm tổng hợp cuối cùng theo trọng số cố định.
- Tối ưu tài nguyên vận hành trên phần cứng phổ thông: Kết quả thực nghiệm trên card đồ họa NVIDIA RTX 2050 dung lượng 4 GB VRAM cho thấy cấu hình lai gồm multilingual-e5-base chạy trên CPU kết hợp PhoWhisper Small chạy trên GPU ở chế độ FP16 chỉ tiêu thụ mức VRAM đỉnh 954,0 MB, còn trống 3.141,5 MB VRAM và tiêu thụ 3.012,2 MB bộ nhớ RAM. Mức tiêu thụ này giảm 52,9% so với cấu hình chạy đồng thời cả hai mô hình trên GPU vốn chiếm tới 2.026,0 MB VRAM, giúp hệ thống vận hành ổn định khi xử lý các tệp âm thanh dài từ 60 đến 300 giây mà không phát sinh lỗi tràn bộ nhớ.

## 5.2. Hạn chế của đề tài

Bên cạnh các kết quả đạt được, nghiên cứu vẫn còn một số hạn chế khách quan cần được ghi nhận và khắc phục trong các giai đoạn tiếp theo:

- Quy mô dữ liệu chuẩn và tập thẩm định còn khiêm tốn: Ngân hàng câu hỏi khởi tạo mới đạt 255 câu hỏi. Các bộ dữ liệu kiểm thử độ tương quan chấm điểm và trích xuất hồ sơ ứng viên mới dừng ở quy mô thử nghiệm nội bộ, chưa có hội đồng chuyên gia tuyển dụng độc lập chấm chéo trên tập mẫu lớn.
- Sai số nhận dạng tiếng nói với thuật ngữ song ngữ: Dù đã áp dụng cắt khoảng lặng bằng bộ phát hiện tiếng nói, tham số chống lặp và gợi ý từ khóa đầu vào, mô hình nhận dạng tiếng nói vẫn có thể nhận dạng sai một số thuật ngữ chuyên ngành Công nghệ thông tin pha trộn giữa tiếng Việt và tiếng Anh, hoặc khi âm thanh đầu vào có nhiễu nền mạnh.
- Phụ thuộc vào độ trễ và giới hạn của dịch vụ mô hình ngôn ngữ lớn bên ngoài: Các tác vụ suy luận văn bản như gợi ý siêu dữ liệu, chấm điểm theo tiêu chí và tổng hợp báo cáo hiện gọi qua cổng mô hình ngôn ngữ lớn tương thích chuẩn OpenAI là FreeLLMAPI Gateway, do đó thời gian phản hồi và độ ổn định chịu ảnh hưởng trực tiếp từ hạ tầng cung cấp mô hình bên ngoài.
- Chưa kiểm thử chịu tải với nhiều người dùng đồng thời: Hệ thống mới được kiểm thử chức năng, kiểm thử tích hợp và đo tài nguyên đơn luồng. Các tác vụ nặng như nhận dạng tiếng nói và chấm điểm hiện vẫn thực thi đồng bộ theo chu kỳ yêu cầu HTTP nên dễ gây nghẽn cổ chai khi nhiều ứng viên nộp bài cùng lúc.
- Phạm vi lĩnh vực còn giới hạn trong ngành Công nghệ thông tin: Bộ phân loại chuyên môn, tập từ khóa chuyên ngành và các mẫu tiêu chí chấm điểm hiện tại mới được thiết kế chuyên biệt cho nhóm vị trí thuộc ngành Công nghệ thông tin.

## 5.3. Hướng phát triển

Từ các hạn chế đã phân tích, hệ thống có thể được mở rộng và nâng cấp theo các hướng cụ thể sau:

- Triển khai hàng đợi tác vụ bất đồng bộ với Redis và Celery: Tách các tác vụ tốn thời gian xử lý như nhận dạng tiếng nói, phân tích âm thanh bằng Librosa, chấm điểm bằng mô hình ngôn ngữ lớn và tổng hợp báo cáo sang cơ chế hàng đợi bất đồng bộ kết hợp WebSocket hoặc Server-Sent Events để thông báo tiến độ theo thời gian thực, đồng thời tiến hành kiểm thử chịu tải đa người dùng.
- Bổ sung câu hỏi đào sâu động và phản hồi giọng nói thời gian thực: Phát triển cơ chế sinh câu hỏi đào sâu thích nghi trực tiếp theo lỗ hổng kiến thức vừa phát hiện trong câu trả lời của ứng viên, kết hợp mô hình tổng hợp tiếng nói có độ trễ thấp nhằm nâng cao tính chân thực của phiên phỏng vấn.
- Xây dựng tập dữ liệu thẩm định độc lập: Thu thập bộ câu trả lời mẫu có điểm chấm chéo từ các kỹ sư và nhà tuyển dụng để đánh giá hệ số tương quan Pearson và Spearman giữa hệ thống với con người, đồng thời tinh chỉnh danh sách từ khóa chuyên ngành nhằm cải thiện chất lượng nhận dạng tiếng nói song ngữ.
- Mở rộng đa lĩnh vực ngoài Công nghệ thông tin: Tận dụng thiết kế lược đồ và bộ phân loại linh hoạt để bổ sung ngân hàng câu hỏi và tiêu chí đánh giá cho các nhóm ngành khác như Kinh tế, Tài chính, Marketing và Quản trị nhân sự.
- Hoàn thiện đóng gói triển khai và giám sát vận hành: Xây dựng cấu hình Docker Compose thống nhất cho toàn bộ 4 thành phần gồm MySQL, FastAPI, Spring Boot và Next.js, kèm theo hệ thống giám sát chỉ số tài nguyên bằng Prometheus và Grafana để sẵn sàng triển khai trên môi trường máy chủ thực tế.

---

# TÀI LIỆU THAM KHẢO

[1] A. Radford, J. W. Kim, T. Xu, G. Brockman, C. McLeavey, and I. Sutskever, "Robust Speech Recognition via Large-Scale Weak Supervision," in *Proc. 40th Int. Conf. Machine Learning (ICML)*, 2023, pp. 28492–28518.

[2] T. Le, Q. Tran, T. Nguyen, V. Tran, L. Nguyen, and D. Q. Nguyen, "PhoWhisper: Automatic Speech Recognition for Vietnamese," in *Proc. 18th Conf. European Chapter of the Association for Computational Linguistics (EACL): System Demonstrations*, 2024, pp. 1–8.

[3] L. Wang, N. Yang, X. Huang, L. Yang, R. Majumder, and F. Wei, "Multilingual E5 Text Embeddings: A Technical Report," *arXiv preprint arXiv:2402.05672*, 2024.

[4] J. Carbonell and J. Goldstein, "The Use of MMR, Diversity-Based Reranking for Reordering Documents and Producing Summaries," in *Proc. 21st Annu. Int. ACM SIGIR Conf. Research and Development in Information Retrieval (SIGIR)*, 1998, pp. 335–336.

[5] L. Zheng et al., "Judging LLM-as-a-Judge with MT-Bench and Chatbot Arena," in *Advances in Neural Information Processing Systems (NeurIPS)*, vol. 36, 2023, pp. 46595–46623.

[6] B. McFee et al., "librosa: Audio and Music Signal Analysis in Python," in *Proc. 14th Python in Science Conf. (SciPy)*, 2015, pp. 18–25.

[7] T. Wolf et al., "Transformers: State-of-the-Art Natural Language Processing," in *Proc. Conf. Empirical Methods in Natural Language Processing (EMNLP): System Demonstrations*, 2020, pp. 38–45.

[8] Broadcom Inc., *Spring Boot Reference Documentation*. [Online]. Available: https://docs.spring.io/spring-boot/index.html.

[9] S. Ramírez, *FastAPI Documentation*. [Online]. Available: https://fastapi.tiangolo.com/.

[10] Vercel Inc., *Next.js Documentation*. [Online]. Available: https://nextjs.org/docs.

---

# PHỤ LỤC A. TỪ ĐIỂN DỮ LIỆU VÀ LƯỢC ĐỒ JSON

Phụ lục này trình bày đặc tả chi tiết hai hợp đồng dữ liệu cốt lõi được thống nhất trong hệ thống, gồm lược đồ câu hỏi phỏng vấn chuẩn và cấu trúc dữ liệu JSON đầu ra của chuỗi xử lý chấm điểm 3 khối.

## A.1. Lược đồ Lược đồ ngân hàng câu hỏi chuẩn

Bảng A.1 tổng hợp các trường dữ liệu chính quy định cấu trúc một bản ghi câu hỏi hợp lệ dùng để lưu trữ, kiểm duyệt và đồng bộ giữa dịch vụ trí tuệ nhân tạo với cơ sở dữ liệu MySQL.

**Bảng A.1. Các trường dữ liệu chính của Lược đồ ngân hàng câu hỏi chuẩn**

| Tên trường | Kiểu dữ liệu | Bắt buộc | Ràng buộc và giá trị cho phép | Mô tả chức năng |
|---|---|---|---|---|
| schema_version | Chuỗi ký tự | Không | Chuỗi định danh phiên bản lược đồ | Phiên bản lược đồ dữ liệu câu hỏi |
| question_id | Chuỗi ký tự | Có | Định dạng mã chữ in hoa, gạch dưới và số, ví dụ BE_API_001 | Mã định danh duy nhất và ổn định cho câu hỏi |
| question_text | Chuỗi ký tự | Có | Độ dài từ 10 đến 1.000 ký tự | Nội dung câu hỏi phỏng vấn rõ ràng, không mơ hồ |
| field_ids | Mảng chuỗi | Có | Tối thiểu 1 phần tử duy nhất theo bộ phân loại chuyên môn chuẩn | Danh sách mã lĩnh vực Công nghệ thông tin của câu hỏi |
| position_ids | Mảng chuỗi | Có | Tối thiểu 1 phần tử duy nhất theo bộ phân loại chuyên môn chuẩn | Danh sách mã vị trí tuyển dụng phù hợp |
| topic_ids | Mảng chuỗi | Có | Tối thiểu 1 phần tử duy nhất theo bộ phân loại chuyên môn chuẩn | Danh sách mã chủ đề kiến thức liên quan |
| question_type | Chuỗi ký tự | Có | TECHNICAL, BEHAVIORAL, EXPERIENCE, SCENARIO, PROBLEM_SOLVING, SYSTEM_DESIGN, DEEP_DIVE | Phân loại câu hỏi phỏng vấn |
| difficulty | Chuỗi ký tự | Có | EASY, MEDIUM, HARD | Độ khó nội tại của câu hỏi |
| applicable_levels | Mảng chuỗi | Có | Tập con của INTERN, FRESHER, JUNIOR, MIDDLE, SENIOR | Các cấp bậc ứng viên phù hợp với câu hỏi |
| cognitive_level | Chuỗi ký tự | Có | REMEMBER, UNDERSTAND, APPLY, ANALYZE, EVALUATE, CREATE | Bậc nhận thức theo thang Bloom |
| intent | Chuỗi ký tự | Có | Độ dài từ 5 đến 500 ký tự | Mục tiêu năng lực mà câu hỏi cần kiểm chứng |
| core_concepts | Mảng chuỗi | Có | Phần tử duy nhất; tối thiểu 1 mục khi ở trạng thái APPROVED | Các khái niệm cốt lõi cần kiểm đếm khi chấm điểm |
| expected_keywords | Mảng chuỗi | Có | Phần tử duy nhất; tối thiểu 1 mục khi ở trạng thái APPROVED | Từ khóa tham khảo hỗ trợ truy xuất và đánh giá |
| rubric_criteria | Mảng chuỗi | Có | Mỗi phần tử có tối thiểu 5 ký tự; tối thiểu 2 mục khi ở trạng thái APPROVED | Tiêu chí chấm điểm dành cho người duyệt và mô hình ngôn ngữ lớn |
| answer_outline | Chuỗi ký tự | Có | Tối đa 3.000 ký tự; tối thiểu 15 ký tự khi ở trạng thái APPROVED | Dàn ý câu trả lời tham khảo |
| follow_up_questions | Mảng chuỗi | Có | Phần tử duy nhất, mỗi câu có tối thiểu 5 ký tự | Danh sách câu hỏi đào sâu gợi ý |
| source | Chuỗi ký tự | Có | Độ dài từ 1 đến 200 ký tự | Nguồn gốc câu hỏi, ví dụ Team-authored |
| source_license | Chuỗi ký tự | Có | Độ dài từ 1 đến 100 ký tự | Điều kiện bản quyền và sử dụng, ví dụ Original |
| review_status | Chuỗi ký tự | Có | DRAFT, PENDING_REVIEW, APPROVED, REJECTED | Trạng thái của câu hỏi trong quy trình kiểm duyệt |
| review_notes | Chuỗi ký tự | Không | Tối đa 1.000 ký tự, mặc định là chuỗi rỗng | Ghi chú kiểm duyệt hoặc lý do từ chối |

Lược đồ trên áp dụng ràng buộc theo điều kiện nếu thì: chỉ khi câu hỏi chuyển sang trạng thái APPROVED thì hệ thống mới bắt buộc phải có đầy đủ danh sách khái niệm cốt lõi, từ khóa tham khảo, tối thiểu 2 tiêu chí chấm điểm và dàn ý câu trả lời đạt độ dài tối thiểu 15 ký tự. Cách thiết kế này vừa giữ sự linh hoạt ở bước đóng góp bản nháp, vừa bảo đảm chất lượng dữ liệu đầu vào cho chuỗi xử lý chấm điểm.

## A.2. Cấu trúc JSON đầu ra chấm điểm 3 khối

Bảng A.2 mô tả cấu trúc phản hồi của giao diện lập trình chấm điểm câu trả lời, thể hiện rõ sự tách biệt giữa ba khối đánh giá.

**Bảng A.2. Cấu trúc JSON đầu ra chấm điểm 3 khối**

| Khối dữ liệu và trường gốc | Các trường con chính | Kiểu dữ liệu | Ý nghĩa và quy tắc ràng buộc |
|---|---|---|---|
| Thông tin phiên và cổng tiền kiểm | session_mode, question_id, gate_decision, gate_reason, warnings | Chuỗi ký tự, giá trị rỗng, mảng chuỗi | Chế độ phiên STANDARD hoặc CUSTOM với question_id bằng rỗng ở chế độ CUSTOM; quyết định tiền kiểm gồm ANSWER, SKIP hoặc CLARIFY kèm cảnh báo phát sinh |
| Khối 1 content_evaluation: Điểm chuyên môn | content_score, relevance_score, keyword_score, completeness_score, final_score | Số thực từ 0,0 đến 100,0 | Các điểm thành phần và điểm tổng hợp chuyên môn do tầng Python quy đổi từ thang rời rạc từ 0 đến 4 và tính theo trọng số cố định |
| Khối 1 content_evaluation: Chi tiết và bằng chứng | criteria_scores, concept_checks, evidence, strengths, improvements, semantic_relevance_score, semantic_relevance_signal, is_follow_up, include_in_main_average | Mảng đối tượng, mảng chuỗi, số thực, chuỗi ký tự, giá trị luận lý | Chi tiết điểm từng tiêu chí, trạng thái khái niệm gồm COVERED, PARTIAL hoặc MISSING, trích dẫn lời thoại, tín hiệu ngữ nghĩa e5-base ở mức HIGH, MEDIUM, LOW hoặc UNAVAILABLE, cùng cờ loại trừ câu hỏi đào sâu khỏi điểm trung bình chính |
| Khối 2 delivery_metrics: Chỉ số trình bày | available, wpm, audio_duration_sec, speech_duration_sec, silence_ratio, long_pause_count, long_pause_duration_sec, filler_word_count, filler_word_ratio, pitch_mean_hz, pitch_std_hz, rms_mean, rms_std, observations | Giá trị luận lý, số thực, số nguyên, mảng chuỗi | Toàn bộ chỉ số âm thanh đo khách quan từ bộ phát hiện tiếng nói, thư viện Librosa và bộ đếm từ đệm; tách biệt hoàn toàn khỏi điểm chuyên môn và chỉ đưa ra nhận xét mô tả trung tính |
| Khối 3 communication_feedback: Nhận xét giao tiếp | structure_feedback, coherence_feedback, professional_tone_feedback, evidence | Chuỗi ký tự, mảng chuỗi | Nhận xét về cấu trúc trình bày, độ mạch lạc và ngôn ngữ chuyên nghiệp kèm bằng chứng từ lời thoại; cấu hình từ chối trường lạ nhằm ngăn chặn tuyệt đối nhãn suy diễn tính cách |
| Siêu dữ liệu truy vết | model_version, pipeline_version, prompt_version, rubric_version | Đối tượng siêu dữ liệu | Thông tin phiên bản mô hình, chuỗi xử lý, câu lệnh mẫu và bộ tiêu chí chấm điểm phục vụ kiểm toán và tái lập kết quả |

Cấu trúc dữ liệu trong Bảng A.2 bảo đảm ba nguyên tắc cốt lõi của hệ thống: không trộn chỉ số giọng nói vào điểm kiến thức chuyên môn, không suy diễn tâm lý hay tính cách của ứng viên, và mọi nhận định đánh giá đều gắn liền với bằng chứng trích xuất trực tiếp từ lời thoại.

---

# PHỤ LỤC B. HƯỚNG DẪN CÀI ĐẶT VÀ SỬ DỤNG HỆ THỐNG

## B.1. Yêu cầu môi trường cài đặt

Để triển khai và chạy thử nghiệm đầy đủ hệ thống Smart Interview System trên máy trạm cục bộ chạy hệ điều hành Windows hoặc Linux, môi trường cần đáp ứng các thành phần phần mềm và phần cứng sau:

- Cơ sở dữ liệu: Hệ quản trị cơ sở dữ liệu MySQL phiên bản 8.x đang hoạt động tại cổng mặc định 3306.
- Máy chủ Backend lõi: Bộ phát triển Java JDK phiên bản 21, sử dụng công cụ Maven Wrapper đi kèm sẵn trong mã nguồn dự án.
- Dịch vụ trí tuệ nhân tạo: Ngôn ngữ Python phiên bản 3.11 trở lên cùng thư viện xử lý âm thanh FFmpeg; khuyến nghị máy tính có card đồ họa NVIDIA hỗ trợ CUDA với tối thiểu 4 GB VRAM khi chạy mô hình nhận dạng tiếng nói cục bộ.
- Giao diện người dùng: Môi trường thực thi Node.js phiên bản 20 trở lên kèm trình quản lý gói npm.
- Cổng mô hình ngôn ngữ lớn: Khóa truy cập hợp lệ cho dịch vụ tương thích chuẩn OpenAI, mặc định kết nối tới FreeLLMAPI Gateway chạy cục bộ tại cổng 3001 hoặc nhà cung cấp thay thế được cấu hình qua tệp biến môi trường.

## B.2. Các bước cài đặt và khởi chạy hệ thống

Hệ thống bao gồm 4 thành phần chính cần được khởi tạo và vận hành theo đúng trình tự dưới đây để đảm bảo kết nối thông suốt giữa các tầng.

- Bước 1: Khởi tạo cơ sở dữ liệu MySQL. Người quản trị đăng nhập vào dịch vụ MySQL cục bộ, tạo cơ sở dữ liệu mang tên smart_interview_db và thực thi tệp kịch bản khởi tạo lược đồ có sẵn trong thư mục database của dự án để thiết lập đầy đủ các bảng dữ liệu cùng dữ liệu mẫu ban đầu.
- Bước 2: Cài đặt và cấu hình dịch vụ trí tuệ nhân tạo. Di chuyển vào thư mục ai, tạo môi trường ảo Python độc lập và cài đặt toàn bộ thư viện phụ thuộc từ tệp requirements.txt. Tiếp theo, sao chép tệp cấu hình mẫu thành tệp biến môi trường chính thức và điền các tham số cần thiết gồm khóa giao tiếp nội bộ, địa chỉ cổng mô hình ngôn ngữ lớn, khóa API và cấu hình thiết bị chạy mô hình nhúng cùng mô hình nhận dạng tiếng nói. Trong trường hợp cần xây dựng lại chỉ mục vector cho 255 câu hỏi, chạy kịch bản đồng bộ chỉ mục có sẵn trước khi khởi động dịch vụ.
- Bước 3: Cài đặt thư viện cho giao diện người dùng. Di chuyển vào thư mục frontend và tiến hành tải đầy đủ các gói thư viện giao diện bằng trình quản lý gói npm.
- Bước 4: Khởi chạy đồng thời 3 dịch vụ ứng dụng. Người dùng có thể thiết lập biến môi trường tài khoản cơ sở dữ liệu rồi chạy kịch bản khởi động nhanh đặt tại thư mục scripts của dự án để mở tự động cả ba dịch vụ. Ngoài ra, người dùng cũng có thể khởi chạy thủ công từng thành phần trên ba cửa sổ dòng lệnh riêng biệt theo thứ tự: đầu tiên khởi động dịch vụ trí tuệ nhân tạo FastAPI lắng nghe tại cổng 8000, tiếp theo khởi động máy chủ Backend Spring Boot lắng nghe tại cổng 8080, và cuối cùng khởi động giao diện người dùng Next.js tại cổng 3000.

## B.3. Luồng thao tác sử dụng cơ bản

Sau khi cả ba dịch vụ khởi động thành công, người dùng mở trình duyệt web, truy cập địa chỉ máy cục bộ tại cổng 3000 và thực hiện các thao tác theo trình tự sau:

1. Đăng ký và đăng nhập: Người dùng tạo tài khoản mới hoặc đăng nhập bằng tài khoản đã có để nhận mã phiên xác thực JWT và truy cập vào bảng điều khiển cá nhân.
2. Khám phá và đóng góp ngân hàng câu hỏi: Tại giao diện ngân hàng câu hỏi, người dùng có thể tìm kiếm và lọc câu hỏi theo lĩnh vực, vị trí, chủ đề hoặc độ khó, thực hiện đánh dấu yêu thích hoặc tham gia bình luận trao đổi. Khi đóng góp câu hỏi mới, người dùng nhập nội dung câu hỏi, kích hoạt chức năng trí tuệ nhân tạo gợi ý siêu dữ liệu, kiểm tra hoặc chỉnh sửa lại từng trường thông tin rồi gửi chờ quản trị viên phê duyệt.
3. Tải lên hồ sơ ứng viên: Ở bước tùy chọn trước khi luyện tập, ứng viên có thể tải lên tệp hồ sơ định dạng PDF hoặc DOCX để hệ thống tự động trích xuất kỹ năng, nhận diện khoảng trống kiến thức so với vị trí mục tiêu và cá nhân hóa danh sách câu hỏi phỏng vấn.
4. Thực hiện phiên phỏng vấn: Hệ thống cung cấp hai chế độ luyện tập linh hoạt. Với chế độ tiêu chuẩn STANDARD, ứng viên chọn vị trí, cấp bậc và chủ đề để bộ chọn câu hỏi tự động gợi ý danh sách câu hỏi phù hợp. Với chế độ tùy chỉnh CUSTOM, ứng viên tự nhập danh sách câu hỏi riêng và xác nhận nhanh bộ tiêu chí chấm điểm gợi ý từ trí tuệ nhân tạo để bắt đầu phiên luyện tập độc lập. Trong quá trình phỏng vấn, ứng viên trả lời từng câu hỏi bằng cách ghi âm trực tiếp qua micro để hệ thống chuyển giọng nói thành văn bản và phân tích âm thanh, hoặc nhập câu trả lời bằng văn bản trực tiếp.
5. Xem báo cáo kết quả và lộ trình ôn tập: Sau khi hoàn tất phiên phỏng vấn, hệ thống tổng hợp và hiển thị báo cáo chi tiết gồm 3 khối tách biệt là Điểm chuyên môn kèm bằng chứng trích dẫn, Chỉ số trình bày âm thanh và Nhận xét giao tiếp, cùng phần tổng kết điểm mạnh, điểm yếu và lộ trình ôn tập sắp xếp theo mức độ ưu tiên.
