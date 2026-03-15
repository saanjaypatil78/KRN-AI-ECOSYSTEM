from typing import Optional
from pydantic import BaseModel


class TokenSnapshot(BaseModel):
    mint: str
    symbol: str = "UNKNOWN"
    market_cap: Optional[float] = None
    volume_24h: Optional[float] = None
    holder_count: Optional[int] = None
    dev_hold_percent: Optional[float] = None
    sniper_hold_percent: Optional[float] = None
    insider_hold_percent: Optional[float] = None
    top_10_hold_percent: Optional[float] = None
    migrated: Optional[bool] = None
    single_candle: Optional[bool] = None
    candle_high_break: Optional[bool] = None
