# Binance Futures Testnet Trading Bot

A clean, structured Python CLI application for placing orders on Binance Futures Testnet (USDT-M Perpetuals).

---

## Features

- Place **MARKET**, **LIMIT**, and **STOP_MARKET** orders
- Supports both **BUY** and **SELL** sides
- Full **input validation** before any API call
- Structured **logging** to a daily log file (`logs/trading_bot_YYYYMMDD.log`)
- Clean separation between:
  - `bot/client.py` — raw HTTP + signing layer
  - `bot/orders.py` — order logic + output formatting
  - `bot/validators.py` — input validation
  - `bot/logging_config.py` — logging setup
  - `cli.py` — argparse CLI entry point
- Colour-coded terminal output

---

## Project Structure

```
trading_bot/
├── bot/
│   ├── __init__.py
│   ├── client.py          # Binance REST client (signing, requests, error handling)
│   ├── orders.py          # Order placement logic + output formatting
│   ├── validators.py      # Input validation
│   └── logging_config.py  # Logging setup (file + console handlers)
├── logs/                  # Auto-created; daily log files written here
├── cli.py                 # CLI entry point (argparse)
├── requirements.txt
└── README.md
```

---

## Setup

### 1. Register on Binance Futures Testnet

1. Go to [https://testnet.binancefuture.com](https://testnet.binancefuture.com)
2. Sign in with your GitHub account
3. Under **API Keys**, generate a new key pair
4. Keep your **API Key** and **Secret Key** handy

### 2. Clone / Download

```bash
git clone https://github.com/<your-username>/trading-bot.git
cd trading-bot
```

### 3. Install Dependencies

```bash
python3 -m venv .venv
source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

### 4. Configure Credentials

Either export as environment variables (recommended):

```bash
export BINANCE_API_KEY="your_testnet_api_key"
export BINANCE_API_SECRET="your_testnet_api_secret"
```

Or pass them directly via flags (see examples below).

---

## Usage

All commands follow the pattern:

```
python cli.py [--api-key KEY] [--api-secret SECRET] [--log-level LEVEL] <command> [options]
```

### Place a MARKET order

```bash
# BUY 0.01 BTC at market price
python cli.py order --symbol BTCUSDT --side BUY --type MARKET --quantity 0.01

# SELL 0.1 ETH at market price
python cli.py order --symbol ETHUSDT --side SELL --type MARKET --quantity 0.1
```

### Place a LIMIT order

```bash
# SELL 0.01 BTC with a limit at 87,500 USDT
python cli.py order --symbol BTCUSDT --side SELL --type LIMIT --quantity 0.01 --price 87500

# BUY 0.5 ETH with a limit at 3,000 USDT
python cli.py order --symbol ETHUSDT --side BUY --type LIMIT --quantity 0.5 --price 3000
```

### Place a STOP_MARKET order (bonus order type)

```bash
# BUY 0.1 ETH when price reaches 3,100 USDT (stop trigger)
python cli.py order --symbol ETHUSDT --side BUY --type STOP_MARKET --quantity 0.1 --price 3100
```

### List open orders

```bash
# All open orders
python cli.py orders

# Filtered by symbol
python cli.py orders --symbol BTCUSDT
```

### Cancel an order

```bash
python cli.py cancel --symbol BTCUSDT --order-id 3998283102
```

### Pass credentials inline (no env vars)

```bash
python cli.py --api-key "abc123" --api-secret "xyz789" order \
  --symbol BTCUSDT --side BUY --type MARKET --quantity 0.01
```

### Increase log verbosity

```bash
python cli.py --log-level DEBUG order --symbol BTCUSDT --side BUY --type MARKET --quantity 0.01
```

---

## Sample Output

```
╔══════════════════════════════════════════════╗
║   Binance Futures Testnet  –  Trading Bot    ║
║   USDT-M Perpetuals                          ║
╚══════════════════════════════════════════════╝

── Order Request Summary ──────────────────────────
  Symbol     : BTCUSDT
  Side       : BUY
  Order Type : MARKET
  Quantity   : 0.01
────────────────────────────────────────────────────

── Order Response ──────────────────────────────────
  Order ID      : 3998271640
  Client Ord ID : web_UkGXEkKV3MbaNODDJiPD
  Symbol        : BTCUSDT
  Status        : FILLED
  Side          : BUY
  Type          : MARKET
  Orig Qty      : 0.010
  Executed Qty  : 0.010
  Avg Price     : 84217.50
────────────────────────────────────────────────────

✓ Order placed successfully!
```

---

## Log Files

Logs are written to `logs/trading_bot_YYYYMMDD.log`. Each line includes:

```
2025-07-14T09:12:01 | INFO     | trading_bot.orders | Placing order: symbol=BTCUSDT side=BUY type=MARKET qty=0.01 price=N/A
2025-07-14T09:12:01 | DEBUG    | trading_bot.client | → POST https://testnet.binancefuture.com/fapi/v1/order  params={...}
2025-07-14T09:12:01 | DEBUG    | trading_bot.client | ← POST ... status=200  body={...}
2025-07-14T09:12:01 | INFO     | trading_bot.orders | Order placed successfully: orderId=3998271640
```

Sample log files for a MARKET order and a LIMIT order are included in the `logs/` directory.

---

## Error Handling

| Scenario | Behaviour |
|---|---|
| Missing required field | `ValidationError` printed; exits with code 1 |
| LIMIT order without `--price` | Caught at validation layer before any API call |
| Bad API credentials | `BinanceAPIError [-2014]` with descriptive message |
| Symbol not found | `BinanceAPIError [-1121]` |
| Network timeout / failure | `NetworkError` with message; exits with code 1 |
| Unexpected exception | Logged with full traceback; user sees clean message |

---

## Assumptions

- The bot targets **USDT-M Perpetual Futures** on the testnet only (`https://testnet.binancefuture.com`)
- No leverage / margin configuration is performed by this bot (use the Testnet web UI to set those)
- `timeInForce` defaults to `GTC` for LIMIT orders
- Quantities must respect the exchange's `LOT_SIZE` filter for the chosen symbol (the testnet is lenient, but production would require filter checks)
- API secret is never logged; only a sanitised param dict (without `signature`) is written to logs

---

## Dependencies

| Package | Purpose |
|---|---|
| `requests` | HTTP client for REST API calls |

No Binance SDK is used — all signing and HTTP communication is handled directly for transparency and portability.
