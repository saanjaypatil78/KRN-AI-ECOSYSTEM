"""Tests for TelegramAlert formatting helpers and signal builder."""
import pytest
from meme_scanner.alerts.telegram import TelegramAlert


# ---------------------------------------------------------------------------
# escape()
# ---------------------------------------------------------------------------

def test_escape_plain_text():
    assert TelegramAlert.escape("hello") == "hello"


def test_escape_special_chars():
    result = TelegramAlert.escape("$42.5K (+3%)")
    # $ and % are NOT MarkdownV2 special chars — left unchanged
    assert "$" in result
    assert "%" in result
    # . + ( ) ARE special — must be escaped
    assert "\\." in result
    assert "\\+" in result
    assert "\\(" in result
    assert "\\)" in result


def test_escape_underscore_and_asterisk():
    result = TelegramAlert.escape("bold_text *star*")
    assert "\\_" in result
    assert "\\*" in result


# ---------------------------------------------------------------------------
# _fmt_usd()
# ---------------------------------------------------------------------------

def test_fmt_usd_none():
    assert TelegramAlert._fmt_usd(None) == "N/A"


def test_fmt_usd_thousands():
    result = TelegramAlert._fmt_usd(42_000)
    assert "42K" in result
    # $ is not a MarkdownV2 special char — not escaped, but present
    assert "$" in result


def test_fmt_usd_millions():
    result = TelegramAlert._fmt_usd(1_500_000)
    assert "1" in result
    assert "M" in result


def test_fmt_usd_small():
    result = TelegramAlert._fmt_usd(500)
    assert "500" in result


def test_fmt_usd_invalid():
    assert TelegramAlert._fmt_usd("bad") == "N/A"


# ---------------------------------------------------------------------------
# _fmt_pct()
# ---------------------------------------------------------------------------

def test_fmt_pct_none():
    assert TelegramAlert._fmt_pct(None) == "N/A"


def test_fmt_pct_zero():
    result = TelegramAlert._fmt_pct(0.0)
    assert "0" in result
    assert "%" in result


def test_fmt_pct_dev_threshold():
    # 0.5% dev — below 1% threshold
    result = TelegramAlert._fmt_pct(0.005)
    assert "0" in result
    # dot must be escaped for MarkdownV2
    assert "\\." in result


def test_fmt_pct_over_threshold():
    # 3.5% dev (e.g. $MMNW)
    result = TelegramAlert._fmt_pct(0.035)
    assert "3" in result


def test_fmt_pct_invalid():
    assert TelegramAlert._fmt_pct("oops") == "N/A"


# ---------------------------------------------------------------------------
# _fmt_num()
# ---------------------------------------------------------------------------

def test_fmt_num_none():
    assert TelegramAlert._fmt_num(None) == "N/A"


def test_fmt_num_integer():
    result = TelegramAlert._fmt_num(250)
    assert "250" in result


def test_fmt_num_bool_true():
    assert TelegramAlert._fmt_num(True) == "Yes"


def test_fmt_num_bool_false():
    assert TelegramAlert._fmt_num(False) == "No"


def test_fmt_num_float_precision():
    result = TelegramAlert._fmt_num(1234.5, precision=1)
    assert "1" in result


# ---------------------------------------------------------------------------
# send_signal — verify no unescaped special chars reach message body
# ---------------------------------------------------------------------------

def test_send_signal_builds_valid_text():
    """send_signal should not raise and should produce MarkdownV2-safe text."""
    import asyncio

    sent_texts: list[str] = []

    async def _run():
        alert = TelegramAlert.__new__(TelegramAlert)
        alert.base_url = ""
        alert.chat_id = "123"
        alert.session = None

        async def _mock_send(text: str) -> None:
            sent_texts.append(text)

        alert.send_message = _mock_send

        await alert.send_signal(
            symbol="Peace",
            mint="So11111111111111111111111111111111111111112",
            flags={
                "market_cap_ok": True, "volume_ok": True, "dev_ok": True,
                "sniper_ok": True, "insider_ok": True, "holders_ok": True,
                "migration_ok": True, "single_candle_ok": True, "high_break_ok": True,
            },
            metrics={
                "market_cap": 55_000,
                "volume_24h": 120_000,
                "holder_count": 250,
                "top_10_pct": 0.30,
                "dev_pct": 0.005,
                "sniper_pct": 0.003,
                "insider_pct": 0.007,
                "migrated": True,
                "single_candle": False,
                "candle_high_break": True,
            },
            position_size_sol=0.1,
        )

    asyncio.run(_run())
    assert len(sent_texts) == 1
    msg = sent_texts[0]
    assert "Peace" in msg
    assert "55K" in msg     # _fmt_usd applied
    assert "0\\.50%" in msg  # _fmt_pct escaped the dot
    assert "✅ All criteria met" in msg
