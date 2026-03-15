import aiohttp
from meme_scanner.infra.http import request_json


class TelegramAlert:
    def __init__(self, bot_token: str, chat_id: str) -> None:
        self.base_url = f"https://api.telegram.org/bot{bot_token}"
        self.chat_id = chat_id
        self.session: aiohttp.ClientSession | None = None

    async def init_session(self) -> None:
        self.session = aiohttp.ClientSession()

    async def close_session(self) -> None:
        if self.session:
            await self.session.close()

    @staticmethod
    def _escape(value: str) -> str:
        special = r"_*[]()~`>#+-=|{}.!"
        for ch in special:
            value = value.replace(ch, f"\\{ch}")
        return value

    async def send_signal(self, symbol: str, mint: str, flags: dict[str, bool], metrics: dict) -> None:
        symbol_safe = self._escape(symbol)
        mint_safe = self._escape(mint)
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
            f"{self._escape(status)}"
        )
        await request_json(
            self.session,
            "POST",
            f"{self.base_url}/sendMessage",
            json_body={"chat_id": self.chat_id, "text": text, "parse_mode": "MarkdownV2"},
        )
