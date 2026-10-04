from __future__ import annotations

import json
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from .config import (
    OPENROUTER_API_KEY,
    OPENROUTER_BASE_URL,
    OPENROUTER_MAX_TOKENS,
    OPENROUTER_MODEL,
    OPENROUTER_REASONING_ENABLED,
    OPENROUTER_SITE_NAME,
    OPENROUTER_SITE_URL,
    OPENROUTER_TIMEOUT_SECONDS,
)


class OpenRouterClientError(RuntimeError):
    """Raised when OpenRouter cannot return a usable chatbot response."""


class OpenRouterClient:
    def __init__(
        self,
        api_key: str = OPENROUTER_API_KEY,
        model: str = OPENROUTER_MODEL,
        base_url: str = OPENROUTER_BASE_URL,
        timeout_seconds: int = OPENROUTER_TIMEOUT_SECONDS,
        max_tokens: int = OPENROUTER_MAX_TOKENS,
        reasoning_enabled: bool = OPENROUTER_REASONING_ENABLED,
        site_url: str = OPENROUTER_SITE_URL,
        site_name: str = OPENROUTER_SITE_NAME,
    ) -> None:
        self.api_key = api_key
        self.model = model
        self.base_url = base_url.rstrip("/")
        self.timeout_seconds = timeout_seconds
        self.max_tokens = max_tokens
        self.reasoning_enabled = reasoning_enabled
        self.site_url = site_url
        self.site_name = site_name

    @property
    def is_configured(self) -> bool:
        return bool(self.api_key)

    def chat(self, messages: list[dict[str, object]], *, temperature: float = 0.2) -> str:
        if not self.is_configured:
            raise OpenRouterClientError("OPENROUTER_API_KEY chua duoc cau hinh.")

        payload: dict[str, object] = {
            "model": self.model,
            "messages": messages,
            "temperature": temperature,
            "max_tokens": self.max_tokens,
        }
        if self.reasoning_enabled:
            payload["reasoning"] = {"enabled": True}

        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json; charset=utf-8",
        }
        if self.site_url:
            headers["HTTP-Referer"] = self.site_url
        if self.site_name:
            headers["X-Title"] = self.site_name

        request = Request(
            f"{self.base_url}/chat/completions",
            data=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
            headers=headers,
            method="POST",
        )

        try:
            with urlopen(request, timeout=self.timeout_seconds) as response:
                data = json.loads(response.read().decode("utf-8"))
        except HTTPError as exc:
            detail = exc.read().decode("utf-8", errors="replace")
            raise OpenRouterClientError(f"OpenRouter tra loi loi HTTP {exc.code}: {detail[:300]}") from exc
        except (TimeoutError, URLError) as exc:
            raise OpenRouterClientError(f"Khong goi duoc OpenRouter: {exc}") from exc
        except json.JSONDecodeError as exc:
            raise OpenRouterClientError("OpenRouter tra ve JSON khong hop le.") from exc

        choices = data.get("choices") or []
        if not choices:
            raise OpenRouterClientError("OpenRouter khong tra ve choices.")

        message = choices[0].get("message") or {}
        content = message.get("content", "")
        if isinstance(content, list):
            text = "".join(part.get("text", "") for part in content if isinstance(part, dict)).strip()
        else:
            text = str(content).strip()
        if not text:
            finish_reason = choices[0].get("finish_reason", "UNKNOWN")
            raise OpenRouterClientError(f"OpenRouter khong tra ve text. finish_reason={finish_reason}")
        return text
