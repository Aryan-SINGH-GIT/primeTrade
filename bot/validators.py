"""
validators.py
Input validation helpers for order parameters.
All functions raise ValueError with a descriptive message on invalid input.
"""

from __future__ import annotations

from decimal import Decimal, InvalidOperation
from typing import Optional

VALID_SIDES = ("BUY", "SELL")
VALID_ORDER_TYPES = ("MARKET", "LIMIT", "STOP_MARKET", "STOP_LIMIT")


def validate_symbol(symbol: str) -> str:
    """Return upper-cased symbol or raise ValueError."""
    symbol = symbol.strip().upper()
    if not symbol or not symbol.isalnum():
        raise ValueError(
            f"Invalid symbol '{symbol}'. Must be alphanumeric, e.g. BTCUSDT."
        )
    return symbol


def validate_side(side: str) -> str:
    """Return upper-cased side or raise ValueError."""
    side = side.strip().upper()
    if side not in VALID_SIDES:
        raise ValueError(
            f"Invalid side '{side}'. Must be one of: {', '.join(VALID_SIDES)}."
        )
    return side


def validate_order_type(order_type: str) -> str:
    """Return upper-cased order type or raise ValueError."""
    order_type = order_type.strip().upper()
    if order_type not in VALID_ORDER_TYPES:
        raise ValueError(
            f"Invalid order type '{order_type}'. "
            f"Must be one of: {', '.join(VALID_ORDER_TYPES)}."
        )
    return order_type


def validate_quantity(quantity: str | float) -> str:
    """Validate quantity is a positive decimal; return as string."""
    try:
        qty = Decimal(str(quantity))
    except InvalidOperation:
        raise ValueError(f"Invalid quantity '{quantity}'. Must be a positive number.")
    if qty <= 0:
        raise ValueError(f"Quantity must be > 0, got {quantity}.")
    return str(qty)


def validate_price(price: Optional[str | float], order_type: str) -> Optional[str]:
    """
    Validate price for order types that require it.
    Returns the price as a string, or None for MARKET orders.
    """
    order_type = order_type.strip().upper()
    requires_price = order_type in ("LIMIT", "STOP_LIMIT")

    if price is None:
        if requires_price:
            raise ValueError(
                f"A price is required for {order_type} orders."
            )
        return None

    try:
        p = Decimal(str(price))
    except InvalidOperation:
        raise ValueError(f"Invalid price '{price}'. Must be a positive number.")
    if p <= 0:
        raise ValueError(f"Price must be > 0, got {price}.")
    return str(p)


def validate_stop_price(
    stop_price: Optional[str | float], order_type: str
) -> Optional[str]:
    """Validate stop_price for STOP_MARKET / STOP_LIMIT orders."""
    order_type = order_type.strip().upper()
    requires_stop = order_type in ("STOP_MARKET", "STOP_LIMIT")

    if stop_price is None:
        if requires_stop:
            raise ValueError(
                f"A stop price is required for {order_type} orders."
            )
        return None

    try:
        sp = Decimal(str(stop_price))
    except InvalidOperation:
        raise ValueError(
            f"Invalid stop_price '{stop_price}'. Must be a positive number."
        )
    if sp <= 0:
        raise ValueError(f"Stop price must be > 0, got {stop_price}.")
    return str(sp)
