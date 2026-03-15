from dataclasses import dataclass
from meme_scanner.config import STRATEGY


@dataclass
class TradeState:
    consecutive_losses: int = 0
    ath_multiple: float = 1.0
    trailing_armed: bool = False

    def next_position_size(self) -> float:
        idx = min(self.consecutive_losses, len(STRATEGY.martingale_steps) - 1)
        return STRATEGY.martingale_steps[idx]

    def register_trade_result(self, pnl_multiple: float) -> None:
        if pnl_multiple > 1:
            self.consecutive_losses = 0
        else:
            self.consecutive_losses += 1

    def update_ath(self, current_multiple: float) -> None:
        self.ath_multiple = max(self.ath_multiple, current_multiple)
        if self.ath_multiple >= 2:
            self.trailing_armed = True

    def trailing_stop_hit(self, current_multiple: float) -> bool:
        if not self.trailing_armed:
            return False
        trigger = self.ath_multiple * (1 - STRATEGY.trailing_stop)
        return current_multiple <= trigger
