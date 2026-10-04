from __future__ import annotations

import unicodedata


HEALTH_DATA_KEYWORDS = [
    "bat thuong",
    "bao cao",
    "canh bao",
    "chi so",
    "du lieu",
    "giac ngu",
    "heart rate",
    "hien tai",
    "hom nay",
    "huyet ap",
    "nhip tim",
    "oxy",
    "pin",
    "spo2",
    "suc khoe",
    "te nga",
    "the nao",
    "tinh trang",
    "tom tat",
]

ALERT_ID_HINTS = ["a-00", "a00", "alert"]


def normalize_text(value: str) -> str:
    without_marks = "".join(
        char
        for char in unicodedata.normalize("NFD", value)
        if unicodedata.category(char) != "Mn"
    )
    return without_marks.replace("đ", "d").replace("Đ", "D").lower()


def needs_health_context(message: str) -> bool:
    normalized = normalize_text(message)
    if any(keyword in normalized for keyword in HEALTH_DATA_KEYWORDS):
        return True
    return any(hint in normalized for hint in ALERT_ID_HINTS)

