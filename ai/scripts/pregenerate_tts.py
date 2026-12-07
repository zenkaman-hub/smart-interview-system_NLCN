"""Pre-generate MP3 disk cache (`ai/storage/tts/`) for all approved questions.

Supports pulling questions from:
- `auto` (default): tries Backend API (`GET /api/v1/questions/browse`) first so all expanded
  MySQL questions are included, and falls back to `ai/datasets/question_bank/exports/question_bank_*.jsonl`.
- `api`: reads directly from Spring Boot Backend API.
- `jsonl`: reads directly from local JSONL dataset exports.

Usage:
    cd ai
    .\.venv\Scripts\python.exe scripts\pregenerate_tts.py
    .\.venv\Scripts\python.exe scripts\pregenerate_tts.py --voices vi-VN-HoaiMyNeural,vi-VN-NamMinhNeural --rate +10%
"""

from __future__ import annotations

import argparse
import asyncio
import json
import sys
import time
from pathlib import Path

import httpx

AI_ROOT = Path(__file__).resolve().parents[1]
if str(AI_ROOT) not in sys.path:
    sys.path.insert(0, str(AI_ROOT))

from app.services.tts_service import get_tts_service  # noqa: E402


def load_from_api(base_url: str, email: str, password: str) -> list[str]:
    with httpx.Client(timeout=15.0) as client:
        login_res = client.post(
            f"{base_url.rstrip('/')}/auth/login",
            json={"email": email, "password": password},
        )
        login_res.raise_for_status()
        token = login_res.json()["data"]["accessToken"]
        headers = {"Authorization": f"Bearer {token}"}

        texts: list[str] = []
        page = 0
        while True:
            res = client.get(
                f"{base_url.rstrip('/')}/questions/browse",
                params={"page": page, "size": 100, "sort": "newest"},
                headers=headers,
            )
            res.raise_for_status()
            data = res.json()["data"]
            items = data.get("items", [])
            for item in items:
                qt = (item.get("questionText") or "").strip()
                if qt:
                    texts.append(qt)
            if page + 1 >= int(data.get("totalPages", 1)) or not items:
                break
            page += 1
        return texts


def load_from_jsonl() -> list[str]:
    exports_dir = AI_ROOT / "datasets" / "question_bank" / "exports"
    jsonl_files = sorted(exports_dir.glob("question_bank_*.jsonl"))
    texts: list[str] = []
    for path in jsonl_files:
        with path.open("r", encoding="utf-8") as fh:
            for line in fh:
                line = line.strip()
                if not line:
                    continue
                row = json.loads(line)
                qt = (row.get("question_text") or "").strip()
                if qt:
                    texts.append(qt)
    return texts


async def pregenerate(
    texts: list[str],
    voices: list[str],
    rate: str,
    concurrency: int,
) -> None:
    tts = get_tts_service()
    unique_texts = list(dict.fromkeys(texts))
    tasks_spec = [(voice, text) for voice in voices for text in unique_texts]

    total = len(tasks_spec)
    skipped = 0
    generated = 0
    failed = 0
    started = time.perf_counter()

    sem = asyncio.Semaphore(max(1, concurrency))

    async def worker(idx: int, voice: str, text: str) -> None:
        nonlocal skipped, generated, failed
        if tts.is_cached_on_disk(text, voice=voice, rate=rate):
            skipped += 1
            return
        async with sem:
            for attempt in range(2):
                try:
                    await tts.synthesize_mp3(text, voice=voice, rate=rate)
                    generated += 1
                    if (generated + skipped) % 25 == 0 or (generated + skipped) == total:
                        elapsed = time.perf_counter() - started
                        print(
                            f"[{generated + skipped}/{total}] generated={generated} "
                            f"skipped={skipped} failed={failed} ({elapsed:.1f}s)"
                        )
                    return
                except Exception as exc:
                    if attempt == 0:
                        await asyncio.sleep(1.0)
                    else:
                        failed += 1
                        print(f"WARN [{idx}] failed ({voice}): {exc}")

    await asyncio.gather(*(worker(i, v, t) for i, (v, t) in enumerate(tasks_spec, start=1)))
    elapsed = time.perf_counter() - started
    print(
        f"\nDone in {elapsed:.1f}s -> cache_dir={tts.cache_dir} | "
        f"total={total}, generated={generated}, skipped={skipped}, failed={failed}"
    )


def main() -> None:
    parser = argparse.ArgumentParser(description="Pre-generate MP3 disk cache for Interview Question Bank")
    parser.add_argument("--source", choices=["auto", "api", "jsonl"], default="auto")
    parser.add_argument("--api-url", default="http://localhost:8080/api/v1")
    parser.add_argument("--email", default="admin@smartinterview.local")
    parser.add_argument("--password", default="Admin@123")
    parser.add_argument(
        "--voices",
        default="vi-VN-HoaiMyNeural,vi-VN-NamMinhNeural",
        help="Comma-separated voices to pre-generate",
    )
    parser.add_argument("--rate", default="+10%", help="Speech rate (default +10%% = Tự nhiên)")
    parser.add_argument("--concurrency", type=int, default=3)
    args = parser.parse_args()

    texts: list[str] = []
    if args.source in ("auto", "api"):
        try:
            texts = load_from_api(args.api_url, args.email, args.password)
            print(f"Loaded {len(texts)} APPROVED questions from Backend API ({args.api_url}).")
        except Exception as exc:
            if args.source == "api":
                raise SystemExit(f"Failed to load questions from API: {exc}")
            print(f"Backend API unavailable ({exc}), falling back to JSONL exports...")

    if not texts:
        texts = load_from_jsonl()
        print(f"Loaded {len(texts)} questions from JSONL exports.")

    if not texts:
        raise SystemExit("No questions found to pre-generate.")

    voices = [v.strip() for v in args.voices.split(",") if v.strip()]
    asyncio.run(pregenerate(texts, voices, args.rate, args.concurrency))


if __name__ == "__main__":
    main()
