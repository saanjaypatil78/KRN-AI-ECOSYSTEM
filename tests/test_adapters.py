"""Tests for provider adapters — normalise raw API responses."""
import pytest
from meme_scanner.scanners.providers.dexscreener_adapter import DexScreenerAdapter
from meme_scanner.scanners.providers.gmgn_adapter import GMGNAdapter
from meme_scanner.scanners.providers.helius_adapter import HeliusAdapter
from meme_scanner.scanners.providers.pumpfun_adapter import PumpFunAdapter


# ---------------------------------------------------------------------------
# DexScreenerAdapter
# ---------------------------------------------------------------------------

def test_dex_normalize_picks_solana_pair():
    raw = {
        "pairs": [
            {"chainId": "ethereum", "marketCap": 9999, "volume": {"h24": 1000},
             "liquidity": {"usd": 100}},
            {"chainId": "solana", "marketCap": 55000, "volume": {"h24": 120000},
             "liquidity": {"usd": 50000}},
        ]
    }
    result = DexScreenerAdapter.normalize(raw)
    assert result["market_cap"] == 55000
    assert result["volume_24h"] == 120000


def test_dex_normalize_picks_highest_liquidity_pair():
    raw = {
        "pairs": [
            {"chainId": "solana", "marketCap": 40000, "volume": {"h24": 5000},
             "liquidity": {"usd": 1000}},
            {"chainId": "solana", "marketCap": 55000, "volume": {"h24": 120000},
             "liquidity": {"usd": 50000}},
        ]
    }
    result = DexScreenerAdapter.normalize(raw)
    assert result["market_cap"] == 55000


def test_dex_normalize_empty_returns_empty():
    assert DexScreenerAdapter.normalize({}) == {}


def test_dex_normalize_no_solana_pairs():
    raw = {"pairs": [{"chainId": "ethereum", "marketCap": 1000}]}
    assert DexScreenerAdapter.normalize(raw) == {}


# ---------------------------------------------------------------------------
# GMGNAdapter
# ---------------------------------------------------------------------------

def test_gmgn_normalize_converts_percentages():
    # GMGN API returns hold percentages as whole numbers (e.g. 0.5 means 0.5%);
    # the adapter divides by 100 to convert to a [0,1] fraction.
    raw = {
        "data": {
            "dev_hold_percent": 0.5,
            "sniper_hold_percent": 2.8,
            "insider_hold_percent": 1.0,
            "top_10_hold_percent": 30.0,
            "holder_count": 350,
        }
    }
    result = GMGNAdapter.normalize(raw)
    # adapter divides by 100
    assert abs(result["dev_hold_percent"] - 0.005) < 1e-9
    assert abs(result["sniper_hold_percent"] - 0.028) < 1e-9
    assert result["holder_count"] == 350


def test_gmgn_normalize_missing_data():
    result = GMGNAdapter.normalize({})
    assert result["dev_hold_percent"] == 0.0
    assert result["holder_count"] is None


# ---------------------------------------------------------------------------
# HeliusAdapter
# ---------------------------------------------------------------------------

def test_helius_parse_supply():
    raw = {"result": {"value": {"uiAmount": 1_000_000_000.0}}}
    assert HeliusAdapter.parse_supply(raw) == 1_000_000_000.0


def test_helius_parse_supply_missing():
    assert HeliusAdapter.parse_supply({}) == 0.0


def test_helius_parse_largest_accounts():
    raw = {
        "result": {
            "value": [
                {"uiAmount": 100_000_000},
                {"uiAmount": 50_000_000},
            ]
        }
    }
    accts = HeliusAdapter.parse_largest_accounts(raw)
    assert len(accts) == 2
    assert accts[0]["uiAmount"] == 100_000_000


# ---------------------------------------------------------------------------
# PumpFunAdapter
# ---------------------------------------------------------------------------

def test_pumpfun_normalize_token():
    raw = {
        "mint": "abc123",
        "symbol": "PEACE",
        "migrated": True,
        "single_candle": False,
        "candle_high_break": True,
    }
    result = PumpFunAdapter.normalize_token(raw)
    assert result["mint"] == "abc123"
    assert result["symbol"] == "PEACE"
    assert result["migrated"] is True
    assert result["single_candle"] is False
    assert result["candle_high_break"] is True


def test_pumpfun_normalize_token_defaults():
    result = PumpFunAdapter.normalize_token({"mint": "xyz"})
    assert result["symbol"] == "UNKNOWN"
