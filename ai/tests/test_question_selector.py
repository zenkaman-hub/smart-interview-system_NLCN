"""Bộ unit test cho lõi thuật toán Question Selector v1 (Tuần 4 — T4.13).

Chức năng chính:
- Kiểm thử từng thành phần độc lập và tích hợp end-to-end với `EmbeddingService` được mock hoàn toàn
  (không tải model thật, không gọi LLM):
  1. Kiểm tra Pydantic schema (`question_id: str`, `question_text`, `SelectorWeights`, `PipelineMeta`).
  2. Kiểm tra Hard Filter bắt buộc `review_status == "APPROVED"` (`DEC-005`), lọc metadata & loại `history`.
  3. Kiểm tra 4 thành phần điểm: `Relevance` (metadata + semantic + index cache), `Novelty`, `Diversity`
     (metadata + MMR), và `DifficultyFit`.
  4. Kiểm tra chọn tuần tự, phân bổ theo tỷ lệ chủ đề (`topic_distribution`) và sắp xếp `EASY -> MEDIUM -> HARD`.
  5. Kiểm tra Fallback và đủ 4 nhóm Warnings (`INSUFFICIENT_APPROVED_QUESTIONS`, `TOPIC_QUOTA_UNMET`,
     `DIFFICULTY_MISMATCH`, `POTENTIAL_CONTENT_REPETITION`) mà tuyệt đối không nhét câu chưa duyệt/lạc vị trí.
"""

from __future__ import annotations

import math
import tempfile
import unittest
from pathlib import Path

from pydantic import ValidationError

from app.pipelines.question_bank.embedding import BaseEmbeddingAdapter, InputType
from app.pipelines.question_bank.index_store import LocalEmbeddingIndex
from app.pipelines.question_selector import (
    QuestionSelector,
    apply_hard_filters,
    combine_weighted_score,
    compute_difficulty_fit_score,
    compute_diversity_score,
    compute_novelty_score,
    compute_relevance_score,
    compute_topic_quotas,
)
from app.schemas.selector import (
    CandidateQuestionInput,
    HistoryQuestionInput,
    QuestionSelectionRequest,
    ScoreComponents,
    SelectorWeights,
)
from app.services.embedding_service import EmbeddingService


class _MockEmbeddingAdapter(BaseEmbeddingAdapter):
    """Adapter embedding giả lập deterministic ánh xạ từ khóa sang vector 4 chiều đã chuẩn hóa L2."""

    def __init__(self, mapping: dict[str, list[float]] | None = None) -> None:
        """Khởi tạo adapter giả lập với bảng ánh xạ chuỗi con -> vector cố định."""
        self._mapping = mapping or {}
        self.encode_calls: list[tuple[list[str], InputType]] = []
        self._loaded = True

    @property
    def model_name(self) -> str:
        """Trả về tên mô hình giả lập dùng cho kiểm thử."""
        return "mock/e5-selector-test"

    @property
    def is_loaded(self) -> bool:
        """Luôn sẵn sàng trong môi trường unit test."""
        return self._loaded

    @property
    def dimension(self) -> int:
        """Trả về số chiều vector cố định (4) của adapter giả lập."""
        return 4

    def warmup(self) -> None:
        """Đánh dấu trạng thái đã nạp cho adapter giả lập."""
        self._loaded = True

    def _vector_for_text(self, text: str) -> list[float]:
        """Sinh vector 4 chiều xác định dựa trên từ khóa trong văn bản."""
        lower = text.lower()
        for key, raw_vec in self._mapping.items():
            if key.lower() in lower:
                norm = math.sqrt(sum(v * v for v in raw_vec)) or 1.0
                return [v / norm for v in raw_vec]
        # Vector mặc định theo 4 trục ngữ nghĩa: REST/API, SQL/DB, OS/Thread, Security/Auth
        raw = [
            1.0 if ("rest" in lower or "api" in lower or "http" in lower) else 0.1,
            1.0 if ("sql" in lower or "index" in lower or "database" in lower) else 0.1,
            1.0 if ("process" in lower or "thread" in lower or "os" in lower) else 0.1,
            1.0 if ("jwt" in lower or "auth" in lower or "security" in lower) else 0.1,
        ]
        norm = math.sqrt(sum(v * v for v in raw)) or 1.0
        return [v / norm for v in raw]

    def encode(
        self,
        texts: list[str],
        *,
        input_type: InputType = "passage",
        normalize: bool = True,
        batch_size: int = 32,
    ) -> list[list[float]]:
        """Mã hóa danh sách văn bản bằng vector giả lập và ghi lại lịch sử lệnh gọi."""
        self.encode_calls.append((list(texts), input_type))
        return [self._vector_for_text(text) for text in texts]


