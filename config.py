from __future__ import annotations

import os
from pathlib import Path


BASE_DIR = Path(__file__).resolve().parent
DATA_PATH = BASE_DIR / "data" / "mock_health_data.json"


def _load_env_file(path: Path) -> None:
    if not path.exists():
        return

    for line in path.read_text(encoding="utf-8").splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith("#") or "=" not in stripped:
            continue
        key, value = stripped.split("=", 1)
        os.environ.setdefault(key.strip(), value.strip().strip('"').strip("'"))


_load_env_file(BASE_DIR.parent / ".env")
_load_env_file(BASE_DIR / ".env")

LLM_PROVIDER = os.getenv("LLM_PROVIDER", "qwen")
QWEN_API_KEY = os.getenv("QWEN_API_KEY", "")
QWEN_MODEL = os.getenv("QWEN_MODEL", "qwen-plus")
QWEN_BASE_URL = os.getenv("QWEN_BASE_URL", "https://dashscope.aliyuncs.com/compatible-mode/v1")
QWEN_TIMEOUT_SECONDS = int(os.getenv("QWEN_TIMEOUT_SECONDS", "8"))
QWEN_MAX_TOKENS = int(os.getenv("QWEN_MAX_TOKENS", "350"))
APP_HOST = os.getenv("APP_HOST", "127.0.0.1")
APP_PORT = int(os.getenv("PORT", os.getenv("APP_PORT", "8000")))

THRESHOLDS = {
    "heart_rate_low": 50,
    "heart_rate_high": 110,
    "spo2_low": 94,
    "systolic_high": 140,
    "systolic_urgent": 180,
    "diastolic_high": 90,
    "diastolic_urgent": 120,
    "sleep_hours_low": 5.0,
    "battery_low": 20,
}
