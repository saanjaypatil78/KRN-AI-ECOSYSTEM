# KRN Meme Scanner Bot

A real-time Telegram bot that scans Pump.fun for Solana meme-coin opportunities
using validated criteria derived from 6 days of live trading data
(Feb 28 – Mar 5 2026, 89 eligible calls, **68.5% win rate, +13.66 SOL net P/L**).

---

## Features

| Feature | Details |
|---------|---------|
| **Real-time scanning** | Polls Pump.fun every 30 s (configurable) |
| **Multi-source enrichment** | DexScreener → market cap + volume; GMGN → dev/sniper/insider %; Helius → top-10 concentration |
| **Rate limiting** | Per-scanner throttles prevent 429s (DexScreener 5/s, GMGN 2/s, Helius 10/s, Pump.fun 5/s) |
| **Criteria engine** | 10 configurable filters; returns `(passed, flags, metrics)` |
| **Rich Telegram alerts** | MarkdownV2-safe; includes MC, volume, holders, top-10 %, dev/sniper/insider %, migration/high-break status, recommended position size |
| **Martingale ladder** | 0.1 → 0.3 → 0.9 SOL steps; auto-resets on win |
| **Trailing stop model** | 40% from ATH once position hits 2×; tracked via `/win` and `/loss` commands |
| **Dedup cache** | In-memory TTL cache prevents duplicate alerts within 24 h |
| **Retry logic** | 3-attempt HTTP retry with exponential back-off on every API call |

---

## Validated Criteria

| Criterion | Rule | Validated by |
|-----------|------|-------------|
| Market cap | $42 K – $100 K | $Lobcat $41 K → manipulation risk |
| Dev wallet | < 1% | $MMNW 3.5% → −55% |
| Snipers | < 1% | $AHRIMAN 2.8% → −55% |
| Volume 24 h | > $100 K AND > MC | Volume < MC = no momentum |
| Holders | > 200 | Low distribution risk |
| Migration | Migrated required | Single-candle migration = 97% rug risk ($minidove −97%) |
| Entry trigger | Candle high break | No break = loss ($WOJAK, $SFM) |

---

## Quick Start

### 1. Clone and configure

```bash
git clone https://github.com/saanjaypatil78/KRN-AI-ECOSYSTEM.git
cd KRN-AI-ECOSYSTEM
cp .env.example .env
# Edit .env and fill in your keys
```

### 2. Install dependencies

```bash
pip install -r requirements.txt
```

### 3. Run

```bash
python bot.py
```

---

## Environment Variables

| Variable | Description | Required |
|----------|-------------|----------|
| `TELEGRAM_BOT_TOKEN` | Bot token from @BotFather | ✅ |
| `TELEGRAM_CHAT_ID` | Target chat/channel ID | ✅ |
| `HELIUS_API_KEY` | Helius RPC free tier key | ✅ |
| `REDIS_URL` | Redis connection URL (optional — in-memory cache used if absent) | ❌ |
| `SCAN_INTERVAL_SECONDS` | Poll frequency (default: `30`) | ❌ |

---

## Docker / Cloud Run Deployment

```bash
# Build
docker build -t krn-scanner .

# Run
docker run --env-file .env krn-scanner
```

For Google Cloud Run (free tier):

```bash
gcloud run deploy krn-scanner \
  --source . \
  --region us-west1 \
  --set-env-vars TELEGRAM_BOT_TOKEN=...,TELEGRAM_CHAT_ID=...,HELIUS_API_KEY=...
```

---

## Telegram Commands

| Command | Description |
|---------|-------------|
| `/start` | Start the scanner |
| `/stop` | Stop the scanner |
| `/status` | Show state, signals sent, scan interval |
| `/settings` | Show all strategy parameters incl. martingale steps |
| `/pnl` | Show wins, losses, current martingale step, next position size |
| `/win` | Record a winning trade → resets martingale |
| `/loss` | Record a losing trade → advances martingale step |
| `/help` | List all commands |

---

## Architecture

```
Pump.fun API ──────────────────────────────────────────────────┐
DexScreener API ── (rate-limited) ── merged TokenSnapshot ──▶ CriteriaChecker
GMGN API ──────────────────────────────────────────────────────┤
Helius RPC ────────────────────────────────────────────────────┘
                                                               │
                                               ┌───────────────▼──────────┐
                                               │    TelegramAlert         │
                                               │  send_signal()           │
                                               │  + TradeState (martingale│
                                               │    & trailing stop)      │
                                               └──────────────────────────┘
```

---

## Running Tests

```bash
pytest tests/ -v
```

---

## Disclaimer

This is a tool for educational and research purposes only.
Crypto trading involves significant risk. The 68.5% win rate was observed over a
limited 6-day period and is not a guarantee of future performance.
Never invest more than you can afford to lose.
