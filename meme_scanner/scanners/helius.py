import aiohttp
from meme_scanner.infra.http import request_json
from meme_scanner.infra.rate_limiter import RateLimiter
from meme_scanner.scanners.providers.helius_adapter import HeliusAdapter


class HeliusScanner:
    def __init__(self, api_key: str) -> None:
        self.url = f"https://mainnet.helius-rpc.com/?api-key={api_key}"
        self.session: aiohttp.ClientSession | None = None
        self._rate_limiter = RateLimiter(max_calls=10, period_seconds=1)

    async def init_session(self) -> None:
        self.session = aiohttp.ClientSession()

    async def close_session(self) -> None:
        if self.session:
            await self.session.close()

    async def get_supply(self, mint: str) -> float:
        await self._rate_limiter.wait()
        raw = await request_json(
            self.session,
            "POST",
            self.url,
            json_body={"jsonrpc": "2.0", "id": "supply", "method": "getTokenSupply", "params": [mint]},
        )
        return HeliusAdapter.parse_supply(raw or {})

    async def get_top10_concentration(self, mint: str) -> dict:
        await self._rate_limiter.wait()
        raw = await request_json(
            self.session,
            "POST",
            self.url,
            json_body={"jsonrpc": "2.0", "id": "largest", "method": "getTokenLargestAccounts", "params": [mint]},
        )
        accts = HeliusAdapter.parse_largest_accounts(raw or {})[:10]
        total_supply = await self.get_supply(mint)
        top_sum = sum(float(a.get("uiAmount", 0) or 0) for a in accts)
        ratio = (top_sum / total_supply) if total_supply > 0 else None
        return {"top_10_hold_percent": ratio}
