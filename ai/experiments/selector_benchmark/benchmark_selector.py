"""Script benchmark lõi Question Selector v1 trên 255 câu hỏi thật (Tuần 4 — T4.15).

Chức năng chính:
- Nạp toàn bộ 255 câu hỏi trong `ai/datasets/question_bank/raw/*.jsonl` (giả lập trạng thái
  `APPROVED` trong bộ nhớ để đánh giá thuật toán, không chỉnh sửa tệp gốc) cùng `LocalEmbeddingIndex`
  (`intfloat/multilingual-e5-base`, 768 chiều) và `EmbeddingService` cục bộ.
- Chạy đánh giá trên 5 hồ sơ ứng viên giả lập (Java Backend Intern, Backend Junior có CV + History,
  Frontend Fresher, DevOps Junior có History, ML Engineer Middle).
- Đo và so sánh trực tiếp **Question Selector v1** vs **Random Baseline** (trung bình 20 lượt) trên
  5 chỉ số định lượng phục vụ luận văn:
  `Recall@K`, `nDCG@K`, `Topic Coverage`, `Repetition Rate` và `latency_ms`.
- Xuất kết quả JSON (`selector_benchmark_results.json`) và báo cáo Markdown
  (`selector_benchmark_report.md`).
"""

from __future__ import annotations

import glob
import json
import math
import random
import sys
import time
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

# Bảo đảm import được gói `app.*` khi chạy trực tiếp từ bất kỳ thư mục làm việc nào.
AI_ROOT = Path(__file__).resolve().parents[2]
if str(AI_ROOT) not in sys.path:
    sys.path.insert(0, str(AI_ROOT))

from app.pipelines.question_bank.embedding import cosine_similarity
from app.pipelines.question_bank.index_store import LocalEmbeddingIndex
from app.pipelines.question_selector import QuestionSelector, apply_hard_filters, compute_topic_quotas
from app.schemas.selector import (
    CandidateQuestionInput,
    HistoryQuestionInput,
    QuestionSelectionRequest,
)
from app.services.embedding_service import create_embedding_service

RAW_DATA_GLOB = AI_ROOT / "datasets" / "question_bank" / "raw" / "*.jsonl"
EMBEDDING_CACHE_DIR = AI_ROOT / "storage" / "embeddings"
OUTPUT_DIR = Path(__file__).resolve().parent
JSON_REPORT_PATH = OUTPUT_DIR / "selector_benchmark_results.json"
MD_REPORT_PATH = OUTPUT_DIR / "selector_benchmark_report.md"

REPETITION_THRESHOLD = 0.91
RANDOM_TRIALS = 20


@dataclass(frozen=True)
class BenchmarkProfile:
    """Mô tả một hồ sơ ứng viên giả lập dùng cho thực nghiệm Question Selector v1."""

    profile_id: str
    title: str
    description: str
    position_id: str
    target_level: str
    target_count: int
    topic_distribution: dict[str, float]
    cv_skills: list[str]
    cv_summary: str
    history_seed_topics: list[str]
    history_count: int = 0


def load_255_questions_as_approved() -> list[CandidateQuestionInput]:
    """Nạp toàn bộ câu hỏi từ `raw/*.jsonl` và giả lập `review_status='APPROVED'` trong RAM."""
    records: list[CandidateQuestionInput] = []
    for file_path in sorted(glob.glob(str(RAW_DATA_GLOB))):
        for line in Path(file_path).read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            obj = json.loads(line)
            obj["review_status"] = "APPROVED"
            records.append(CandidateQuestionInput.model_validate(obj))
    return records


