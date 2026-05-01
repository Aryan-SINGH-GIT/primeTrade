"""
cli.py
CLI entry point for the Binance Futures Testnet Trading Bot.
Uses argparse for argument parsing with subcommands per order type.

Usage examples:
  python cli.py market --symbol BTCUSDT --side BUY --quantity 0.001
  python cli.py limit  --symbol BTCUSDT --side SELL --quantity 0.001 --price 95000
  python cli.py stop-limit --symbol BTCUSDT --side SELL --quantity 0.001 --price 94000 --stop-price 94500
  python cli.py stop-market --symbol BTCUSDT --side SELL --quantity 0.001 --stop-price 94500
"""

from __future__ import annotations

import argparse
import io
import sys

# Force UTF-8 output on Windows
if sys.stdout.encoding and sys.stdout.encoding.lower() != 'utf-8':
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8', errors='replace')

from bot.client import BinanceAPIError, BinanceFuturesClient
from bot.logging_config import get_logger
from bot.orders import OrderManager

logger = get_logger("trading_bot.cli")

# ── ANSI colours (disabled on Windows if not supported) ───────────────────────
GREEN = "\033[92m"
RED = "\033[91m"
CYAN = "\033[96m"
YELLOW = "\033[93m"
BOLD = "\033[1m"
RESET = "\033[0m"


def _print_request_summary(**kwargs: object) -> None:
    print(f"\n{BOLD}{CYAN}{'=' * 52}{RESET}")
    print(f"{BOLD}{CYAN}  ORDER REQUEST SUMMARY{RESET}")
    print(f"{BOLD}{CYAN}{'=' * 52}{RESET}")
    for k, v in kwargs.items():
        if v is not None:
            print(f"  {k:<15}: {v}")
    print(f"{BOLD}{CYAN}{'=' * 52}{RESET}\n")


def _success(result) -> None:
    print(f"\n{BOLD}{GREEN}{result.summary()}{RESET}")
    print(f"\n{BOLD}{GREEN}[OK] Order submitted successfully!{RESET}\n")


def _failure(msg: str) -> None:
    print(f"\n{BOLD}{RED}[FAILED] Order failed: {msg}{RESET}\n")


# ── subcommand handlers ────────────────────────────────────────────────────────

def cmd_market(args: argparse.Namespace, manager: OrderManager) -> int:
    _print_request_summary(
        symbol=args.symbol,
        side=args.side,
        type="MARKET",
        quantity=args.quantity,
    )
    try:
        result = manager.place_market_order(args.symbol, args.side, args.quantity)
        _success(result)
        return 0
    except (ValueError, BinanceAPIError, ConnectionError) as exc:
        _failure(str(exc))
        return 1


def cmd_limit(args: argparse.Namespace, manager: OrderManager) -> int:
    _print_request_summary(
        symbol=args.symbol,
        side=args.side,
        type="LIMIT",
        quantity=args.quantity,
        price=args.price,
        time_in_force=args.tif,
    )
    try:
        result = manager.place_limit_order(
            args.symbol, args.side, args.quantity, args.price, args.tif
        )
        _success(result)
        return 0
    except (ValueError, BinanceAPIError, ConnectionError) as exc:
        _failure(str(exc))
        return 1


def cmd_stop_limit(args: argparse.Namespace, manager: OrderManager) -> int:
    _print_request_summary(
        symbol=args.symbol,
        side=args.side,
        type="STOP_LIMIT",
        quantity=args.quantity,
        price=args.price,
        stop_price=args.stop_price,
        time_in_force=args.tif,
    )
    try:
        result = manager.place_stop_limit_order(
            args.symbol,
            args.side,
            args.quantity,
            args.price,
            args.stop_price,
            args.tif,
        )
        _success(result)
        return 0
    except (ValueError, BinanceAPIError, ConnectionError) as exc:
        _failure(str(exc))
        return 1


def cmd_stop_market(args: argparse.Namespace, manager: OrderManager) -> int:
    _print_request_summary(
        symbol=args.symbol,
        side=args.side,
        type="STOP_MARKET",
        quantity=args.quantity,
        stop_price=args.stop_price,
    )
    try:
        result = manager.place_stop_market_order(
            args.symbol, args.side, args.quantity, args.stop_price
        )
        _success(result)
        return 0
    except (ValueError, BinanceAPIError, ConnectionError) as exc:
        _failure(str(exc))
        return 1


