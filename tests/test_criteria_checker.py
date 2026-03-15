"""Tests for the CriteriaChecker — validates every filter rule from the trading log."""
import pytest
from meme_scanner.criteria.checker import CriteriaChecker
from meme_scanner.models import TokenSnapshot


def _snap(**kwargs) -> TokenSnapshot:
    defaults = dict(
        mint="So11111111111111111111111111111111111111112",
        symbol="TEST",
        market_cap=55_000,
        volume_24h=120_000,
        holder_count=250,
        dev_hold_percent=0.005,
        sniper_hold_percent=0.003,
        insider_hold_percent=0.007,
        top_10_hold_percent=0.30,
        migrated=True,
        single_candle=False,
        candle_high_break=True,
    )
    defaults.update(kwargs)
    return TokenSnapshot(**defaults)


checker = CriteriaChecker()


def test_all_criteria_pass():
    passed, flags, metrics = checker.check(_snap())
    assert passed
    assert all(flags.values())


def test_market_cap_too_low_fails():
    passed, flags, _ = checker.check(_snap(market_cap=30_000))
    assert not passed
    assert not flags["market_cap_ok"]


def test_market_cap_too_high_fails():
    passed, flags, _ = checker.check(_snap(market_cap=110_000))
    assert not passed
    assert not flags["market_cap_ok"]


def test_market_cap_boundary_min():
    passed, flags, _ = checker.check(_snap(market_cap=42_000))
    assert flags["market_cap_ok"]


def test_market_cap_boundary_max():
    passed, flags, _ = checker.check(_snap(market_cap=100_000))
    assert flags["market_cap_ok"]


def test_volume_below_threshold_fails():
    passed, flags, _ = checker.check(_snap(volume_24h=80_000))
    assert not passed
    assert not flags["volume_ok"]


def test_volume_less_than_mc_fails():
    # volume > market_cap required
    passed, flags, _ = checker.check(_snap(market_cap=55_000, volume_24h=50_000))
    assert not passed
    assert not flags["volume_gt_mc_ok"]


def test_dev_percent_over_limit_fails():
    # Dev > 1% → dump risk (validated by $MMNW 3.5% → -55%)
    passed, flags, _ = checker.check(_snap(dev_hold_percent=0.035))
    assert not passed
    assert not flags["dev_ok"]


def test_sniper_percent_over_limit_fails():
    # Snipers > 1% → dump risk (validated by $AHRIMAN 2.8% → -55%)
    passed, flags, _ = checker.check(_snap(sniper_hold_percent=0.028))
    assert not passed
    assert not flags["sniper_ok"]


def test_insider_percent_over_limit_fails():
    passed, flags, _ = checker.check(_snap(insider_hold_percent=0.02))
    assert not passed
    assert not flags["insider_ok"]


def test_holders_below_minimum_fails():
    passed, flags, _ = checker.check(_snap(holder_count=150))
    assert not passed
    assert not flags["holders_ok"]


def test_not_migrated_fails():
    passed, flags, _ = checker.check(_snap(migrated=False))
    assert not passed
    assert not flags["migration_ok"]


def test_single_candle_migration_fails():
    # Single candle migration = 97% rug risk ($minidove -97%)
    passed, flags, _ = checker.check(_snap(single_candle=True))
    assert not passed
    assert not flags["single_candle_ok"]


def test_no_candle_high_break_fails():
    # No high break = loss ($WOJAK, $SFM)
    passed, flags, _ = checker.check(_snap(candle_high_break=False))
    assert not passed
    assert not flags["high_break_ok"]


def test_metrics_includes_top10_pct():
    _, _, metrics = checker.check(_snap(top_10_hold_percent=0.25))
    assert "top_10_pct" in metrics
    assert metrics["top_10_pct"] == 0.25


def test_none_fields_fail_gracefully():
    snap = _snap(market_cap=None, volume_24h=None)
    passed, flags, _ = checker.check(snap)
    assert not passed
    assert not flags["market_cap_ok"]
    assert not flags["volume_ok"]
