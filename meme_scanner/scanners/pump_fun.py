import aiohttp
from meme_scanner.infra.http import request_json
from meme_scanner.infra.rate_limiter import RateLimiter
from meme_scanner.scanners.providers.pumpfun_adapter import PumpFunAdapter


class PumpFunScanner:
    def __init__(self) -> None:
        self.base_url = "https://frontend-api.pump.fun"
        self.session: aiohttp.ClientSession | None = None
        self._rate_limiter = RateLimiter(max_calls=5, period_seconds=1)

    async def init_session(self) -> None:
        self.session = aiohttp.ClientSession()

    async def close_session(self) -> None:
        if self.session:
            await self.session.close()

    async def get_new_tokens(self, limit: int = 50) -> list[dict]:
        await self._rate_limiter.wait()
        raw = await request_json(
            self.session,
            "GET",
            f"{self.base_url}/coins",
            params={"limit": limit, "offset": 0},
        )
        coins = (raw or {}).get("coins") or []
        return [PumpFunAdapter.normalize_token(c) for c in coins if c.get("mint")]

    async def get_migration_state(self, mint: str) -> dict:
        await self._rate_limiter.wait()
        raw = await request_json(self.session, "GET", f"{self.base_url}/coins/{mint}/raydium")
        return {
            "migrated": (raw or {}).get("migrated"),
            "single_candle": (raw or {}).get("single_candle"),
        }
