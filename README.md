# ELCA AI Chatbot V1

Chatbot API rieng cho ELCA Connect, dung OpenRouter qua Chat Completions API.

## Cau hinh

Tao `.env` o thu muc goc project hoac `elca_ai/.env`:

```env
LLM_PROVIDER=openrouter
OPENROUTER_API_KEY=your_openrouter_api_key
OPENROUTER_MODEL=qwen/qwen3.8-27b:free
OPENROUTER_BASE_URL=https://openrouter.ai/api/v1
OPENROUTER_TIMEOUT_SECONDS=12
OPENROUTER_MAX_TOKENS=500
OPENROUTER_REASONING_ENABLED=true
OPENROUTER_SITE_URL=
OPENROUTER_SITE_NAME=ELCA Connect
APP_HOST=127.0.0.1
APP_PORT=8000
BACKEND_BASE_URL=https://your-backend-domain.com
BACKEND_INTERNAL_TOKEN=your_internal_token
BACKEND_TIMEOUT_SECONDS=5
```

Chatbot khong doc mock data. Khi cau hoi can du lieu suc khoe, chatbot moi goi backend internal API.

Backend can co:

- `GET /internal/ai/patients/{patient_id}/health-context?hours=24`
- `POST /internal/ai/fallback-answer`

`/internal/ai/fallback-answer` dung de backend tao cau tra loi an toan khi OpenRouter loi hoac chua cau hinh API key.

## Chay CLI

```powershell
python -X utf8 -m elca_ai.main chat "Xin chao, ban co the lam gi?" --json
python -X utf8 -m elca_ai.main chat "Me toi hom nay co gi bat thuong khong?" --patient-id P-001 --json
```

## Chay API

```powershell
python -m elca_ai.api_server
```

Endpoint:

- `GET http://127.0.0.1:8000/health`
- `POST http://127.0.0.1:8000/chat`

Body:

```json
{
  "user_id": "U-001",
  "patient_id": "P-001",
  "session_id": "S-001",
  "message": "Me toi hom nay co gi bat thuong khong?",
  "hours": 24
}
```

## Deploy Railway

Railway se chay lenh trong `Procfile`:

```Procfile
web: python -m elca_ai.api_server
```

Them cac bien moi truong trong Railway service:

```env
LLM_PROVIDER=openrouter
OPENROUTER_API_KEY=your_openrouter_api_key
OPENROUTER_MODEL=qwen/qwen3.8-27b:free
OPENROUTER_BASE_URL=https://openrouter.ai/api/v1
OPENROUTER_TIMEOUT_SECONDS=12
OPENROUTER_MAX_TOKENS=500
OPENROUTER_REASONING_ENABLED=true
OPENROUTER_SITE_NAME=ELCA Connect
APP_HOST=0.0.0.0
BACKEND_BASE_URL=https://your-backend-domain.com
BACKEND_INTERNAL_TOKEN=your_internal_token
BACKEND_TIMEOUT_SECONDS=5
```

Khong can set `PORT` tren Railway vi Railway tu inject bien nay khi deploy.

Healthcheck path nen dat:

```text
/health
```

Response:

```json
{
  "answer": "...",
  "source": "openrouter",
  "model": "qwen/qwen3.8-27b:free",
  "patient_id": "P-001",
  "session_id": "S-001",
  "tool_calls": ["get_health_context"],
  "memory_candidates": [
    {
      "type": "preference",
      "content": "Nguoi dung muon cau tra loi ngan gon.",
      "confidence": 0.85
    }
  ],
  "latency_ms": 900
}
```

`memory_candidates` la goi y de backend xem xet va luu vao DB. `elca_ai` khong tu ghi DB.
