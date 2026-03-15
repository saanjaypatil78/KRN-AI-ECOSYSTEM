from meme_scanner.config import STRATEGY
from meme_scanner.models import TokenSnapshot


class CriteriaChecker:
    def check(self, token: TokenSnapshot) -> tuple[bool, dict[str, bool], dict[str, float | int | str | bool | None]]:
        metrics = {
            "market_cap": token.market_cap,
            "volume_24h": token.volume_24h,
            "holder_count": token.holder_count,
            "dev_pct": token.dev_hold_percent,
            "sniper_pct": token.sniper_hold_percent,
            "insider_pct": token.insider_hold_percent,
            "top_10_pct": token.top_10_hold_percent,
            "migrated": token.migrated,
            "single_candle": token.single_candle,
            "candle_high_break": token.candle_high_break,
        }

        flags = {
            "market_cap_ok": (token.market_cap is not None and STRATEGY.min_market_cap <= token.market_cap <= STRATEGY.max_market_cap),
            "volume_ok": (token.volume_24h is not None and token.volume_24h >= STRATEGY.min_volume_24h),
            "volume_gt_mc_ok": (
                token.volume_24h is not None and token.market_cap is not None and token.volume_24h > token.market_cap
            ),
            "dev_ok": (token.dev_hold_percent is not None and token.dev_hold_percent <= STRATEGY.max_dev_percent),
            "sniper_ok": (token.sniper_hold_percent is not None and token.sniper_hold_percent <= STRATEGY.max_sniper_percent),
            "insider_ok": (token.insider_hold_percent is not None and token.insider_hold_percent <= STRATEGY.max_insider_percent),
            "holders_ok": (token.holder_count is not None and token.holder_count >= STRATEGY.min_holders),
            "migration_ok": (token.migrated is True if STRATEGY.require_migration else True),
            "single_candle_ok": (token.single_candle is False if STRATEGY.no_single_candle else True),
            "high_break_ok": (token.candle_high_break is True if STRATEGY.require_candle_high_break else True),
        }
        return all(flags.values()), flags, metrics
