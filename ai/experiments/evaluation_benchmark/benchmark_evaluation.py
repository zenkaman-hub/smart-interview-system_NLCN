"""Script benchmark độ chính xác (MAE/RMSE) và độ ổn định nhiều lần chạy cho pipeline Chấm điểm (`DEC-007`).

Chức năng chính:
- Đọc bộ dữ liệu mẫu có nhãn chuẩn (`labeled_answers.v1.jsonl`).
- Hỗ trợ 2 chế độ chạy:
  1. `--dry-run`: kiểm tra nhanh Pre-check Gate, chọn rubric và hợp lệ dữ liệu nhãn (0 gọi LLM).
  2. Chạy thực tế qua `LLMClient` (`--runs N`, `--model ...`, `--with-embedding`) để đo:
     - Tỷ lệ phân loại đúng Pre-check Gate (`ANSWER`/`SKIP`/`CLARIFY`).
     - Sai số tuyệt đối trung bình (`MAE`) và `RMSE` so với `human_final_score`.
     - Độ ổn định giữa các lần chạy (`mean_max_spread`: độ lệch tối đa trung bình giữa các run).
- Xuất báo cáo kết quả ra JSON để lưu vết thực nghiệm Tuần 7.
"""

from __future__ import annotations

import argparse
import json
import math
import statistics
import sys
import time
from pathlib import Path
from typing import Any

# Đảm bảo import được `app.*` khi chạy trực tiếp từ thư mục gốc hoặc `ai/`
AI_ROOT = Path(__file__).resolve().parents[2]
if str(AI_ROOT) not in sys.path:
    sys.path.insert(0, str(AI_ROOT))

from app.pipelines.answer_evaluation import run_precheck_gate, select_rubric_template
from app.schemas.evaluation import AnswerEvaluationRequest
from app.services.embedding_service import get_embedding_service
from app.services.evaluation_service import EvaluationService
from app.services.llm_client import create_llm_client

DEFAULT_DATASET_PATH = Path(__file__).resolve().parent / "labeled_answers.v1.jsonl"
DEFAULT_OUTPUT_PATH = Path(__file__).resolve().parent / "evaluation_benchmark_results.json"


def load_labeled_samples(dataset_path: Path) -> list[dict[str, Any]]:
    """Đọc danh sách mẫu có nhãn từ tệp JSONL."""
    samples: list[dict[str, Any]] = []
    with dataset_path.open("r", encoding="utf-8") as fh:
        for line_no, line in enumerate(fh, start=1):
            stripped = line.strip()
            if not stripped:
                continue
            try:
                samples.append(json.loads(stripped))
            except json.JSONDecodeError as exc:
                raise ValueError(f"Lỗi cú pháp JSON tại dòng {line_no}: {exc}") from exc
    return samples


def compute_mae_rmse(predictions: list[float], targets: list[float]) -> tuple[float, float]:
    """Tính sai số tuyệt đối trung bình (MAE) và căn bậc hai sai số toàn phương trung bình (RMSE)."""
    if not predictions or len(predictions) != len(targets):
        return 0.0, 0.0
    abs_errors = [abs(p - t) for p, t in zip(predictions, targets)]
    sq_errors = [(p - t) ** 2 for p, t in zip(predictions, targets)]
    mae = round(sum(abs_errors) / len(abs_errors), 2)
    rmse = round(math.sqrt(sum(sq_errors) / len(sq_errors)), 2)
    return mae, rmse


def run_dry_check(samples: list[dict[str, Any]]) -> dict[str, Any]:
    """Chạy kiểm tra nhanh Pre-check Gate và Rubric selection trên toàn bộ tập nhãn (0 token LLM)."""
    gate_matches = 0
    rubric_matches = 0
    details: list[dict[str, Any]] = []

    for sample in samples:
        req = AnswerEvaluationRequest.model_validate(sample["request"])
        precheck = run_precheck_gate(req.transcript)
        rubric = select_rubric_template(req.question_type, is_follow_up=req.is_follow_up)

        gate_ok = precheck.decision == sample["expected_gate"]
        rubric_ok = rubric.version == sample["expected_rubric"]
        gate_matches += int(gate_ok)
        rubric_matches += int(rubric_ok)

        details.append(
            {
                "sample_id": sample["sample_id"],
                "category": sample["category"],
                "expected_gate": sample["expected_gate"],
                "actual_gate": precheck.decision,
                "gate_ok": gate_ok,
                "expected_rubric": sample["expected_rubric"],
                "actual_rubric": rubric.version,
                "rubric_ok": rubric_ok,
            }
        )

    total = len(samples)
    return {
        "mode": "dry_run",
        "total_samples": total,
        "gate_accuracy": round(gate_matches / total, 4) if total else 0.0,
        "rubric_accuracy": round(rubric_matches / total, 4) if total else 0.0,
        "details": details,
    }