def build_profiles() -> list[BenchmarkProfile]:
    """Khởi tạo 5 hồ sơ ứng viên giả lập đại diện cho nhiều vai trò và cấp độ IT."""
    return [
        BenchmarkProfile(
            profile_id="P1_JAVA_BACKEND_INTERN",
            title="Java Backend Intern",
            description="Thực tập sinh Java Backend cần nắm vững nền tảng Backend, SQL và cấu trúc dữ liệu.",
            position_id="BACKEND_DEVELOPER",
            target_level="INTERN",
            target_count=5,
            topic_distribution={"BACKEND": 0.4, "SQL": 0.4, "DATA_STRUCTURES_ALGORITHMS": 0.2},
            cv_skills=["Java", "Spring Boot", "SQL", "OOP", "HTTP"],
            cv_summary="Sinh viên năm 4 CNTT, làm đồ án web bằng Java Spring Boot và MySQL.",
            history_seed_topics=[],
            history_count=0,
        ),
        BenchmarkProfile(
            profile_id="P2_BACKEND_JUNIOR_CV_HISTORY",
            title="Backend Junior (có CV + History)",
            description="Ứng viên Backend Junior đã làm 1 buổi trước, CV mạnh REST API, SQL và System Design.",
            position_id="BACKEND_DEVELOPER",
            target_level="JUNIOR",
            target_count=6,
            topic_distribution={"REST_API": 0.34, "SQL": 0.33, "SYSTEM_DESIGN": 0.33},
            cv_skills=["REST", "SQL", "PostgreSQL", "Redis", "System Design", "Caching"],
            cv_summary="1.5 năm kinh nghiệm xây dựng REST API, tối ưu truy vấn SQL và caching với Redis.",
            history_seed_topics=["REST_API", "SQL", "SYSTEM_DESIGN"],
            history_count=3,
        ),
        BenchmarkProfile(
            profile_id="P3_FRONTEND_FRESHER",
            title="Frontend Fresher",
            description="Fresher Frontend tập trung vào nền tảng Web, Frontend và JavaScript.",
            position_id="FRONTEND_DEVELOPER",
            target_level="FRESHER",
            target_count=5,
            topic_distribution={"WEB": 0.4, "FRONTEND": 0.4, "JAVASCRIPT": 0.2},
            cv_skills=["JavaScript", "HTML", "CSS", "React", "DOM", "HTTP"],
            cv_summary="Fresher Frontend phát triển SPA bằng React, Next.js và tối ưu hiệu năng trình duyệt.",
            history_seed_topics=[],
            history_count=0,
        ),
        BenchmarkProfile(
            profile_id="P4_DEVOPS_JUNIOR_HISTORY",
            title="DevOps Engineer Junior (có History)",
            description="DevOps Junior tập trung CI/CD, Cloud và Docker, có lịch sử 2 câu ở buổi trước.",
            position_id="DEVOPS_ENGINEER",
            target_level="JUNIOR",
            target_count=5,
            topic_distribution={"CICD": 0.4, "CLOUD": 0.3, "DOCKER": 0.3},
            cv_skills=["Docker", "CI/CD", "Linux", "AWS", "Kubernetes"],
            cv_summary="Triển khai pipeline CI/CD GitHub Actions, container hóa Docker và vận hành dịch vụ Cloud.",
            history_seed_topics=["CICD", "DOCKER"],
            history_count=2,
        ),
        BenchmarkProfile(
            profile_id="P5_ML_ENGINEER_MIDDLE",
            title="ML Engineer Middle",
            description="Kỹ sư Machine Learning cấp độ Middle chuyên sâu ML, đánh giá mô hình và NLP.",
            position_id="ML_ENGINEER",
            target_level="MIDDLE",
            target_count=5,
            topic_distribution={"MACHINE_LEARNING": 0.4, "MODEL_EVALUATION": 0.3, "NLP": 0.3},
            cv_skills=["Machine Learning", "NLP", "Transformer", "F1-score", "PyTorch"],
            cv_summary="3 năm kinh nghiệm huấn luyện mô hình NLP tiếng Việt, đánh giá precision/recall và triển khai MLOps.",
            history_seed_topics=[],
            history_count=0,
        ),
    ]


