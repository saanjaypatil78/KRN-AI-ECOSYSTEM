import asyncio
import time


class RateLimiter:
    def __init__(self, max_calls: int, period_seconds: int) -> None:
        self.max_calls = max_calls
        self.period_seconds = period_seconds
        self.calls: list[float] = []
        self._lock = asyncio.Lock()

    async def wait(self) -> None:
        async with self._lock:
            now = time.time()
            self.calls = [t for t in self.calls if now - t < self.period_seconds]
            if len(self.calls) >= self.max_calls:
                wait_for = self.period_seconds - (now - self.calls[0])
                await asyncio.sleep(max(wait_for, 0))
            self.calls.append(time.time())
