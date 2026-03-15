import json
import time
from typing import Any


class TTLCache:
    def __init__(self) -> None:
        self._store: dict[str, tuple[float, str]] = {}

    def set_json(self, key: str, value: Any, ttl_seconds: int) -> None:
        self._store[key] = (time.time() + ttl_seconds, json.dumps(value))

    def get_json(self, key: str) -> Any | None:
        entry = self._store.get(key)
        if not entry:
            return None
        expiry, raw = entry
        if time.time() > expiry:
            del self._store[key]
            return None
        return json.loads(raw)

    def seen_recently(self, key: str) -> bool:
        return self.get_json(key) is not None

    def mark_seen(self, key: str, ttl_seconds: int = 86400) -> None:
        self.set_json(key, {"seen": True}, ttl_seconds)