def build_history_for_profile(
    profile: BenchmarkProfile,
    all_questions: list[CandidateQuestionInput],
) -> list[HistoryQuestionInput]:
    """Tạo danh sách lịch sử câu hỏi giả lập ổn định từ chính kho 255 câu cho hồ sơ có history."""
    if profile.history_count <= 0:
        return []
    history: list[HistoryQuestionInput] = []
    used_ids: set[str] = set()
    for topic in profile.history_seed_topics:
        for q in all_questions:
            if (
                q.question_id not in used_ids
                and profile.position_id in q.position_ids
                and topic in q.topic_ids
            ):
                history.append(
                    HistoryQuestionInput(
                        question_id=q.question_id,
                        question_text=q.question_text,
                        topic_ids=list(q.topic_ids),
                        days_ago=5,
                    )
                )
                used_ids.add(q.question_id)
                break
        if len(history) >= profile.history_count:
            break
    return history[: profile.history_count]


def compute_relevance_grade(
    candidate: CandidateQuestionInput,
    profile: BenchmarkProfile,
) -> int:
    """Chấm nhãn mức độ phù hợp chuẩn (0..3) dùng để tính `Recall@K` và `nDCG@K` khách quan."""
    grade = 0
    if profile.position_id in candidate.position_ids:
        grade += 1
    if set(candidate.topic_ids) & set(profile.topic_distribution.keys()):
        grade += 1
    if profile.target_level in candidate.applicable_levels:
        grade += 1
    return grade


def compute_recall_at_k(
    selected_ids: list[str],
    eligible_questions: list[CandidateQuestionInput],
    profile: BenchmarkProfile,
) -> float:
    """Tính `Recall@K` dựa trên tập câu hỏi phù hợp cao (`grade >= 3`) trong pool hợp lệ."""
    relevant_ids = {
        q.question_id
        for q in eligible_questions
        if compute_relevance_grade(q, profile) >= 3
    }
    if not relevant_ids:
        # Fallback về ngưỡng grade >= 2 nếu không có câu nào đạt trọn 3 tiêu chí.
        relevant_ids = {
            q.question_id
            for q in eligible_questions
            if compute_relevance_grade(q, profile) >= 2
        }
    if not relevant_ids:
        return 0.0
    denom = min(len(selected_ids), len(relevant_ids))
    if denom == 0:
        return 0.0
    hits = sum(1 for qid in selected_ids if qid in relevant_ids)
    return round(hits / denom, 4)


def compute_ndcg_at_k(
    selected_ids: list[str],
    eligible_questions: list[CandidateQuestionInput],
    profile: BenchmarkProfile,
) -> float:
    """Tính `nDCG@K` đo chất lượng xếp hạng của danh sách K câu hỏi được chọn."""
    if not selected_ids:
        return 0.0
    grade_map = {q.question_id: compute_relevance_grade(q, profile) for q in eligible_questions}
    dcg = sum(
        (2 ** grade_map.get(qid, 0) - 1) / math.log2(rank + 1)
        for rank, qid in enumerate(selected_ids, start=1)
    )
    ideal_grades = sorted(grade_map.values(), reverse=True)[: len(selected_ids)]
    idcg = sum(
        (2 ** g - 1) / math.log2(rank + 1)
        for rank, g in enumerate(ideal_grades, start=1)
    )
    if idcg <= 0:
        return 0.0
    return round(dcg / idcg, 4)


def compute_topic_coverage_score(
    selected_questions: list[CandidateQuestionInput],
    topic_quotas: dict[str, int],
) -> float:
    """Tính chỉ số `Topic Coverage` (mức độ hoàn thành trung bình quota của các chủ đề mục tiêu)."""
    if not topic_quotas:
        return 1.0 if selected_questions else 0.0
    counts: dict[str, int] = {topic: 0 for topic in topic_quotas}
    for q in selected_questions:
        for topic in q.topic_ids:
            norm = topic.strip().upper()
            if norm in counts:
                counts[norm] += 1
    ratios = [
        min(1.0, counts[topic] / target) if target > 0 else 1.0
        for topic, target in topic_quotas.items()
    ]
    return round(sum(ratios) / len(ratios), 4)


