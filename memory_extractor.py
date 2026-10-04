from __future__ import annotations

import json
import re
from typing import Any

from .openrouter_client import OpenRouterClient, OpenRouterClientError


ALLOWED_MEMORY_TYPES = {
    "preference",
    "relationship",
    "care_note",
    "conversation_summary",
}

SENSITIVE_PATTERNS = [
    r"\b\d{8,}\b",
    r"\b\d{1,3}\s*(bpm|mmhg|%)\b",
    r"\bspo2\s*\d+",
    r"\b\d+/\d+\s*mmhg\b",
    r"api[_ -]?key",
    r"token",
    r"password",
    r"mat khau",
    r"dia chi",
    r"so dien thoai",
]


class MemoryExtractor:
    def __init__(self, llm_client: OpenRouterClient | None = None) -> None:
        self.llm_client = llm_client or OpenRouterClient()

    def extract(
        self,
        user_message: str,
        assistant_answer: str,
        health_context: dict[str, Any] | None = None,
    ) -> list[dict[str, object]]:
        if not self.llm_client.is_configured:
            return []

        messages = self._build_messages(user_message, assistant_answer, health_context)
        try:
            raw = self.llm_client.chat(messages, temperature=0.0)
        except OpenRouterClientError:
            return []

        return self._parse_candidates(raw)

    def _build_messages(
        self,
        user_message: str,
        assistant_answer: str,
        health_context: dict[str, Any] | None,
    ) -> list[dict[str, str]]:
        system_prompt = (
            "Ban la bo loc memory cho chatbot ELCA Connect. "
            "Nhiem vu: chon thong tin nao nen luu dai han de ca nhan hoa hoi thoai sau nay. "
            "Chi tra ve JSON hop le, khong markdown. "
            "Chi duoc dung cac type: preference, relationship, care_note, conversation_summary. "
            "Khong luu raw health reading nhu SpO2, huyet ap, nhip tim, pin, timestamp. "
            "Khong luu so dien thoai, dia chi, token, API key, mat khau, thong tin dinh danh nhay cam. "
            "Khong luu chan doan y khoa do AI suy dien. "
            "Neu khong chac thong tin co ich dai han, tra ve mang rong."
        )
        user_prompt = {
            "user_message": user_message,
            "assistant_answer": assistant_answer,
            "health_context_for_filtering_only": health_context or {},
            "required_output": {
                "memory_candidates": [
                    {
                        "type": "preference|relationship|care_note|conversation_summary",
                        "content": "short safe memory in Vietnamese",
                        "confidence": 0.0,
                    }
                ]
            },
        }
        return [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": json.dumps(user_prompt, ensure_ascii=False, separators=(",", ":"))},
        ]

    def _parse_candidates(self, raw: str) -> list[dict[str, object]]:
        text = raw.strip()
        if text.startswith("```"):
            text = re.sub(r"^```(?:json)?\s*", "", text, flags=re.IGNORECASE)
            text = re.sub(r"\s*```$", "", text)

        try:
            payload = json.loads(text)
        except json.JSONDecodeError:
            return []

        candidates = payload.get("memory_candidates") if isinstance(payload, dict) else None
        if not isinstance(candidates, list):
            return []

        safe_candidates: list[dict[str, object]] = []
        for item in candidates[:5]:
            if not isinstance(item, dict):
                continue
            memory_type = str(item.get("type", "")).strip()
            content = str(item.get("content", "")).strip()
            if memory_type not in ALLOWED_MEMORY_TYPES or not content:
                continue
            if self._looks_sensitive_or_transient(content):
                continue

            try:
                confidence = float(item.get("confidence", 0.0))
            except (TypeError, ValueError):
                confidence = 0.0
            confidence = max(0.0, min(1.0, confidence))
            if confidence < 0.5:
                continue

            safe_candidates.append({
                "type": memory_type,
                "content": content[:240],
                "confidence": confidence,
            })

        return safe_candidates

    @staticmethod
    def _looks_sensitive_or_transient(content: str) -> bool:
        normalized = content.lower()
        return any(re.search(pattern, normalized, flags=re.IGNORECASE) for pattern in SENSITIVE_PATTERNS)
