"""Benchmark đối chứng các mô hình ASR trên thuật ngữ IT song ngữ Việt–Anh (Tuần 8).

Chức năng chính:
- So sánh trực tiếp trên cùng tệp âm thanh thật (truyền qua `--audio`, không commit tệp audio lên Git):
  1. `vinai/PhoWhisper-small` (sau khi vá hallucination + trim silence + `end_sec`)
  2. `openai/whisper-small` (`fp16` trên RTX 2050 4 GB)
  3. `openai/whisper-medium` (`fp16` trên RTX 2050 4 GB)
- Mỗi mô hình chạy 2 lượt: **không có** `initial_prompt` và **có** `initial_prompt` (gợi ý thuật ngữ IT).
- Chạy mỗi mô hình trong tiến trình con tách biệt để đo sạch VRAM đỉnh (MB), độ trễ (ms),
  `segments[0].end_sec` và tỷ lệ khớp thuật ngữ IT (`Index`, `MySQL`, `SELECT`, `INSERT`).
- Xuất báo cáo tại `ai/experiments/asr_benchmark/asr_it_terms_benchmark_report.md`.
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

AI_ROOT = Path(__file__).resolve().parents[2]
if str(AI_ROOT) not in sys.path:
    sys.path.insert(0, str(AI_ROOT))

REPORT_DIR = Path(__file__).resolve().parent
DEFAULT_TERMS = ["Index", "MySQL", "SELECT", "INSERT"]
DEFAULT_PROMPT = "Index, MySQL, SELECT, INSERT"


def _evaluate_terms(text: str, terms: list[str]) -> dict[str, bool]:
    """Kiểm tra từng thuật ngữ IT có xuất hiện chính xác (không phân biệt hoa/thường) trong transcript."""
    lowered = text.lower()
    return {
        term: bool(re.search(rf"\b{re.escape(term.lower())}\b", lowered))
        for term in terms
    }


def _run_model_worker(
    audio_path: Path,
    model_name: str,
    device: str,
    use_fp16: bool,
    prompt: str,
    terms: list[str],
) -> dict[str, Any]:
    """Chạy 1 mô hình ASR với cả 2 chế độ (không prompt & có prompt) trong tiến trình sạch."""
    import torch  # type: ignore[import-not-found]

    from app.pipelines.asr.phowhisper import PhoWhisperAdapter
    from app.pipelines.audio_analysis.preprocessor import preprocess_audio_bytes

    raw_bytes = audio_path.read_bytes()
    preprocessed = preprocess_audio_bytes(raw_bytes, filename=audio_path.name)

    cuda_available = bool(torch.cuda.is_available())
    if cuda_available:
        torch.cuda.empty_cache()
        torch.cuda.reset_peak_memory_stats()

    adapter = PhoWhisperAdapter(
        model_name=model_name,
        device=device,
        use_fp16=use_fp16,
        default_language="vi",
        trim_silence=True,
    )

    # Lượt 1 (bao gồm load model): không có initial_prompt
    t0 = time.perf_counter()
    res_no_prompt = adapter.transcribe(
        preprocessed.waveform,
        preprocessed.sample_rate,
        language="vi",
        initial_prompt=None,
    )
    first_call_ms = round((time.perf_counter() - t0) * 1000.0, 2)

    # Lượt 2 (warm): không có initial_prompt (đo độ trễ suy luận thuần)
    t_warm_no = time.perf_counter()
    res_no_prompt = adapter.transcribe(
        preprocessed.waveform,
        preprocessed.sample_rate,
        language="vi",
        initial_prompt=None,
    )
    warm_no_prompt_ms = round((time.perf_counter() - t_warm_no) * 1000.0, 2)

    # Lượt 3 (warm): có initial_prompt
    t_warm_prompt = time.perf_counter()
    res_with_prompt = adapter.transcribe(
        preprocessed.waveform,
        preprocessed.sample_rate,
        language="vi",
        initial_prompt=prompt,
    )
    warm_with_prompt_ms = round((time.perf_counter() - t_warm_prompt) * 1000.0, 2)

    vram_peak_allocated_mb = (
        round(torch.cuda.max_memory_allocated() / (1024 * 1024), 2) if cuda_available else 0.0
    )
    vram_peak_reserved_mb = (
        round(torch.cuda.max_memory_reserved() / (1024 * 1024), 2) if cuda_available else 0.0
    )

    def _pack(res, latency_ms: float) -> dict[str, Any]:
        hits = _evaluate_terms(res.normalized_transcript, terms)
        return {
            "transcript": res.transcript,
            "normalized_transcript": res.normalized_transcript,
            "segments_count": len(res.segments),
            "first_segment_start_sec": res.segments[0].start_sec if res.segments else None,
            "first_segment_end_sec": res.segments[0].end_sec if res.segments else None,
            "last_segment_end_sec": res.segments[-1].end_sec if res.segments else None,
            "warnings": res.warnings,
            "term_hits": hits,
            "terms_matched": sum(1 for v in hits.values() if v),
            "terms_total": len(terms),
            "warm_latency_ms": latency_ms,
        }

    return {
        "model_name": model_name,
        "device": res_no_prompt.device,
        "fp16_used": res_no_prompt.fp16_used,
        "audio_duration_sec": preprocessed.duration_sec,
        "first_load_and_infer_ms": first_call_ms,
        "vram_peak_allocated_mb": vram_peak_allocated_mb,
        "vram_peak_reserved_mb": vram_peak_reserved_mb,
        "without_prompt": _pack(res_no_prompt, warm_no_prompt_ms),
        "with_prompt": _pack(res_with_prompt, warm_with_prompt_ms),
        "status": "OK",
    }


def _invoke_worker(audio_path: Path, model_name: str, device: str, use_fp16: bool, prompt: str) -> dict[str, Any]:
    cmd = [
        sys.executable,
        str(Path(__file__).resolve()),
        "--worker",
        "--audio",
        str(audio_path),
        "--model",
        model_name,
        "--device",
        device,
        "--prompt",
        prompt,
        "--fp16" if use_fp16 else "--no-fp16",
    ]
    completed = subprocess.run(
        cmd,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=900,
        check=False,
    )
    if completed.returncode != 0:
        return {
            "model_name": model_name,
            "status": "FAILED",
            "error": (completed.stderr or completed.stdout)[-600:],
        }
    lines = [line.strip() for line in completed.stdout.splitlines() if line.strip()]
    for line in reversed(lines):
        if line.startswith("{") and line.endswith("}"):
            return json.loads(line)
    return {"model_name": model_name, "status": "FAILED", "error": "Không đọc được JSON từ worker."}


def _write_report(results: list[dict[str, Any]], prompt: str, out_path: Path) -> None:
    now_str = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    lines = [
        "# Báo cáo Benchmark đối chứng ASR trên thuật ngữ IT song ngữ Việt–Anh",
        "",
        f"- **Thời điểm đo:** {now_str}",
        "- **Tệp thử nghiệm:** Âm thanh thực tế ~18s (có tiếng quạt nền + 4 thuật ngữ IT: `Index`, `MySQL`, `SELECT`, `INSERT`; tệp cá nhân không commit lên Git).",
        f"- **Gợi ý từ vựng (`initial_prompt`):** `{prompt}`",
        "",
        "## 1. Bảng so sánh tổng hợp (RTX 2050 4 GB VRAM, `fp16=True`)",
        "",
        "| Mô hình | Chế độ `initial_prompt` | Khớp thuật ngữ IT | `segments[0].end_sec` | Độ trễ warm (ms) | VRAM Peak Reserved (MB) | Hallucination ở đuôi |",
        "|---|---|---:|---:|---:|---:|---|",
    ]

    for r in results:
        if r.get("status") != "OK":
            lines.append(f"| `{r['model_name']}` | - | FAILED | - | - | - | {r.get('error', '')[:80]} |")
            continue
        for mode_key, mode_label in (("without_prompt", "Không prompt"), ("with_prompt", "Có `initial_prompt`")):
            m = r[mode_key]
            hallu = "Có (đã lọc)" if any("hallucination" in w.lower() for w in m["warnings"]) else "Không"
            lines.append(
                f"| `{r['model_name']}` | {mode_label} | **{m['terms_matched']}/{m['terms_total']}** "
                f"| `{m['first_segment_end_sec']}` | {m['warm_latency_ms']:.1f} "
                f"| {r['vram_peak_reserved_mb']:.1f} | {hallu} |"
            )

    lines.extend(["", "## 2. Chi tiết Transcript đầu ra từng mô hình", ""])
    for r in results:
        if r.get("status") != "OK":
            continue
        lines.append(f"### `{r['model_name']}` (VRAM Peak Reserved: `{r['vram_peak_reserved_mb']:.1f} MB`)")
        for mode_key, mode_label in (("without_prompt", "Không prompt"), ("with_prompt", "Có `initial_prompt`")):
            m = r[mode_key]
            hit_str = ", ".join(f"{k}: {'OK' if v else 'MISS'}" for k, v in m["term_hits"].items())
            lines.append(f"- **{mode_label}** ({m['warm_latency_ms']:.1f} ms | {hit_str}):")
            lines.append(f"  - `transcript`: `{m['transcript']}`")
            lines.append(f"  - `normalized_transcript`: `{m['normalized_transcript']}`")
        lines.append("")

    out_path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser(description="Benchmark đối chứng PhoWhisper vs Whisper trên thuật ngữ IT.")
    parser.add_argument("--audio", type=Path, required=True, help="Đường dẫn tệp âm thanh thử nghiệm cục bộ.")
    parser.add_argument("--worker", action="store_true")
    parser.add_argument("--model", default="vinai/PhoWhisper-small")
    parser.add_argument("--device", default="cuda")
    parser.add_argument("--fp16", action=argparse.BooleanOptionalAction, default=True)
    parser.add_argument("--prompt", default=DEFAULT_PROMPT)
    args = parser.parse_args()

    if args.worker:
        res = _run_model_worker(args.audio, args.model, args.device, args.fp16, args.prompt, DEFAULT_TERMS)
        print(json.dumps(res, ensure_ascii=False))
        return 0

    models = [
        "vinai/PhoWhisper-small",
        "openai/whisper-small",
        "openai/whisper-medium",
    ]
    results: list[dict[str, Any]] = []
    for model_name in models:
        print(f"Đang benchmark {model_name} trên {args.device} (fp16={args.fp16})...")
        res = _invoke_worker(args.audio, model_name, args.device, args.fp16, args.prompt)
        results.append(res)
        if res.get("status") == "OK":
            print(
                f" -> OK | VRAM={res['vram_peak_reserved_mb']} MB | "
                f"no_prompt={res['without_prompt']['terms_matched']}/4 | "
                f"with_prompt={res['with_prompt']['terms_matched']}/4"
            )
        else:
            print(f" -> FAILED: {res.get('error')}")

    json_path = REPORT_DIR / "asr_it_terms_benchmark_results.json"
    md_path = REPORT_DIR / "asr_it_terms_benchmark_report.md"
    json_path.write_text(json.dumps(results, ensure_ascii=False, indent=2), encoding="utf-8")
    _write_report(results, args.prompt, md_path)
    print(f"Đã xuất báo cáo tại: {md_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