def compute_repetition_rate(
    selected_ids: list[str],
    history_ids: list[str],
    embedding_index: LocalEmbeddingIndex,
    *,
    threshold: float = REPETITION_THRESHOLD,
) -> float:
    """Tính `Repetition Rate` (tỷ lệ câu bị lặp ID hoặc vượt ngưỡng cosine với buổi hiện tại/lịch sử)."""
    if not selected_ids:
        return 0.0
    history_set = set(history_ids)
    vectors = {qid: embedding_index.get_vector(qid) for qid in set(selected_ids) | history_set}
    repeated_count = 0

    for idx, qid in enumerate(selected_ids):
        is_repeated = qid in history_set
        vec = vectors.get(qid)
        if not is_repeated and vec is not None:
            # Kiểm tra lặp ngữ nghĩa với lịch sử
            for hid in history_ids:
                hvec = vectors.get(hid)
                if hvec is not None and cosine_similarity(vec, hvec) >= threshold:
                    is_repeated = True
                    break
        if not is_repeated and vec is not None:
            # Kiểm tra lặp ngữ nghĩa với các câu trước đó ngay trong buổi hiện tại
            for prev_qid in selected_ids[:idx]:
                pvec = vectors.get(prev_qid)
                if pvec is not None and cosine_similarity(vec, pvec) >= threshold:
                    is_repeated = True
                    break
        if is_repeated:
            repeated_count += 1

    return round(repeated_count / len(selected_ids), 4)


