from __future__ import annotations

from dataclasses import dataclass

from .backend_client import BackendClient, BackendClientError
from .config import MEMORY_RECENT_LIMIT


@dataclass
class MemoryContext:
    profile_memory: dict
    recent_messages: list[dict[str, str]]


class MemoryProvider:
    def get_memory(self, user_id: str | None, patient_id: str, session_id: str | None) -> MemoryContext:
        return MemoryContext(profile_memory={}, recent_messages=[])

    def save_turn(
        self,
        user_id: str | None,
        patient_id: str,
        session_id: str | None,
        user_message: str,
        assistant_answer: str,
    ) -> None:
        return None


class BackendMemoryProvider(MemoryProvider):
    def __init__(
        self,
        backend_client: BackendClient | None = None,
        recent_limit: int = MEMORY_RECENT_LIMIT,
    ) -> None:
        self.backend_client = backend_client or BackendClient()
        self.recent_limit = recent_limit

    def get_memory(self, user_id: str | None, patient_id: str, session_id: str | None) -> MemoryContext:
        try:
            payload = self.backend_client.get_json(
                "/internal/ai/memory",
                {
                    "user_id": user_id or "",
                    "patient_id": patient_id,
                    "session_id": session_id or "",
                    "limit": self.recent_limit,
                },
            )
        except BackendClientError:
            return MemoryContext(profile_memory={}, recent_messages=[])

        profile_memory = payload.get("profile_memory") or {}
        recent_messages = payload.get("recent_messages") or []
        if not isinstance(profile_memory, dict):
            profile_memory = {}
        if not isinstance(recent_messages, list):
            recent_messages = []

        cleaned_messages: list[dict[str, str]] = []
        for item in recent_messages[: self.recent_limit]:
            if not isinstance(item, dict):
                continue
            role = str(item.get("role", "")).strip()
            content = str(item.get("content", "")).strip()
            if role in {"user", "assistant"} and content:
                cleaned_messages.append({"role": role, "content": content})

        return MemoryContext(profile_memory=profile_memory, recent_messages=cleaned_messages)

    def save_turn(
        self,
        user_id: str | None,
        patient_id: str,
        session_id: str | None,
        user_message: str,
        assistant_answer: str,
    ) -> None:
        try:
            self.backend_client.post_json(
                "/internal/ai/memory/messages",
                {
                    "user_id": user_id,
                    "patient_id": patient_id,
                    "session_id": session_id,
                    "messages": [
                        {"role": "user", "content": user_message},
                        {"role": "assistant", "content": assistant_answer},
                    ],
                },
            )
        except BackendClientError:
            return None
