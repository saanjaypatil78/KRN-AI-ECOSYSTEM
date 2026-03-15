"""Tests for TradeState — martingale ladder and trailing stop logic."""
import pytest
from meme_scanner.engine.trade_state import TradeState
from meme_scanner.config import STRATEGY


def test_initial_position_is_first_step():
    ts = TradeState()
    assert ts.next_position_size() == STRATEGY.martingale_steps[0]


def test_martingale_advances_on_loss():
    ts = TradeState()
    ts.register_trade_result(0.5)  # loss
    assert ts.next_position_size() == STRATEGY.martingale_steps[1]


def test_martingale_double_loss():
    ts = TradeState()
    ts.register_trade_result(0.5)
    ts.register_trade_result(0.5)
    assert ts.next_position_size() == STRATEGY.martingale_steps[2]


def test_martingale_capped_at_last_step():
    ts = TradeState()
    for _ in range(10):
        ts.register_trade_result(0.5)
    assert ts.next_position_size() == STRATEGY.martingale_steps[-1]


def test_win_resets_martingale():
    ts = TradeState()
    ts.register_trade_result(0.5)
    ts.register_trade_result(0.5)
    ts.register_trade_result(2.0)  # win
    assert ts.next_position_size() == STRATEGY.martingale_steps[0]
    assert ts.consecutive_losses == 0


def test_trailing_stop_not_armed_below_2x():
    ts = TradeState()
    ts.update_ath(1.8)
    assert not ts.trailing_armed


def test_trailing_stop_armed_at_2x():
    ts = TradeState()
    ts.update_ath(2.0)
    assert ts.trailing_armed


def test_trailing_stop_not_hit_within_range():
    ts = TradeState()
    ts.update_ath(3.0)
    # 20% drawdown from ATH — trailing stop is 40%
    assert not ts.trailing_stop_hit(3.0 * 0.80)


def test_trailing_stop_hit_at_40pct_drawdown():
    ts = TradeState()
    ts.update_ath(3.0)
    # exactly 40% drawdown from ATH
    assert ts.trailing_stop_hit(3.0 * 0.60)


def test_trailing_stop_hit_beyond_40pct():
    ts = TradeState()
    ts.update_ath(5.0)
    assert ts.trailing_stop_hit(5.0 * 0.50)


def test_trailing_stop_does_not_fire_when_not_armed():
    ts = TradeState()
    # ATH never reached 2X — stop should never fire regardless of price
    ts.update_ath(1.5)
    assert not ts.trailing_stop_hit(0.1)


def test_ath_only_moves_up():
    ts = TradeState()
    ts.update_ath(4.0)
    ts.update_ath(2.0)  # lower value — should be ignored
    assert ts.ath_multiple == 4.0
