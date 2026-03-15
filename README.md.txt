# Solana Meme Scanner Bot Scaffold

This repository now contains a runnable Python scaffold for a Telegram-based Solana meme-coin scanner.

## What was added

- Provider-based scanners for Pump.fun, DexScreener, GMGN, and Helius.
- Shared HTTP retry utility and in-memory TTL dedup cache.
- Criteria engine returning `(passed, flags, metrics)`.
- Telegram alert sender with MarkdownV2 escaping and session reuse.
- Trade-state module with martingale ladder and 40% trailing-stop model.
- Environment-based configuration and startup validation.

## Quick start

1. Copy `.env.example` to `.env` and fill values.
2. Install dependencies: `pip install -r requirements.txt`
3. Run: `python bot.py`

## Notes

- This is a scaffold and not financial advice.
- API schemas for unofficial endpoints (especially GMGN/Pump.fun) can change.
- Replace `TTLCache` with Redis-backed implementation for production.
