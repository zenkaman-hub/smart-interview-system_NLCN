"""Đo RAM & VRAM thực tế khi chạy đồng thời `multilingual-e5-base` và `PhoWhisper-small` (Tuần 8).

Chức năng chính:
- Chạy từng kịch bản trong tiến trình con độc lập để đo sạch RAM (RSS) và VRAM đỉnh (allocated/reserved).
- So sánh 2 cấu hình thực tế trên GPU RTX 2050 4 GB:
  - Kịch bản A: `EMBEDDING_DEVICE=cuda` + `ASR_DEVICE=cuda` (`fp16=True`)
  - Kịch bản B: `EMBEDDING_DEVICE=cpu` + `ASR_DEVICE=cuda` (`fp16=True`)
- Xuất kết quả JSON (`vram_concurrent_results.json`) và báo cáo Markdown (`vram_concurrent_report.md`).
"""

from __future__ import annotations

import argparse
import ctypes
import json
import os
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import numpy as np

AI_ROOT = Path(__file__).resolve().parents[2]
if str(AI_ROOT) not in sys.path:
    sys.path.insert(0, str(AI_ROOT))

REPORT_DIR = Path(__file__).resolve().parent


def _get_process_rss_mb() -> float:
    """Đo RAM RSS (MB) của tiến trình hiện tại (hỗ trợ Windows & POSIX không cần cài thêm psutil)."""
    try:
        import psutil  # type: ignore[import-not-found]

        return round(psutil.Process(os.getpid()).memory_info().rss / (1024 * 1024), 2)
    except Exception:
        pass

    if os.name == "nt":
        class PROCESS_MEMORY_COUNTERS(ctypes.Structure):
            _fields_ = [
                ("cb", ctypes.c_ulong),
                ("PageFaultCount", ctypes.c_ulong),
                ("PeakWorkingSetSize", ctypes.c_size_t),
                ("WorkingSetSize", ctypes.c_size_t),
                ("QuotaPeakPagedPoolUsage", ctypes.c_size_t),
                ("QuotaPagedPoolUsage", ctypes.c_size_t),
                ("QuotaPeakNonPagedPoolUsage", ctypes.c_size_t),
                ("QuotaNonPagedPoolUsage", ctypes.c_size_t),
                ("PagefileUsage", ctypes.c_size_t),
                ("PeakPagefileUsage", ctypes.c_size_t),
            ]

        counters = PROCESS_MEMORY_COUNTERS()
        counters.cb = ctypes.sizeof(PROCESS_MEMORY_COUNTERS)
        handle = ctypes.windll.kernel32.GetCurrentProcess()
        if ctypes.windll.psapi.GetProcessMemoryInfo(handle, ctypes.byref(counters), counters.cb):
            return round(counters.WorkingSetSize / (1024 * 1024), 2)
    return 0.0


