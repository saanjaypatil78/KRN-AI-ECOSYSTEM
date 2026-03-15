import asyncio
from meme_scanner.alerts.telegram import TelegramAlert
from meme_scanner.config import APP, validate_config
from meme_scanner.criteria.checker import CriteriaChecker
from meme_scanner.infra.cache import TTLCache
from meme_scanner.models import TokenSnapshot
from meme_scanner.scanners.dexscreener import DexScreenerScanner
from meme_scanner.scanners.gmgn import GMGNScanner
from meme_scanner.scanners.helius import HeliusScanner
from meme_scanner.scanners.pump_fun import PumpFunScanner


class MemeScannerApp:
    def __init__(self) -> None:
        self.cache = TTLCache()
        self.pump = PumpFunScanner()
        self.dex = DexScreenerScanner()
        self.gmgn = GMGNScanner()
        self.helius = HeliusScanner(APP.helius_api_key)
        self.criteria = CriteriaChecker()
        self.alert = TelegramAlert(APP.telegram_bot_token, APP.telegram_chat_id)

    async def start(self) -> None:
        validate_config()
        await self.pump.init_session()
        await self.dex.init_session()
        await self.gmgn.init_session()
        await self.helius.init_session()
        await self.alert.init_session()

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
                await self.alert.send_signal(snapshot.symbol, snapshot.mint, flags, metrics)
            self.cache.mark_seen(f"seen:{mint}", ttl_seconds=86400)

    async def run(self) -> None:
        await self.start()
        try:
            while True:
                await self.scan_once()
                await asyncio.sleep(APP.scan_interval_seconds)
        finally:
            await self.stop()


if __name__ == "__main__":
    asyncio.run(MemeScannerApp().run())
