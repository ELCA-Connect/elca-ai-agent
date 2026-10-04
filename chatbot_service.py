from __future__ import annotations

from dataclasses import dataclass
from time import perf_counter

from .config import LLM_PROVIDER
from .health_context import HealthContextProvider
from .intent import needs_health_context
from .memory_extractor import MemoryExtractor
from .openrouter_client import OpenRouterClient, OpenRouterClientError
from .prompt_builder import build_chat_messages


@dataclass
class ChatResponse:
    answer: str
    source: str
    model: str | None
    patient_id: str | None
    session_id: str | None
    tool_calls: list[str]
    memory_candidates: list[dict[str, object]]
    latency_ms: int

    def to_dict(self) -> dict[str, object]:
        return {
            "answer": self.answer,
            "source": self.source,
            "model": self.model,
            "patient_id": self.patient_id,
            "session_id": self.session_id,
            "tool_calls": self.tool_calls,
            "memory_candidates": self.memory_candidates,
            "latency_ms": self.latency_ms,
        }


class ChatbotService:
    def __init__(
        self,
        health_context: HealthContextProvider | None = None,
        memory_extractor: MemoryExtractor | None = None,
        llm_client: OpenRouterClient | None = None,
        provider: str = LLM_PROVIDER,
    ) -> None:
        self.health_context = health_context or HealthContextProvider()
        self.llm_client = llm_client or OpenRouterClient()
        self.memory_extractor = memory_extractor or MemoryExtractor(self.llm_client)
        self.provider = provider

    def chat(
        self,
        message: str,
        patient_id: str | None,
        hours: int = 24,
        user_id: str | None = None,
        session_id: str | None = None,
    ) -> ChatResponse:
        started = perf_counter()
        tool_calls: list[str] = []
        clean_message = message.strip()
        clean_patient_id = (patient_id or "").strip()
        clean_user_id = (user_id or "").strip()
        clean_session_id = (session_id or "").strip()
        if not clean_message:
            return self._response("Ban hay nhap cau hoi ve tinh trang suc khoe.", "local_fallback", None, clean_patient_id or None, clean_session_id or None, tool_calls, [], started)

        should_fetch_health = needs_health_context(clean_message)
        health_context: dict | None = None
        fallback: str | None = None

        if should_fetch_health:
            if not clean_patient_id:
                return self._response("Cau hoi nay can du lieu suc khoe, nhung request dang thieu patient_id.", "config_error", None, None, clean_session_id or None, tool_calls, [], started)
            tool_calls.append("get_health_context")
            try:
                health_context = self.health_context.get_context(clean_patient_id, hours)
            except Exception:
                fallback = self.health_context.fallback_answer(clean_message, clean_patient_id, hours)
                return self._response_with_memory(fallback, "local_fallback", None, clean_patient_id, clean_session_id or None, tool_calls, [], clean_message, clean_user_id, health_context, started)
            fallback = self.health_context.fallback_answer(clean_message, clean_patient_id, hours)

        if self.provider != "openrouter" or not self.llm_client.is_configured:
            answer = fallback or "ELCA AI da san sang. Hay hoi minh ve tinh trang suc khoe, canh bao, giac ngu hoac pin cua nguoi than."
            return self._response_with_memory(answer, "local_fallback", None, clean_patient_id or None, clean_session_id or None, tool_calls, [], clean_message, clean_user_id, health_context, started)

        messages = build_chat_messages(clean_message, fallback, health_context)
        try:
            answer = self.llm_client.chat(messages)
        except OpenRouterClientError:
            answer = fallback or "Hien chatbot chua the goi OpenRouter. Vui long thu lai sau."
            return self._response_with_memory(answer, "local_fallback", None, clean_patient_id or None, clean_session_id or None, tool_calls, [], clean_message, clean_user_id, health_context, started)

        memory_candidates = self._extract_memory_candidates(clean_user_id, clean_message, answer, health_context, tool_calls)
        return self._response(answer, "openrouter", self.llm_client.model, clean_patient_id or None, clean_session_id or None, tool_calls, memory_candidates, started)

    def _response_with_memory(
        self,
        answer: str,
        source: str,
        model: str | None,
        patient_id: str | None,
        session_id: str | None,
        tool_calls: list[str],
        memory_candidates: list[dict[str, object]],
        user_message: str,
        user_id: str,
        health_context: dict | None,
        started: float,
    ) -> ChatResponse:
        if user_id and not memory_candidates:
            memory_candidates = self._extract_memory_candidates(user_id, user_message, answer, health_context, tool_calls)
        return self._response(answer, source, model, patient_id, session_id, tool_calls, memory_candidates, started)

    def _extract_memory_candidates(
        self,
        user_id: str,
        user_message: str,
        assistant_answer: str,
        health_context: dict | None,
        tool_calls: list[str],
    ) -> list[dict[str, object]]:
        if not user_id or not self.llm_client.is_configured:
            return []
        tool_calls.append("extract_memory_candidates")
        return self.memory_extractor.extract(user_message, assistant_answer, health_context)

    @staticmethod
    def _response(
        answer: str,
        source: str,
        model: str | None,
        patient_id: str | None,
        session_id: str | None,
        tool_calls: list[str],
        memory_candidates: list[dict[str, object]],
        started: float,
    ) -> ChatResponse:
        latency_ms = int((perf_counter() - started) * 1000)
        return ChatResponse(
            answer=answer,
            source=source,
            model=model,
            patient_id=patient_id,
            session_id=session_id,
            tool_calls=tool_calls,
            memory_candidates=memory_candidates,
            latency_ms=latency_ms,
        )
