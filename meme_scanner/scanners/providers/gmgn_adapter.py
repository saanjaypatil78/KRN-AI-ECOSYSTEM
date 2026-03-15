from typing import Any


class GMGNAdapter:
    @staticmethod
    def normalize(raw: dict[str, Any]) -> dict[str, Any]:
        data = raw.get("data") or {}
        return {
            "dev_hold_percent": (data.get("dev_hold_percent") or 0) / 100,
            "sniper_hold_percent": (data.get("sniper_hold_percent") or 0) / 100,
            "insider_hold_percent": (data.get("insider_hold_percent") or 0) / 100,
            "top_10_hold_percent": (data.get("top_10_hold_percent") or 0) / 100,
            "holder_count": data.get("holder_count"),
        }
