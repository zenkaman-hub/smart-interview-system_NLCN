"""Lớp adapter `LLMClient` chuẩn OpenAI-compatible kết nối FreeLLMAPI / Gemini / OpenRouter (T3.11).

Chức năng chính:
- Tách biệt hoàn toàn lớp gọi LLM khỏi nghiệp vụ chính theo `DEC-006`.
- Đọc `LLM_BASE_URL`, `LLM_API_KEY`, `LLM_MODEL`, `LLM_FALLBACK_MODELS`, `LLM_TIMEOUT_SECONDS`,
  `LLM_MAX_RETRIES` từ biến môi trường (tuyệt đối không hardcode hay ghi log API key).
- Hỗ trợ `chat_completion` (văn bản) và `chat_json` (JSON mode có fallback trích xuất JSON).
- Xử lý chặt chẽ timeout, lỗi API key, model không khả dụng, retry giới hạn, fallback model
  và ghi log an toàn (`provider`, `model`, `latency_ms`, `status`).
"""

from __future__ import annotations

import json
import logging
import re
import time
from abc import ABC, abstractmethod
from collections.abc import Sequence
from dataclasses import dataclass, field
from functools import lru_cache
from typing import Any

from app.core.config import Settings, get_settings
from app.core.exceptions import AppException

logger = logging.getLogger("app.services.llm_client")

_JSON_FENCE_RE = re.compile(r"```(?:json)?\s*(.*?)\s*```", flags=re.DOTALL | re.IGNORECASE)


def extract_json_from_text(raw_text: str) -> Any:
    """Trích xuất và parse JSON từ chuỗi phản hồi LLM (hỗ trợ bóc khối ```json ... ```)."""
    cleaned = raw_text.strip()
    if not cleaned:
        raise ValueError("Phản hồi LLM rỗng, không thể parse JSON.")

    try:
        return json.loads(cleaned)
    except json.JSONDecodeError:
        pass

    fence_match = _JSON_FENCE_RE.search(cleaned)
    if fence_match:
        return json.loads(fence_match.group(1).strip())

    # Tìm cặp ngoặc JSON đầu/cuối ({...} hoặc [...]) nếu model có thêm lời dẫn ngắn
    first_obj = cleaned.find("{")
    last_obj = cleaned.rfind("}")
    if first_obj != -1 and last_obj > first_obj:
        return json.loads(cleaned[first_obj : last_obj + 1])

    first_arr = cleaned.find("[")
    last_arr = cleaned.rfind("]")
    if first_arr != -1 and last_arr > first_arr:
        return json.loads(cleaned[first_arr : last_arr + 1])

    raise ValueError("Không tìm thấy cấu trúc JSON hợp lệ trong phản hồi LLM.")


@dataclass(frozen=True)
class LLMResponse:
    """Đối tượng chuẩn chứa kết quả trả về từ LLM Gateway kèm thông số đo hiệu năng."""

    content: str
    model: str
    requested_model: str
    provider: str
    latency_ms: float
    finish_reason: str | None = None
    usage: dict[str, int] = field(default_factory=dict)
    used_fallback: bool = False
    parsed_json: Any = None


