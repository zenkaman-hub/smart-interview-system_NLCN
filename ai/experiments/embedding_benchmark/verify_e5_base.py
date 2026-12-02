"""Script kiểm chứng và đánh giá ban đầu mô hình `intfloat/multilingual-e5-base` (T3.4).

Chức năng chính:
- Khởi tạo mô hình `intfloat/multilingual-e5-base` qua `SentenceTransformerAdapter`.
- Kiểm tra xử lý tiếng Việt có dấu, thuật ngữ IT song ngữ và tiền tố E5 (`query:` / `passage:`).
- So sánh độ tương đồng cosine giữa các cặp câu hỏi cùng nghĩa và khác chủ đề.
- Đo kích thước vector, RAM (RSS), VRAM (nếu có CUDA) và thời gian suy luận trên GPU/CPU.
- Xuất kết quả dạng JSON để tổng hợp báo cáo hiệu năng ban đầu.
"""

from __future__ import annotations

import gc
import json
import math
import os
import sys
import time
from pathlib import Path
from typing import Any

AI_ROOT = Path(__file__).resolve().parents[2]
if str(AI_ROOT) not in sys.path:
    sys.path.insert(0, str(AI_ROOT))

from app.pipelines.question_bank.embedding import (  # noqa: E402
    SentenceTransformerAdapter,
    cosine_similarity,
)

# Cặp câu hỏi có nội dung giống nhau / diễn đạt lại (paraphrase)
SIMILAR_PAIRS: list[tuple[str, str]] = [
    (
        "Trình bày sự khác nhau giữa process và thread trong hệ điều hành.",
        "Phân biệt tiến trình (process) và luồng (thread) trong OS.",
    ),
    (
        "REST API và SOAP API khác nhau như thế nào?",
        "So sánh điểm khác biệt giữa kiến trúc REST và giao thức SOAP.",
    ),
    (
        "Index trong cơ sở dữ liệu quan hệ hoạt động ra sao và khi nào không nên đánh index?",
        "Cơ chế hoạt động của chỉ mục (index) trong SQL là gì và nhược điểm khi lạm dụng index?",
    ),
    (
        "Giải thích cơ chế phòng chống SQL Injection trong ứng dụng backend.",
        "Làm thế nào để ngăn chặn lỗ hổng tấn công SQL Injection khi truy vấn cơ sở dữ liệu?",
    ),
]

# Cặp câu hỏi khác chủ đề hoàn toàn
DIFFERENT_TOPIC_PAIRS: list[tuple[str, str]] = [
    (
        "Trình bày sự khác nhau giữa process và thread trong hệ điều hành.",
        "CSS Flexbox và CSS Grid khác nhau ở điểm nào khi dàn trang web?",
    ),
    (
        "Giải thích cơ chế phòng chống SQL Injection trong ứng dụng backend.",
        "Overfitting trong Machine Learning là gì và các cách giảm overfitting?",
    ),
    (
        "Docker container khác gì so với máy ảo (Virtual Machine)?",
        "Hãy kể về một lần bạn giải quyết xung đột trong nhóm dự án.",
    ),
    (
        "Sự khác nhau giữa TCP và UDP trong tầng giao vận mạng máy tính là gì?",
        "Nguyên tắc thiết kế giao diện người dùng responsive trên thiết bị di động là gì?",
    ),
]

