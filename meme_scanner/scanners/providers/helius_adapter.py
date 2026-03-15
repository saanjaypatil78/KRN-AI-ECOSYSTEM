from typing import Any


class HeliusAdapter:
    @staticmethod
    def parse_supply(raw: dict[str, Any]) -> float:
        value = (((raw.get("result") or {}).get("value") or {}).get("uiAmount") or 0)
        return float(value)

    @staticmethod
    def parse_largest_accounts(raw: dict[str, Any]) -> list[dict[str, Any]]:
        return ((raw.get("result") or {}).get("value") or [])
