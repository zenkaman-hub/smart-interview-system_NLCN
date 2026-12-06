"""Service điều phối toàn bộ pipeline Speech-to-Text & Audio Analysis (Tuần 6 — Nhóm E).

Chức năng chính:
- Cung cấp `AudioProcessingService` điều phối lần lượt:
  Preprocessing → ASR (`BaseASRAdapter`) → VAD → Librosa Features → Filler Words.
- Tách bạch lỗi từng bước để lỗi ở bước phụ (VD trích F0) không làm mất kết quả đã xử lý thành công.
- Cung cấp dependency factories `get_asr_adapter()` và `get_audio_processing_service()` cho FastAPI.
"""

from __future__ import annotations

import logging
import time
from functools import lru_cache

from fastapi import Depends

from app.core.config import Settings, get_settings
from app.pipelines.asr.base import ASRSegment, BaseASRAdapter, build_asr_initial_prompt
from app.pipelines.asr.phowhisper import PhoWhisperAdapter
from app.pipelines.audio_analysis.features import (
    EnergyFeaturesData,
    PitchFeaturesData,
    compute_speaking_rate_wpm,
    extract_energy_features,
    extract_pitch_features,
)
from app.pipelines.audio_analysis.filler_words import FillerWordsResult, detect_filler_words
from app.pipelines.audio_analysis.preprocessor import PreprocessedAudio, preprocess_audio_bytes
from app.pipelines.audio_analysis.vad import detect_speech_segments
from app.schemas.audio import (
    AudioAnalyzeResponseData,
    AudioMetadataSchema,
    AudioProcessResponseData,
    EnergyFeaturesSchema,
    FillerOccurrenceSchema,
    FillerWordsSchema,
    PitchFeaturesSchema,
    ProcessingStatus,
    SpeechTranscribeResponseData,
    TranscriptSegmentSchema,
    VadSegmentSchema,
)
from app.schemas.common import PipelineMeta

logger = logging.getLogger("app.services.audio_service")

ASR_PIPELINE_VERSION = "speech-transcribe-v1.0.0"
AUDIO_ANALYZE_PIPELINE_VERSION = "audio-analyze-v1.0.0"
AUDIO_PROCESS_PIPELINE_VERSION = "audio-process-v1.0.0"


def _dedupe_warnings(warnings: list[str]) -> list[str]:
    """Loại bỏ cảnh báo trùng lặp nhưng giữ nguyên thứ tự phát sinh."""
    seen: set[str] = set()
    result: list[str] = []
    for item in warnings:
        if item and item not in seen:
            seen.add(item)
            result.append(item)
    return result


def _to_audio_metadata_schema(audio: PreprocessedAudio) -> AudioMetadataSchema:
    """Chuyển `PreprocessedAudio` sang `AudioMetadataSchema` trả về trong API."""
    return AudioMetadataSchema(
        filename=audio.filename,
        original_format=audio.original_format,
        file_size_bytes=audio.file_size_bytes,
        original_sample_rate=audio.original_sample_rate,
        original_channels=audio.original_channels,
        normalized_sample_rate=audio.sample_rate,
        audio_duration_sec=audio.duration_sec,
    )


def _to_filler_schema(result: FillerWordsResult) -> FillerWordsSchema:
    """Chuyển `FillerWordsResult` sang Pydantic `FillerWordsSchema`."""
    return FillerWordsSchema(
        total_count=result.total_count,
        total_words=result.total_words,
        filler_ratio=result.filler_ratio,
        counts_by_word=dict(result.counts_by_word),
        occurrences=[
            FillerOccurrenceSchema(
                word=occ.word,
                matched_text=occ.matched_text,
                start_char=occ.start_char,
                end_char=occ.end_char,
                segment_start_sec=occ.segment_start_sec,
                segment_end_sec=occ.segment_end_sec,
            )
            for occ in result.occurrences
        ],
        ratio_formula=result.ratio_formula,
    )


