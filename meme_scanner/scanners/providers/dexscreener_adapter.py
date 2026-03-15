from typing import Any


class DexScreenerAdapter:
    @staticmethod
    def normalize(raw: dict[str, Any]) -> dict[str, Any]:
        pairs = raw.get("pairs") or []
        sol_pairs = [p for p in pairs if p.get("chainId") == "solana"]
        if not sol_pairs:
            return {}
        pair = max(sol_pairs, key=lambda x: (x.get("liquidity") or {}).get("usd", 0))
        return {
            "market_cap": pair.get("marketCap"),
            "volume_24h": (pair.get("volume") or {}).get("h24"),
        }
