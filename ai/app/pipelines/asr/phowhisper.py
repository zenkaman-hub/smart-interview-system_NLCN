"""Adapter tích hợp mô hình ASR Whisper / `vinai/PhoWhisper-small` (Tuần 6 — Nhóm B, cập nhật Tuần 8).

Chức năng chính:
- Tích hợp `vinai/PhoWhisper-small` hoặc mọi mô hình Whisper HuggingFace (`openai/whisper-small`,
  `openai/whisper-medium`, ...) qua `BaseASRAdapter`.
- Hỗ trợ cấu hình `ASR_DEVICE` độc lập với `EMBEDDING_DEVICE` và `fp16` khi chạy GPU RTX 2050 4 GB.
- Cắt vùng im lặng/nhiễu nền đầu–cuối bằng VAD trước khi đưa vào ASR (giảm hallucination ở đuôi).
- Bổ sung chống lặp khi generate (`no_repeat_ngram_size=3`, `repetition_penalty=1.15`, `max_new_tokens`
  tỷ lệ theo thời lượng audio), bật `return_timestamps=True` và bù mốc thời gian để `end_sec` không bị `None`.
- Hỗ trợ `initial_prompt` (gợi ý thuật ngữ IT song ngữ Việt–Anh qua `prompt_ids`) và làm sạch chuỗi lặp
  bất thường trong `normalized_transcript` (giữ nguyên `transcript` gốc).
"""

from __future__ import annotations

import logging
import math
import threading
from typing import Any

import numpy as np

from app.core.exceptions import AppException
from app.pipelines.asr.base import (
    ASRResult,
    ASRSegment,
    BaseASRAdapter,
    clean_hallucination_artifacts,
)
from app.pipelines.audio_analysis.vad import detect_speech_segments

logger = logging.getLogger("app.pipelines.asr.phowhisper")

PIPELINE_VERSION = "asr-phowhisper-v1.1.0"
_SILENCE_PEAK_THRESHOLD = 1e-6
_DEFAULT_TRIM_PAD_SEC = 0.25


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


def compute_max_new_tokens(duration_sec: float) -> int:
    """Tính giới hạn `max_new_tokens` tỷ lệ theo thời lượng audio để chặn vòng lặp hallucination."""
    if duration_sec <= 0:
        return 64
    # Tiếng Việt + thuật ngữ IT thường ~2.5–4.5 từ/giây (~6–10 token/giây); dùng hệ số 12 để dư dả nhưng chặn lặp vô hạn
    estimated = int(math.ceil(duration_sec * 12.0))
    return max(64, min(440, estimated))


def trim_waveform_for_asr(
    waveform: np.ndarray,
    sample_rate: int,
    *,
    top_db: float = 28.0,
    pad_sec: float = _DEFAULT_TRIM_PAD_SEC,
) -> tuple[np.ndarray, float, float]:
    """Cắt vùng im lặng/nhiễu nền đầu–cuối bằng VAD trước khi đưa vào ASR.

    Trả về `(trimmed_waveform, trim_start_sec, trim_end_sec)`. Nếu VAD không tìm thấy đoạn nói rõ
    (hoặc lỗi), trả lại waveform gốc với `(0.0, full_duration_sec)`.
    """
    full_duration = float(len(waveform)) / float(sample_rate) if sample_rate > 0 else 0.0
    if waveform.size == 0 or sample_rate <= 0:
        return waveform, 0.0, full_duration

    try:
        vad_result = detect_speech_segments(
            waveform,
            sample_rate,
            top_db=top_db,
            min_speech_ms=150,
            min_silence_ms=250,
        )
    except Exception as exc:  # pragma: no cover - phòng thủ nếu librosa lỗi trên input bất thường
        logger.warning("Không thể chạy VAD trim trước ASR (%s); dùng waveform gốc.", exc)
        return waveform, 0.0, full_duration

    if not vad_result.segments:
        return waveform, 0.0, full_duration

    start_sec = max(0.0, vad_result.segments[0].start_sec - pad_sec)
    end_sec = min(full_duration, vad_result.segments[-1].end_sec + pad_sec)
    if end_sec - start_sec < 0.1:
        return waveform, 0.0, full_duration

    start_idx = max(0, int(round(start_sec * sample_rate)))
    end_idx = min(len(waveform), int(round(end_sec * sample_rate)))
    trimmed = np.ascontiguousarray(waveform[start_idx:end_idx], dtype=np.float32)
    if trimmed.size == 0:
        return waveform, 0.0, full_duration

    return trimmed, round(start_idx / sample_rate, 3), round(end_idx / sample_rate, 3)


