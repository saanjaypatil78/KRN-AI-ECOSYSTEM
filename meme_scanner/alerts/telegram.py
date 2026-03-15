import aiohttp
from meme_scanner.infra.http import request_json


class TelegramAlert:
    def __init__(self, bot_token: str, chat_id: str) -> None:
        self.base_url = f"https://api.telegram.org/bot{bot_token}"
        self.chat_id = chat_id
        self.session: aiohttp.ClientSession | None = None
        self._offset: int = 0

    async def init_session(self) -> None:
        self.session = aiohttp.ClientSession()
        await self.set_my_commands()

    async def close_session(self) -> None:
        if self.session:
            await self.session.close()

    async def set_my_commands(self) -> None:
        """Register the bot's command list with Telegram so they appear in the menu."""
        commands = [
            {"command": "start", "description": "Start the meme scanner"},
            {"command": "stop", "description": "Stop the meme scanner"},
            {"command": "status", "description": "Show scanner status"},
            {"command": "settings", "description": "Show current strategy settings"},
            {"command": "pnl", "description": "Show wins/losses and martingale step"},
            {"command": "win", "description": "Record a winning trade"},
            {"command": "loss", "description": "Record a losing trade"},
            {"command": "help", "description": "Show available commands"},
        ]
        await request_json(
            self.session,
            "POST",
            f"{self.base_url}/setMyCommands",
            json_body={"commands": commands},
        )

    async def get_updates(self) -> list[dict]:
        """Long-poll Telegram for new messages (blocks up to 30 s server-side)."""
        data = await request_json(
            self.session,
            "POST",
            f"{self.base_url}/getUpdates",
            json_body={"offset": self._offset, "timeout": 30, "allowed_updates": ["message"]},
            timeout_seconds=35,
        )
        updates = (data or {}).get("result") or []
        if updates:
            self._offset = updates[-1]["update_id"] + 1
        return updates

    @staticmethod
    def escape(value: str) -> str:
        """Escape a string for Telegram MarkdownV2 formatting."""
        special = r"_*[]()~`>#+-=|{}.!"
        for ch in special:
            value = value.replace(ch, f"\\{ch}")
        return value

    @staticmethod
    def _fmt_num(value: object, precision: int = 0) -> str:
        """Format a number and escape it for MarkdownV2."""
        if value is None:
            return "N/A"
        if isinstance(value, bool):
            return "Yes" if value else "No"
        try:
            text = f"{float(value):,.{precision}f}"
        except (TypeError, ValueError):
            text = str(value)
        return TelegramAlert.escape(text)

    @staticmethod
    def _fmt_usd(value: object) -> str:
        """Format a USD value with K/M suffix and escape it for MarkdownV2."""
        if value is None:
            return "N/A"
        try:
            v = float(value)
        except (TypeError, ValueError):
            return "N/A"
        if v >= 1_000_000:
            text = f"${v / 1_000_000:.1f}M"
        elif v >= 1_000:
            text = f"${v / 1_000:.0f}K"
        else:
            text = f"${v:.0f}"
        return TelegramAlert.escape(text)

    @staticmethod
    def _fmt_pct(value: object) -> str:
        """Format a decimal fraction as a percentage and escape it for MarkdownV2."""
        if value is None:
            return "N/A"
        try:
            text = f"{float(value) * 100:.2f}%"
        except (TypeError, ValueError):
            return "N/A"
        return TelegramAlert.escape(text)

    async def send_message(self, text: str) -> None:
        """Send a MarkdownV2-formatted message to the configured chat."""
        await request_json(
            self.session,
            "POST",
            f"{self.base_url}/sendMessage",
            json_body={"chat_id": self.chat_id, "text": text, "parse_mode": "MarkdownV2"},
        )

    async def send_signal(
        self,
        symbol: str,
        mint: str,
        flags: dict[str, bool],
        metrics: dict,
        position_size_sol: float = 0.1,
    ) -> None:
        symbol_safe = self.escape(symbol)
        mint_safe = self.escape(mint)
        failed = [k for k, v in flags.items() if not v]
        if not failed:
            status_line = "✅ All criteria met"
        else:
            status_line = f"⚠️ Failed: {self.escape(', '.join(failed))}"

        mig_icon = "✅" if metrics.get("migrated") else "❌"
        hb_icon = "✅" if metrics.get("candle_high_break") else "❌"
        sc_val = metrics.get("single_candle")
        sc_icon = "✅" if sc_val is False else ("❓" if sc_val is None else "⚠️")

        text = (
            f"🚨 *Scanner Alert*\n"
            f"Token: `${symbol_safe}`\n"
            f"Mint: `{mint_safe}`\n"
            f"\n"
            f"*📊 Metrics*\n"
            f"💰 MC: {self._fmt_usd(metrics.get('market_cap'))}\n"
            f"📈 Vol 24h: {self._fmt_usd(metrics.get('volume_24h'))}\n"
            f"👥 Holders: {self._fmt_num(metrics.get('holder_count'))}\n"
            f"🏆 Top 10: {self._fmt_pct(metrics.get('top_10_pct'))}\n"
            f"\n"
            f"*🔍 Risk Checks*\n"
            f"Dev: {self._fmt_pct(metrics.get('dev_pct'))}\n"
            f"Sniper: {self._fmt_pct(metrics.get('sniper_pct'))}\n"
            f"Insider: {self._fmt_pct(metrics.get('insider_pct'))}\n"
            f"Migrated: {mig_icon}  High Break: {hb_icon}  Single Candle: {sc_icon}\n"
            f"\n"
            f"*💼 Position:* {self.escape(f'{position_size_sol:.2f}')} SOL\n"
            f"🛑 Trailing stop: 40% from ATH after 2X\n"
            f"\n"
            f"{status_line}"
        )
        await self.send_message(text)
