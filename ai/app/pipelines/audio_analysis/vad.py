"""Phát hiện vùng có tiếng nói (VAD) và thống kê khoảng lặng (Tuần 6 — Nhóm C).

Chức năng chính:
- Xác định các đoạn có tiếng nói (`vad_segments`) bằng phân tích năng lượng RMS thích nghi
  (`librosa.effects.split`) kết hợp gộp khoảng lặng ngắn và lọc nhiễu xung ngắn.
- Tính `audio_duration_sec`, `speech_duration_sec`, `silence_duration_sec`, `silence_ratio`,
  `pause_count` và `long_pause_count` minh bạch theo đơn vị giây.
- Phân biệt rõ `None` (không xác định khi thời lượng = 0) với `0.0` thực tế; không suy diễn tâm lý (`DEC-003`).
"""

from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np

_SILENCE_PEAK_THRESHOLD = 1e-5


@dataclass
class VadSegmentData:
    """Một khoảng thời gian có tiếng nói được phát hiện bởi VAD (đơn vị: giây)."""

    start_sec: float
    end_sec: float
    duration_sec: float


@dataclass
class VadResult:
    """Kết quả thống kê vùng tiếng nói và khoảng lặng của tệp âm thanh."""

    segments: list[VadSegmentData] = field(default_factory=list)
    audio_duration_sec: float = 0.0
    speech_duration_sec: float = 0.0
    silence_duration_sec: float = 0.0
    silence_ratio: float | None = None
    pause_count: int = 0
    long_pause_count: int = 0
    warnings: list[str] = field(default_factory=list)


def _merge_and_filter_intervals(
    intervals: np.ndarray,
    sample_rate: int,
    min_speech_sec: float,
    min_silence_sec: float,
) -> list[VadSegmentData]:
    """Gộp các khoảng tiếng nói cách nhau ngắn hơn `min_silence_sec` và loại bỏ nhiễu ngắn hơn `min_speech_sec`."""
    if intervals.size == 0:
        return []

    raw_pairs: list[tuple[float, float]] = [
        (float(start) / sample_rate, float(end) / sample_rate)
        for start, end in intervals
        if end > start
    ]
    if not raw_pairs:
        return []

    merged: list[list[float]] = [[raw_pairs[0][0], raw_pairs[0][1]]]
    for start_sec, end_sec in raw_pairs[1:]:
        gap = start_sec - merged[-1][1]
        if gap < min_silence_sec:
            merged[-1][1] = max(merged[-1][1], end_sec)
        else:
            merged.append([start_sec, end_sec])

    segments: list[VadSegmentData] = []
    for start_sec, end_sec in merged:
        duration = end_sec - start_sec
        if duration >= min_speech_sec:
            segments.append(
                VadSegmentData(
                    start_sec=round(start_sec, 3),
                    end_sec=round(end_sec, 3),
                    duration_sec=round(duration, 3),
                )
            )
    return segments


def detect_speech_segments(
    waveform: np.ndarray,
    sample_rate: int = 16000,
    *,
    top_db: float = 28.0,
    min_speech_ms: int = 200,
    min_silence_ms: int = 300,
    long_pause_sec: float = 1.0,
) -> VadResult:
    """Phát hiện vùng tiếng nói (VAD) và tính các chỉ số khoảng lặng trên tín hiệu mono."""
    warnings: list[str] = []
    if waveform.size == 0 or sample_rate <= 0:
        warnings.append("Tín hiệu âm thanh rỗng; không thể chạy VAD.")
        return VadResult(
            segments=[],
            audio_duration_sec=0.0,
            speech_duration_sec=0.0,
            silence_duration_sec=0.0,
            silence_ratio=None,
            pause_count=0,
            long_pause_count=0,
            warnings=warnings,
        )

    audio_duration_sec = float(len(waveform)) / float(sample_rate)
    peak = float(np.max(np.abs(waveform)))

    if peak < _SILENCE_PEAK_THRESHOLD:
        warnings.append("Không phát hiện đoạn tiếng nói nào (VAD): âm thanh im lặng hoàn toàn.")
        return VadResult(
            segments=[],
            audio_duration_sec=round(audio_duration_sec, 4),
            speech_duration_sec=0.0,
            silence_duration_sec=round(audio_duration_sec, 4),
            silence_ratio=1.0,
            pause_count=0,
            long_pause_count=0,
            warnings=warnings,
        )

    import librosa  # type: ignore[import-not-found]

    frame_length = min(1024, max(256, len(waveform)))
    hop_length = max(64, frame_length // 4)
    intervals = librosa.effects.split(
        waveform.astype(np.float32, copy=False),
        top_db=top_db,
        frame_length=frame_length,
        hop_length=hop_length,
    )

    min_speech_sec = float(min_speech_ms) / 1000.0
    min_silence_sec = float(min_silence_ms) / 1000.0
    segments = _merge_and_filter_intervals(intervals, sample_rate, min_speech_sec, min_silence_sec)

    if not segments:
        warnings.append("Không phát hiện đoạn tiếng nói nào đạt ngưỡng thời lượng tối thiểu (VAD).")
        return VadResult(
            segments=[],
            audio_duration_sec=round(audio_duration_sec, 4),
            speech_duration_sec=0.0,
            silence_duration_sec=round(audio_duration_sec, 4),
            silence_ratio=1.0,
            pause_count=0,
            long_pause_count=0,
            warnings=warnings,
        )

    speech_duration_sec = min(audio_duration_sec, sum(seg.duration_sec for seg in segments))
    silence_duration_sec = max(0.0, audio_duration_sec - speech_duration_sec)
    silence_ratio = round(silence_duration_sec / audio_duration_sec, 4) if audio_duration_sec > 0 else None

    # Đếm số khoảng nghỉ (pause) nằm giữa hai đoạn tiếng nói liên tiếp
    pause_count = 0
    long_pause_count = 0
    for idx in range(1, len(segments)):
        gap = max(0.0, segments[idx].start_sec - segments[idx - 1].end_sec)
        if gap >= min_silence_sec:
            pause_count += 1
        if gap >= long_pause_sec:
            long_pause_count += 1

    return VadResult(
        segments=segments,
        audio_duration_sec=round(audio_duration_sec, 4),
        speech_duration_sec=round(speech_duration_sec, 4),
        silence_duration_sec=round(silence_duration_sec, 4),
        silence_ratio=silence_ratio,
        pause_count=pause_count,
        long_pause_count=long_pause_count,
        warnings=warnings,
    )