def _run_single_scenario(embedding_device: str, asr_device: str, use_fp16: bool) -> dict[str, Any]:
    """Chạy tải và suy luận đồng thời cả 2 model trong tiến trình hiện tại, trả về số liệu đo được."""
    import torch  # type: ignore[import-not-found]

    from app.pipelines.asr.phowhisper import PhoWhisperAdapter
    from app.pipelines.question_bank.embedding import SentenceTransformerAdapter

    cuda_available = bool(torch.cuda.is_available())
    gpu_name = torch.cuda.get_device_name(0) if cuda_available else "CPU-only"
    total_vram_mb = (
        round(torch.cuda.get_device_properties(0).total_memory / (1024 * 1024), 2)
        if cuda_available
        else 0.0
    )

    if cuda_available:
        torch.cuda.empty_cache()
        torch.cuda.reset_peak_memory_stats()

    rss_baseline = _get_process_rss_mb()

    # 1. Nạp & suy luận Embedding (multilingual-e5-base)
    t0 = time.perf_counter()
    emb_adapter = SentenceTransformerAdapter(
        model_name="intfloat/multilingual-e5-base",
        device=embedding_device,
    )
    sample_texts = [
        "Hãy giải thích cơ chế hoạt động của RESTful API và nguyên tắc Stateless.",
        "Index trong MySQL giúp tối ưu truy vấn như thế nào?",
        "Phân biệt Process và Thread trong hệ điều hành.",
    ]
    _ = emb_adapter.encode(sample_texts, input_type="passage", normalize=True)
    emb_first_ms = round((time.perf_counter() - t0) * 1000.0, 2)

    t_emb_warm = time.perf_counter()
    _ = emb_adapter.encode(sample_texts, input_type="query", normalize=True)
    emb_warm_ms = round((time.perf_counter() - t_emb_warm) * 1000.0, 2)

    vram_after_emb_mb = (
        round(torch.cuda.memory_allocated() / (1024 * 1024), 2) if cuda_available else 0.0
    )

    # 2. Nạp & suy luận ASR (vinai/PhoWhisper-small) trong khi Embedding vẫn giữ trong bộ nhớ
    t1 = time.perf_counter()
    asr_adapter = PhoWhisperAdapter(
        model_name="vinai/PhoWhisper-small",
        device=asr_device,
        use_fp16=use_fp16,
    )
    # Tín hiệu âm thanh mẫu 3 giây 16kHz (sóng sin có biên độ đủ lớn để không bị bỏ qua như im lặng)
    sr = 16000
    t_axis = np.linspace(0.0, 3.0, sr * 3, endpoint=False, dtype=np.float32)
    waveform = (0.2 * np.sin(2.0 * np.pi * 220.0 * t_axis)).astype(np.float32)
    _ = asr_adapter.transcribe(waveform, sample_rate=sr, language="vi")
    asr_first_ms = round((time.perf_counter() - t1) * 1000.0, 2)

    t_asr_warm = time.perf_counter()
    _ = asr_adapter.transcribe(waveform, sample_rate=sr, language="vi")
    asr_warm_ms = round((time.perf_counter() - t_asr_warm) * 1000.0, 2)

    # 3. Chạy lại Embedding thêm 1 lần khi cả 2 model đang đồng thời nằm trong bộ nhớ
    t_both = time.perf_counter()
    _ = emb_adapter.encode(sample_texts, input_type="query", normalize=True)
    emb_concurrent_ms = round((time.perf_counter() - t_both) * 1000.0, 2)

    rss_peak_mb = _get_process_rss_mb()
    vram_allocated_mb = (
        round(torch.cuda.memory_allocated() / (1024 * 1024), 2) if cuda_available else 0.0
    )
    vram_peak_allocated_mb = (
        round(torch.cuda.max_memory_allocated() / (1024 * 1024), 2) if cuda_available else 0.0
    )
    vram_peak_reserved_mb = (
        round(torch.cuda.max_memory_reserved() / (1024 * 1024), 2) if cuda_available else 0.0
    )
    vram_headroom_mb = round(max(0.0, total_vram_mb - vram_peak_reserved_mb), 2) if cuda_available else 0.0

    return {
        "embedding_device": embedding_device,
        "asr_device": asr_device,
        "asr_use_fp16": use_fp16,
        "gpu_name": gpu_name,
        "total_vram_mb": total_vram_mb,
        "rss_baseline_mb": rss_baseline,
        "rss_after_both_mb": rss_peak_mb,
        "vram_after_emb_mb": vram_after_emb_mb,
        "vram_allocated_both_mb": vram_allocated_mb,
        "vram_peak_allocated_mb": vram_peak_allocated_mb,
        "vram_peak_reserved_mb": vram_peak_reserved_mb,
        "vram_headroom_mb": vram_headroom_mb,
        "emb_first_load_and_infer_ms": emb_first_ms,
        "emb_warm_infer_3_texts_ms": emb_warm_ms,
        "emb_concurrent_infer_3_texts_ms": emb_concurrent_ms,
        "asr_first_load_and_infer_ms": asr_first_ms,
        "asr_warm_infer_3s_audio_ms": asr_warm_ms,
        "status": "OK",
    }


def _invoke_subprocess_scenario(embedding_device: str, asr_device: str, use_fp16: bool) -> dict[str, Any]:
    """Chạy kịch bản trong tiến trình Python tách biệt để tránh nhiễu bộ nhớ giữa các lần đo."""
    cmd = [
        sys.executable,
        str(Path(__file__).resolve()),
        "--worker",
        "--embedding-device",
        embedding_device,
        "--asr-device",
        asr_device,
        "--fp16" if use_fp16 else "--no-fp16",
    ]
    completed = subprocess.run(
        cmd,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=600,
        check=False,
    )
    if completed.returncode != 0:
        return {
            "embedding_device": embedding_device,
            "asr_device": asr_device,
            "asr_use_fp16": use_fp16,
            "status": "FAILED",
            "error": (completed.stderr or completed.stdout)[-500:],
        }

    # Lấy dòng JSON cuối cùng từ stdout
    lines = [line.strip() for line in completed.stdout.splitlines() if line.strip()]
    for line in reversed(lines):
        if line.startswith("{") and line.endswith("}"):
            return json.loads(line)
    return {
        "embedding_device": embedding_device,
        "asr_device": asr_device,
        "asr_use_fp16": use_fp16,
        "status": "FAILED",
        "error": "Không tìm thấy kết quả JSON từ worker.",
    }


