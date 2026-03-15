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

    async def send_message(self, text: str) -> None:
        """Send a MarkdownV2-formatted message to the configured chat."""
        await request_json(
            self.session,
            "POST",
            f"{self.base_url}/sendMessage",
            json_body={"chat_id": self.chat_id, "text": text, "parse_mode": "MarkdownV2"},
        )

    async def send_signal(self, symbol: str, mint: str, flags: dict[str, bool], metrics: dict) -> None:
        symbol_safe = self.escape(symbol)
        mint_safe = self.escape(mint)
        failed = [k for k, v in flags.items() if not v]
        status = "✅ All criteria met" if not failed else f"❌ Failed: {', '.join(failed)}"
        text = (
            f"*Scanner Alert*\n"
            f"Token: ${symbol_safe}\n"
            f"Mint: `{mint_safe}`\n"
            f"MC: {metrics.get('market_cap')}\n"
            f"Vol24h: {metrics.get('volume_24h')}\n"
            f"Dev: {metrics.get('dev_pct')}\n"
            f"Sniper: {metrics.get('sniper_pct')}\n"
            f"Insider: {metrics.get('insider_pct')}\n"
            f"{self.escape(status)}"
        )
        await self.send_message(text)
