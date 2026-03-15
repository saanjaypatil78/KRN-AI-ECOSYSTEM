import os
from dataclasses import dataclass
from dotenv import load_dotenv

load_dotenv()


@dataclass(frozen=True)
class StrategyConfig:
    min_market_cap: int = 42000
    max_market_cap: int = 100000
    min_volume_24h: int = 100000
    max_dev_percent: float = 0.01
    max_sniper_percent: float = 0.01
    max_insider_percent: float = 0.01
    min_holders: int = 200
    require_migration: bool = True
    require_candle_high_break: bool = True
    no_single_candle: bool = True
    trailing_stop: float = 0.40
    martingale_steps: tuple[float, ...] = (0.1, 0.3, 0.9)


@dataclass(frozen=True)
class AppConfig:
    telegram_bot_token: str
    telegram_chat_id: str
    helius_api_key: str
    redis_url: str
    scan_interval_seconds: int


STRATEGY = StrategyConfig()

APP = AppConfig(
    telegram_bot_token=os.getenv("TELEGRAM_BOT_TOKEN", ""),
    telegram_chat_id=os.getenv("TELEGRAM_CHAT_ID", ""),
    helius_api_key=os.getenv("HELIUS_API_KEY", ""),
    redis_url=os.getenv("REDIS_URL", "redis://localhost:6379/0"),
    scan_interval_seconds=int(os.getenv("SCAN_INTERVAL_SECONDS", "30")),
)


def validate_config() -> None:
    missing = []
    if not APP.telegram_bot_token:
        missing.append("TELEGRAM_BOT_TOKEN")
    if not APP.telegram_chat_id:
        missing.append("TELEGRAM_CHAT_ID")
    if not APP.helius_api_key:
        missing.append("HELIUS_API_KEY")
    if missing:
        raise ValueError(f"Missing environment variables: {', '.join(missing)}")
