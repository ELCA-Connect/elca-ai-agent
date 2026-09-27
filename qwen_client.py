from __future__ import annotations

import json
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from .config import QWEN_API_KEY, QWEN_BASE_URL, QWEN_MAX_TOKENS, QWEN_MODEL, QWEN_TIMEOUT_SECONDS


class QwenClientError(RuntimeError):
    """Raised when Qwen cannot return a usable chatbot response."""


class QwenClient:
    def __init__(
        self,
        api_key: str = QWEN_API_KEY,
        model: str = QWEN_MODEL,
        base_url: str = QWEN_BASE_URL,
        timeout_seconds: int = QWEN_TIMEOUT_SECONDS,
        max_tokens: int = QWEN_MAX_TOKENS,
    ) -> None:
        self.api_key = api_key
        self.model = model
        self.base_url = base_url.rstrip("/")
        self.timeout_seconds = timeout_seconds
        self.max_tokens = max_tokens

    @property
    def is_configured(self) -> bool:
        return bool(self.api_key)

    def chat(self, messages: list[dict[str, str]], *, temperature: float = 0.2) -> str:
        if not self.is_configured:
            raise QwenClientError("QWEN_API_KEY chua duoc cau hinh.")

        payload = {
            "model": self.model,
            "messages": messages,
            "temperature": temperature,
            "max_tokens": self.max_tokens,
        }
        request = Request(
            f"{self.base_url}/chat/completions",
            data=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
            headers={
                "Authorization": f"Bearer {self.api_key}",
                "Content-Type": "application/json; charset=utf-8",
            },
            method="POST",
        )

        try:
            with urlopen(request, timeout=self.timeout_seconds) as response:
                data = json.loads(response.read().decode("utf-8"))
        except HTTPError as exc:
            detail = exc.read().decode("utf-8", errors="replace")
            raise QwenClientError(f"Qwen API tra loi loi HTTP {exc.code}: {detail[:300]}") from exc
        except (TimeoutError, URLError) as exc:
            raise QwenClientError(f"Khong goi duoc Qwen API: {exc}") from exc
        except json.JSONDecodeError as exc:
            raise QwenClientError("Qwen API tra ve JSON khong hop le.") from exc

        choices = data.get("choices") or []
        if not choices:
            raise QwenClientError("Qwen API khong tra ve choices.")

        message = choices[0].get("message") or {}
        content = message.get("content", "")
        if isinstance(content, list):
            text = "".join(part.get("text", "") for part in content if isinstance(part, dict)).strip()
        else:
            text = str(content).strip()
        if not text:
            finish_reason = choices[0].get("finish_reason", "UNKNOWN")
            raise QwenClientError(f"Qwen API khong tra ve text. finish_reason={finish_reason}")
        return text

