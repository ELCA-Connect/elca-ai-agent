from __future__ import annotations

from .backend_client import BackendClient, BackendClientError


class HealthContextProvider:
    def __init__(self, backend_client: BackendClient | None = None) -> None:
        self.backend_client = backend_client or BackendClient()

    def get_context(self, patient_id: str, hours: int = 24) -> dict:
        return self.backend_client.get_json(
            f"/internal/ai/patients/{patient_id}/health-context",
            {"hours": hours},
        )

    def fallback_answer(self, message: str, patient_id: str, hours: int = 24) -> str:
        try:
            payload = self.backend_client.post_json(
                "/internal/ai/fallback-answer",
                {
                    "patient_id": patient_id,
                    "message": message,
                    "hours": hours,
                },
            )
        except BackendClientError:
            return (
                "Hien chua lay duoc du lieu suc khoe moi nhat tu he thong. "
                "Vui long thu lai sau hoac kiem tra truc tiep neu co dau hieu bat thuong."
            )

        answer = str(payload.get("answer", "")).strip()
        if answer:
            return answer
        return (
            "Hien chua co du lieu du de tra loi chac chan. "
            "Vui long kiem tra lai du lieu suc khoe moi nhat trong ung dung."
        )
