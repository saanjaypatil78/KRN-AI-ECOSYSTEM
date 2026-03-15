import aiohttp
from meme_scanner.infra.http import request_json
from meme_scanner.infra.rate_limiter import RateLimiter
from meme_scanner.scanners.providers.gmgn_adapter import GMGNAdapter


class GMGNScanner:
    def __init__(self) -> None:
        self.base_url = "https://gmgn.ai/defi/quotation/v1/tokens/sol"
        self.session: aiohttp.ClientSession | None = None
        self._rate_limiter = RateLimiter(max_calls=2, period_seconds=1)

    async def init_session(self) -> None:
        self.session = aiohttp.ClientSession()

    async def close_session(self) -> None:
        if self.session:
            await self.session.close()

    async def get_security_data(self, mint: str) -> dict:
        await self._rate_limiter.wait()
        raw = await request_json(self.session, "GET", f"{self.base_url}/{mint}/security")
        return GMGNAdapter.normalize(raw or {})
