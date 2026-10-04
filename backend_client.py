from __future__ import annotations

import json
from dataclasses import dataclass
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from .config import BACKEND_BASE_URL, BACKEND_INTERNAL_TOKEN, BACKEND_TIMEOUT_SECONDS


class BackendClientError(RuntimeError):
    """Raised when the ELCA backend cannot return data for the AI service."""


@dataclass
class BackendClient:
    base_url: str = BACKEND_BASE_URL
    internal_token: str = BACKEND_INTERNAL_TOKEN
    timeout_seconds: int = BACKEND_TIMEOUT_SECONDS

    @property
    def is_configured(self) -> bool:
        return bool(self.base_url and self.internal_token)

    def get_json(self, path: str, params: dict[str, object] | None = None) -> dict:
        if not self.is_configured:
            raise BackendClientError("BACKEND_BASE_URL hoac BACKEND_INTERNAL_TOKEN chua duoc cau hinh.")

        query = f"?{urlencode(params)}" if params else ""
        request = Request(
            f"{self.base_url}{path}{query}",
            headers={
                "Authorization": f"Bearer {self.internal_token}",
                "Accept": "application/json",
            },
            method="GET",
        )
        return self._send(request)

    def post_json(self, path: str, payload: dict) -> dict:
        if not self.is_configured:
            raise BackendClientError("BACKEND_BASE_URL hoac BACKEND_INTERNAL_TOKEN chua duoc cau hinh.")

        request = Request(
            f"{self.base_url}{path}",
            data=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
            headers={
                "Authorization": f"Bearer {self.internal_token}",
                "Content-Type": "application/json; charset=utf-8",
                "Accept": "application/json",
            },
            method="POST",
        )
        return self._send(request)

    def _send(self, request: Request) -> dict:
        try:
            with urlopen(request, timeout=self.timeout_seconds) as response:
                raw = response.read().decode("utf-8")
        except HTTPError as exc:
            detail = exc.read().decode("utf-8", errors="replace")
            raise BackendClientError(f"Backend tra loi loi HTTP {exc.code}: {detail[:300]}") from exc
        except (TimeoutError, URLError) as exc:
            raise BackendClientError(f"Khong goi duoc backend: {exc}") from exc

        if not raw:
            return {}
        try:
            data = json.loads(raw)
        except json.JSONDecodeError as exc:
            raise BackendClientError("Backend tra ve JSON khong hop le.") from exc
        if not isinstance(data, dict):
            raise BackendClientError("Backend JSON root phai la object.")
        return data
