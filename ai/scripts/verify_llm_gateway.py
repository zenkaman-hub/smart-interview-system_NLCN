"""Script kiểm chứng thực tế kết nối FastAPI <-> FreeLLMAPI Gateway (T3.11).

Chức năng chính:
- Đọc cấu hình từ `ai/.env` (tuyệt đối không in giá trị `LLM_API_KEY`).
- Kiểm tra phản hồi văn bản (`chat_completion`) và phản hồi JSON (`chat_json`) tiếng Việt.
- Kiểm tra xử lý lỗi: API key sai, model không tồn tại và timeout cực ngắn.
- Ghi nhận thời gian phản hồi (`latency_ms`) và log lỗi chuẩn.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

AI_ROOT = Path(__file__).resolve().parents[1]
if str(AI_ROOT) not in sys.path:
    sys.path.insert(0, str(AI_ROOT))

from app.core.config import get_settings  # noqa: E402
from app.core.exceptions import AppException  # noqa: E402
from app.core.logging import setup_logging  # noqa: E402
from app.services.llm_client import OpenAICompatibleLLMClient, create_llm_client  # noqa: E402


def main() -> None:
    """Chạy lần lượt 5 kịch bản kiểm chứng kết nối thực tế với FreeLLMAPI."""
    settings = get_settings()
    setup_logging("INFO")

    print("=== KIỂM CHỨNG KẾT NỐI FREELMAPI (T3.11) ===")
    print(f"Base URL : {settings.llm_base_url}")
    print(f"Model    : {settings.llm_model}")
    print(f"API Key  : {'SET' if settings.llm_api_key else 'EMPTY'}")
    print(f"Timeout  : {settings.llm_timeout_seconds}s | Max retries: {settings.llm_max_retries}\n")

    client = create_llm_client(settings)

    # 1. Phản hồi văn bản tiếng Việt
    print("[1/5] Kiểm tra chat completion (văn bản)...")
    text_res = client.chat_completion(
        [
            {"role": "system", "content": "Bạn là trợ lý phỏng vấn IT, trả lời ngắn gọn trong 1 câu tiếng Việt."},
            {"role": "user", "content": "Process và Thread khác nhau điểm cốt lõi nào?"},
        ],
        temperature=0.0,
        max_tokens=120,
    )
    print(f"  -> OK | model={text_res.model} | latency={text_res.latency_ms} ms")
    print(f"  -> Content: {text_res.content}\n")

    # 2. Phản hồi JSON
    print("[2/5] Kiểm tra phản hồi JSON (`chat_json`)...")
    json_res = client.chat_json(
        [
            {
                "role": "system",
                "content": (
                    "Chỉ trả về duy nhất một JSON object hợp lệ với 2 khóa: "
                    "`difficulty` (EASY/MEDIUM/HARD) và `keywords` (mảng 3 chuỗi ngắn)."
                ),
            },
            {"role": "user", "content": "Câu hỏi: Giải thích nguyên lý ACID trong cơ sở dữ liệu quan hệ."},
        ],
        temperature=0.0,
        max_tokens=150,
    )
    print(f"  -> OK | model={json_res.model} | latency={json_res.latency_ms} ms")
    print(f"  -> Parsed JSON: {json.dumps(json_res.parsed_json, ensure_ascii=False)}\n")

    # 3. Xử lý lỗi API Key sai
    print("[3/5] Kiểm tra xử lý lỗi API Key sai...")
    bad_key_client = OpenAICompatibleLLMClient(
        base_url=settings.llm_base_url,
        api_key="invalid-freellmapi-key-test",
        default_model=settings.llm_model,
        timeout_seconds=10,
        max_retries=0,
    )
    try:
        bad_key_client.chat_completion([{"role": "user", "content": "Hi"}])
        print("  -> CẢNH BÁO: Gateway không từ chối API key sai.")
    except AppException as exc:
        print(f"  -> OK | Bắt được lỗi: {exc.error_code} (HTTP {exc.status_code}) — {exc.message}\n")

    # 4. Xử lý lỗi model không khả dụng
    print("[4/5] Kiểm tra xử lý model không khả dụng...")
    bad_model_client = OpenAICompatibleLLMClient(
        base_url=settings.llm_base_url,
        api_key=settings.llm_api_key,
        default_model="non-existent-model-xyz-999",
        timeout_seconds=10,
        max_retries=0,
    )
    try:
        bad_model_client.chat_completion([{"role": "user", "content": "Hi"}])
        print("  -> CẢNH BÁO: Gateway vẫn trả kết quả cho model không tồn tại.")
    except AppException as exc:
        print(f"  -> OK | Bắt được lỗi: {exc.error_code} (HTTP {exc.status_code}) — {exc.message}\n")

    # 5. Xử lý lỗi timeout
    print("[5/5] Kiểm tra xử lý timeout (timeout=0.001s)...")
    timeout_client = OpenAICompatibleLLMClient(
        base_url=settings.llm_base_url,
        api_key=settings.llm_api_key,
        default_model=settings.llm_model,
        timeout_seconds=0.001,
        max_retries=0,
    )
    try:
        timeout_client.chat_completion([{"role": "user", "content": "Hãy viết một đoạn giải thích ngắn về REST API."}])
        print("  -> CẢNH BÁO: Không kích hoạt được timeout với 0.001s.")
    except AppException as exc:
        print(f"  -> OK | Bắt được lỗi: {exc.error_code} (HTTP {exc.status_code}) — {exc.message}\n")

    print("=== HOÀN TẤT KIỂM CHỨNG FREELMAPI ===")


if __name__ == "__main__":
    main()
