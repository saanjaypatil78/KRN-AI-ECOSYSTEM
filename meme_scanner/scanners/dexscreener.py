import aiohttp
from meme_scanner.infra.http import request_json
from meme_scanner.infra.rate_limiter import RateLimiter
from meme_scanner.scanners.providers.dexscreener_adapter import DexScreenerAdapter


class DexScreenerScanner:
    def __init__(self) -> None:
        self.base_url = "https://api.dexscreener.com/latest/dex/tokens"
        self.session: aiohttp.ClientSession | None = None
        self._rate_limiter = RateLimiter(max_calls=5, period_seconds=1)

    async def init_session(self) -> None:
        self.session = aiohttp.ClientSession()

    async def close_session(self) -> None:
        if self.session:
            await self.session.close()

    async def get_token_data(self, mint: str) -> dict:
        await self._rate_limiter.wait()
        raw = await request_json(self.session, "GET", f"{self.base_url}/{mint}")
        return DexScreenerAdapter.normalize(raw or {})