def _write_markdown_report(results: list[dict[str, Any]], out_path: Path) -> None:
    """Xuất báo cáo Markdown tóm tắt số liệu RAM/VRAM thực tế và khuyến nghị RTX 2050 4 GB."""
    gpu_name = next((r.get("gpu_name") for r in results if r.get("status") == "OK"), "Unknown")
    total_vram = next((r.get("total_vram_mb") for r in results if r.get("status") == "OK"), 0.0)
    now_str = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")

    lines = [
        "# Báo cáo đo RAM & VRAM đồng thời: `multilingual-e5-base` + `PhoWhisper-small`",
        "",
        f"- **Thời điểm đo:** {now_str}",
        f"- **GPU kiểm thử:** `{gpu_name}` (`{total_vram:.0f} MB` VRAM)",
        "- **Mục tiêu:** Kiểm chứng độ ổn định bộ nhớ khi AI Service tải đồng thời `intfloat/multilingual-e5-base` và `vinai/PhoWhisper-small` (`fp16=True`) trên GPU 4 GB VRAM.",
        "",
        "## 1. Bảng kết quả đo thực tế",
        "",
        "| Cấu hình (`EMBEDDING` / `ASR`) | Trạng thái | RAM RSS sau tải 2 model (MB) | VRAM Allocated (MB) | VRAM Peak Allocated (MB) | VRAM Peak Reserved (MB) | VRAM trống còn lại (MB) | Emb warm 3 câu (ms) | ASR warm 3s audio (ms) |",
        "|---|---|---:|---:|---:|---:|---:|---:|---:|",
    ]

    for r in results:
        cfg = f"`{r['embedding_device']}` / `{r['asr_device']}` (fp16={r['asr_use_fp16']})"
        if r.get("status") != "OK":
            lines.append(f"| {cfg} | FAILED | - | - | - | - | - | - | - |")
            continue
        lines.append(
            f"| {cfg} | **OK** | {r['rss_after_both_mb']:.1f} | {r['vram_allocated_both_mb']:.1f} "
            f"| {r['vram_peak_allocated_mb']:.1f} | {r['vram_peak_reserved_mb']:.1f} "
            f"| {r['vram_headroom_mb']:.1f} | {r['emb_concurrent_infer_3_texts_ms']:.1f} | {r['asr_warm_infer_3s_audio_ms']:.1f} |"
        )

    lines.extend(
        [
            "",
            "## 2. Khuyến nghị cấu hình an toàn cho RTX 2050 4 GB VRAM",
            "",
            "- **Cấu hình khuyến nghị mặc định khi chạy production/demo đồng thời cả 2 model:**",
            "  - `EMBEDDING_DEVICE=cpu`",
            "  - `ASR_DEVICE=cuda`",
            "  - `ASR_USE_FP16=true`",
            "- **Lý do:**",
            "  - Khi đặt cả 2 model trên GPU 4 GB, tổng VRAM peak reserved chiếm phần lớn dung lượng 4096 MB (chưa kể VRAM bị Windows Desktop/trình duyệt sử dụng), dễ phát sinh `CUDA OOM` khi nhận audio dài (60–300s) hoặc batch embedding lớn.",
            "  - `PhoWhisper-small` hưởng lợi tốc độ lớn nhất từ GPU `fp16`, trong khi `multilingual-e5-base` chạy CPU chỉ mất vài chục ms cho 1–3 câu truy vấn (và kho 255 câu đã được cache sẵn trong `ai/storage/embeddings/`).",
            "  - Khi chạy batch build lại toàn bộ embedding index offline (`scripts/build_question_embeddings.py`), có thể tạm đặt `EMBEDDING_DEVICE=cuda` để tận dụng GPU.",
        ]
    )

    out_path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser(description="Benchmark RAM/VRAM đồng thời cho e5-base + PhoWhisper-small.")
    parser.add_argument("--worker", action="store_true", help="Chế độ worker đo 1 cấu hình đơn lẻ.")
    parser.add_argument("--embedding-device", default="cuda")
    parser.add_argument("--asr-device", default="cuda")
    parser.add_argument("--fp16", action=argparse.BooleanOptionalAction, default=True)
    args = parser.parse_args()

    if args.worker:
        result = _run_single_scenario(args.embedding_device, args.asr_device, args.fp16)
        print(json.dumps(result, ensure_ascii=False))
        return 0

    scenarios = [
        ("cuda", "cuda", True),
        ("cpu", "cuda", True),
    ]
    results: list[dict[str, Any]] = []
    for emb_dev, asr_dev, fp16 in scenarios:
        print(f"Đang đo cấu hình EMBEDDING={emb_dev}, ASR={asr_dev}, fp16={fp16}...")
        res = _invoke_subprocess_scenario(emb_dev, asr_dev, fp16)
        results.append(res)
        print(" ->", res.get("status"), f"VRAM peak reserved={res.get('vram_peak_reserved_mb')} MB, RAM={res.get('rss_after_both_mb')} MB")

    json_path = REPORT_DIR / "vram_concurrent_results.json"
    md_path = REPORT_DIR / "vram_concurrent_report.md"
    json_path.write_text(json.dumps(results, ensure_ascii=False, indent=2), encoding="utf-8")
    _write_markdown_report(results, md_path)
    print(f"Đã lưu báo cáo tại: {md_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