def run_benchmark() -> dict[str, Any]:
    """Chạy toàn bộ benchmark 5 hồ sơ, so sánh Selector v1 với Random Baseline và lưu JSON/MD."""
    all_questions = load_255_questions_as_approved()
    q_by_id = {q.question_id: q for q in all_questions}

    index = LocalEmbeddingIndex(EMBEDDING_CACHE_DIR)
    loaded = index.load()
    if not loaded or index.count == 0:
        raise RuntimeError(
            f"Không tìm thấy LocalEmbeddingIndex tại '{EMBEDDING_CACHE_DIR}'. "
            "Hãy chạy `python scripts/build_question_embeddings.py` trước."
        )

    emb_service = create_embedding_service()
    emb_service.initialize()  # Warmup 1 lần để đo latency suy luận công bằng.
    selector = QuestionSelector(embedding_service=emb_service, embedding_index=index)

    profiles = build_profiles()
    profile_results: list[dict[str, Any]] = []
    rng = random.Random(42)

    for profile in profiles:
        history = build_history_for_profile(profile, all_questions)
        req = QuestionSelectionRequest(
            position_id=profile.position_id,
            topic_distribution=profile.topic_distribution,
            target_level=profile.target_level,  # type: ignore[arg-type]
            target_count=profile.target_count,
            cv_skills=profile.cv_skills,
            cv_summary=profile.cv_summary,
            candidates=all_questions,
            history=history,
            repetition_similarity_threshold=REPETITION_THRESHOLD,
        )

        # Lấy pool hợp lệ và quota chuẩn để tính metric khách quan.
        filter_res = apply_hard_filters(req)
        eligible = filter_res.eligible
        quotas = compute_topic_quotas(req, filter_res.required_topics)
        history_ids = [h.question_id for h in history]

        # 1. Chạy Question Selector v1 (đo latency_ms thực tế gồm cả embed query trên GPU/CPU).
        t0 = time.perf_counter()
        sel_resp = selector.select(req)
        latency_ms = round((time.perf_counter() - t0) * 1000.0, 2)

        sel_ids = [item.question_id for item in sel_resp.selected_questions]
        sel_objs = [q_by_id[qid] for qid in sel_ids]

        selector_metrics = {
            "recall_at_k": compute_recall_at_k(sel_ids, eligible, profile),
            "ndcg_at_k": compute_ndcg_at_k(sel_ids, eligible, profile),
            "topic_coverage": compute_topic_coverage_score(sel_objs, quotas),
            "repetition_rate": compute_repetition_rate(sel_ids, history_ids, index),
            "latency_ms": latency_ms,
        }

        # 2. Chạy Random Baseline (trung bình RANDOM_TRIALS lần chọn ngẫu nhiên trên cùng pool eligible).
        rand_recalls: list[float] = []
        rand_ndcgs: list[float] = []
        rand_covs: list[float] = []
        rand_reps: list[float] = []
        sample_k = min(profile.target_count, len(eligible))
        for _ in range(RANDOM_TRIALS):
            sample_objs = rng.sample(eligible, sample_k) if sample_k > 0 else []
            sample_ids = [q.question_id for q in sample_objs]
            rand_recalls.append(compute_recall_at_k(sample_ids, eligible, profile))
            rand_ndcgs.append(compute_ndcg_at_k(sample_ids, eligible, profile))
            rand_covs.append(compute_topic_coverage_score(sample_objs, quotas))
            rand_reps.append(compute_repetition_rate(sample_ids, history_ids, index))

        random_metrics = {
            "recall_at_k": round(sum(rand_recalls) / len(rand_recalls), 4),
            "ndcg_at_k": round(sum(rand_ndcgs) / len(rand_ndcgs), 4),
            "topic_coverage": round(sum(rand_covs) / len(rand_covs), 4),
            "repetition_rate": round(sum(rand_reps) / len(rand_reps), 4),
        }

        profile_results.append(
            {
                "profile_id": profile.profile_id,
                "title": profile.title,
                "position_id": profile.position_id,
                "target_level": profile.target_level,
                "target_count": profile.target_count,
                "history_count": len(history),
                "eligible_candidates": len(eligible),
                "selected_count": len(sel_ids),
                "selector": selector_metrics,
                "random_baseline": random_metrics,
                "warnings": [w.code for w in sel_resp.warnings],
                "difficulty_distribution": sel_resp.difficulty_distribution,
                "selected_questions": [
                    {
                        "order": item.order,
                        "question_id": item.question_id,
                        "difficulty": item.difficulty,
                        "topic_ids": item.topic_ids,
                        "final_score": item.final_score,
                        "question_text": item.question_text,
                    }
                    for item in sel_resp.selected_questions
                ],
            }
        )

    def _avg(group: str, key: str) -> float:
        """Tính trung bình một chỉ số trên toàn bộ 5 hồ sơ."""
        vals = [row[group][key] for row in profile_results]
        return round(sum(vals) / len(vals), 4)

    summary = {
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "dataset_size": len(all_questions),
        "indexed_vectors": index.count,
        "embedding_model": emb_service.model_name,
        "repetition_threshold": REPETITION_THRESHOLD,
        "random_trials_per_profile": RANDOM_TRIALS,
        "averages": {
            "selector": {
                "recall_at_k": _avg("selector", "recall_at_k"),
                "ndcg_at_k": _avg("selector", "ndcg_at_k"),
                "topic_coverage": _avg("selector", "topic_coverage"),
                "repetition_rate": _avg("selector", "repetition_rate"),
                "latency_ms": round(
                    sum(row["selector"]["latency_ms"] for row in profile_results) / len(profile_results),
                    2,
                ),
            },
            "random_baseline": {
                "recall_at_k": _avg("random_baseline", "recall_at_k"),
                "ndcg_at_k": _avg("random_baseline", "ndcg_at_k"),
                "topic_coverage": _avg("random_baseline", "topic_coverage"),
                "repetition_rate": _avg("random_baseline", "repetition_rate"),
            },
        },
        "profiles": profile_results,
    }

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    JSON_REPORT_PATH.write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    MD_REPORT_PATH.write_text(_render_markdown_report(summary), encoding="utf-8")
    return summary