def _extract_segments_from_output(
    output: dict[str, Any],
    *,
    offset_sec: float = 0.0,
    fallback_end_sec: float | None = None,
    fallback_text: str = "",
) -> list[ASRSegment]:
    """Chuyển `chunks` từ pipeline HuggingFace thành `ASRSegment`, cộng bù offset và vá `end_sec=None`."""
    chunks = output.get("chunks")
    segments: list[ASRSegment] = []

    if isinstance(chunks, list):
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
                    start_sec = round(float(ts[0]) + offset_sec, 3)
                if ts[1] is not None:
                    end_sec = round(float(ts[1]) + offset_sec, 3)

            if start_sec is None:
                start_sec = round(offset_sec, 3)
            if end_sec is None and fallback_end_sec is not None:
                end_sec = round(max(start_sec, fallback_end_sec), 3)

            segments.append(ASRSegment(text=text, start_sec=start_sec, end_sec=end_sec))

    if not segments and fallback_text.strip():
        start_val = round(offset_sec, 3)
        end_val = round(max(start_val, fallback_end_sec), 3) if fallback_end_sec is not None else None
        segments.append(ASRSegment(text=fallback_text.strip(), start_sec=start_val, end_sec=end_val))

    return segments


class PhoWhisperAdapter(BaseASRAdapter):
    """Adapter chạy `vinai/PhoWhisper-small` hoặc Whisper HuggingFace với lazy-load, fp16 và chống lặp."""

    def __init__(
        self,
        model_name: str = "vinai/PhoWhisper-small",
        *,
        device: str = "auto",
        use_fp16: bool = True,
        default_language: str = "vi",
        chunk_length_s: int = 30,
        trim_silence: bool = True,
        vad_top_db: float = 28.0,
    ) -> None:
        """Khởi tạo cấu hình adapter ASR (chưa nạp trọng số cho tới lần gọi `transcribe` đầu tiên)."""
        self._model_name = model_name
        self._requested_device = device
        self._use_fp16 = use_fp16
        self._default_language = default_language
        self._chunk_length_s = chunk_length_s
        self._trim_silence = trim_silence
        self._vad_top_db = vad_top_db

        self._lock = threading.Lock()
        self._pipeline: Any | None = None
        self._processor: Any | None = None
        self._resolved_device: str | None = None
        self._fp16_active: bool = False

    @property
    def model_name(self) -> str:
        """Trả về tên mô hình ASR đang được cấu hình."""
        return self._model_name

    def _ensure_loaded(self) -> tuple[Any, str, bool]:
        """Nạp mô hình Whisper/PhoWhisper một lần duy nhất theo cơ chế an toàn luồng."""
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

            self._processor = processor
            self._pipeline = asr_pipe
            self._resolved_device = resolved_device
            self._fp16_active = fp16_active
            return asr_pipe, resolved_device, fp16_active

    def _build_prompt_ids(self, initial_prompt: str | None, resolved_device: str) -> Any | None:
        """Chuyển `initial_prompt` sang `prompt_ids` tensor cho Whisper (trả `None` nếu không hỗ trợ)."""
        if not initial_prompt or not initial_prompt.strip() or self._processor is None:
            return None
        get_prompt_ids = getattr(self._processor, "get_prompt_ids", None)
        if not callable(get_prompt_ids):
            return None
        try:
            prompt_ids = get_prompt_ids(initial_prompt.strip(), return_tensors="pt")
            if hasattr(prompt_ids, "to"):
                prompt_ids = prompt_ids.to(resolved_device)
            return prompt_ids
        except Exception as exc:
            logger.warning("Không thể tạo prompt_ids cho initial_prompt (%s); bỏ qua gợi ý từ vựng.", exc)
            return None

    def _run_pipeline(
        self,
        asr_pipe: Any,
        waveform: np.ndarray,
        sample_rate: int,
        language: str,
        *,
        duration_sec: float,
        initial_prompt: str | None = None,
        resolved_device: str = "cpu",
    ) -> dict[str, Any]:
        """Thực thi suy luận ASR dưới `torch.inference_mode()` kèm chống lặp, timestamps và fallback an toàn."""
        import torch  # type: ignore[import-not-found]

        audio_input = {"array": waveform.astype(np.float32, copy=False), "sampling_rate": sample_rate}
        generate_kwargs: dict[str, Any] = {
            "task": "transcribe",
            "no_repeat_ngram_size": 3,
            "repetition_penalty": 1.15,
            "max_new_tokens": compute_max_new_tokens(duration_sec),
        }
        if language:
            generate_kwargs["language"] = language

        # HuggingFace chunked Whisper (>28s) raises RuntimeError/ValueError with prompt_ids;
        # only attach prompt_ids for short single-chunk clips and always fallback cleanly on any error.
        prompt_ids = (
            self._build_prompt_ids(initial_prompt, resolved_device)
            if duration_sec <= 28.0
            else None
        )
        if prompt_ids is not None:
            generate_kwargs["prompt_ids"] = prompt_ids

        with torch.inference_mode():
            try:
                return asr_pipe(
                    audio_input,
                    return_timestamps=True,
                    generate_kwargs=generate_kwargs,
                )
            except Exception as param_exc:
                if _is_cuda_oom(param_exc):
                    raise
                # Fallback 1: bỏ prompt_ids nếu model/pipeline không hỗ trợ prompt_ids kết hợp timestamps
                if "prompt_ids" in generate_kwargs:
                    logger.warning(
                        "Suy luận ASR với prompt_ids gặp lỗi (%s); thử lại không dùng prompt_ids.",
                        param_exc,
                    )
                    fallback_kwargs = {k: v for k, v in generate_kwargs.items() if k != "prompt_ids"}
                    try:
                        return asr_pipe(
                            audio_input,
                            return_timestamps=True,
                            generate_kwargs=fallback_kwargs,
                        )
                    except Exception as retry_exc:
                        if _is_cuda_oom(retry_exc):
                            raise

                if not isinstance(param_exc, (TypeError, ValueError)):
                    raise

                logger.warning(
                    "Suy luận ASR với timestamps/generate_kwargs gặp lỗi tham số (%s); thử fallback cơ bản.",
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
        initial_prompt: str | None = None,
    ) -> ASRResult:
        """Nhận diện giọng nói từ waveform mono 16kHz, cắt khoảng lặng đầu–cuối, chống lặp và trả segments đầy đủ."""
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

        # Cắt vùng im lặng/nhiễu nền đầu–cuối trước ASR (không làm thay đổi mảng waveform gốc của caller)
        full_duration = float(len(waveform)) / float(sample_rate) if sample_rate > 0 else 0.0
        if self._trim_silence:
            asr_waveform, trim_start_sec, trim_end_sec = trim_waveform_for_asr(
                waveform,
                sample_rate,
                top_db=self._vad_top_db,
            )
        else:
            asr_waveform, trim_start_sec, trim_end_sec = waveform, 0.0, full_duration

        trimmed_duration = max(0.1, trim_end_sec - trim_start_sec)

        try:
            raw_output = self._run_pipeline(
                asr_pipe,
                asr_waveform,
                sample_rate,
                active_language,
                duration_sec=trimmed_duration,
                initial_prompt=initial_prompt,
                resolved_device=resolved_device,
            )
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
        normalized_text, hallucination_detected = clean_hallucination_artifacts(raw_text)
        if hallucination_detected:
            warnings.append(
                "Phát hiện chuỗi lặp bất thường (hallucination) ở cuối transcript và đã làm sạch trong normalized_transcript."
            )

        segments = (
            _extract_segments_from_output(
                raw_output,
                offset_sec=trim_start_sec,
                fallback_end_sec=trim_end_sec,
                fallback_text=normalized_text or raw_text,
            )
            if isinstance(raw_output, dict)
            else []
        )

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
