"""Bộ kiểm thử đơn vị cho lớp `LLMClient` Adapter (T3.11 — DEC-006).

Chức năng chính:
- Kiểm tra gọi `chat_completion` (văn bản) và `chat_json` (JSON mode + fallback bóc markdown fence).
- Kiểm tra xử lý lỗi thiếu/sai API key (`LLM_AUTH_ERROR`, không retry).
- Kiểm tra xử lý timeout có retry giới hạn (`LLM_TIMEOUT`).
- Kiểm tra fallback sang model dự phòng khi model chính không khả dụng (`LLM_MODEL_UNAVAILABLE`).
- Đảm bảo không làm lộ API key trong thông điệp lỗi.
"""

from __future__ import annotations

import sys
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import MagicMock

AI_ROOT = Path(__file__).resolve().parents[1]
if str(AI_ROOT) not in sys.path:
    sys.path.insert(0, str(AI_ROOT))

from app.core.exceptions import AppException  # noqa: E402
from app.services.llm_client import LLMClient, OpenAICompatibleLLMClient, extract_json_from_text  # noqa: E402


class AuthenticationError(Exception):
    """Ngoại lệ giả lập lỗi xác thực HTTP 401 giống OpenAI SDK."""

    status_code = 401


class APITimeoutError(Exception):
    """Ngoại lệ giả lập lỗi timeout giống OpenAI SDK."""


class NotFoundError(Exception):
    """Ngoại lệ giả lập lỗi model không tồn tại HTTP 404 giống OpenAI SDK."""

    status_code = 404


class BadRequestError(Exception):
    """Ngoại lệ giả lập lỗi HTTP 400 khi model không hỗ trợ JSON mode."""

    status_code = 400


def _make_fake_completion(content: str, model: str = "auto:default") -> SimpleNamespace:
    """Tạo đối tượng phản hồi giả lập có cấu trúc giống `ChatCompletion` của OpenAI SDK."""
    return SimpleNamespace(
        model=model,
        choices=[
            SimpleNamespace(
                message=SimpleNamespace(content=content),
                finish_reason="stop",
            )
        ],
        usage=SimpleNamespace(prompt_tokens=15, completion_tokens=20, total_tokens=35),
    )