def run_live_benchmark(
    samples: list[dict[str, Any]],
    *,
    runs: int = 2,
    model: str | None = None,
    with_embedding: bool = False,
) -> dict[str, Any]:
    """Chạy benchmark thực tế qua `LLMClient` nhiều lần để đo MAE, RMSE và độ ổn định."""
    llm_client = create_llm_client()
    embedding_service = get_embedding_service() if with_embedding else None
    service = EvaluationService()

    mean_predictions: list[float] = []
    human_targets: list[float] = []
    spreads: list[float] = []
    gate_correct = 0
    sample_reports: list[dict[str, Any]] = []

    for sample in samples:
        req_dict = dict(sample["request"])
        if model:
            req_dict["model"] = model
        req = AnswerEvaluationRequest.model_validate(req_dict)

        run_scores: list[float] = []
        run_latencies: list[float] = []
        last_gate = ""
        last_rubric = ""

        for _ in range(max(1, runs)):
            t0 = time.perf_counter()
            res = service.evaluate_answer(req, llm_client, embedding_service=embedding_service)
            run_latencies.append(round((time.perf_counter() - t0) * 1000.0, 2))
            run_scores.append(res.content_evaluation.final_score)
            last_gate = res.gate_decision
            last_rubric = res.meta.rubric_version or ""

        avg_score = round(statistics.mean(run_scores), 2)
        spread = round(max(run_scores) - min(run_scores), 2) if len(run_scores) > 1 else 0.0
        human_score = float(sample["human_final_score"])

        mean_predictions.append(avg_score)
        human_targets.append(human_score)
        spreads.append(spread)
        if last_gate == sample["expected_gate"]:
            gate_correct += 1

        sample_reports.append(
            {
                "sample_id": sample["sample_id"],
                "category": sample["category"],
                "human_final_score": human_score,
                "run_scores": run_scores,
                "mean_predicted_score": avg_score,
                "abs_error": round(abs(avg_score - human_score), 2),
                "max_spread": spread,
                "gate_decision": last_gate,
                "rubric_version": last_rubric,
                "avg_latency_ms": round(statistics.mean(run_latencies), 2),
            }
        )

    mae, rmse = compute_mae_rmse(mean_predictions, human_targets)
    return {
        "mode": "live",
        "model_override": model or "default",
        "runs_per_sample": runs,
        "with_embedding": with_embedding,
        "total_samples": len(samples),
        "gate_accuracy": round(gate_correct / len(samples), 4) if samples else 0.0,
        "mae": mae,
        "rmse": rmse,
        "mean_max_spread": round(statistics.mean(spreads), 2) if spreads else 0.0,
        "samples": sample_reports,
    }


def main() -> None:
    """Điểm vào CLI để chạy dry-run hoặc live benchmark cho pipeline đánh giá câu trả lời."""
    parser = argparse.ArgumentParser(description="Benchmark Answer Evaluation Pipeline (DEC-007).")
    parser.add_argument("--dataset", type=Path, default=DEFAULT_DATASET_PATH)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT_PATH)
    parser.add_argument("--dry-run", action="store_true", help="Chỉ kiểm tra Pre-check Gate & Rubric (0 gọi LLM).")
    parser.add_argument("--runs", type=int, default=2, help="Số lần chạy lặp lại mỗi mẫu để đo độ ổn định.")
    parser.add_argument("--model", type=str, default=None, help="Override tên model LLM.")
    parser.add_argument("--with-embedding", action="store_true", help="Bật Semantic Check với e5-base.")
    args = parser.parse_args()

    samples = load_labeled_samples(args.dataset)
    if args.dry_run:
        report = run_dry_check(samples)
    else:
        report = run_live_benchmark(
            samples,
            runs=args.runs,
            model=args.model,
            with_embedding=args.with_embedding,
        )

    args.output.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({k: v for k, v in report.items() if k not in ("details", "samples")}, ensure_ascii=False, indent=2))
    print(f"Đã lưu báo cáo tại: {args.output}")


if __name__ == "__main__":
    main()