class BaseLLMClient(ABC):
    """Giao diện trừu tượng cho mọi LLM provider adapter nhằm dễ mock và thay đổi nhà cung cấp."""

    @abstractmethod
    def chat_completion(
        self,
        messages: Sequence[dict[str, str]],
        *,
        model: str | None = None,
        temperature: float = 0.0,
        max_tokens: int | None = None,
        timeout_seconds: float | None = None,
    ) -> LLMResponse:
        """Gửi yêu cầu chat completion và nhận phản hồi văn bản."""

    @abstractmethod
    def chat_json(
        self,
        messages: Sequence[dict[str, str]],
        *,
        model: str | None = None,
        temperature: float = 0.0,
        max_tokens: int | None = None,
        timeout_seconds: float | None = None,
    ) -> LLMResponse:
        """Gửi yêu cầu chat completion và trả về `LLMResponse` có kèm `parsed_json` hợp lệ."""

    def chat(
        self,
        messages: Sequence[dict[str, str]],
        *,
        model: str | None = None,
        temperature: float = 0.0,
        max_tokens: int | None = None,
        timeout_seconds: float | None = None,
    ) -> LLMResponse:
        """Gửi yêu cầu chat completion (tên gọi chuẩn ngắn gọn theo đặc tả T3.12)."""
        return self.chat_completion(
            messages,
            model=model,
            temperature=temperature,
            max_tokens=max_tokens,
            timeout_seconds=timeout_seconds,
        )

    def chat_from_prompts(
        self,
        *,
        system_prompt: str,
        user_prompt: str,
        model: str | None = None,
        temperature: float = 0.0,
        max_tokens: int | None = None,
        timeout_seconds: float | None = None,
        expect_json: bool = False,
    ) -> LLMResponse:
        """Hỗ trợ truyền trực tiếp `system_prompt` và `user_prompt` (tùy chọn chế độ JSON)."""
        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ]
        if expect_json:
            return self.chat_json(
                messages,
                model=model,
                temperature=temperature,
                max_tokens=max_tokens,
                timeout_seconds=timeout_seconds,
            )
        return self.chat(
            messages,
            model=model,
            temperature=temperature,
            max_tokens=max_tokens,
            timeout_seconds=timeout_seconds,
        )


