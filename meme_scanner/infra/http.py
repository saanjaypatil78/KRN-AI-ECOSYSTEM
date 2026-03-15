import asyncio
from typing import Any
import aiohttp


async def request_json(
    session: aiohttp.ClientSession,
    method: str,
    url: str,
    *,
    params: dict[str, Any] | None = None,
    json_body: dict[str, Any] | None = None,
    timeout_seconds: int = 10,
    retries: int = 3,
) -> dict[str, Any] | None:
    for attempt in range(1, retries + 1):
        try:
            timeout = aiohttp.ClientTimeout(total=timeout_seconds)
            async with session.request(method, url, params=params, json=json_body, timeout=timeout) as response:
                if response.status >= 400:
                    if attempt == retries:
                        return None
                    await asyncio.sleep(attempt)
                    continue
                return await response.json()
        except Exception:
            if attempt == retries:
                return None
            await asyncio.sleep(attempt)
    return None
