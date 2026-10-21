from __future__ import annotations

from dataclasses import dataclass
from time import perf_counter

from config import LLM_PROVIDER
from health_data import HealthDataProvider
from prompt_builder import build_chat_messages
from qwen_client import QwenClient, QwenClientError


@dataclass
class ChatResponse:
    answer: str
    source: str
    model: str | None
    patient_id: str | None
    latency_ms: int

    def to_dict(self) -> dict[str, object]:
        return {
            "answer": self.answer,
            "source": self.source,
            "model": self.model,
            "patient_id": self.patient_id,
            "latency_ms": self.latency_ms,
        }


class ChatbotService:
    def __init__(
        self,
        health_data: HealthDataProvider | None = None,
        qwen_client: QwenClient | None = None,
        provider: str = LLM_PROVIDER,
    ) -> None:
        self.health_data = health_data or HealthDataProvider()
        self.qwen_client = qwen_client or QwenClient()
        self.provider = provider

    def chat(self, message: str, patient_id: str | None = "P-001", hours: int = 24) -> ChatResponse:
        started = perf_counter()
        clean_message = message.strip()
        if not clean_message:
            return self._response("Ban hay nhap cau hoi ve tinh trang suc khoe.", "local_fallback", None, patient_id, started)

        # Health data integration is intentionally bypassed for this version.
        # The provider stays injectable so the backend/data source can be
        # connected later without changing the API contract.
        fallback = "Hien chua co du lieu suc khoe de phan tich. Vui long thu lai sau khi he thong ket noi du lieu."
        if self.provider != "qwen" or not self.qwen_client.is_configured:
            return self._response(fallback, "local_fallback", None, patient_id, started)

        context: dict = {}
        messages = build_chat_messages(clean_message, fallback, context)
        try:
            answer = self.qwen_client.chat(messages)
        except QwenClientError:
            return self._response(fallback, "local_fallback", None, patient_id, started)

        return self._response(answer, "qwen", self.qwen_client.model, patient_id, started)

    @staticmethod
    def _response(answer: str, source: str, model: str | None, patient_id: str | None, started: float) -> ChatResponse:
        latency_ms = int((perf_counter() - started) * 1000)
        return ChatResponse(
            answer=answer,
            source=source,
            model=model,
            patient_id=patient_id,
            latency_ms=latency_ms,
        )