# Tập 32 câu hỏi tiếng Việt đa lĩnh vực để đo tốc độ batch
BENCHMARK_BATCH_TEXTS: list[str] = [
    "Trình bày sự khác nhau giữa process và thread.",
    "REST API và SOAP API khác nhau như thế nào?",
    "Giải thích nguyên lý SOLID trong lập trình hướng đối tượng.",
    "Transaction và tính chất ACID trong cơ sở dữ liệu quan hệ là gì?",
    "Phân biệt INNER JOIN, LEFT JOIN và FULL OUTER JOIN trong SQL.",
    "Deadlock là gì và làm sao để phòng tránh deadlock?",
    "Cơ chế Garbage Collection trong Java hoạt động như thế nào?",
    "Sự khác nhau giữa authentication và authorization (JWT, OAuth2).",
    "Docker image và Docker container khác nhau ở điểm nào?",
    "CI/CD là gì và mang lại lợi ích gì cho quy trình phát triển phần mềm?",
    "Giải thích mô hình 7 tầng OSI và vai trò của tầng Transport.",
    "Phân biệt HTTP và HTTPS, cơ chế bắt tay TLS diễn ra ra sao?",
    "Tấn công XSS và CSRF khác nhau như thế nào? Cách phòng chống?",
    "Độ phức tạp thời gian của thuật toán QuickSort và MergeSort là bao nhiêu?",
    "Hash Table xử lý va chạm (collision) bằng những phương pháp nào?",
    "Bias-Variance tradeoff trong học máy có ý nghĩa gì?",
    "Khi nào nên dùng Precision, Recall và F1-score thay vì Accuracy?",
    "Sự khác biệt giữa Microservices và Monolithic Architecture là gì?",
    "Message Queue như Kafka hoặc RabbitMQ giải quyết bài toán nào?",
    "Caching bằng Redis có những chiến lược cập nhật cache nào phổ biến?",
    "Phân biệt SQL và NoSQL, khi nào nên chọn MongoDB thay vì MySQL?",
    "Giải thích cơ chế Event Loop trong JavaScript/Node.js.",
    "React Virtual DOM hoạt động như thế nào để tối ưu render?",
    "Unit test, Integration test và End-to-End test khác nhau ra sao?",
    "CAP theorem trong hệ thống phân tán phát biểu điều gì?",
    "Load Balancer tầng 4 và tầng 7 khác nhau ở điểm nào?",
    "Kubernetes Pod, Deployment và Service có vai trò gì?",
    "Giải thích nguyên lý hoạt động của Git rebase so với Git merge.",
    "Clean Architecture tách các tầng phụ thuộc như thế nào?",
    "Kỹ thuật Normalization (1NF, 2NF, 3NF) trong thiết kế CSDL là gì?",
    "Làm thế nào để tối ưu một câu truy vấn SQL chạy chậm trên bảng triệu dòng?",
    "Hãy mô tả một sự cố production khó nhất bạn từng xử lý và bài học rút ra.",
]


def _get_ram_mb() -> float:
    """Đo dung lượng RAM (RSS) hiện tại của tiến trình theo đơn vị MB."""
    import psutil  # type: ignore[import-not-found]

    process = psutil.Process(os.getpid())
    return round(process.memory_info().rss / (1024 * 1024), 2)


def _get_vram_stats_mb() -> dict[str, float] | None:
    """Đo dung lượng VRAM đang cấp phát và đỉnh cấp phát của GPU CUDA (MB)."""
    import torch  # type: ignore[import-not-found]

    if not torch.cuda.is_available():
        return None
    return {
        "allocated_mb": round(torch.cuda.memory_allocated() / (1024 * 1024), 2),
        "reserved_mb": round(torch.cuda.memory_reserved() / (1024 * 1024), 2),
        "max_allocated_mb": round(torch.cuda.max_memory_allocated() / (1024 * 1024), 2),
    }


def benchmark_on_device(model_name: str, device: str) -> dict[str, Any]:
    """Đo thời gian nạp mô hình, RAM/VRAM, kích thước vector và tốc độ suy luận trên một thiết bị."""
    import torch  # type: ignore[import-not-found]

    gc.collect()
    if torch.cuda.is_available():
        torch.cuda.empty_cache()
        torch.cuda.reset_peak_memory_stats()

    ram_before_mb = _get_ram_mb()

    adapter = SentenceTransformerAdapter(model_name=model_name, device=device)
    t0 = time.perf_counter()
    adapter.warmup()
    load_seconds = round(time.perf_counter() - t0, 3)

    dim = adapter.dimension
    ram_after_load_mb = _get_ram_mb()
    vram_after_load = _get_vram_stats_mb() if adapter.device.startswith("cuda") else None

    # Đo độ trễ 1 câu truy vấn đơn (warmup 1 lần rồi đo trung bình 5 lần)
    single_text = ["Trình bày sự khác nhau giữa process và thread trong hệ điều hành."]
    _ = adapter.encode(single_text, input_type="query", normalize=True)
    if adapter.device.startswith("cuda"):
        torch.cuda.synchronize()

    single_times_ms: list[float] = []
    for _ in range(5):
        t_start = time.perf_counter()
        vec = adapter.encode(single_text, input_type="query", normalize=True)
        if adapter.device.startswith("cuda"):
            torch.cuda.synchronize()
        single_times_ms.append((time.perf_counter() - t_start) * 1000.0)

    l2_norm = round(math.sqrt(sum(x * x for x in vec[0])), 6)

    # Đo tốc độ batch 32 câu hỏi
    t_batch_start = time.perf_counter()
    batch_vecs = adapter.encode(
        BENCHMARK_BATCH_TEXTS,
        input_type="passage",
        normalize=True,
        batch_size=32,
    )
    if adapter.device.startswith("cuda"):
        torch.cuda.synchronize()
    batch_ms = round((time.perf_counter() - t_batch_start) * 1000.0, 2)
    throughput = round(len(BENCHMARK_BATCH_TEXTS) / (batch_ms / 1000.0), 2)

    ram_after_infer_mb = _get_ram_mb()
    vram_after_infer = _get_vram_stats_mb() if adapter.device.startswith("cuda") else None

    result: dict[str, Any] = {
        "requested_device": device,
        "resolved_device": adapter.device,
        "dimension": dim,
        "sample_l2_norm": l2_norm,
        "load_seconds": load_seconds,
        "single_query_avg_ms": round(sum(single_times_ms) / len(single_times_ms), 2),
        "single_query_min_ms": round(min(single_times_ms), 2),
        "batch_32_ms": batch_ms,
        "batch_32_throughput_qps": throughput,
        "batch_output_count": len(batch_vecs),
        "ram_before_mb": ram_before_mb,
        "ram_after_load_mb": ram_after_load_mb,
        "ram_after_infer_mb": ram_after_infer_mb,
        "ram_delta_mb": round(ram_after_infer_mb - ram_before_mb, 2),
        "vram_after_load_mb": vram_after_load,
        "vram_after_infer_mb": vram_after_infer,
    }

    # Giải phóng bộ nhớ trước khi benchmark thiết bị tiếp theo
    del adapter
    gc.collect()
    if torch.cuda.is_available():
        torch.cuda.empty_cache()

    return result


