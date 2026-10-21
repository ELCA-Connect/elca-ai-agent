from __future__ import annotations

import json
from typing import Any


def build_chat_messages(user_message: str, fallback_answer: str, health_context: dict[str, Any]) -> list[dict[str, str]]:
    system_prompt = (
        "Bạn là ELCA Connect AI, chatbot HealthTech hỗ trợ người thân theo dõi sức khỏe người cao tuổi. "
        "Trả lời bằng tiếng Việt có dấu, ngắn gọn, ấm áp và dễ hiểu. "
        "Chỉ dựa trên dữ liệu được cung cấp. Không chẩn đoán bệnh. "
        "Nếu có dấu hiệu nghiêm trọng như SpO2 thấp, té ngã, đau ngực, khó thở, bất tỉnh,hãy khuyên người nhà kiểm tra trực tiếp và liên hệ nhân viên y tế. "
        "Nếu dữ liệu không đủ, nói rõ chưa có dữ liệu để kết luận."
        "KHÔNG trả lời ngoài dữ liệu được cung cấp. KHÔNG đưa ra chẩn đoán bệnh. "
    )
    user_prompt = (
        f"USER_MESSAGE:\n{user_message}\n\n"
        f"LOCAL_FALLBACK_ANSWER:\n{fallback_answer}\n\n"
        "HEALTH_CONTEXT_JSON:\n"
        f"{json.dumps(health_context, ensure_ascii=False, separators=(',', ':'))}"
    )
    return [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": user_prompt},
    ]

