#!/usr/bin/env python3
"""
cli.py – Command-line interface for the Binance Futures Testnet trading bot.

Usage examples
--------------
# Place a MARKET BUY for 0.01 BTC
python cli.py order --symbol BTCUSDT --side BUY --type MARKET --quantity 0.01

# Place a LIMIT SELL for 0.01 BTC at 70000 USDT
python cli.py order --symbol BTCUSDT --side SELL --type LIMIT --quantity 0.01 --price 70000

# Place a STOP_MARKET order
python cli.py order --symbol BTCUSDT --side SELL --type STOP_MARKET --quantity 0.01 --price 60000

# List open orders
python cli.py orders --symbol BTCUSDT

# Cancel an order
python cli.py cancel --symbol BTCUSDT --order-id 123456789
"""

from __future__ import annotations

import argparse
import os
import sys

from bot.client import BinanceFuturesClient
from bot.logging_config import setup_logging, get_logger
from bot.orders import place_order, cancel_order, list_open_orders

# ── Bootstrap logging before anything else ──────────────────────────────────
setup_logging()
logger = get_logger("cli")

_BOLD = "\033[1m"
_CYAN = "\033[96m"
_RESET = "\033[0m"

BANNER = f"""
{_BOLD}{_CYAN}╔══════════════════════════════════════════════╗
║   Binance Futures Testnet  –  Trading Bot    ║
║   USDT-M Perpetuals                          ║
╚══════════════════════════════════════════════╝{_RESET}
"""


# ── Credential helpers ────────────────────────────────────────────────────────

def _get_credentials(args: argparse.Namespace) -> tuple[str, str]:
    """
    Resolve API key and secret from CLI flags or environment variables.
    Priority: CLI flags > environment variables.
    """
    api_key = getattr(args, "api_key", None) or os.environ.get("BINANCE_API_KEY", "")
    api_secret = getattr(args, "api_secret", None) or os.environ.get("BINANCE_API_SECRET", "")

    if not api_key or not api_secret:
        print(
            "\n\033[91m✗ API credentials not found.\033[0m\n"
            "  Supply them via:\n"
            "    --api-key / --api-secret flags, OR\n"
            "    BINANCE_API_KEY / BINANCE_API_SECRET environment variables.\n"
        )
        sys.exit(1)

    return api_key, api_secret


# ── Sub-command handlers ───────────────────────────────────────────────────────

def cmd_order(args: argparse.Namespace) -> None:
    logger.info(
        "CLI 'order' command: symbol=%s side=%s type=%s qty=%s price=%s",
        args.symbol, args.side, args.type, args.quantity, args.price,
    )
    api_key, api_secret = _get_credentials(args)
    client = BinanceFuturesClient(api_key, api_secret)

    result = place_order(
        client=client,
        symbol=args.symbol,
        side=args.side,
        order_type=args.type,
        quantity=args.quantity,
        price=args.price,
    )
    sys.exit(0 if result["success"] else 1)


def cmd_orders(args: argparse.Namespace) -> None:
    logger.info("CLI 'orders' command: symbol=%s", args.symbol)
    api_key, api_secret = _get_credentials(args)
    client = BinanceFuturesClient(api_key, api_secret)
    list_open_orders(client, symbol=args.symbol)


def cmd_cancel(args: argparse.Namespace) -> None:
    logger.info("CLI 'cancel' command: symbol=%s orderId=%s", args.symbol, args.order_id)
    api_key, api_secret = _get_credentials(args)
    client = BinanceFuturesClient(api_key, api_secret)
    result = cancel_order(client, symbol=args.symbol, order_id=args.order_id)
    sys.exit(0 if result["success"] else 1)


# ── Parser construction ────────────────────────────────────────────────────────

def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="trading_bot",
        description="Binance Futures Testnet trading bot (USDT-M)",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__,
    )

    # Global credential flags (alternative to env vars)
    parser.add_argument("--api-key", metavar="KEY", help="Binance API key (or set BINANCE_API_KEY)")
    parser.add_argument("--api-secret", metavar="SECRET", help="Binance API secret (or set BINANCE_API_SECRET)")
    parser.add_argument("--log-level", default="INFO", choices=["DEBUG", "INFO", "WARNING", "ERROR"],
                        help="Console log verbosity (default: INFO)")

    subparsers = parser.add_subparsers(title="commands", dest="command")
    subparsers.required = True

    # ── place order ──────────────────────────────────────────────────────────
    order_p = subparsers.add_parser(
        "order",
        help="Place a new order",
        description="Place a MARKET, LIMIT, or STOP_MARKET order on Binance Futures Testnet.",
    )
    order_p.add_argument("--symbol", required=True, metavar="SYMBOL",
                         help="Trading pair, e.g. BTCUSDT")
    order_p.add_argument("--side", required=True, choices=["BUY", "SELL"],
                         help="Order side: BUY or SELL")
    order_p.add_argument("--type", required=True, dest="type",
                         choices=["MARKET", "LIMIT", "STOP_MARKET"],
                         help="Order type")
    order_p.add_argument("--quantity", required=True, metavar="QTY",
                         help="Order quantity (in base asset, e.g. 0.01)")
    order_p.add_argument("--price", metavar="PRICE", default=None,
                         help="Limit price (required for LIMIT); stop price for STOP_MARKET")
    order_p.set_defaults(func=cmd_order)

    # ── list open orders ─────────────────────────────────────────────────────
    orders_p = subparsers.add_parser("orders", help="List open orders")
    orders_p.add_argument("--symbol", metavar="SYMBOL", default=None,
                           help="Filter by symbol (optional)")
    orders_p.set_defaults(func=cmd_orders)

    # ── cancel order ─────────────────────────────────────────────────────────
    cancel_p = subparsers.add_parser("cancel", help="Cancel an open order")
    cancel_p.add_argument("--symbol", required=True, metavar="SYMBOL",
                           help="Trading pair, e.g. BTCUSDT")
    cancel_p.add_argument("--order-id", required=True, type=int, dest="order_id",
                           help="Numeric order ID to cancel")
    cancel_p.set_defaults(func=cmd_cancel)

    return parser


# ── Entry point ───────────────────────────────────────────────────────────────

def main() -> None:
    print(BANNER)
    parser = build_parser()
    args = parser.parse_args()

    # Re-apply log level if user overrode it
    setup_logging(level=args.log_level)

    logger.debug("Parsed arguments: %s", vars(args))
    args.func(args)


if __name__ == "__main__":
    main()
