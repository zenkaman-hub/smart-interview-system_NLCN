"""Adapter tích hợp mô hình ASR `vinai/PhoWhisper-small` (Tuần 6 — Nhóm B).

Chức năng chính:
- Tích hợp `vinai/PhoWhisper-small` (hoặc mô hình Whisper tương thích HuggingFace) qua `BaseASRAdapter`.
- Hỗ trợ cấu hình `ASR_DEVICE` hoàn toàn độc lập với `EMBEDDING_DEVICE` và `fp16` khi chạy GPU
  (tối ưu cho GPU RTX 2050 4 GB VRAM để tránh CUDA OOM khi chạy song song `multilingual-e5-base`).
- Lazy-load an toàn luồng 1 lần, giữ nguyên `transcript` gốc và trả kèm `segments`/timestamps nếu có.
"""

from __future__ import annotations

import logging
import threading
from typing import Any

import numpy as np

from app.core.exceptions import AppException
from app.pipelines.asr.base import (
    ASRResult,
    ASRSegment,
    BaseASRAdapter,
    normalize_transcript,
)

logger = logging.getLogger("app.pipelines.asr.phowhisper")

PIPELINE_VERSION = "asr-phowhisper-v1.0.0"
_SILENCE_PEAK_THRESHOLD = 1e-6


def resolve_asr_device(requested_device: str = "auto") -> str:
    """Xác định thiết bị chạy ASR (`cuda`/`cuda:N`/`cpu`) độc lập với thiết bị embedding."""
    device = requested_device.strip().lower()
    if device not in ("auto", "cpu", "cuda") and not device.startswith("cuda:"):
        raise AppException(
            error_code="INVALID_ASR_DEVICE",
            message=f"Thiết bị ASR không hợp lệ: {requested_device!r}. Chỉ nhận 'auto', 'cpu', 'cuda' hoặc 'cuda:N'.",
            status_code=400,
        )

    if device == "cpu":
        return "cpu"

    try:
        import torch  # type: ignore[import-not-found]

        cuda_available = bool(torch.cuda.is_available())
    except ImportError:
        cuda_available = False

    if device.startswith("cuda"):
        if not cuda_available:
            logger.warning("Cấu hình ASR_DEVICE=%s nhưng CUDA không khả dụng; chuyển sang CPU.", device)
            return "cpu"
        return device

    return "cuda" if cuda_available else "cpu"


def _extract_segments_from_output(output: dict[str, Any]) -> list[ASRSegment]:
    """Chuyển danh sách `chunks` từ pipeline HuggingFace thành danh sách `ASRSegment` chuẩn hóa."""
    chunks = output.get("chunks")
    if not isinstance(chunks, list):
        return []

    segments: list[ASRSegment] = []
    for chunk in chunks:
        if not isinstance(chunk, dict):
            continue
        text = str(chunk.get("text", "")).strip()
        if not text:
            continue
        ts = chunk.get("timestamp")
        start_sec: float | None = None
        end_sec: float | None = None
        if isinstance(ts, (tuple, list)) and len(ts) == 2:
            if ts[0] is not None:
                start_sec = round(float(ts[0]), 3)
            if ts[1] is not None:
                end_sec = round(float(ts[1]), 3)
        segments.append(ASRSegment(text=text, start_sec=start_sec, end_sec=end_sec))
    return segments


