from __future__ import annotations

import json
from typing import Any


def build_chat_messages(
    user_message: str,
    fallback_answer: str | None = None,
    health_context: dict[str, Any] | None = None,
) -> list[dict[str, str]]:
    system_prompt = (
        "Ban la ELCA Connect AI, chatbot HealthTech ho tro nguoi than theo doi suc khoe nguoi cao tuoi. "
        "Tra loi bang tieng Viet co dau, ngan gon, am ap va de hieu. "
        "Khong chan doan benh. "
        "Neu du lieu suc khoe duoc cung cap thi chi dua tren du lieu do. "
        "Neu khong co du lieu suc khoe, hay tra loi cau hoi chung va noi ro rang ban chua truy cap du lieu moi nhat. "
        "Neu co dau hieu nghiem trong nhu SpO2 thap, te nga, dau nguc, kho tho, bat tinh, "
        "hay khuyen nguoi nha kiem tra truc tiep va lien he nhan vien y te. "
        "Neu du lieu khong du, noi ro chua co du lieu de ket luan."
    )
    user_prompt = (
        f"USER_MESSAGE:\n{user_message}\n\n"
        f"LOCAL_FALLBACK_ANSWER:\n{fallback_answer or 'khong co'}\n\n"
        "HEALTH_CONTEXT_JSON:\n"
        f"{json.dumps(health_context or {}, ensure_ascii=False, separators=(',', ':'))}"
    )
    return [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": user_prompt},
    ]
