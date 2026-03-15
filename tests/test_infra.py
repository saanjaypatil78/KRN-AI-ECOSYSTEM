"""Tests for infrastructure utilities: TTLCache and RateLimiter."""
import asyncio
import time
import pytest
from meme_scanner.infra.cache import TTLCache
from meme_scanner.infra.rate_limiter import RateLimiter


# ---------------------------------------------------------------------------
# TTLCache
# ---------------------------------------------------------------------------

def test_set_and_get_json():
    cache = TTLCache()
    cache.set_json("key1", {"val": 42}, ttl_seconds=60)
    assert cache.get_json("key1") == {"val": 42}


def test_expired_entry_returns_none():
    cache = TTLCache()
    cache.set_json("exp", {"x": 1}, ttl_seconds=0)
    time.sleep(0.01)
    assert cache.get_json("exp") is None


def test_seen_recently_true_when_fresh():
    cache = TTLCache()
    cache.mark_seen("token:abc")
    assert cache.seen_recently("token:abc")


def test_seen_recently_false_after_expiry():
    cache = TTLCache()
    cache.set_json("token:xyz", {"seen": True}, ttl_seconds=0)
    time.sleep(0.01)
    assert not cache.seen_recently("token:xyz")


def test_mark_seen_uses_default_ttl():
    cache = TTLCache()
    cache.mark_seen("token:default")
    assert cache.seen_recently("token:default")


def test_unknown_key_returns_none():
    cache = TTLCache()
    assert cache.get_json("no_such_key") is None


# ---------------------------------------------------------------------------
# RateLimiter
# ---------------------------------------------------------------------------

def test_rate_limiter_allows_up_to_max_calls_immediately():
    limiter = RateLimiter(max_calls=3, period_seconds=10)

    async def _run():
        start = time.monotonic()
        for _ in range(3):
            await limiter.wait()
        elapsed = time.monotonic() - start
        # All 3 calls should complete near-instantly (< 0.5 s)
        assert elapsed < 0.5

    asyncio.run(_run())


def test_rate_limiter_blocks_on_overflow():
    """4th call within 1 second window should be delayed."""
    limiter = RateLimiter(max_calls=3, period_seconds=1)

    async def _run():
        for _ in range(3):
            await limiter.wait()  # fills window
        start = time.monotonic()
        await limiter.wait()       # 4th call must wait for the window to clear
        elapsed = time.monotonic() - start
        # Should wait at least half the period (generous lower bound to avoid flakiness)
        assert elapsed >= 0.5

    asyncio.run(_run())
