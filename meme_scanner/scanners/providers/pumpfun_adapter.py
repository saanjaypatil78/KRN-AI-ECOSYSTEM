from typing import Any


class PumpFunAdapter:
    @staticmethod
    def normalize_token(raw: dict[str, Any]) -> dict[str, Any]:
        return {
            "mint": raw.get("mint"),
            "symbol": raw.get("symbol", "UNKNOWN"),
            "migrated": raw.get("migrated"),
            "single_candle": raw.get("single_candle"),
            "candle_high_break": raw.get("candle_high_break"),
        }