def _make_candidate(
    qid: str,
    text: str,
    *,
    positions: list[str] | None = None,
    topics: list[str] | None = None,
    qtype: str = "TECHNICAL",
    difficulty: str = "MEDIUM",
    levels: list[str] | None = None,
    cognitive: str | None = "ANALYZE",
    concepts: list[str] | None = None,
    keywords: list[str] | None = None,
    review_status: str = "APPROVED",
) -> CandidateQuestionInput:
    """Hàm tiện ích tạo nhanh một đối tượng `CandidateQuestionInput` hợp lệ cho bài kiểm thử."""
    return CandidateQuestionInput(
        question_id=qid,
        question_text=text,
        position_ids=positions if positions is not None else ["BACKEND_DEVELOPER"],
        topic_ids=topics if topics is not None else ["REST_API"],
        question_type=qtype,  # type: ignore[arg-type]
        difficulty=difficulty,  # type: ignore[arg-type]
        applicable_levels=levels if levels is not None else ["FRESHER", "JUNIOR"],  # type: ignore[arg-type]
        cognitive_level=cognitive,  # type: ignore[arg-type]
        core_concepts=concepts or ["REST", "HTTP"],
        expected_keywords=keywords or ["stateless", "status code"],
        review_status=review_status,  # type: ignore[arg-type]
    )