class PhoWhisperAdapter(BaseASRAdapter):
    """Adapter chạy `vinai/PhoWhisper-small` (hoặc Whisper HuggingFace) với lazy-load & fp16."""

    def __init__(
        self,
        model_name: str = "vinai/PhoWhisper-small",
        *,
        device: str = "auto",
        use_fp16: bool = True,
        default_language: str = "vi",
        chunk_length_s: int = 30,
    ) -> None:
        """Khởi tạo cấu hình adapter ASR (chưa nạp trọng số cho tới lần gọi `transcribe` đầu tiên)."""
        self._model_name = model_name
        self._requested_device = device
        self._use_fp16 = use_fp16
        self._default_language = default_language
        self._chunk_length_s = chunk_length_s

        self._lock = threading.Lock()
        self._pipeline: Any | None = None
        self._resolved_device: str | None = None
        self._fp16_active: bool = False

    @property
    def model_name(self) -> str:
        """Trả về tên mô hình ASR đang được cấu hình."""
        return self._model_name

    def _ensure_loaded(self) -> tuple[Any, str, bool]:
        """Nạp mô hình PhoWhisper một lần duy nhất theo cơ chế an toàn luồng."""
        if self._pipeline is not None and self._resolved_device is not None:
            return self._pipeline, self._resolved_device, self._fp16_active

        with self._lock:
            if self._pipeline is not None and self._resolved_device is not None:
                return self._pipeline, self._resolved_device, self._fp16_active

            resolved_device = resolve_asr_device(self._requested_device)
            fp16_active = bool(self._use_fp16 and resolved_device.startswith("cuda"))

            try:
                import torch  # type: ignore[import-not-found]
                from transformers import (  # type: ignore[import-not-found]
                    AutoModelForSpeechSeq2Seq,
                    AutoProcessor,
                    pipeline,
                )

                torch_dtype = torch.float16 if fp16_active else torch.float32
                logger.info(
                    "Đang nạp mô hình ASR '%s' trên thiết bị=%s (fp16=%s)...",
                    self._model_name,
                    resolved_device,
                    fp16_active,
                )

                processor = AutoProcessor.from_pretrained(self._model_name)
                model = AutoModelForSpeechSeq2Seq.from_pretrained(
                    self._model_name,
                    torch_dtype=torch_dtype,
                    low_cpu_mem_usage=True,
                )
                model.to(resolved_device)
                model.eval()

                asr_pipe = pipeline(
                    task="automatic-speech-recognition",
                    model=model,
                    tokenizer=processor.tokenizer,
                    feature_extractor=processor.feature_extractor,
                    torch_dtype=torch_dtype,
                    device=resolved_device,
                    chunk_length_s=self._chunk_length_s,
                )
            except Exception as exc:
                logger.exception("Lỗi nạp mô hình ASR '%s': %s", self._model_name, exc)
                raise AppException(
                    error_code="ASR_MODEL_LOAD_FAILED",
                    message=f"Không thể nạp mô hình ASR '{self._model_name}'. Vui lòng kiểm tra cấu hình hoặc bộ nhớ.",
                    status_code=503,
                ) from exc

            self._pipeline = asr_pipe
            self._resolved_device = resolved_device
            self._fp16_active = fp16_active
            return asr_pipe, resolved_device, fp16_active

    def _run_pipeline(
        self,
        asr_pipe: Any,
        waveform: np.ndarray,
        sample_rate: int,
        language: str,
    ) -> dict[str, Any]:
        """Thực thi suy luận ASR dưới `torch.inference_mode()` có fallback tham số tương thích."""
        import torch  # type: ignore[import-not-found]

        audio_input = {"array": waveform.astype(np.float32, copy=False), "sampling_rate": sample_rate}
        generate_kwargs: dict[str, Any] = {"task": "transcribe"}
        if language:
            generate_kwargs["language"] = language

        with torch.inference_mode():
            try:
                return asr_pipe(
                    audio_input,
                    return_timestamps=True,
                    generate_kwargs=generate_kwargs,
                )
            except (TypeError, ValueError) as param_exc:
                # Một số bản PhoWhisper/transformers không nhận tham số language hoặc timestamps theo cùng chữ ký
                logger.warning(
                    "Suy luận ASR với timestamps/language gặp lỗi tham số (%s); thử fallback cơ bản.",
                    param_exc,
                )
                try:
                    return asr_pipe(audio_input, return_timestamps=True)
                except Exception:
                    return asr_pipe(audio_input)

    def transcribe(
        self,
        waveform: np.ndarray,
        sample_rate: int = 16000,
        *,
        language: str | None = None,
    ) -> ASRResult:
        """Nhận diện giọng nói từ waveform mono 16kHz, giữ nguyên transcript gốc và trả segments."""
        active_language = (language or self._default_language or "vi").strip()
        warnings: list[str] = []

        if waveform.size == 0 or float(np.max(np.abs(waveform))) < _SILENCE_PEAK_THRESHOLD:
            warnings.append("Âm thanh im lặng hoặc rỗng; bỏ qua bước suy luận ASR.")
            return ASRResult(
                transcript="",
                normalized_transcript="",
                segments=[],
                language=active_language,
                model_version=self._model_name,
                device=self._resolved_device or self._requested_device,
                fp16_used=self._fp16_active,
                warnings=warnings,
            )

        asr_pipe, resolved_device, fp16_active = self._ensure_loaded()

        try:
            raw_output = self._run_pipeline(asr_pipe, waveform, sample_rate, active_language)
        except Exception as exc:
            error_name = type(exc).__name__
            if "OutOfMemory" in error_name or "out of memory" in str(exc).lower():
                try:
                    import torch  # type: ignore[import-not-found]

                    if torch.cuda.is_available():
                        torch.cuda.empty_cache()
                except Exception:
                    pass
                logger.error("CUDA OOM khi chạy ASR '%s' trên %s.", self._model_name, resolved_device)
                raise AppException(
                    error_code="ASR_CUDA_OOM",
                    message=(
                        "GPU hết VRAM khi chạy ASR. Hãy đặt ASR_USE_FP16=true hoặc tách "
                        "EMBEDDING_DEVICE=cpu / ASR_DEVICE=cpu trong cấu hình."
                    ),
                    status_code=503,
                ) from exc

            logger.exception("Lỗi suy luận ASR '%s': %s", self._model_name, exc)
            raise AppException(
                error_code="ASR_INFERENCE_FAILED",
                message="Không thể chuyển giọng nói thành văn bản do lỗi suy luận ASR.",
                status_code=502,
            ) from exc

        raw_text = str(raw_output.get("text", "")).strip() if isinstance(raw_output, dict) else ""
        normalized_text = normalize_transcript(raw_text)
        segments = _extract_segments_from_output(raw_output) if isinstance(raw_output, dict) else []

        if not raw_text:
            warnings.append("ASR không nhận diện được lời nói rõ ràng trong đoạn âm thanh.")

        return ASRResult(
            transcript=raw_text,
            normalized_transcript=normalized_text,
            segments=segments,
            language=active_language,
            model_version=self._model_name,
            device=resolved_device,
            fp16_used=fp16_active,
            warnings=warnings,
        )