class AudioProcessingService:
    """Service điều phối tiền xử lý âm thanh, ASR, VAD, Librosa và phát hiện từ đệm."""

    def __init__(self, settings: Settings | None = None) -> None:
        """Khởi tạo service với cấu hình hệ thống (mặc định đọc từ `get_settings()`)."""
        self._settings = settings or get_settings()

    def _preprocess(self, content: bytes, filename: str) -> PreprocessedAudio:
        """Gọi bước tiền xử lý âm thanh theo giới hạn và tần số mẫu trong cấu hình."""
        return preprocess_audio_bytes(
            content,
            filename=filename,
            max_file_size_bytes=self._settings.get_audio_max_file_size_bytes(),
            max_duration_sec=self._settings.audio_max_duration_sec,
            min_duration_sec=self._settings.audio_min_duration_sec,
            target_sample_rate=self._settings.audio_target_sample_rate,
            ffmpeg_binary=self._settings.ffmpeg_binary,
        )

    def _run_acoustic_and_text_analysis(
        self,
        audio: PreprocessedAudio,
        *,
        transcript: str | None = None,
        segments: list[ASRSegment] | None = None,
    ) -> tuple[dict, ProcessingStatus, list[str]]:
        """Chạy VAD, trích xuất F0/RMS, tốc độ nói và phát hiện từ đệm trên waveform đã chuẩn hóa."""
        warnings: list[str] = list(audio.warnings)
        status: ProcessingStatus = "completed"

        vad_result = detect_speech_segments(
            audio.waveform,
            audio.sample_rate,
            top_db=self._settings.vad_top_db,
            min_speech_ms=self._settings.vad_min_speech_ms,
            min_silence_ms=self._settings.vad_min_silence_ms,
            long_pause_sec=self._settings.vad_long_pause_sec,
        )
        warnings.extend(vad_result.warnings)

        # Trích xuất F0 — cô lập lỗi để không làm mất kết quả VAD/RMS/ASR
        try:
            pitch_data, pitch_warnings = extract_pitch_features(audio.waveform, audio.sample_rate)
            warnings.extend(pitch_warnings)
        except Exception as exc:  # pragma: no cover - phòng thủ lỗi thư viện ngoài dự kiến
            logger.warning("Lỗi ngoài dự kiến khi trích xuất pitch F0: %s", exc)
            pitch_data = PitchFeaturesData()
            warnings.append("Không thể trích xuất cao độ F0 do lỗi nội bộ.")
            status = "partial"

        # Trích xuất RMS — cô lập lỗi để không làm mất kết quả các bước khác
        try:
            energy_data, energy_warnings = extract_energy_features(audio.waveform, audio.sample_rate)
            warnings.extend(energy_warnings)
        except Exception as exc:  # pragma: no cover
            logger.warning("Lỗi ngoài dự kiến khi trích xuất energy RMS: %s", exc)
            energy_data = EnergyFeaturesData()
            warnings.append("Không thể trích xuất năng lượng RMS do lỗi nội bộ.")
            status = "partial"

        speaking_rate_wpm, word_count, speaking_rate_basis, wpm_warnings = compute_speaking_rate_wpm(
            transcript,
            vad_result.speech_duration_sec,
        )
        warnings.extend(wpm_warnings)

        filler_schema: FillerWordsSchema | None = None
        if transcript is not None:
            filler_result = detect_filler_words(
                transcript,
                custom_fillers=self._settings.get_custom_filler_words_list(),
                segments=segments,
            )
            filler_schema = _to_filler_schema(filler_result)

        analysis_payload = {
            "audio_duration_sec": vad_result.audio_duration_sec,
            "speech_duration_sec": vad_result.speech_duration_sec,
            "silence_duration_sec": vad_result.silence_duration_sec,
            "silence_ratio": vad_result.silence_ratio,
            "pause_count": vad_result.pause_count,
            "long_pause_count": vad_result.long_pause_count,
            "speaking_rate_wpm": speaking_rate_wpm,
            "speaking_rate_basis": speaking_rate_basis,
            "word_count": word_count,
            "pitch_features": PitchFeaturesSchema(
                mean_hz=pitch_data.mean_hz,
                std_hz=pitch_data.std_hz,
                min_hz=pitch_data.min_hz,
                max_hz=pitch_data.max_hz,
                voiced_ratio=pitch_data.voiced_ratio,
                unit=pitch_data.unit,
            ),
            "energy_features": EnergyFeaturesSchema(
                mean_rms=energy_data.mean_rms,
                std_rms=energy_data.std_rms,
                max_rms=energy_data.max_rms,
                mean_db=energy_data.mean_db,
                dynamic_range_db=energy_data.dynamic_range_db,
                unit=energy_data.unit,
            ),
            "vad_segments": [
                VadSegmentSchema(
                    start_sec=seg.start_sec,
                    end_sec=seg.end_sec,
                    duration_sec=seg.duration_sec,
                )
                for seg in vad_result.segments
            ],
            "filler_words": filler_schema,
        }
        return analysis_payload, status, _dedupe_warnings(warnings)

    def transcribe_audio(
        self,
        content: bytes,
        filename: str,
        asr_adapter: BaseASRAdapter,
        *,
        language: str | None = None,
        initial_prompt: str | None = None,
        hint_keywords: str | None = None,
    ) -> SpeechTranscribeResponseData:
        """Tiền xử lý và chuyển giọng nói thành văn bản (endpoint `/api/v1/speech/transcribe`)."""
        started = time.perf_counter()
        audio = self._preprocess(content, filename)
        effective_prompt = build_asr_initial_prompt(
            initial_prompt=initial_prompt,
            hint_keywords=hint_keywords,
        )
        transcribe_kwargs: dict = {"language": language or self._settings.asr_language}
        if effective_prompt is not None:
            transcribe_kwargs["initial_prompt"] = effective_prompt
        asr_result = asr_adapter.transcribe(
            audio.waveform,
            audio.sample_rate,
            **transcribe_kwargs,
        )

        warnings = _dedupe_warnings([*audio.warnings, *asr_result.warnings])
        latency_ms = (time.perf_counter() - started) * 1000.0
        logger.info(
            "Speech transcribe completed | fmt=%s | duration=%.2fs | chars=%d | segments=%d | model=%s | latency_ms=%.2f",
            audio.original_format,
            audio.duration_sec,
            len(asr_result.transcript),
            len(asr_result.segments),
            asr_result.model_version or asr_adapter.model_name,
            latency_ms,
        )

        return SpeechTranscribeResponseData(
            transcript=asr_result.transcript,
            normalized_transcript=asr_result.normalized_transcript,
            segments=[
                TranscriptSegmentSchema(
                    text=seg.text,
                    start_sec=seg.start_sec,
                    end_sec=seg.end_sec,
                )
                for seg in asr_result.segments
            ],
            language=asr_result.language,
            audio_duration_sec=audio.duration_sec,
            audio_metadata=_to_audio_metadata_schema(audio),
            processing_status="completed",
            warnings=warnings,
            meta=PipelineMeta(
                model_version=asr_result.model_version or asr_adapter.model_name,
                pipeline_version=ASR_PIPELINE_VERSION,
            ),
        )

    def analyze_audio(
        self,
        content: bytes,
        filename: str,
        *,
        transcript: str | None = None,
    ) -> AudioAnalyzeResponseData:
        """Phân tích đặc trưng âm thanh VAD/Librosa và từ đệm nếu có transcript (`/api/v1/audio/analyze`)."""
        started = time.perf_counter()
        audio = self._preprocess(content, filename)
        analysis, status, warnings = self._run_acoustic_and_text_analysis(
            audio,
            transcript=transcript,
            segments=None,
        )

        latency_ms = (time.perf_counter() - started) * 1000.0
        logger.info(
            "Audio analyze completed | fmt=%s | duration=%.2fs | speech=%.2fs | vad_segments=%d | latency_ms=%.2f",
            audio.original_format,
            analysis["audio_duration_sec"],
            analysis["speech_duration_sec"],
            len(analysis["vad_segments"]),
            latency_ms,
        )

        return AudioAnalyzeResponseData(
            **analysis,
            audio_metadata=_to_audio_metadata_schema(audio),
            processing_status=status,
            warnings=warnings,
            meta=PipelineMeta(
                model_version="librosa-acoustic-v1",
                pipeline_version=AUDIO_ANALYZE_PIPELINE_VERSION,
            ),
        )

    def process_audio(
        self,
        content: bytes,
        filename: str,
        asr_adapter: BaseASRAdapter,
        *,
        language: str | None = None,
        initial_prompt: str | None = None,
        hint_keywords: str | None = None,
    ) -> AudioProcessResponseData:
        """Chạy trọn gói Preprocess + ASR + VAD + Librosa + Filler Words trong 1 lần upload (`/api/v1/audio/process`)."""
        started = time.perf_counter()
        audio = self._preprocess(content, filename)
        effective_prompt = build_asr_initial_prompt(
            initial_prompt=initial_prompt,
            hint_keywords=hint_keywords,
        )
        transcribe_kwargs: dict = {"language": language or self._settings.asr_language}
        if effective_prompt is not None:
            transcribe_kwargs["initial_prompt"] = effective_prompt
        asr_result = asr_adapter.transcribe(
            audio.waveform,
            audio.sample_rate,
            **transcribe_kwargs,
        )

        analysis, status, analysis_warnings = self._run_acoustic_and_text_analysis(
            audio,
            transcript=asr_result.transcript,
            segments=asr_result.segments,
        )
        warnings = _dedupe_warnings([*asr_result.warnings, *analysis_warnings])

        # Bảo đảm filler_words luôn là FillerWordsSchema (không None vì đã có transcript từ ASR)
        filler_words = analysis.pop("filler_words") or FillerWordsSchema()

        latency_ms = (time.perf_counter() - started) * 1000.0
        logger.info(
            "Audio process completed | fmt=%s | duration=%.2fs | speech=%.2fs | words=%s | fillers=%d | model=%s | latency_ms=%.2f",
            audio.original_format,
            analysis["audio_duration_sec"],
            analysis["speech_duration_sec"],
            analysis["word_count"],
            filler_words.total_count,
            asr_result.model_version or asr_adapter.model_name,
            latency_ms,
        )

        return AudioProcessResponseData(
            transcript=asr_result.transcript,
            normalized_transcript=asr_result.normalized_transcript,
            segments=[
                TranscriptSegmentSchema(
                    text=seg.text,
                    start_sec=seg.start_sec,
                    end_sec=seg.end_sec,
                )
                for seg in asr_result.segments
            ],
            language=asr_result.language,
            **analysis,
            filler_words=filler_words,
            audio_metadata=_to_audio_metadata_schema(audio),
            processing_status=status,
            warnings=warnings,
            meta=PipelineMeta(
                model_version=f"{asr_result.model_version or asr_adapter.model_name}+librosa-acoustic-v1",
                pipeline_version=AUDIO_PROCESS_PIPELINE_VERSION,
            ),
        )


@lru_cache(maxsize=1)
def _build_default_asr_adapter() -> PhoWhisperAdapter:
    """Khởi tạo và cache một thực thể `PhoWhisperAdapter` mặc định theo cấu hình hệ thống."""
    settings = get_settings()
    return PhoWhisperAdapter(
        model_name=settings.asr_model,
        device=settings.asr_device,
        use_fp16=settings.asr_use_fp16,
        default_language=settings.asr_language,
        chunk_length_s=settings.asr_chunk_length_s,
        vad_top_db=settings.vad_top_db,
    )


def get_asr_adapter() -> BaseASRAdapter:
    """FastAPI dependency trả về adapter ASR (dễ override bằng mock trong unit/integration test)."""
    return _build_default_asr_adapter()


def get_audio_processing_service(
    settings: Settings = Depends(get_settings),
) -> AudioProcessingService:
    """FastAPI dependency khởi tạo `AudioProcessingService` với `Settings` hiện hành."""
    return AudioProcessingService(settings=settings)