class TestQuestionSelectorV1(unittest.TestCase):
    """Tập kiểm thử đơn vị cho từng thành phần của Question Selector v1."""

    def test_schema_weights_must_sum_to_one(self) -> None:
        """Kiểm tra `SelectorWeights` từ chối bộ trọng số có tổng khác 1.0 và chấp nhận mặc định."""
        default_weights = SelectorWeights()
        self.assertAlmostEqual(
            default_weights.relevance
            + default_weights.novelty
            + default_weights.diversity
            + default_weights.difficulty_fit,
            1.0,
        )
        with self.assertRaises(ValidationError):
            SelectorWeights(relevance=0.5, novelty=0.5, diversity=0.2, difficulty_fit=0.2)

    def test_hard_filter_enforces_approved_and_metadata_and_history(self) -> None:
        """Kiểm tra Hard Filter chỉ giữ câu APPROVED (`DEC-005`), đúng metadata và loại câu trùng history."""
        candidates = [
            _make_candidate("Q_OK_1", "Giải thích REST API và HTTP methods.", review_status="APPROVED"),
            _make_candidate("Q_OK_1", "Bản trùng ID trong cùng đầu vào.", review_status="APPROVED"),
            _make_candidate("Q_DRAFT", "Câu nháp chưa duyệt.", review_status="DRAFT"),
            _make_candidate("Q_PENDING", "Câu đang chờ duyệt.", review_status="PENDING_REVIEW"),
            _make_candidate("Q_REJECTED", "Câu bị từ chối.", review_status="REJECTED"),
            _make_candidate("Q_HIST", "Câu đã làm ở buổi trước.", review_status="APPROVED"),
            _make_candidate(
                "Q_WRONG_POS",
                "Câu của vị trí Frontend.",
                positions=["FRONTEND_DEVELOPER"],
                review_status="APPROVED",
            ),
            _make_candidate(
                "Q_WRONG_TOPIC",
                "Câu sai chủ đề.",
                topics=["DEVOPS"],
                review_status="APPROVED",
            ),
            _make_candidate(
                "Q_WRONG_DIFF",
                "Câu quá khó ngoài bộ lọc.",
                difficulty="HARD",
                review_status="APPROVED",
            ),
            _make_candidate(
                "Q_WRONG_TYPE",
                "Câu hành vi ngoài bộ lọc.",
                qtype="BEHAVIORAL",
                review_status="APPROVED",
            ),
        ]

        req = QuestionSelectionRequest(
            position_id="BACKEND_DEVELOPER",
            topic_ids=["REST_API"],
            allowed_difficulties=["EASY", "MEDIUM"],
            allowed_question_types=["TECHNICAL"],
            target_count=5,
            candidates=candidates,
            history=[HistoryQuestionInput(question_id="Q_HIST")],
        )

        result = apply_hard_filters(req)
        self.assertEqual([c.question_id for c in result.eligible], ["Q_OK_1"])
        self.assertEqual(result.stats.rejected_unapproved, 3)
        self.assertEqual(result.stats.rejected_duplicate_candidate, 1)
        self.assertEqual(result.stats.rejected_history, 1)
        self.assertEqual(result.stats.rejected_position, 1)
        self.assertEqual(result.stats.rejected_topic, 1)
        self.assertEqual(result.stats.rejected_difficulty, 1)
        self.assertEqual(result.stats.rejected_question_type, 1)

    def test_relevance_uses_metadata_semantic_and_local_index_cache(self) -> None:
        """Kiểm tra Relevance kết hợp metadata + semantic similarity và ưu tiên đọc vector từ index cục bộ."""
        adapter = _MockEmbeddingAdapter()
        emb_service = EmbeddingService(adapter=adapter)

        q_api = _make_candidate(
            "Q_API",
            "Thiết kế REST API chuẩn HTTP và xử lý idempotency.",
            topics=["REST_API"],
            concepts=["REST", "HTTP", "Idempotency"],
            keywords=["REST", "HTTP"],
        )
        q_os = _make_candidate(
            "Q_OS",
            "Phân biệt process và thread trong hệ điều hành.",
            topics=["OPERATING_SYSTEMS"],
            concepts=["Process", "Thread"],
            keywords=["process", "thread"],
        )

        with tempfile.TemporaryDirectory() as tmp_dir:
            index = LocalEmbeddingIndex(Path(tmp_dir), model_name=adapter.model_name)
            index.sync_from_records(
                [
                    {
                        "question_id": q_api.question_id,
                        "question_text": q_api.question_text,
                        "topic_ids": q_api.topic_ids,
                        "position_ids": q_api.position_ids,
                        "review_status": "APPROVED",
                    },
                    {
                        "question_id": q_os.question_id,
                        "question_text": q_os.question_text,
                        "topic_ids": q_os.topic_ids,
                        "position_ids": q_os.position_ids,
                        "review_status": "APPROVED",
                    },
                ],
                emb_service,
                auto_save=False,
            )
            adapter.encode_calls.clear()

            req = QuestionSelectionRequest(
                position_id="BACKEND_DEVELOPER",
                topic_ids=["REST_API", "OPERATING_SYSTEMS"],
                cv_skills=["REST", "HTTP"],
                cv_summary="Kinh nghiệm xây dựng REST API với Spring Boot.",
                target_count=2,
                candidates=[q_api, q_os],
            )
            selector = QuestionSelector(embedding_service=emb_service, embedding_index=index)
            resp = selector.select(req)

            # Vì cả 2 câu đã có trong index, chỉ có đúng 1 lần gọi embed cho `query` (0 lần `passage`).
            passage_calls = [call for call in adapter.encode_calls if call[1] == "passage"]
            query_calls = [call for call in adapter.encode_calls if call[1] == "query"]
            self.assertEqual(len(passage_calls), 0)
            self.assertEqual(len(query_calls), 1)

            score_map = {item.question_id: item.score_components.relevance for item in resp.selected_questions}
            self.assertGreater(score_map["Q_API"], score_map["Q_OS"])

    def test_novelty_penalizes_candidate_similar_to_history(self) -> None:
        """Kiểm tra Novelty giảm mạnh với câu hỏi gần nghĩa lịch sử buổi trước so với câu hoàn toàn mới."""
        cand_near_hist = _make_candidate(
            "Q_NEAR",
            "Trình bày nguyên lý đánh index trong SQL database.",
            topics=["SQL"],
        )
        cand_fresh = _make_candidate(
            "Q_FRESH",
            "Cơ chế xác thực JWT và refresh token trong security.",
            topics=["SECURITY"],
        )
        history = [
            HistoryQuestionInput(
                question_id="H_SQL_1",
                question_text="Giải thích B-Tree index trong SQL database.",
                topic_ids=["SQL"],
                days_ago=3,
            )
        ]

        vec_sql = [0.0, 1.0, 0.0, 0.0]
        vec_near = [0.05, 0.9987, 0.0, 0.0]
        vec_sec = [0.0, 0.0, 0.0, 1.0]

        nov_near, sim_near = compute_novelty_score(
            cand_near_hist,
            history,
            candidate_vector=vec_near,
            history_vectors={"H_SQL_1": vec_sql},
        )
        nov_fresh, sim_fresh = compute_novelty_score(
            cand_fresh,
            history,
            candidate_vector=vec_sec,
            history_vectors={"H_SQL_1": vec_sql},
        )

        self.assertGreater(sim_near, 0.95)
        self.assertLess(sim_fresh, 0.1)
        self.assertLess(nov_near, nov_fresh)
        self.assertGreaterEqual(nov_fresh, 0.95)

    def test_diversity_mmr_prefers_diverse_topic_type_and_vector(self) -> None:
        """Kiểm tra Diversity (metadata + MMR) ưu tiên câu khác chủ đề/loại/vector so với câu đã chọn."""
        selected = [
            _make_candidate(
                "Q_SEL_1",
                "Giải thích REST API và trạng thái HTTP.",
                topics=["REST_API"],
                qtype="TECHNICAL",
                cognitive="UNDERSTAND",
            )
        ]
        cand_similar = _make_candidate(
            "Q_SIM",
            "REST API dùng các mã trạng thái HTTP nào?",
            topics=["REST_API"],
            qtype="TECHNICAL",
            cognitive="UNDERSTAND",
        )
        cand_diverse = _make_candidate(
            "Q_DIV",
            "Tối ưu truy vấn SQL khi bảng có hàng triệu dòng.",
            topics=["SQL"],
            qtype="PROBLEM_SOLVING",
            cognitive="EVALUATE",
        )

        vectors = {
            "Q_SEL_1": [1.0, 0.0, 0.0, 0.0],
            "Q_SIM": [0.98, 0.2, 0.0, 0.0],
            "Q_DIV": [0.0, 1.0, 0.0, 0.0],
        }

        div_sim, max_sim_1 = compute_diversity_score(
            cand_similar,
            selected,
            candidate_vector=vectors["Q_SIM"],
            selected_vectors=vectors,
        )
        div_diff, max_sim_2 = compute_diversity_score(
            cand_diverse,
            selected,
            candidate_vector=vectors["Q_DIV"],
            selected_vectors=vectors,
        )

        self.assertGreater(max_sim_1, 0.9)
        self.assertAlmostEqual(max_sim_2, 0.0)
        self.assertGreater(div_diff, div_sim)

    def test_difficulty_fit_matches_target_level_and_applicable_levels(self) -> None:
        """Kiểm tra DifficultyFit chấm cao câu EASY cho INTERN và câu HARD cho SENIOR."""
        q_easy_intern = _make_candidate(
            "Q_EASY",
            "Khái niệm HTTP GET và POST cơ bản.",
            difficulty="EASY",
            levels=["INTERN", "FRESHER"],
        )
        q_hard_senior = _make_candidate(
            "Q_HARD",
            "Thiết kế hệ thống phân tán đa vùng chịu lỗi cao.",
            difficulty="HARD",
            levels=["MIDDLE", "SENIOR"],
        )

        self.assertGreater(
            compute_difficulty_fit_score(q_easy_intern, "INTERN"),
            compute_difficulty_fit_score(q_hard_senior, "INTERN"),
        )
        self.assertGreater(
            compute_difficulty_fit_score(q_hard_senior, "SENIOR"),
            compute_difficulty_fit_score(q_easy_intern, "SENIOR"),
        )

        # Kiểm tra tổng hợp trọng số chuẩn 0.35 / 0.25 / 0.20 / 0.20
        comps = ScoreComponents(relevance=0.8, novelty=1.0, diversity=0.9, difficulty_fit=0.5)
        expected = round(0.35 * 0.8 + 0.25 * 1.0 + 0.20 * 0.9 + 0.20 * 0.5, 4)
        self.assertEqual(combine_weighted_score(comps, SelectorWeights()), expected)

    def test_sequential_topic_distribution_and_difficulty_ordering(self) -> None:
        """Kiểm tra phân bổ tỷ lệ chủ đề (60/40 trên 5 câu -> 3/2) và sắp xếp EASY -> MEDIUM -> HARD."""
        adapter = _MockEmbeddingAdapter()
        emb_service = EmbeddingService(adapter=adapter)
        selector = QuestionSelector(embedding_service=emb_service)

        candidates = [
            _make_candidate("API_1", "REST API cơ bản và HTTP methods.", topics=["REST_API"], difficulty="HARD"),
            _make_candidate("API_2", "REST API idempotency và retry.", topics=["REST_API"], difficulty="EASY"),
            _make_candidate("API_3", "Thiết kế phân trang REST API.", topics=["REST_API"], difficulty="MEDIUM"),
            _make_candidate("API_4", "Versioning trong REST API.", topics=["REST_API"], difficulty="MEDIUM"),
            _make_candidate("SQL_1", "SQL index và execution plan.", topics=["SQL"], difficulty="HARD"),
            _make_candidate("SQL_2", "SQL JOIN cơ bản.", topics=["SQL"], difficulty="EASY"),
            _make_candidate("SQL_3", "SQL transaction isolation levels.", topics=["SQL"], difficulty="MEDIUM"),
        ]

        req = QuestionSelectionRequest(
            position_id="BACKEND_DEVELOPER",
            topic_distribution={"REST_API": 0.6, "SQL": 0.4},
            target_level="JUNIOR",
            target_count=5,
            candidates=candidates,
            sort_order="DIFFICULTY_ASC",
        )

        quotas = compute_topic_quotas(req, ["REST_API", "SQL"])
        self.assertEqual(quotas, {"REST_API": 3, "SQL": 2})

        resp = selector.select(req)
        self.assertEqual(len(resp.selected_questions), 5)
        self.assertEqual(resp.meta.model_version, "mock/e5-selector-test")
        self.assertTrue(resp.meta.pipeline_version.startswith("question-selector-"))

        # Kiểm tra độ phủ chủ đề khớp 3 REST_API và 2 SQL
        cov_map = {item.topic_id: item for item in resp.topic_coverage}
        self.assertEqual(cov_map["REST_API"].selected_count, 3)
        self.assertEqual(cov_map["REST_API"].target_count, 3)
        self.assertEqual(cov_map["SQL"].selected_count, 2)
        self.assertEqual(cov_map["SQL"].target_count, 2)

        # Kiểm tra sắp xếp EASY -> MEDIUM -> HARD và order 1..5
        diff_rank = {"EASY": 0, "MEDIUM": 1, "HARD": 2}
        ranks = [diff_rank[item.difficulty] for item in resp.selected_questions]
        self.assertEqual(ranks, sorted(ranks))
        self.assertEqual([item.order for item in resp.selected_questions], [1, 2, 3, 4, 5])

        # Mọi câu được chọn đều có `selection_reason` không rỗng
        for item in resp.selected_questions:
            self.assertTrue(item.selection_reason.strip())

    def test_warnings_insufficient_approved_and_topic_unmet_no_silent_leak(self) -> None:
        """Kiểm tra cảnh báo thiếu câu APPROVED & thiếu quota chủ đề; tuyệt đối không nhét câu chưa duyệt/lạc vị trí."""
        selector = QuestionSelector()

        candidates = [
            _make_candidate("API_OK_1", "REST API cơ bản.", topics=["REST_API"], review_status="APPROVED"),
            _make_candidate("API_OK_2", "REST API nâng cao.", topics=["REST_API"], review_status="APPROVED"),
            _make_candidate("SQL_DRAFT", "SQL chưa duyệt.", topics=["SQL"], review_status="DRAFT"),
            _make_candidate("SQL_PENDING", "SQL chờ duyệt.", topics=["SQL"], review_status="PENDING_REVIEW"),
            _make_candidate(
                "SQL_WRONG_POS",
                "SQL của vị trí khác.",
                positions=["DATA_ENGINEER"],
                topics=["SQL"],
                review_status="APPROVED",
            ),
        ]

        req = QuestionSelectionRequest(
            position_id="BACKEND_DEVELOPER",
            topic_distribution={"REST_API": 0.5, "SQL": 0.5},
            target_level="JUNIOR",
            target_count=4,
            candidates=candidates,
        )

        resp = selector.select(req)
        selected_ids = [item.question_id for item in resp.selected_questions]

        # Chỉ chọn đúng 2 câu APPROVED đúng vị trí; không nhét câu DRAFT/PENDING/lạc vị trí
        self.assertEqual(selected_ids, ["API_OK_1", "API_OK_2"])
        warning_codes = {w.code for w in resp.warnings}
        self.assertIn("INSUFFICIENT_APPROVED_QUESTIONS", warning_codes)
        self.assertIn("TOPIC_QUOTA_UNMET", warning_codes)

    def test_warnings_difficulty_mismatch_and_content_repetition(self) -> None:
        """Kiểm tra phát cảnh báo `DIFFICULTY_MISMATCH` và `POTENTIAL_CONTENT_REPETITION` chính xác."""
        # Map để cả 2 câu ứng viên và lịch sử đều nằm rất sát nhau về ngữ nghĩa (cosine ~ 1.0)
        adapter = _MockEmbeddingAdapter(
            mapping={
                "lock": [1.0, 0.0, 0.0, 0.0],
                "deadlock": [0.99, 0.1, 0.0, 0.0],
            }
        )
        emb_service = EmbeddingService(adapter=adapter)
        selector = QuestionSelector(embedding_service=emb_service)

        candidates = [
            _make_candidate(
                "Q_HARD_1",
                "Phân tích deadlock và chiến lược phát hiện lock trong hệ điều hành.",
                topics=["OPERATING_SYSTEMS"],
                difficulty="HARD",
                levels=["SENIOR"],
            ),
            _make_candidate(
                "Q_HARD_2",
                "Giải thích cơ chế phòng tránh deadlock khi nhiều luồng giữ lock.",
                topics=["OPERATING_SYSTEMS"],
                difficulty="HARD",
                levels=["SENIOR"],
            ),
        ]

        req = QuestionSelectionRequest(
            position_id="BACKEND_DEVELOPER",
            topic_ids=["OPERATING_SYSTEMS"],
            target_level="INTERN",  # Lệch rõ với câu HARD/SENIOR
            target_count=2,
            candidates=candidates,
            history=[
                HistoryQuestionInput(
                    question_id="H_OS_LOCK",
                    question_text="Deadlock xảy ra khi nào khi dùng lock?",
                    topic_ids=["OPERATING_SYSTEMS"],
                    days_ago=2,
                )
            ],
            repetition_similarity_threshold=0.85,
        )

        resp = selector.select(req)
        warning_codes = {w.code for w in resp.warnings}
        self.assertIn("DIFFICULTY_MISMATCH", warning_codes)
        self.assertIn("POTENTIAL_CONTENT_REPETITION", warning_codes)


if __name__ == "__main__":
    unittest.main()