class TestLLMClient(unittest.TestCase):
    """Kiểm thử toàn diện `OpenAICompatibleLLMClient` bằng mock SDK client."""

    def test_extract_json_from_text_handles_plain_and_fenced_json(self) -> None:
        """Trích xuất đúng JSON từ chuỗi thuần, khối ```json``` và chuỗi có lời dẫn."""
        self.assertEqual(extract_json_from_text('{"a": 1}'), {"a": 1})
        self.assertEqual(extract_json_from_text('```json\n{"difficulty": "MEDIUM"}\n```'), {"difficulty": "MEDIUM"})
        self.assertEqual(extract_json_from_text('Kết quả: {"ok": true} xong.'), {"ok": True})

    def test_chat_completion_text_success(self) -> None:
        """Gọi `chat_completion` thành công trả về `LLMResponse` có nội dung, latency và usage."""
        sdk_mock = MagicMock()
        sdk_mock.chat.completions.create.return_value = _make_fake_completion(
            "Process có vùng nhớ riêng, Thread dùng chung bộ nhớ.",
            model="gemini-2.5-flash",
        )
        client = OpenAICompatibleLLMClient(
            base_url="http://localhost:3001/v1",
            api_key="test-secret-key",
            default_model="auto:default",
            client=sdk_mock,
        )

        res = client.chat_completion([{"role": "user", "content": "Process khác gì Thread?"}])
        self.assertEqual(res.content, "Process có vùng nhớ riêng, Thread dùng chung bộ nhớ.")
        self.assertEqual(res.model, "gemini-2.5-flash")
        self.assertEqual(res.requested_model, "auto:default")
        self.assertEqual(res.usage["total_tokens"], 35)
        self.assertGreaterEqual(res.latency_ms, 0.0)
        self.assertFalse(res.used_fallback)

    def test_chat_json_falls_back_when_json_mode_unsupported(self) -> None:
        """Nếu model từ chối `response_format=json_object` (400), tự gọi lại không dùng response_format và parse JSON."""
        sdk_mock = MagicMock()
        sdk_mock.chat.completions.create.side_effect = [
            BadRequestError("response_format json_object is not supported"),
            _make_fake_completion('```json\n{"difficulty": "HARD", "keywords": ["ACID"]}\n```'),
        ]
        client = OpenAICompatibleLLMClient(
            base_url="http://localhost:3001/v1",
            api_key="test-secret-key",
            default_model="auto:default",
            max_retries=1,
            retry_backoff_seconds=0.0,
            client=sdk_mock,
        )

        res = client.chat_json([{"role": "user", "content": "Trả JSON"}])
        self.assertEqual(res.parsed_json, {"difficulty": "HARD", "keywords": ["ACID"]})
        self.assertEqual(sdk_mock.chat.completions.create.call_count, 2)
        self.assertIn("response_format", sdk_mock.chat.completions.create.call_args_list[0].kwargs)
        self.assertNotIn("response_format", sdk_mock.chat.completions.create.call_args_list[1].kwargs)

    def test_missing_or_invalid_api_key_raises_auth_error_without_retry(self) -> None:
        """Thiếu API key hoặc gặp lỗi 401 phải ném `LLM_AUTH_ERROR` ngay, không retry và không lộ key."""
        empty_key_client = OpenAICompatibleLLMClient(
            base_url="http://localhost:3001/v1",
            api_key="",
            default_model="auto:default",
        )
        with self.assertRaises(AppException) as ctx_empty:
            empty_key_client.chat_completion([{"role": "user", "content": "Hi"}])
        self.assertEqual(ctx_empty.exception.error_code, "LLM_AUTH_ERROR")

        sdk_mock = MagicMock()
        sdk_mock.chat.completions.create.side_effect = AuthenticationError("Invalid key sk-secret-12345")
        client = OpenAICompatibleLLMClient(
            base_url="http://localhost:3001/v1",
            api_key="sk-secret-12345",
            default_model="auto:default",
            max_retries=2,
            retry_backoff_seconds=0.0,
            client=sdk_mock,
        )
        with self.assertRaises(AppException) as ctx_auth:
            client.chat_completion([{"role": "user", "content": "Hi"}])
        self.assertEqual(ctx_auth.exception.error_code, "LLM_AUTH_ERROR")
        self.assertEqual(sdk_mock.chat.completions.create.call_count, 1)
        self.assertNotIn("sk-secret-12345", ctx_auth.exception.message)

    def test_timeout_retries_then_raises_504(self) -> None:
        """Gặp `APITimeoutError` phải retry đúng `max_retries` lần rồi ném `LLM_TIMEOUT` (504)."""
        sdk_mock = MagicMock()
        sdk_mock.chat.completions.create.side_effect = APITimeoutError("timed out")
        client = OpenAICompatibleLLMClient(
            base_url="http://localhost:3001/v1",
            api_key="test-key",
            default_model="auto:default",
            max_retries=2,
            retry_backoff_seconds=0.0,
            client=sdk_mock,
        )

        with self.assertRaises(AppException) as ctx:
            client.chat_completion([{"role": "user", "content": "Hi"}])
        self.assertEqual(ctx.exception.error_code, "LLM_TIMEOUT")
        self.assertEqual(ctx.exception.status_code, 504)
        # 1 lần gọi đầu + 2 lần retry = 3 lần
        self.assertEqual(sdk_mock.chat.completions.create.call_count, 3)

    def test_model_unavailable_falls_back_to_secondary_model(self) -> None:
        """Khi model chính không khả dụng (404), tự chuyển sang model dự phòng trong `fallback_models`."""
        sdk_mock = MagicMock()
        sdk_mock.chat.completions.create.side_effect = [
            NotFoundError("Model primary-model not found"),
            _make_fake_completion("Phản hồi từ model dự phòng.", model="backup-model"),
        ]
        client = OpenAICompatibleLLMClient(
            base_url="http://localhost:3001/v1",
            api_key="test-key",
            default_model="primary-model",
            fallback_models=["backup-model"],
            max_retries=0,
            retry_backoff_seconds=0.0,
            client=sdk_mock,
        )

        res = client.chat_completion([{"role": "user", "content": "Xin chào"}])
        self.assertEqual(res.model, "backup-model")
        self.assertTrue(res.used_fallback)
        self.assertEqual(res.content, "Phản hồi từ model dự phòng.")

    def test_shared_llm_client_chat_and_chat_from_prompts(self) -> None:
        """Giao diện `LLMClient.chat()` và `chat_from_prompts()` truyền đúng system/user prompt."""
        sdk_mock = MagicMock()
        sdk_mock.chat.completions.create.side_effect = [
            _make_fake_completion("Trả lời ngắn.", model="qwen3.8-27b"),
            _make_fake_completion('{"difficulty": "MEDIUM"}', model="qwen3.8-27b"),
        ]
        client = LLMClient(
            base_url="http://localhost:3001/v1",
            api_key="test-key",
            default_model="qwen3.8-27b",
            client=sdk_mock,
        )

        r1 = client.chat([{"role": "user", "content": "Xin chào"}], temperature=0.2, max_tokens=64)
        self.assertEqual(r1.content, "Trả lời ngắn.")
        self.assertEqual(sdk_mock.chat.completions.create.call_args_list[0].kwargs["max_tokens"], 64)

        r2 = client.chat_from_prompts(
            system_prompt="Bạn là hệ thống gợi ý metadata.",
            user_prompt="Câu hỏi về REST API",
            expect_json=True,
        )
        self.assertEqual(r2.parsed_json, {"difficulty": "MEDIUM"})
        sent_messages = sdk_mock.chat.completions.create.call_args_list[1].kwargs["messages"]
        self.assertEqual(sent_messages[0]["role"], "system")
        self.assertEqual(sent_messages[1]["role"], "user")


if __name__ == "__main__":
    unittest.main()
