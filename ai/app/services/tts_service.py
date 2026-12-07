"""Neural Text-to-Speech service using Microsoft Edge TTS (`edge-tts`).

Supports Vietnamese Neural voices (`vi-VN-HoaiMyNeural` / `vi-VN-NamMinhNeural`)
with zero GPU VRAM usage and a 2-tier MP3 cache (in-memory LRU + persistent disk cache in `ai/storage/tts/`).
"""

from __future__ import annotations

import hashlib
import logging
import re
from collections import OrderedDict
from pathlib import Path

import edge_tts

from app.core.exceptions import AppException

logger = logging.getLogger(__name__)

AI_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_TTS_CACHE_DIR = AI_ROOT / "storage" / "tts"

ALLOWED_VOICES: dict[str, str] = {
    "vi-VN-HoaiMyNeural": "vi-VN-HoaiMyNeural",
    "vi-VN-NamMinhNeural": "vi-VN-NamMinhNeural",
    "female": "vi-VN-HoaiMyNeural",
    "male": "vi-VN-NamMinhNeural",
}
DEFAULT_VOICE = "vi-VN-HoaiMyNeural"
MAX_CACHE_ITEMS = 256

_IT_SPEECH_REPLACEMENTS: list[tuple[re.Pattern[str], str]] = [
    (re.compile(r"\bC\+\+", re.IGNORECASE), "C plus plus"),
    (re.compile(r"\bC#", re.IGNORECASE), "C sharp"),
    (re.compile(r"\bB\+Tree\b", re.IGNORECASE), "B plus Tree"),
    (re.compile(r"\bCI/CD\b", re.IGNORECASE), "C I C D"),
    (re.compile(r"\bUI/UX\b", re.IGNORECASE), "U I U X"),
    (re.compile(r"\bRESTful\b", re.IGNORECASE), "REST full"),
]


class TtsService:
    """Synthesizes Vietnamese speech to MP3 bytes with RAM LRU + persistent disk caching."""

    def __init__(
        self,
        max_cache_items: int = MAX_CACHE_ITEMS,
        cache_dir: Path | None = None,
    ) -> None:
        self._max_cache_items = max_cache_items
        self._cache_dir = cache_dir or DEFAULT_TTS_CACHE_DIR
        self._cache: OrderedDict[tuple[str, str, str], bytes] = OrderedDict()

    @property
    def cache_dir(self) -> Path:
        return self._cache_dir

    @staticmethod
    def resolve_voice(voice: str | None) -> str:
        if not voice or not voice.strip():
            return DEFAULT_VOICE
        return ALLOWED_VOICES.get(voice.strip(), DEFAULT_VOICE)

    @staticmethod
    def normalize_rate(rate: str | None) -> str:
        if not rate or not rate.strip():
            return "+0%"
        cleaned = rate.strip()
        if re.fullmatch(r"[+-](?:[0-4]?\d|50)%", cleaned):
            return cleaned
        return "+0%"

    @staticmethod
    def preprocess_text(text: str) -> str:
        normalized = " ".join(text.strip().split())
        for pattern, replacement in _IT_SPEECH_REPLACEMENTS:
            normalized = pattern.sub(replacement, normalized)
        return normalized

    def get_cache_path(self, text: str, *, voice: str | None = None, rate: str | None = None) -> Path:
        cleaned = self.preprocess_text(text)
        resolved_voice = self.resolve_voice(voice)
        resolved_rate = self.normalize_rate(rate)
        digest = hashlib.sha256(f"{resolved_voice}|{resolved_rate}|{cleaned}".encode("utf-8")).hexdigest()[:24]
        return self._cache_dir / f"{resolved_voice}_{digest}.mp3"

    def is_cached_on_disk(self, text: str, *, voice: str | None = None, rate: str | None = None) -> bool:
        path = self.get_cache_path(text, voice=voice, rate=rate)
        return path.is_file() and path.stat().st_size > 0

    def _put_ram_cache(self, key: tuple[str, str, str], audio_bytes: bytes) -> None:
        self._cache[key] = audio_bytes
        self._cache.move_to_end(key)
        if len(self._cache) > self._max_cache_items:
            self._cache.popitem(last=False)

    def _write_disk_cache(self, path: Path, audio_bytes: bytes) -> None:
        try:
            path.parent.mkdir(parents=True, exist_ok=True)
            tmp_path = path.with_suffix(".mp3.tmp")
            tmp_path.write_bytes(audio_bytes)
            tmp_path.replace(path)
        except OSError as exc:
            logger.warning("Failed to persist TTS disk cache at %s: %s", path, exc)

    async def synthesize_mp3(
        self,
        text: str,
        *,
        voice: str | None = None,
        rate: str | None = None,
    ) -> bytes:
        cleaned = self.preprocess_text(text)
        if not cleaned:
            raise AppException(
                error_code="TTS_EMPTY_TEXT",
                message="Text to synthesize must not be empty.",
                status_code=400,
            )

        resolved_voice = self.resolve_voice(voice)
        resolved_rate = self.normalize_rate(rate)
        cache_key = (resolved_voice, resolved_rate, cleaned)

        # Tier 1: RAM LRU cache
        cached = self._cache.get(cache_key)
        if cached is not None:
            self._cache.move_to_end(cache_key)
            return cached

        # Tier 2: Persistent disk cache (ai/storage/tts/*.mp3)
        disk_path = self.get_cache_path(cleaned, voice=resolved_voice, rate=resolved_rate)
        if disk_path.is_file():
            try:
                disk_bytes = disk_path.read_bytes()
                if disk_bytes:
                    self._put_ram_cache(cache_key, disk_bytes)
                    return disk_bytes
            except OSError as exc:
                logger.warning("Failed to read TTS disk cache %s: %s", disk_path, exc)

        # Cache miss: generate via Edge TTS
        try:
            communicate = edge_tts.Communicate(cleaned, voice=resolved_voice, rate=resolved_rate)
            chunks: list[bytes] = []
            async for chunk in communicate.stream():
                if chunk.get("type") == "audio" and chunk.get("data"):
                    chunks.append(chunk["data"])
            audio_bytes = b"".join(chunks)
            if not audio_bytes:
                raise AppException(
                    error_code="TTS_EMPTY_AUDIO",
                    message="TTS provider returned empty audio.",
                    status_code=502,
                )
        except AppException:
            raise
        except Exception as exc:
            logger.error("edge-tts synthesis failed: %s", exc)
            raise AppException(
                error_code="TTS_SYNTHESIS_FAILED",
                message="Failed to synthesize speech via Edge TTS.",
                status_code=502,
            ) from exc

        self._write_disk_cache(disk_path, audio_bytes)
        self._put_ram_cache(cache_key, audio_bytes)
        return audio_bytes


_tts_service = TtsService()


def get_tts_service() -> TtsService:
    return _tts_service
