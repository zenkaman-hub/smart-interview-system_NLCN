"""Endpoints FastAPI cho Speech-to-Text và Audio Analysis (Tuần 6 — Nhóm F).

Chức năng chính:
- `POST /api/v1/speech/transcribe`: nhận tệp audio (WebM/Opus, WAV, MP3, M4A) → transcript gốc + segments.
- `POST /api/v1/audio/analyze`: phân tích đặc trưng âm thanh (VAD, F0, RMS, tốc độ nói, từ đệm nếu có transcript).
- `POST /api/v1/audio/process`: pipeline gộp 1 lần upload (Preprocess + ASR + VAD + Librosa + Filler words).
- Kế thừa `verify_internal_api_key` từ `api_v1_router` và chuẩn hóa vỏ `ApiResponse[T]`.
"""

from __future__ import annotations

from fastapi import APIRouter, Depends, File, Form, Query, Request, UploadFile
from fastapi.responses import Response
from pydantic import BaseModel, Field

from app.pipelines.asr.base import BaseASRAdapter
from app.schemas.audio import (
    AudioAnalyzeResponseData,
    AudioProcessResponseData,
    SpeechTranscribeResponseData,
)
from app.schemas.common import ApiResponse
from app.services.audio_service import (
    AudioProcessingService,
    get_asr_adapter,
    get_audio_processing_service,
)
from app.services.tts_service import TtsService, get_tts_service

speech_router = APIRouter(prefix="/speech", tags=["Speech & Audio Analysis"])
audio_router = APIRouter(prefix="/audio", tags=["Speech & Audio Analysis"])


class SpeechSynthesizeRequest(BaseModel):
    text: str = Field(..., min_length=1, max_length=1500)
    voice: str | None = Field(default="vi-VN-HoaiMyNeural", max_length=64)
    rate: str | None = Field(default="+0%", max_length=16)


@speech_router.post(
    "/synthesize",
    summary="Chuyển câu hỏi thành giọng đọc Neural song ngữ Việt-Anh (Edge TTS MP3)",
    responses={200: {"content": {"audio/mpeg": {}}}},
)
async def synthesize_speech(
    payload: SpeechSynthesizeRequest,
    tts_service: TtsService = Depends(get_tts_service),
) -> Response:
    """Sinh audio MP3 bằng Microsoft Edge Neural TTS hỗ trợ phát âm thuật ngữ IT tiếng Anh tự nhiên."""
    audio_bytes = await tts_service.synthesize_mp3(
        payload.text,
        voice=payload.voice,
        rate=payload.rate,
    )
    return Response(content=audio_bytes, media_type="audio/mpeg")


@speech_router.post(
    "/transcribe",
    response_model=ApiResponse[SpeechTranscribeResponseData],
    summary="Chuyển giọng nói tiếng Việt thành văn bản (ASR — Whisper)",
    description=(
        "Nhận tệp âm thanh (WebM/Opus, WAV, MP3, M4A), kiểm tra chữ ký tệp thực tế (không tin MIME), "
        "chuẩn hóa về 16kHz mono, cắt khoảng lặng bằng VAD chống lặp, xóa tệp tạm sau xử lý và chạy ASR "
        "(mặc định `openai/whisper-medium`, cấu hình qua `ASR_MODEL`). "
        "Giữ nguyên `transcript` gốc và trả kèm `segments`/timestamps."
    ),
)
async def transcribe_speech(
    request: Request,
    file: UploadFile = File(..., description="Tệp âm thanh định dạng WebM/Opus, WAV, MP3 hoặc M4A."),
    language: str | None = Query(
        default=None,
        max_length=16,
        description="Mã ngôn ngữ ASR tùy chọn (mặc định theo `ASR_LANGUAGE`, VD `vi`).",
    ),
    initial_prompt: str | None = Query(
        default=None,
        max_length=500,
        description="Gợi ý ngữ cảnh/từ vựng tùy chọn cho Whisper (VD câu hỏi hoặc thuật ngữ IT tiếng Anh).",
    ),
    hint_keywords: str | None = Query(
        default=None,
        max_length=500,
        description="Danh sách thuật ngữ IT phân tách bởi dấu phẩy (VD `Index, MySQL, SELECT, INSERT`).",
    ),
    asr_adapter: BaseASRAdapter = Depends(get_asr_adapter),
    audio_service: AudioProcessingService = Depends(get_audio_processing_service),
) -> ApiResponse[SpeechTranscribeResponseData]:
    """Xử lý upload tệp âm thanh và trả về transcript gốc cùng segments từ ASR."""
    content = await file.read()
    filename = file.filename or "uploaded_audio"
    result = audio_service.transcribe_audio(
        content,
        filename,
        asr_adapter,
        language=language,
        initial_prompt=initial_prompt,
        hint_keywords=hint_keywords,
    )
    correlation_id = getattr(request.state, "correlation_id", "-")
    return ApiResponse[SpeechTranscribeResponseData](
        data=result,
        message="Audio transcribed successfully",
        correlation_id=correlation_id,
    )