def evaluate_semantic_quality(model_name: str, device: str) -> dict[str, Any]:
    """Đánh giá khả năng phân biệt cặp câu hỏi tiếng Việt giống nhau và khác chủ đề."""
    adapter = SentenceTransformerAdapter(model_name=model_name, device=device)

    similar_results: list[dict[str, Any]] = []
    for q_text, p_text in SIMILAR_PAIRS:
        q_vec = adapter.encode([q_text], input_type="query", normalize=True)[0]
        p_vec = adapter.encode([p_text], input_type="passage", normalize=True)[0]
        sim_qp = round(cosine_similarity(q_vec, p_vec), 4)

        p1_vec = adapter.encode([q_text], input_type="passage", normalize=True)[0]
        sim_pp = round(cosine_similarity(p1_vec, p_vec), 4)
        similar_results.append(
            {
                "text_a": q_text,
                "text_b": p_text,
                "cosine_query_passage": sim_qp,
                "cosine_passage_passage": sim_pp,
            }
        )

    different_results: list[dict[str, Any]] = []
    for q_text, p_text in DIFFERENT_TOPIC_PAIRS:
        q_vec = adapter.encode([q_text], input_type="query", normalize=True)[0]
        p_vec = adapter.encode([p_text], input_type="passage", normalize=True)[0]
        sim_qp = round(cosine_similarity(q_vec, p_vec), 4)

        p1_vec = adapter.encode([q_text], input_type="passage", normalize=True)[0]
        sim_pp = round(cosine_similarity(p1_vec, p_vec), 4)
        different_results.append(
            {
                "text_a": q_text,
                "text_b": p_text,
                "cosine_query_passage": sim_qp,
                "cosine_passage_passage": sim_pp,
            }
        )

    avg_sim_qp = round(
        sum(item["cosine_query_passage"] for item in similar_results) / len(similar_results), 4
    )
    avg_diff_qp = round(
        sum(item["cosine_query_passage"] for item in different_results) / len(different_results), 4
    )

    return {
        "similar_pairs": similar_results,
        "different_topic_pairs": different_results,
        "avg_similar_cosine_qp": avg_sim_qp,
        "avg_different_cosine_qp": avg_diff_qp,
        "separation_margin_qp": round(avg_sim_qp - avg_diff_qp, 4),
    }


def main() -> None:
    """Chạy toàn bộ quy trình kiểm chứng T3.4 và lưu kết quả JSON."""
    import torch  # type: ignore[import-not-found]

    model_name = "intfloat/multilingual-e5-base"
    cuda_available = bool(torch.cuda.is_available())
    gpu_name = torch.cuda.get_device_name(0) if cuda_available else None

    summary: dict[str, Any] = {
        "model_name": model_name,
        "torch_version": torch.__version__,
        "cuda_available": cuda_available,
        "gpu_name": gpu_name,
        "device_benchmarks": {},
    }

    if cuda_available:
        summary["device_benchmarks"]["cuda"] = benchmark_on_device(model_name, "cuda")
    summary["device_benchmarks"]["cpu"] = benchmark_on_device(model_name, "cpu")

    eval_device = "cuda" if cuda_available else "cpu"
    summary["semantic_evaluation"] = evaluate_semantic_quality(model_name, eval_device)

    out_path = Path(__file__).resolve().parent / "e5_base_baseline_results.json"
    out_path.write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    print(f"\nĐã lưu kết quả JSON tại: {out_path}")


if __name__ == "__main__":
    main()
