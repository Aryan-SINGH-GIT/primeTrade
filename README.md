# Binance Futures Testnet Trading Bot

A clean, production-ready Python CLI for placing orders on **Binance Futures Testnet (USDT-M)**.  
Supports **MARKET**, **LIMIT**, **STOP-LIMIT**, and **STOP-MARKET** orders with structured logging, full error handling, and a reusable layered architecture.

---

## Project Structure

```
primeTrade.ai/
├── bot/
│   ├── __init__.py
│   ├── client.py          # Low-level REST client (HMAC signing, retries)
│   ├── orders.py          # Order placement logic + OrderResult value object
│   ├── validators.py      # Input validation (raises ValueError on bad input)
│   └── logging_config.py  # Rotating file + console logger
├── cli.py                 # CLI entry point (argparse subcommands)
├── logs/                  # Auto-created; contains trading_bot.log
├── .env                   # Your API credentials (never commit this)
├── .env.example           # Template
├── requirements.txt
└── README.md
```

---

## Setup

### 1. Clone the repository

```bash
git clone https://github.com/<your-username>/primeTrade.ai.git
cd primeTrade.ai
```

### 2. Create and activate a virtual environment

```bash
python -m venv venv

# Windows
venv\Scripts\activate

# macOS / Linux
source venv/bin/activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure API credentials

Register at [https://testnet.binancefuture.com](https://testnet.binancefuture.com) and generate API keys.

Copy the example env file and fill in your keys:

```bash
cp .env.example .env
```

Edit `.env`:

```
BINANCE_API_KEY=your_testnet_api_key_here
BINANCE_API_SECRET=your_testnet_api_secret_here
BINANCE_BASE_URL=https://testnet.binancefuture.com
```

---

## How to Run

All commands are run from the project root.

### View help

```bash
python cli.py --help
python cli.py market --help
python cli.py limit  --help
```

---

### Place a MARKET order

```bash
# Buy 0.001 BTC at market price
python cli.py market --symbol BTCUSDT --side BUY --quantity 0.001

# Sell 0.01 ETH at market price
python cli.py market --symbol ETHUSDT --side SELL --quantity 0.01
```

**Sample output:**

```
────────────────────────────────────────────────────
  ORDER REQUEST SUMMARY
────────────────────────────────────────────────────
  symbol         : BTCUSDT
  side           : BUY
  type           : MARKET
  quantity       : 0.001
────────────────────────────────────────────────────

────────────────────────────────────────────────────
  ORDER RESPONSE
────────────────────────────────────────────────────
  Order ID       : 3851274691
  Symbol         : BTCUSDT
  Side           : BUY
  Type           : MARKET
  Status         : FILLED
  Orig Qty       : 0.001
  Executed Qty   : 0.001
  Avg Price      : 96432.10
────────────────────────────────────────────────────

✔  Order submitted successfully!
```

---

### Place a LIMIT order

```bash
# Sell 0.001 BTC at $95,000
python cli.py limit --symbol BTCUSDT --side SELL --quantity 0.001 --price 95000

# Buy with IOC time-in-force
python cli.py limit --symbol BTCUSDT --side BUY --quantity 0.001 --price 90000 --tif IOC
```

---

### Place a STOP-LIMIT order *(bonus)*

Triggers a limit order when the stop price is reached.

```bash
python cli.py stop-limit \
  --symbol BTCUSDT \
  --side SELL \
  --quantity 0.001 \
  --stop-price 94500 \
  --price 94000
```

---

### Place a STOP-MARKET order *(bonus)*

Triggers a market order when the stop price is reached.

```bash
python cli.py stop-market \
  --symbol BTCUSDT \
  --side SELL \
  --quantity 0.001 \
  --stop-price 94500
```

---

### Check account balance

```bash
python cli.py account
```

---

## Logging

All API requests, responses, and errors are written to `logs/trading_bot.log`.

- **Console**: INFO level and above (clean, human-readable)  
- **File**: DEBUG level (full request/response details, timestamps)

Log rotation: 5 MB per file, 3 backups kept.

Example log entry:

```
2025-05-01T14:23:01 | INFO     | trading_bot.orders | Placing MARKET order | symbol=BTCUSDT side=BUY qty=0.001
2025-05-01T14:23:02 | DEBUG    | trading_bot.client | → POST /fapi/v1/order  params={...}
2025-05-01T14:23:02 | DEBUG    | trading_bot.client | ← POST /fapi/v1/order  status=200  body={...}
2025-05-01T14:23:02 | INFO     | trading_bot.orders | Order placed successfully | orderId=3851274691 status=FILLED
```

---

## Architecture

| Layer | File | Responsibility |
|---|---|---|
| **Transport / Auth** | `bot/client.py` | HMAC-SHA256 signing, HTTP retries, error parsing |
| **Validation** | `bot/validators.py` | Input sanitization, raises `ValueError` on failure |
| **Business Logic** | `bot/orders.py` | Order orchestration, `OrderResult` value object |
| **CLI** | `cli.py` | argparse subcommands, colored output, exit codes |
| **Logging** | `bot/logging_config.py` | Rotating file handler + console handler |

---

## Error Handling

| Scenario | Behavior |
|---|---|
| Missing API keys | `EnvironmentError` with clear message before any request |
| Invalid symbol / side / qty / price | `ValueError` with descriptive message, printed to console |
| Binance API error (e.g. `-2019 margin insufficient`) | `BinanceAPIError` caught, logged, printed to console |
| Network timeout / connection failure | Retried up to 3 times, then `ConnectionError` raised |

All failures print a red ✘ message to stdout and exit with code `1`.

---

## Assumptions

- **Testnet only** — the `BINANCE_BASE_URL` defaults to `https://testnet.binancefuture.com`. Change it in `.env` to switch environments.
- Quantity and price precision must satisfy Binance symbol filters (LOT_SIZE, PRICE_FILTER). The testnet is lenient, but real trading requires adjustment to `stepSize` / `tickSize`.
- Stop-limit orders use Binance Futures type `STOP` (which is a stop-limit order). Stop-market uses `STOP_MARKET`.
- `timeInForce` defaults to `GTC` for LIMIT orders.

---

## Requirements

```
requests>=2.31.0
python-dotenv>=1.0.0
```

Python 3.8+ required.
