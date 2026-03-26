"""
High-level order placement logic.

This layer sits between the CLI and the raw BinanceFuturesClient.
It is responsible for:
  - Calling validators before touching the client
  - Formatting and printing human-readable summaries
  - Returning structured result dicts that the CLI can use
"""

from __future__ import annotations

from typing import Any, Dict, Optional

from bot.client import BinanceFuturesClient, BinanceAPIError, NetworkError
from bot.validators import validate_all, ValidationError
from bot.logging_config import get_logger

logger = get_logger("orders")

# ANSI colours (gracefully degrade on terminals that don't support them)
_GREEN = "\033[92m"
_RED = "\033[91m"
_CYAN = "\033[96m"
_YELLOW = "\033[93m"
_BOLD = "\033[1m"
_RESET = "\033[0m"


def _print_summary(params: dict) -> None:
    print(f"\n{_BOLD}{_CYAN}── Order Request Summary ──────────────────────────{_RESET}")
    print(f"  Symbol     : {params['symbol']}")
    print(f"  Side       : {params['side']}")
    print(f"  Order Type : {params['order_type']}")
    print(f"  Quantity   : {params['quantity']}")
    if params.get("price"):
        print(f"  Price      : {params['price']}")
    print(f"{_CYAN}────────────────────────────────────────────────────{_RESET}\n")


def _print_response(response: Dict[str, Any]) -> None:
    print(f"{_BOLD}{_GREEN}── Order Response ──────────────────────────────────{_RESET}")
    print(f"  Order ID      : {response.get('orderId', 'N/A')}")
    print(f"  Client Ord ID : {response.get('clientOrderId', 'N/A')}")
    print(f"  Symbol        : {response.get('symbol', 'N/A')}")
    print(f"  Status        : {response.get('status', 'N/A')}")
    print(f"  Side          : {response.get('side', 'N/A')}")
    print(f"  Type          : {response.get('type', 'N/A')}")
    print(f"  Orig Qty      : {response.get('origQty', 'N/A')}")
    print(f"  Executed Qty  : {response.get('executedQty', 'N/A')}")
    avg_price = response.get("avgPrice") or response.get("price") or "N/A"
    print(f"  Avg Price     : {avg_price}")
    print(f"{_GREEN}────────────────────────────────────────────────────{_RESET}\n")


def place_order(
    client: BinanceFuturesClient,
    symbol: str,
    side: str,
    order_type: str,
    quantity: str,
    price: Optional[str] = None,
) -> Dict[str, Any]:
    """
    Validate inputs, place the order, print results, and return a result dict.

    Returns
    -------
    dict with keys: success (bool), params (dict), response (dict|None), error (str|None)
    """
    # --- Validation ---
    try:
        params = validate_all(symbol, side, order_type, quantity, price)
    except ValidationError as exc:
        logger.error("Validation failed: %s", exc)
        print(f"\n{_RED}✗ Validation Error:{_RESET} {exc}\n")
        return {"success": False, "params": None, "response": None, "error": str(exc)}

    _print_summary(params)

    # --- API call ---
    try:
        response = client.place_order(
            symbol=params["symbol"],
            side=params["side"],
            order_type=params["order_type"],
            quantity=params["quantity"],
            price=params["price"],
        )
    except BinanceAPIError as exc:
        logger.error("Binance API error while placing order: %s", exc)
        print(f"{_RED}✗ Binance API Error [{exc.code}]:{_RESET} {exc.message}\n")
        return {"success": False, "params": params, "response": None, "error": str(exc)}
    except NetworkError as exc:
        logger.error("Network error while placing order: %s", exc)
        print(f"{_RED}✗ Network Error:{_RESET} {exc}\n")
        return {"success": False, "params": params, "response": None, "error": str(exc)}
    except Exception as exc:  # noqa: BLE001
        logger.exception("Unexpected error while placing order")
        print(f"{_RED}✗ Unexpected Error:{_RESET} {exc}\n")
        return {"success": False, "params": params, "response": None, "error": str(exc)}

    _print_response(response)
    print(f"{_BOLD}{_GREEN}✓ Order placed successfully!{_RESET}\n")
    logger.info("Order placed successfully: orderId=%s", response.get("orderId"))

    return {"success": True, "params": params, "response": response, "error": None}


def cancel_order(
    client: BinanceFuturesClient,
    symbol: str,
    order_id: int,
) -> Dict[str, Any]:
    """Cancel an open order and print the result."""
    try:
        response = client.cancel_order(symbol=symbol.upper(), order_id=order_id)
        print(f"\n{_GREEN}✓ Order {order_id} cancelled successfully.{_RESET}")
        print(f"  Status: {response.get('status', 'N/A')}\n")
        logger.info("Order cancelled: orderId=%s status=%s", order_id, response.get("status"))
        return {"success": True, "response": response, "error": None}
    except BinanceAPIError as exc:
        logger.error("Failed to cancel order %s: %s", order_id, exc)
        print(f"\n{_RED}✗ Failed to cancel order [{exc.code}]:{_RESET} {exc.message}\n")
        return {"success": False, "response": None, "error": str(exc)}
    except NetworkError as exc:
        logger.error("Network error cancelling order %s: %s", order_id, exc)
        print(f"\n{_RED}✗ Network Error:{_RESET} {exc}\n")
        return {"success": False, "response": None, "error": str(exc)}


def list_open_orders(
    client: BinanceFuturesClient,
    symbol: Optional[str] = None,
) -> None:
    """Fetch and print all open orders."""
    try:
        orders = client.get_open_orders(symbol=symbol.upper() if symbol else None)
        if not orders:
            print(f"\n{_YELLOW}No open orders found.{_RESET}\n")
            return
        print(f"\n{_BOLD}{_CYAN}── Open Orders ─────────────────────────────────────{_RESET}")
        for o in orders:
            print(
                f"  [{o['orderId']}] {o['symbol']} {o['side']} {o['type']} "
                f"qty={o['origQty']} price={o.get('price', 'N/A')} status={o['status']}"
            )
        print(f"{_CYAN}────────────────────────────────────────────────────{_RESET}\n")
    except (BinanceAPIError, NetworkError) as exc:
        logger.error("Failed to list open orders: %s", exc)
        print(f"\n{_RED}✗ Error fetching open orders:{_RESET} {exc}\n")
