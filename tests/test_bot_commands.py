"""Tests for MemeScannerApp._handle_command — covers every bot command."""
import asyncio
import pytest
from unittest.mock import AsyncMock, patch
from meme_scanner.engine.trade_state import TradeState
from meme_scanner.alerts.telegram import TelegramAlert


# ---------------------------------------------------------------------------
# Minimal app harness — avoids needing real API keys or network
# ---------------------------------------------------------------------------

def _make_app():
    """Return a MemeScannerApp with all network calls replaced by mocks."""
    # Import here to avoid module-level side-effects in bot.py (validate_config)
    from bot import MemeScannerApp

    app = MemeScannerApp.__new__(MemeScannerApp)
    app.alert = TelegramAlert.__new__(TelegramAlert)
    app.alert.base_url = ""
    app.alert.chat_id = "test"
    app.alert.session = None
    app.alert._offset = 0
    app.trade_state = TradeState()
    app._scanning = False
    app._signals_sent = 3
    app._wins = 1
    app._losses = 0
    # Capture every outgoing message
    app._sent: list[str] = []

    async def _send(text: str) -> None:
        app._sent.append(text)

    app.alert.send_message = _send
    return app


# ---------------------------------------------------------------------------
# /start
# ---------------------------------------------------------------------------

def test_start_command_enables_scanning():
    app = _make_app()
    app._scanning = False
    asyncio.run(app._handle_command("/start"))
    assert app._scanning is True
    assert app._sent


# ---------------------------------------------------------------------------
# /stop
# ---------------------------------------------------------------------------

def test_stop_command_disables_scanning():
    app = _make_app()
    app._scanning = True
    asyncio.run(app._handle_command("/stop"))
    assert app._scanning is False
    assert app._sent


# ---------------------------------------------------------------------------
# /status
# ---------------------------------------------------------------------------

def test_status_command_contains_signals_count():
    app = _make_app()
    asyncio.run(app._handle_command("/status"))
    assert app._sent
    assert "3" in app._sent[0]   # _signals_sent == 3


def test_status_running():
    app = _make_app()
    app._scanning = True
    asyncio.run(app._handle_command("/status"))
    assert "Running" in app._sent[0]


def test_status_stopped():
    app = _make_app()
    app._scanning = False
    asyncio.run(app._handle_command("/status"))
    assert "Stopped" in app._sent[0]


# ---------------------------------------------------------------------------
# /settings
# ---------------------------------------------------------------------------

def test_settings_command_includes_martingale_steps():
    app = _make_app()
    asyncio.run(app._handle_command("/settings"))
    assert app._sent
    msg = app._sent[0]
    # Dots are MarkdownV2-escaped to `\.` in the outgoing message
    assert "0\\.1" in msg
    assert "0\\.3" in msg
    assert "0\\.9" in msg


# ---------------------------------------------------------------------------
# /pnl
# ---------------------------------------------------------------------------

def test_pnl_command_shows_wins_and_losses():
    app = _make_app()
    app._wins = 4
    app._losses = 2
    asyncio.run(app._handle_command("/pnl"))
    msg = app._sent[0]
    assert "4" in msg
    assert "2" in msg


def test_pnl_shows_next_position_size():
    app = _make_app()
    # No consecutive losses → first martingale step = 0.1; dot is MarkdownV2-escaped
    asyncio.run(app._handle_command("/pnl"))
    assert "0\\.10" in app._sent[0]


# ---------------------------------------------------------------------------
# /win
# ---------------------------------------------------------------------------

def test_win_command_increments_wins():
    app = _make_app()
    app._wins = 2
    app.trade_state.consecutive_losses = 1
    asyncio.run(app._handle_command("/win"))
    assert app._wins == 3


def test_win_command_resets_martingale():
    app = _make_app()
    app.trade_state.consecutive_losses = 2
    asyncio.run(app._handle_command("/win"))
    assert app.trade_state.consecutive_losses == 0


def test_win_message_mentions_reset():
    app = _make_app()
    asyncio.run(app._handle_command("/win"))
    assert "reset" in app._sent[0].lower() or "Win" in app._sent[0]


# ---------------------------------------------------------------------------
# /loss
# ---------------------------------------------------------------------------

def test_loss_command_increments_losses():
    app = _make_app()
    app._losses = 0
    asyncio.run(app._handle_command("/loss"))
    assert app._losses == 1


def test_loss_command_advances_martingale():
    app = _make_app()
    app.trade_state.consecutive_losses = 0
    asyncio.run(app._handle_command("/loss"))
    assert app.trade_state.consecutive_losses == 1


def test_loss_message_shows_new_position():
    app = _make_app()
    asyncio.run(app._handle_command("/loss"))
    # After 1 loss, next position is martingale_steps[1] = 0.3; dot is MarkdownV2-escaped
    assert "0\\.30" in app._sent[0]


# ---------------------------------------------------------------------------
# /help
# ---------------------------------------------------------------------------

def test_help_lists_all_commands():
    app = _make_app()
    asyncio.run(app._handle_command("/help"))
    msg = app._sent[0]
    for cmd in ["/start", "/stop", "/status", "/settings", "/pnl", "/win", "/loss"]:
        assert cmd in msg


# ---------------------------------------------------------------------------
# Bot-suffixed commands (e.g., /start@MyBot)
# ---------------------------------------------------------------------------

def test_bot_suffix_stripped():
    app = _make_app()
    app._scanning = False
    asyncio.run(app._handle_command("/start@KRNMemeBot"))
    assert app._scanning is True


# ---------------------------------------------------------------------------
# Unknown command — should not raise
# ---------------------------------------------------------------------------

def test_unknown_command_does_not_raise():
    app = _make_app()
    asyncio.run(app._handle_command("/unknownxyz"))