@audio_router.post(
    "/analyze",
    response_model=ApiResponse[AudioAnalyzeResponseData],
    summary="Trích xuất đặc trưng âm thanh khách quan (VAD + Librosa + Filler words)",
    description=(
        "Trích xuất `audio_duration_sec`, `speech_duration_sec`, `silence_ratio`, `vad_segments`, "
        "`pitch_features` (F0), `energy_features` (RMS), `speaking_rate_wpm` và `filler_words` "
        "(nếu truyền kèm `transcript`). Phân biệt rõ `null` với `0`; tuyệt đối không suy diễn cảm xúc/tính cách (`DEC-003`)."
    ),
)
async def analyze_audio(
    request: Request,
    file: UploadFile = File(..., description="Tệp âm thanh định dạng WebM/Opus, WAV, MP3 hoặc M4A."),
    transcript: str | None = Form(
        default=None,
        description="Transcript tùy chọn để tính `speaking_rate_wpm` và thống kê `filler_words` tiếng Việt.",
    ),
    audio_service: AudioProcessingService = Depends(get_audio_processing_service),
) -> ApiResponse[AudioAnalyzeResponseData]:
    """Phân tích đặc trưng âm thanh từ tệp upload và (tùy chọn) transcript đi kèm."""
    content = await file.read()
    filename = file.filename or "uploaded_audio"
    result = audio_service.analyze_audio(
        content,
        filename,
        transcript=transcript,
    )
    correlation_id = getattr(request.state, "correlation_id", "-")
    return ApiResponse[AudioAnalyzeResponseData](
        data=result,
        message="Audio analyzed successfully",
        correlation_id=correlation_id,
    )


@audio_router.post(
    "/process",
    response_model=ApiResponse[AudioProcessResponseData],
    summary="Pipeline gộp 1 lần upload: Preprocess + ASR + VAD + Librosa + Filler words",
    description=(
        "Tiếp nhận tệp âm thanh 1 lần duy nhất, chuẩn hóa 16kHz mono, chạy ASR (mặc định `openai/whisper-medium`), "
        "sau đó trích xuất đầy đủ đặc trưng âm thanh (VAD, F0, RMS, WPM) và thống kê từ đệm tiếng Việt "
        "mà không sửa đổi `transcript` gốc."
    ),
)
async def process_audio(
    request: Request,
    file: UploadFile = File(..., description="Tệp âm thanh định dạng WebM/Opus, WAV, MP3 hoặc M4A."),
    language: str | None = Query(
        default=None,
        max_length=16,
        description="Mã ngôn ngữ ASR tùy chọn (mặc định theo `ASR_LANGUAGE`, VD `vi`).",
    ),
    initial_prompt: str | None = Query(
        default=None,
        max_length=500,
        description="Gợi ý ngữ cảnh/từ vựng tùy chọn cho Whisper (VD câu hỏi hoặc thuật ngữ IT tiếng Anh).",
    ),
    hint_keywords: str | None = Query(
        default=None,
        max_length=500,
        description="Danh sách thuật ngữ IT phân tách bởi dấu phẩy (VD `Index, MySQL, SELECT, INSERT`).",
    ),
    asr_adapter: BaseASRAdapter = Depends(get_asr_adapter),
    audio_service: AudioProcessingService = Depends(get_audio_processing_service),
) -> ApiResponse[AudioProcessResponseData]:
    """Chạy toàn bộ pipeline xử lý giọng nói và phân tích âm thanh trong một yêu cầu duy nhất."""
    content = await file.read()
    filename = file.filename or "uploaded_audio"
    result = audio_service.process_audio(
        content,
        filename,
        asr_adapter,
        language=language,
        initial_prompt=initial_prompt,
        hint_keywords=hint_keywords,
    )
    correlation_id = getattr(request.state, "correlation_id", "-")
    return ApiResponse[AudioProcessResponseData](
        data=result,
        message="Audio processed successfully",
        correlation_id=correlation_id,
    )