def cmd_account(args: argparse.Namespace, manager: OrderManager) -> int:
    """Display USDT balance from the testnet account."""
    try:
        data = manager._client.get_account()
        assets = data.get("assets", [])
        print(f"\n{BOLD}{CYAN}{'=' * 52}{RESET}")
        print(f"{BOLD}{CYAN}  ACCOUNT BALANCE (USDT-M Futures){RESET}")
        print(f"{BOLD}{CYAN}{'=' * 52}{RESET}")
        for asset in assets:
            if float(asset.get('walletBalance', 0)) > 0:
                print(
                    f"  {asset['asset']:<8}: "
                    f"wallet={asset['walletBalance']}  "
                    f"available={asset['availableBalance']}"
                )
        print(f"\n{BOLD}{CYAN}{'=' * 52}{RESET}\n")
        return 0
    except Exception as exc:
        _failure(str(exc))
        return 1


# ── argument parser ────────────────────────────────────────────────────────────

def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="trading_bot",
        description=(
            "Binance Futures Testnet Trading Bot — "
            "place MARKET, LIMIT, STOP_LIMIT, and STOP_MARKET orders."
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python cli.py market       --symbol BTCUSDT --side BUY  --quantity 0.001
  python cli.py limit        --symbol BTCUSDT --side SELL --quantity 0.001 --price 95000
  python cli.py stop-limit   --symbol BTCUSDT --side SELL --quantity 0.001 --price 94000 --stop-price 94500
  python cli.py stop-market  --symbol BTCUSDT --side SELL --quantity 0.001 --stop-price 94500
  python cli.py account
        """,
    )

    sub = parser.add_subparsers(dest="command", required=True, metavar="COMMAND")

    # ── market ─────────────────────────────────────────────────────────────────
    p_market = sub.add_parser("market", help="Place a MARKET order")
    _add_common_args(p_market)

    # ── limit ──────────────────────────────────────────────────────────────────
    p_limit = sub.add_parser("limit", help="Place a LIMIT order")
    _add_common_args(p_limit)
    p_limit.add_argument(
        "--price", required=True, help="Limit price (e.g. 95000)"
    )
    p_limit.add_argument(
        "--tif",
        default="GTC",
        choices=["GTC", "IOC", "FOK"],
        help="Time-in-force (default: GTC)",
    )

    # ── stop-limit (bonus) ─────────────────────────────────────────────────────
    p_sl = sub.add_parser("stop-limit", help="Place a STOP_LIMIT order (bonus)")
    _add_common_args(p_sl)
    p_sl.add_argument("--price", required=True, help="Limit price")
    p_sl.add_argument("--stop-price", required=True, dest="stop_price",
                      help="Stop trigger price")
    p_sl.add_argument(
        "--tif",
        default="GTC",
        choices=["GTC", "IOC", "FOK"],
        help="Time-in-force (default: GTC)",
    )

    # ── stop-market (bonus) ────────────────────────────────────────────────────
    p_sm = sub.add_parser("stop-market", help="Place a STOP_MARKET order (bonus)")
    _add_common_args(p_sm)
    p_sm.add_argument("--stop-price", required=True, dest="stop_price",
                      help="Stop trigger price")

    # ── account ────────────────────────────────────────────────────────────────
    sub.add_parser("account", help="Show testnet account balances")

    return parser


def _add_common_args(p: argparse.ArgumentParser) -> None:
    p.add_argument(
        "--symbol",
        required=True,
        metavar="SYMBOL",
        help="Trading pair, e.g. BTCUSDT",
    )
    p.add_argument(
        "--side",
        required=True,
        choices=["BUY", "SELL"],
        help="Order side: BUY or SELL",
    )
    p.add_argument(
        "--quantity",
        required=True,
        metavar="QTY",
        help="Order quantity in base asset units",
    )


# ── entry point ────────────────────────────────────────────────────────────────

def main() -> None:
    # Enable ANSI on Windows
    try:
        import ctypes
        kernel32 = ctypes.windll.kernel32
        kernel32.SetConsoleMode(kernel32.GetStdHandle(-11), 7)
    except Exception:
        pass

    parser = build_parser()
    args = parser.parse_args()

    try:
        client = BinanceFuturesClient()
    except EnvironmentError as exc:
        print(f"{RED}Configuration error: {exc}{RESET}")
        sys.exit(2)

    manager = OrderManager(client)

    dispatch = {
        "market": cmd_market,
        "limit": cmd_limit,
        "stop-limit": cmd_stop_limit,
        "stop-market": cmd_stop_market,
        "account": cmd_account,
    }

    handler = dispatch.get(args.command)
    if handler is None:
        parser.print_help()
        sys.exit(1)

    sys.exit(handler(args, manager))


if __name__ == "__main__":
    main()