def _render_markdown_report(summary: dict[str, Any]) -> str:
    """Biên soạn báo cáo Markdown trực quan phục vụ kiểm chứng và viết chương Thực nghiệm luận văn."""
    avg_sel = summary["averages"]["selector"]
    avg_rnd = summary["averages"]["random_baseline"]

    lines: list[str] = [
        "# Báo cáo Benchmark Question Selector v1 (Tuần 4 — T4.15)",
        "",
        f"- **Thời điểm chạy (UTC):** `{summary['generated_at_utc']}`",
        f"- **Kho dữ liệu thực nghiệm:** `{summary['dataset_size']}` câu hỏi (giả lập `review_status = APPROVED` trong RAM, giữ nguyên tệp gốc)",
        f"- **Chỉ mục vector cục bộ:** `{summary['indexed_vectors']}` vector (`{summary['embedding_model']}`, 0 token LLM)",
        f"- **Ngưỡng cảnh báo lặp ngữ nghĩa:** `cosine >= {summary['repetition_threshold']}`",
        f"- **So sánh đối chứng:** Random Baseline (trung bình `{summary['random_trials_per_profile']}` lượt trên cùng tập ứng viên hợp lệ)",
        "",
        "---",
        "",
        "## 1. Bảng tổng hợp trung bình trên 5 hồ sơ ứng viên",
        "",
        "| Phương pháp | Recall@K | nDCG@K | Topic Coverage | Repetition Rate | Latency TB (ms) |",
        "|---|---:|---:|---:|---:|---:|",
        (
            f"| **Question Selector v1** | **{avg_sel['recall_at_k']:.4f}** | **{avg_sel['ndcg_at_k']:.4f}** | "
            f"**{avg_sel['topic_coverage']:.4f}** | **{avg_sel['repetition_rate']:.4f}** | **{avg_sel['latency_ms']:.2f} ms** |"
        ),
        (
            f"| Random Baseline (20 lượt) | {avg_rnd['recall_at_k']:.4f} | {avg_rnd['ndcg_at_k']:.4f} | "
            f"{avg_rnd['topic_coverage']:.4f} | {avg_rnd['repetition_rate']:.4f} | — |"
        ),
        "",
        "---",
        "",
        "## 2. Kết quả chi tiết theo từng hồ sơ",
        "",
        "| Hồ sơ | Vị trí / Cấp độ | Eligible | Recall@K (Sel / Rand) | nDCG@K (Sel / Rand) | Topic Cov (Sel / Rand) | Rep Rate (Sel / Rand) | Latency (ms) | Warnings |",
        "|---|---|---:|---:|---:|---:|---:|---:|---|",
    ]

    for row in summary["profiles"]:
        s = row["selector"]
        r = row["random_baseline"]
        warn_str = ", ".join(row["warnings"]) if row["warnings"] else "Không"
        lines.append(
            f"| **{row['title']}** | `{row['position_id']}` / `{row['target_level']}` | {row['eligible_candidates']} | "
            f"**{s['recall_at_k']:.4f}** / {r['recall_at_k']:.4f} | "
            f"**{s['ndcg_at_k']:.4f}** / {r['ndcg_at_k']:.4f} | "
            f"**{s['topic_coverage']:.4f}** / {r['topic_coverage']:.4f} | "
            f"**{s['repetition_rate']:.4f}** / {r['repetition_rate']:.4f} | "
            f"{s['latency_ms']:.2f} | {warn_str} |"
        )

    lines.extend(["", "---", "", "## 3. Chi tiết bộ câu hỏi được chọn cho từng hồ sơ", ""])
    for row in summary["profiles"]:
        lines.append(f"### {row['profile_id']} — {row['title']} (`{row['target_level']}`, `K={row['target_count']}`)")
        lines.append(f"- **Phân bổ độ khó:** `{row['difficulty_distribution']}`")
        lines.append("")
        lines.append("| STT | Mã câu hỏi | Độ khó | Chủ đề | Điểm | Nội dung rút gọn |")
        lines.append("|---:|---|---|---|---:|---|")
        for q in row["selected_questions"]:
            snippet = q["question_text"].replace("|", "\\|")[:85]
            lines.append(
                f"| {q['order']} | `{q['question_id']}` | `{q['difficulty']}` | "
                f"`{', '.join(q['topic_ids'])}` | {q['final_score']:.4f} | {snippet}... |"
            )
        lines.append("")

    return "\n".join(lines)


if __name__ == "__main__":
    result = run_benchmark()
    print("=== BENCHMARK QUESTION SELECTOR V1 HOÀN TẤT ===")
    print("Averages (Selector v1):", result["averages"]["selector"])
    print("Averages (Random Base):", result["averages"]["random_baseline"])
    print("JSON report:", JSON_REPORT_PATH)
    print("MD report:  ", MD_REPORT_PATH)
