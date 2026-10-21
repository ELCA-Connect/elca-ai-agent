from __future__ import annotations

import json
from datetime import datetime, timedelta
from pathlib import Path
from statistics import mean
from typing import Any

from config import DATA_PATH, THRESHOLDS


def _parse_time(value: str) -> datetime:
    return datetime.fromisoformat(value)


def _fmt(value: float | int | None, suffix: str = "") -> str:
    if value is None:
        return "khong co du lieu"
    if isinstance(value, float):
        return f"{value:.1f}{suffix}"
    return f"{value}{suffix}"


def _range(values: list[float | int]) -> dict[str, float | int | None]:
    if not values:
        return {"avg": None, "min": None, "max": None}
    return {"avg": mean(values), "min": min(values), "max": max(values)}


class HealthDataProvider:
    def __init__(self, data_path: Path = DATA_PATH) -> None:
        self.data_path = data_path

    def load(self) -> dict[str, Any]:
        # Health data is optional in the deployed agent. When no local mock
        # file is present, return an empty dataset so fallback responses still
        # work instead of crashing the request.
        if not self.data_path.exists():
            return {}
        with self.data_path.open("r", encoding="utf-8") as file:
            return json.load(file)

    def get_patient(self, patient_id: str | None = None) -> dict[str, Any] | None:
        patient = self.load().get("patient", {})
        if patient_id and patient.get("id") != patient_id:
            return None
        return patient

    def recent_readings(self, patient_id: str | None = None, hours: int = 24) -> list[dict[str, Any]]:
        if self.get_patient(patient_id) is None:
            return []
        readings = self.load().get("readings", [])
        if not readings:
            return []

        latest = max(_parse_time(item["timestamp"]) for item in readings)
        start = latest - timedelta(hours=hours)
        return [
            item
            for item in readings
            if start <= _parse_time(item["timestamp"]) <= latest
        ]

    def recent_alerts(self, patient_id: str | None = None, hours: int = 24) -> list[dict[str, Any]]:
        if self.get_patient(patient_id) is None:
            return []
        data = self.load()
        alerts = data.get("alerts", [])
        if not alerts:
            return []

        reference_times = [_parse_time(item["timestamp"]) for item in data.get("readings", [])]
        reference_times.extend(_parse_time(item["timestamp"]) for item in alerts)
        latest = max(reference_times)
        start = latest - timedelta(hours=hours)
        return [
            item
            for item in alerts
            if start <= _parse_time(item["timestamp"]) <= latest
        ]

    def latest_sleep(self, patient_id: str | None = None) -> dict[str, Any] | None:
        if self.get_patient(patient_id) is None:
            return None
        sleeps = self.load().get("sleep", [])
        return sleeps[-1] if sleeps else None

    def stats(self, patient_id: str | None = None, hours: int = 24) -> dict[str, Any]:
        readings = self.recent_readings(patient_id, hours)
        if not readings:
            return {"hours": hours, "count": 0}

        heart_rates = [item["heart_rate"] for item in readings if item.get("heart_rate") is not None]
        spo2_values = [item["spo2"] for item in readings if item.get("spo2") is not None]
        systolic_values = [
            item["blood_pressure"]["systolic"]
            for item in readings
            if item.get("blood_pressure")
        ]
        diastolic_values = [
            item["blood_pressure"]["diastolic"]
            for item in readings
            if item.get("blood_pressure")
        ]
        latest = readings[-1]
        return {
            "hours": hours,
            "count": len(readings),
            "latest": latest,
            "heart_rate": _range(heart_rates),
            "spo2": _range(spo2_values),
            "systolic": _range(systolic_values),
            "diastolic": _range(diastolic_values),
            "steps_total": sum(item.get("steps", 0) for item in readings),
            "fall_detected": any(item.get("fall_detected", False) for item in readings),
            "battery": latest.get("battery_percent"),
        }

    def anomalies(self, patient_id: str | None = None, hours: int = 24) -> list[dict[str, str]]:
        anomalies: list[dict[str, str]] = []
        for item in self.recent_readings(patient_id, hours):
            timestamp = item["timestamp"]
            heart_rate = item.get("heart_rate")
            spo2 = item.get("spo2")
            bp = item.get("blood_pressure") or {}
            battery = item.get("battery_percent")

            if heart_rate is not None and heart_rate >= THRESHOLDS["heart_rate_high"]:
                anomalies.append({
                    "time": timestamp,
                    "level": "medium",
                    "type": "heart_rate_high",
                    "message": f"Nhip tim cao {heart_rate} bpm.",
                })
            if heart_rate is not None and heart_rate <= THRESHOLDS["heart_rate_low"]:
                anomalies.append({
                    "time": timestamp,
                    "level": "medium",
                    "type": "heart_rate_low",
                    "message": f"Nhip tim thap {heart_rate} bpm.",
                })
            if spo2 is not None and spo2 < THRESHOLDS["spo2_low"]:
                anomalies.append({
                    "time": timestamp,
                    "level": "high",
                    "type": "spo2_low",
                    "message": f"SpO2 thap {spo2}%.",
                })
            if bp.get("systolic", 0) >= THRESHOLDS["systolic_urgent"] or bp.get("diastolic", 0) >= THRESHOLDS["diastolic_urgent"]:
                anomalies.append({
                    "time": timestamp,
                    "level": "urgent",
                    "type": "blood_pressure_urgent",
                    "message": f"Huyet ap rat cao {bp.get('systolic')}/{bp.get('diastolic')} mmHg.",
                })
            elif bp.get("systolic", 0) >= THRESHOLDS["systolic_high"] or bp.get("diastolic", 0) >= THRESHOLDS["diastolic_high"]:
                anomalies.append({
                    "time": timestamp,
                    "level": "medium",
                    "type": "blood_pressure_high",
                    "message": f"Huyet ap cao {bp.get('systolic')}/{bp.get('diastolic')} mmHg.",
                })
            if item.get("fall_detected"):
                anomalies.append({
                    "time": timestamp,
                    "level": "urgent",
                    "type": "fall_detected",
                    "message": "Vong deo ghi nhan kha nang te nga.",
                })
            if battery is not None and battery < THRESHOLDS["battery_low"]:
                anomalies.append({
                    "time": timestamp,
                    "level": "low",
                    "type": "battery_low",
                    "message": f"Pin vong deo thap {battery}%.",
                })

        return anomalies

    def local_summary(self, patient_id: str | None = None, hours: int = 24) -> str:
        patient = self.get_patient(patient_id)
        if patient is None:
            return f"Khong tim thay du lieu cho patient_id '{patient_id}'."

        stats = self.stats(patient_id, hours)
        if stats.get("count", 0) == 0:
            return f"Chua co du lieu suc khoe trong {hours} gio gan day."

        alerts = self.recent_alerts(patient_id, hours)
        anomalies = self.anomalies(patient_id, hours)
        urgent_items = [item for item in anomalies if item["level"] == "urgent"]
        high_items = [item for item in anomalies if item["level"] == "high"]
        status = "can theo doi"
        if urgent_items:
            status = "can kiem tra ngay"
        elif high_items or alerts:
            status = "can chu y"

        lines = [
            f"Bao cao {hours} gio gan day cho {patient.get('name', 'nguoi than')}: trang thai {status}.",
            f"Nhip tim trung binh {_fmt(stats['heart_rate']['avg'], ' bpm')} "
            f"(thap nhat {_fmt(stats['heart_rate']['min'])}, cao nhat {_fmt(stats['heart_rate']['max'])}).",
            f"SpO2 trung binh {_fmt(stats['spo2']['avg'], '%')} "
            f"(thap nhat {_fmt(stats['spo2']['min'], '%')}).",
            f"Huyet ap trung binh khoang {_fmt(stats['systolic']['avg'])}/{_fmt(stats['diastolic']['avg'])} mmHg.",
            f"Tong so buoc ghi nhan: {stats['steps_total']}. Pin vong deo hien tai: {_fmt(stats['battery'], '%')}.",
        ]
        if alerts:
            alert_text = "; ".join(f"{alert['id']}: {alert['title']}" for alert in alerts)
            lines.append(f"Canh bao gan day: {alert_text}.")
        elif anomalies:
            lines.append("He thong phat hien mot so chi so can chu y dua tren nguong an toan da cau hinh.")
        else:
            lines.append("Chua thay dau hieu bat thuong ro rang trong du lieu gan day.")
        lines.append("Luu y: day la thong tin ho tro theo doi, khong thay the chan doan y khoa.")
        return "\n".join(lines)

    def local_answer(self, message: str, patient_id: str | None = None, hours: int = 24) -> str:
        normalized = _normalize_text(message)
        if any(word in normalized for word in ["bao cao", "tom tat", "tong quan", "hom nay", "bat thuong", "canh bao"]):
            return self.local_summary(patient_id, hours)
        if "pin" in normalized:
            stats = self.stats(patient_id, hours)
            return f"Pin vong deo hien tai la {_fmt(stats.get('battery'), '%')}."
        if "ngu" in normalized or "sleep" in normalized:
            sleep = self.latest_sleep(patient_id)
            if not sleep:
                return "Chua co du lieu giac ngu de danh gia."
            return f"Giac ngu gan nhat: {sleep.get('hours')} gio, chat luong {sleep.get('quality', 'khong ro')}."
        return self.local_summary(patient_id, hours)

    def compact_context(self, patient_id: str | None = None, hours: int = 24) -> dict[str, Any]:
        patient = self.get_patient(patient_id)
        stats = self.stats(patient_id, hours)
        return {
            "patient": patient,
            "hours": hours,
            "latest_reading": stats.get("latest"),
            "stats": {
                "heart_rate": stats.get("heart_rate"),
                "spo2": stats.get("spo2"),
                "blood_pressure": {
                    "systolic": stats.get("systolic"),
                    "diastolic": stats.get("diastolic"),
                },
                "steps_total": stats.get("steps_total"),
                "battery": stats.get("battery"),
            },
            "recent_alerts": self.recent_alerts(patient_id, hours),
            "top_anomalies": self.anomalies(patient_id, hours)[:5],
            "latest_sleep": self.latest_sleep(patient_id),
        }


def _normalize_text(value: str) -> str:
    import unicodedata

    without_marks = "".join(
        char
        for char in unicodedata.normalize("NFD", value)
        if unicodedata.category(char) != "Mn"
    )
    return without_marks.replace("đ", "d").replace("Đ", "D").lower()

