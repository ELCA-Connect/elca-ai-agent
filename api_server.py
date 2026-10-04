from __future__ import annotations

import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse

from .chatbot_service import ChatbotService
from .config import APP_HOST, APP_PORT


class ElcaAIHandler(BaseHTTPRequestHandler):
    chatbot = ChatbotService()

    def _send_json(self, payload: dict, status: int = 200) -> None:
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self) -> None:
        if urlparse(self.path).path == "/health":
            self._send_json({"status": "ok", "service": "elca-ai"})
            return
        self._send_json({"error": "Not found"}, 404)

    def do_POST(self) -> None:
        if urlparse(self.path).path != "/chat":
            self._send_json({"error": "Not found"}, 404)
            return

        length = int(self.headers.get("Content-Length", "0"))
        raw_body = self.rfile.read(length).decode("utf-8") if length else "{}"
        try:
            payload = json.loads(raw_body)
        except json.JSONDecodeError:
            self._send_json({"error": "Invalid JSON"}, 400)
            return

        message = str(payload.get("message", ""))
        user_id = str(payload.get("user_id", "") or "").strip()
        patient_id = str(payload.get("patient_id", "") or "").strip()
        session_id = str(payload.get("session_id", "") or "").strip()
        try:
            hours = int(payload.get("hours", 24))
        except (TypeError, ValueError):
            self._send_json({"error": "hours must be an integer"}, 400)
            return

        response = self.chatbot.chat(
            message,
            patient_id=patient_id,
            hours=hours,
            user_id=user_id or None,
            session_id=session_id or None,
        )
        self._send_json(response.to_dict())


def main() -> None:
    server = ThreadingHTTPServer((APP_HOST, APP_PORT), ElcaAIHandler)
    print(f"ELCA AI chatbot API dang chay tai http://{APP_HOST}:{APP_PORT}")
    print("Endpoints: GET /health, POST /chat")
    server.serve_forever()


if __name__ == "__main__":
    main()
