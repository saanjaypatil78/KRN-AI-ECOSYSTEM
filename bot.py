import asyncio
import logging
from meme_scanner.alerts.telegram import TelegramAlert
from meme_scanner.config import APP, STRATEGY, validate_config
from meme_scanner.criteria.checker import CriteriaChecker
from meme_scanner.engine.trade_state import TradeState
from meme_scanner.infra.cache import TTLCache
from meme_scanner.models import TokenSnapshot
from meme_scanner.scanners.dexscreener import DexScreenerScanner
from meme_scanner.scanners.gmgn import GMGNScanner
from meme_scanner.scanners.helius import HeliusScanner
from meme_scanner.scanners.pump_fun import PumpFunScanner

logger = logging.getLogger(__name__)

_WIN_MULTIPLIER = 2.0   # pnl multiple that counts as a winning trade
_LOSS_MULTIPLIER = 0.5  # pnl multiple that counts as a losing trade


class MemeScannerApp:
    def __init__(self) -> None:
        self.cache = TTLCache()
        self.pump = PumpFunScanner()
        self.dex = DexScreenerScanner()
        self.gmgn = GMGNScanner()
        self.helius = HeliusScanner(APP.helius_api_key)
        self.criteria = CriteriaChecker()
        self.alert = TelegramAlert(APP.telegram_bot_token, APP.telegram_chat_id)
        self.trade_state = TradeState()
        self._scanning: bool = True
        self._signals_sent: int = 0
        self._wins: int = 0
        self._losses: int = 0

    async def start(self) -> None:
        validate_config()
        await self.pump.init_session()
        await self.dex.init_session()
        await self.gmgn.init_session()
        await self.helius.init_session()
        await self.alert.init_session()
        online = self.alert.escape("KRN Meme Scanner online.")
        help_hint = self.alert.escape("Send /help for available commands.")
        await self.alert.send_message(f"🤖 *{online}*\n{help_hint}")

    async def stop(self) -> None:
        await self.pump.close_session()
        await self.dex.close_session()
        await self.gmgn.close_session()
        await self.helius.close_session()
        await self.alert.close_session()

    async def scan_once(self) -> None:
        tokens = await self.pump.get_new_tokens(limit=50)
        for token in tokens:
            mint = token["mint"]
            if self.cache.seen_recently(f"seen:{mint}"):
                continue

            merged = dict(token)
            merged.update(await self.dex.get_token_data(mint))
            merged.update(await self.gmgn.get_security_data(mint))
            merged.update(await self.pump.get_migration_state(mint))
            merged.update(await self.helius.get_top10_concentration(mint))

            snapshot = TokenSnapshot(**merged)
            passed, flags, metrics = self.criteria.check(snapshot)
            if passed:
                pos_size = self.trade_state.next_position_size()
                await self.alert.send_signal(snapshot.symbol, snapshot.mint, flags, metrics, pos_size)
                self._signals_sent += 1
            self.cache.mark_seen(f"seen:{mint}", ttl_seconds=86400)

    async def _handle_command(self, text: str) -> None:
        cmd = text.strip().split()[0].lower().lstrip("/")
        if "@" in cmd:
            cmd = cmd.split("@")[0]

        esc = self.alert.escape

        if cmd == "start":
            self._scanning = True
            await self.alert.send_message("✅ Scanner *started*\\.")
        elif cmd == "stop":
            self._scanning = False
            await self.alert.send_message("⏹ Scanner *stopped*\\.")
        elif cmd == "status":
            state = "🟢 Running" if self._scanning else "🔴 Stopped"
            msg = (
                f"*Scanner Status*\n"
                f"State: {state}\n"
                f"Signals sent: {esc(str(self._signals_sent))}\n"
                f"Scan interval: {esc(str(APP.scan_interval_seconds))}s"
            )
            await self.alert.send_message(msg)
        elif cmd == "settings":
            steps = ", ".join(f"{s:.1f}" for s in STRATEGY.martingale_steps)
            msg = (
                f"*Strategy Settings*\n"
                f"MC range: {esc(str(STRATEGY.min_market_cap))}–{esc(str(STRATEGY.max_market_cap))}\n"
                f"Min vol 24h: {esc(str(STRATEGY.min_volume_24h))}\n"
                f"Max dev %: {esc(str(STRATEGY.max_dev_percent))}\n"
                f"Max sniper %: {esc(str(STRATEGY.max_sniper_percent))}\n"
                f"Max insider %: {esc(str(STRATEGY.max_insider_percent))}\n"
                f"Min holders: {esc(str(STRATEGY.min_holders))}\n"
                f"Trailing stop: {esc(str(STRATEGY.trailing_stop))}\n"
                f"Martingale steps: {esc(steps)} SOL\n"
                f"Require migration: {esc(str(STRATEGY.require_migration))}"
            )
            await self.alert.send_message(msg)
        elif cmd == "pnl":
            pos_size = self.trade_state.next_position_size()
            msg = (
                f"*📊 Trade Summary*\n"
                f"Signals sent: {esc(str(self._signals_sent))}\n"
                f"Wins: {esc(str(self._wins))}\n"
                f"Losses: {esc(str(self._losses))}\n"
                f"Martingale step: {esc(str(self.trade_state.consecutive_losses))}\n"
                f"Next position: {esc(f'{pos_size:.2f}')} SOL"
            )
            await self.alert.send_message(msg)
        elif cmd == "win":
            self._wins += 1
            self.trade_state.register_trade_result(_WIN_MULTIPLIER)
            pos_size = self.trade_state.next_position_size()
            await self.alert.send_message(
                f"🏆 Win recorded\\! Martingale reset\\.\n"
                f"Next position: {esc(f'{pos_size:.2f}')} SOL"
            )
        elif cmd == "loss":
            self._losses += 1
            self.trade_state.register_trade_result(_LOSS_MULTIPLIER)
            pos_size = self.trade_state.next_position_size()
            await self.alert.send_message(
                f"💀 Loss recorded\\. Martingale step: {esc(str(self.trade_state.consecutive_losses))}\\.\n"
                f"Next position: {esc(f'{pos_size:.2f}')} SOL"
            )
        elif cmd == "help":
            msg = (
                "*Available Commands*\n"
                "/start \\- Start the scanner\n"
                "/stop \\- Stop the scanner\n"
                "/status \\- Show scanner status\n"
                "/settings \\- Show strategy settings\n"
                "/pnl \\- Show wins/losses and martingale step\n"
                "/win \\- Record a winning trade\n"
                "/loss \\- Record a losing trade\n"
                "/help \\- Show this message"
            )
            await self.alert.send_message(msg)

    async def _scanner_loop(self) -> None:
        while True:
            if self._scanning:
                try:
                    await self.scan_once()
                except Exception as exc:
                    logger.exception("Error during scan: %s", exc)
            await asyncio.sleep(APP.scan_interval_seconds)

    async def _command_loop(self) -> None:
        while True:
            try:
                updates = await self.alert.get_updates()
                for update in updates:
                    msg = update.get("message") or {}
                    text = msg.get("text") or ""
                    if text.startswith("/"):
                        await self._handle_command(text)
            except Exception as exc:
                logger.exception("Error in command loop: %s", exc)
                await asyncio.sleep(5)

    async def run(self) -> None:
        await self.start()
        try:
            await asyncio.gather(self._scanner_loop(), self._command_loop())
        finally:
            await self.stop()


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
    asyncio.run(MemeScannerApp().run())