class OpenAICompatibleLLMClient(BaseLLMClient):
    """Triển khai `LLMClient` dùng OpenAI Python SDK tương thích FreeLLMAPI / OpenRouter / Gemini."""

    def __init__(
        self,
        *,
        base_url: str,
        api_key: str,
        default_model: str,
        provider: str = "freellmapi",
        fallback_models: Sequence[str] | None = None,
        timeout_seconds: float = 45.0,
        max_retries: int = 2,
        default_max_tokens: int | None = 900,
        retry_backoff_seconds: float = 0.5,
        client: Any | None = None,
    ) -> None:
        """Khởi tạo LLMClient với cấu hình gateway, timeout, retry và danh sách model dự phòng."""
        self.base_url = base_url.strip()
        self._api_key = api_key.strip()
        self.default_model = default_model.strip()
        self.provider = provider.strip() or "openai-compatible"
        self.fallback_models = [m.strip() for m in (fallback_models or []) if m.strip()]
        self.timeout_seconds = float(timeout_seconds)
        self.max_retries = max(0, int(max_retries))
        self.default_max_tokens = default_max_tokens
        self.retry_backoff_seconds = max(0.0, float(retry_backoff_seconds))
        self._client = client

    def _get_sdk_client(self) -> Any:
        """Khởi tạo hoặc trả về OpenAI SDK client đã cấu hình `base_url` và `api_key`."""
        if not self._api_key:
            logger.error(
                "LLM auth error | provider=%s | reason=missing_api_key",
                self.provider,
            )
            raise AppException(
                error_code="LLM_AUTH_ERROR",
                message="Thiếu cấu hình `LLM_API_KEY` trong biến môi trường.",
                status_code=502,
            )

        if self._client is not None:
            return self._client

        try:
            from openai import OpenAI  # type: ignore[import-not-found]
        except ImportError as exc:
            raise AppException(
                error_code="LLM_DEPENDENCY_MISSING",
                message="Chưa cài đặt thư viện `openai`. Hãy chạy `pip install openai`.",
                status_code=503,
            ) from exc

        # Tắt retry ẩn bên trong SDK để tự kiểm soát retry, fallback và logging minh bạch
        self._client = OpenAI(
            base_url=self.base_url,
            api_key=self._api_key,
            timeout=self.timeout_seconds,
            max_retries=0,
        )
        return self._client

    def _build_candidate_models(self, requested_model: str | None) -> list[str]:
        """Tạo danh sách model thử lần lượt (model chính + danh sách fallback không trùng lặp)."""
        primary = (requested_model or self.default_model).strip()
        if not primary:
            raise AppException(
                error_code="LLM_MODEL_NOT_CONFIGURED",
                message="Chưa cấu hình `LLM_MODEL` mặc định hoặc tên model cho yêu cầu.",
                status_code=400,
            )

        candidates = [primary]
        for fb in self.fallback_models:
            if fb not in candidates:
                candidates.append(fb)
        return candidates

    def _classify_exception(self, exc: Exception) -> tuple[str, int, bool, bool]:
        """Phân loại ngoại lệ từ OpenAI SDK -> `(error_code, status_code, retryable, allow_fallback)`."""
        name = type(exc).__name__
        status_code = getattr(exc, "status_code", None)

        if name in ("AuthenticationError", "PermissionDeniedError") or status_code in (401, 403):
            return ("LLM_AUTH_ERROR", 502, False, False)

        if name in ("APITimeoutError", "TimeoutError"):
            return ("LLM_TIMEOUT", 504, True, True)

        if name == "APIConnectionError":
            return ("LLM_CONNECTION_ERROR", 503, True, False)

        if name == "NotFoundError" or status_code == 404:
            # Model không tồn tại -> không retry vô ích trên cùng model, chuyển ngay sang fallback
            return ("LLM_MODEL_UNAVAILABLE", 503, False, True)

        if name in ("RateLimitError", "InternalServerError") or status_code in (
            429,
            500,
            502,
            503,
            504,
        ):
            return ("LLM_MODEL_UNAVAILABLE", 503, True, True)

        if name in ("BadRequestError", "UnprocessableEntityError") or status_code in (400, 422):
            return ("LLM_BAD_REQUEST", 502, False, True)

        return ("LLM_GATEWAY_ERROR", 502, False, True)

    def _invoke_single_call(
        self,
        sdk_client: Any,
        *,
        model: str,
        messages: Sequence[dict[str, str]],
        temperature: float,
        max_tokens: int | None,
        timeout_seconds: float,
        response_format: dict[str, Any] | None,
    ) -> Any:
        """Gọi trực tiếp `chat.completions.create` với các tham số đã chuẩn hóa."""
        kwargs: dict[str, Any] = {
            "model": model,
            "messages": list(messages),
            "temperature": temperature,
            "timeout": timeout_seconds,
        }
        if max_tokens is not None:
            kwargs["max_tokens"] = max_tokens
        if response_format is not None:
            kwargs["response_format"] = response_format

        return sdk_client.chat.completions.create(**kwargs)

    def _extract_usage(self, raw_completion: Any) -> dict[str, int]:
        """Trích xuất thống kê token sử dụng từ phản hồi OpenAI-compatible (nếu có)."""
        usage = getattr(raw_completion, "usage", None)
        if usage is None:
            return {}
        stats: dict[str, int] = {}
        for key in ("prompt_tokens", "completion_tokens", "total_tokens"):
            val = getattr(usage, key, None)
            if isinstance(val, int):
                stats[key] = val
        return stats

    def _execute(
        self,
        messages: Sequence[dict[str, str]],
        *,
        model: str | None = None,
        temperature: float = 0.0,
        max_tokens: int | None = None,
        timeout_seconds: float | None = None,
        expect_json: bool = False,
    ) -> LLMResponse:
        """Thực thi gọi LLM có retry giới hạn, fallback model và log an toàn."""
        if not messages:
            raise AppException(
                error_code="INVALID_LLM_MESSAGES",
                message="Danh sách `messages` gửi tới LLM không được rỗng.",
                status_code=422,
            )

        sdk_client = self._get_sdk_client()
        candidates = self._build_candidate_models(model)
        requested_model = candidates[0]
        effective_timeout = float(timeout_seconds if timeout_seconds is not None else self.timeout_seconds)
        effective_max_tokens = max_tokens if max_tokens is not None else self.default_max_tokens

        last_error_code = "LLM_MODEL_UNAVAILABLE"
        last_status_code = 503
        last_error_message = "Không thể nhận phản hồi hợp lệ từ LLM Gateway."

        for model_idx, candidate_model in enumerate(candidates):
            used_fallback = model_idx > 0
            response_format: dict[str, Any] | None = {"type": "json_object"} if expect_json else None

            for attempt in range(1, self.max_retries + 2):
                t0 = time.perf_counter()
                try:
                    raw = self._invoke_single_call(
                        sdk_client,
                        model=candidate_model,
                        messages=messages,
                        temperature=temperature,
                        max_tokens=effective_max_tokens,
                        timeout_seconds=effective_timeout,
                        response_format=response_format,
                    )
                    latency_ms = round((time.perf_counter() - t0) * 1000.0, 2)

                    choices = getattr(raw, "choices", None) or []
                    if not choices:
                        raise RuntimeError("Phản hồi LLM không có phần tử `choices`.")

                    message_obj = getattr(choices[0], "message", None)
                    content = (getattr(message_obj, "content", None) or "").strip()
                    finish_reason = getattr(choices[0], "finish_reason", None)
                    actual_model = str(getattr(raw, "model", None) or candidate_model)

                    parsed_json: Any = None
                    if expect_json:
                        parsed_json = extract_json_from_text(content)

                    usage_stats = self._extract_usage(raw)
                    logger.info(
                        "LLM call OK | provider=%s | model=%s | actual_model=%s | attempt=%d | latency_ms=%.2f | tokens=%s | fallback=%s | json=%s",
                        self.provider,
                        candidate_model,
                        actual_model,
                        attempt,
                        latency_ms,
                        usage_stats.get("total_tokens", "-"),
                        used_fallback,
                        expect_json,
                    )
                    return LLMResponse(
                        content=content,
                        model=actual_model,
                        requested_model=requested_model,
                        provider=self.provider,
                        latency_ms=latency_ms,
                        finish_reason=finish_reason,
                        usage=usage_stats,
                        used_fallback=used_fallback,
                        parsed_json=parsed_json,
                    )

                except Exception as exc:
                    latency_ms = round((time.perf_counter() - t0) * 1000.0, 2)
                    err_code, http_status, retryable, allow_fallback = self._classify_exception(exc)

                    # Nếu model không hỗ trợ tham số response_format=json_object -> hạ xuống text + tự parse JSON
                    if expect_json and response_format is not None and err_code == "LLM_BAD_REQUEST":
                        logger.warning(
                            "LLM JSON mode unsupported | provider=%s | model=%s | fallback_to_text_json=True",
                            self.provider,
                            candidate_model,
                        )
                        response_format = None
                        continue

                    # Nếu lỗi parse JSON khi expect_json=True
                    if isinstance(exc, (ValueError, json.JSONDecodeError)):
                        err_code = "LLM_INVALID_JSON"
                        http_status = 502
                        retryable = True
                        allow_fallback = True

                    logger.warning(
                        "LLM call FAILED | provider=%s | model=%s | attempt=%d | latency_ms=%.2f | error_code=%s | exc_type=%s",
                        self.provider,
                        candidate_model,
                        attempt,
                        latency_ms,
                        err_code,
                        type(exc).__name__,
                    )

                    last_error_code = err_code
                    last_status_code = http_status
                    last_error_message = self._build_safe_error_message(err_code, candidate_model)

                    if err_code == "LLM_AUTH_ERROR":
                        raise AppException(
                            error_code=err_code,
                            message=last_error_message,
                            status_code=http_status,
                        ) from exc

                    if retryable and attempt <= self.max_retries:
                        if self.retry_backoff_seconds > 0:
                            time.sleep(self.retry_backoff_seconds * attempt)
                        continue

                    if not allow_fallback:
                        raise AppException(
                            error_code=err_code,
                            message=last_error_message,
                            status_code=http_status,
                        ) from exc
                    break

        raise AppException(
            error_code=last_error_code,
            message=last_error_message,
            status_code=last_status_code,
        )

    @staticmethod
    def _build_safe_error_message(error_code: str, model_name: str) -> str:
        """Tạo thông điệp lỗi an toàn cho caller mà không làm lộ API key hay chi tiết nhạy cảm."""
        messages = {
            "LLM_AUTH_ERROR": "Xác thực với LLM Gateway thất bại. Vui lòng kiểm tra `LLM_API_KEY`.",
            "LLM_TIMEOUT": f"Yêu cầu tới mô hình '{model_name}' vượt quá thời gian chờ (timeout).",
            "LLM_CONNECTION_ERROR": "Không thể kết nối tới LLM Gateway. Vui lòng kiểm tra `LLM_BASE_URL` và trạng thái dịch vụ.",
            "LLM_MODEL_UNAVAILABLE": f"Mô hình LLM '{model_name}' hiện không khả dụng hoặc quá tải.",
            "LLM_INVALID_JSON": f"Mô hình '{model_name}' trả về dữ liệu không phải JSON hợp lệ.",
        }
        return messages.get(
            error_code,
            f"Gọi mô hình LLM '{model_name}' thất bại ({error_code}).",
        )

    def chat(
        self,
        messages: Sequence[dict[str, str]],
        *,
        model: str | None = None,
        temperature: float = 0.0,
        max_tokens: int | None = None,
        timeout_seconds: float | None = None,
    ) -> LLMResponse:
        """Gửi yêu cầu chat completion (tên gọi chuẩn ngắn gọn theo đặc tả T3.12)."""
        return self.chat_completion(
            messages,
            model=model,
            temperature=temperature,
            max_tokens=max_tokens,
            timeout_seconds=timeout_seconds,
        )

    def chat_from_prompts(
        self,
        *,
        system_prompt: str,
        user_prompt: str,
        model: str | None = None,
        temperature: float = 0.0,
        max_tokens: int | None = None,
        timeout_seconds: float | None = None,
        expect_json: bool = False,
    ) -> LLMResponse:
        """Hỗ trợ truyền trực tiếp `system_prompt` và `user_prompt` (tùy chọn chế độ JSON)."""
        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ]
        if expect_json:
            return self.chat_json(
                messages,
                model=model,
                temperature=temperature,
                max_tokens=max_tokens,
                timeout_seconds=timeout_seconds,
            )
        return self.chat(
            messages,
            model=model,
            temperature=temperature,
            max_tokens=max_tokens,
            timeout_seconds=timeout_seconds,
        )

    def chat_completion(
        self,
        messages: Sequence[dict[str, str]],
        *,
        model: str | None = None,
        temperature: float = 0.0,
        max_tokens: int | None = None,
        timeout_seconds: float | None = None,
    ) -> LLMResponse:
        """Gửi yêu cầu chat completion trả về văn bản thông qua LLM Gateway."""
        return self._execute(
            messages,
            model=model,
            temperature=temperature,
            max_tokens=max_tokens,
            timeout_seconds=timeout_seconds,
            expect_json=False,
        )

    def chat_json(
        self,
        messages: Sequence[dict[str, str]],
        *,
        model: str | None = None,
        temperature: float = 0.0,
        max_tokens: int | None = None,
        timeout_seconds: float | None = None,
    ) -> LLMResponse:
        """Gửi yêu cầu chat completion kỳ vọng JSON (có fallback tự trích xuất JSON nếu cần)."""
        return self._execute(
            messages,
            model=model,
            temperature=temperature,
            max_tokens=max_tokens,
            timeout_seconds=timeout_seconds,
            expect_json=True,
        )

    def list_models(self) -> list[str]:
        """Lấy danh sách mã model đang khả dụng từ endpoint `/v1/models` của LLM Gateway."""
        sdk_client = self._get_sdk_client()
        try:
            page = sdk_client.models.list()
            return [str(item.id) for item in getattr(page, "data", []) if getattr(item, "id", None)]
        except Exception as exc:
            err_code, http_status, _, _ = self._classify_exception(exc)
            raise AppException(
                error_code=err_code,
                message=self._build_safe_error_message(err_code, "models.list"),
                status_code=http_status,
            ) from exc


# Bí danh lớp chuẩn `LLMClient` dùng chung cho toàn bộ các service AI (T3.12)
LLMClient = OpenAICompatibleLLMClient


def create_llm_client(settings: Settings | None = None) -> LLMClient:
    """Khởi tạo thực thể `LLMClient` từ cấu hình môi trường."""
    active_settings = settings or get_settings()
    return LLMClient(
        base_url=active_settings.llm_base_url,
        api_key=active_settings.llm_api_key,
        default_model=active_settings.llm_model,
        provider=active_settings.llm_provider,
        fallback_models=active_settings.get_llm_fallback_models_list(),
        timeout_seconds=active_settings.llm_timeout_seconds,
        max_retries=active_settings.llm_max_retries,
        default_max_tokens=active_settings.llm_max_tokens,
    )


@lru_cache(maxsize=1)
def get_llm_client() -> OpenAICompatibleLLMClient:
    """Trả về thực thể `LLMClient` dùng chung (singleton) cho toàn bộ ứng dụng FastAPI."""
    return create_llm_client()
