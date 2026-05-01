"""
orders.py
Business logic layer for order placement and result formatting.
Sits between the CLI and the raw BinanceFuturesClient.
"""

from __future__ import annotations

from typing import Any, Dict, Optional

from bot.client import BinanceFuturesClient, BinanceAPIError
from bot.logging_config import get_logger
from bot import validators

logger = get_logger("trading_bot.orders")


class OrderResult:
    """Lightweight value object wrapping a raw Binance order response."""

    def __init__(self, raw: Dict[str, Any]) -> None:
        self.raw = raw
        self.order_id: int = raw.get("orderId", 0)
        self.client_order_id: str = raw.get("clientOrderId", "")
        self.symbol: str = raw.get("symbol", "")
        self.side: str = raw.get("side", "")
        self.order_type: str = raw.get("type", "")
        self.status: str = raw.get("status", "")
        self.price: str = raw.get("price", "0")
        self.avg_price: str = raw.get("avgPrice", "0")
        self.orig_qty: str = raw.get("origQty", "0")
        self.executed_qty: str = raw.get("executedQty", "0")
        self.time_in_force: str = raw.get("timeInForce", "")
        self.transact_time: int = raw.get("updateTime", 0)

    def summary(self) -> str:
        lines = [
            "=" * 52,
            "  ORDER RESPONSE",
            "=" * 52,
            f"  Order ID       : {self.order_id}",
            f"  Client ID      : {self.client_order_id}",
            f"  Symbol         : {self.symbol}",
            f"  Side           : {self.side}",
            f"  Type           : {self.order_type}",
            f"  Status         : {self.status}",
            f"  Orig Qty       : {self.orig_qty}",
            f"  Executed Qty   : {self.executed_qty}",
            f"  Avg Price      : {self.avg_price}",
            f"  Limit Price    : {self.price}",
            "=" * 52,
        ]
        return "\n".join(lines)


class OrderManager:
    """
    High-level order operations.
    Validates input, delegates to the API client, and returns OrderResult objects.
    """

    def __init__(self, client: Optional[BinanceFuturesClient] = None) -> None:
        self._client = client or BinanceFuturesClient()

    # ── public methods ─────────────────────────────────────────────────────────

    def place_market_order(
        self,
        symbol: str,
        side: str,
        quantity: str,
    ) -> OrderResult:
        """Place a MARKET order."""
        symbol = validators.validate_symbol(symbol)
        side = validators.validate_side(side)
        quantity = validators.validate_quantity(quantity)

        logger.info(
            "Placing MARKET order | symbol=%s side=%s qty=%s",
            symbol, side, quantity,
        )

        params = {
            "symbol": symbol,
            "side": side,
            "type": "MARKET",
            "quantity": quantity,
        }
        return self._execute(params)

    def place_limit_order(
        self,
        symbol: str,
        side: str,
        quantity: str,
        price: str,
        time_in_force: str = "GTC",
    ) -> OrderResult:
        """Place a LIMIT order."""
        symbol = validators.validate_symbol(symbol)
        side = validators.validate_side(side)
        quantity = validators.validate_quantity(quantity)
        price = validators.validate_price(price, "LIMIT")

        logger.info(
            "Placing LIMIT order | symbol=%s side=%s qty=%s price=%s tif=%s",
            symbol, side, quantity, price, time_in_force,
        )

        params = {
            "symbol": symbol,
            "side": side,
            "type": "LIMIT",
            "quantity": quantity,
            "price": price,
            "timeInForce": time_in_force,
        }
        return self._execute(params)

    def place_stop_limit_order(
        self,
        symbol: str,
        side: str,
        quantity: str,
        price: str,
        stop_price: str,
        time_in_force: str = "GTC",
    ) -> OrderResult:
        """Place a STOP_LIMIT (bonus) order."""
        symbol = validators.validate_symbol(symbol)
        side = validators.validate_side(side)
        quantity = validators.validate_quantity(quantity)
        price = validators.validate_price(price, "STOP_LIMIT")
        stop_price = validators.validate_stop_price(stop_price, "STOP_LIMIT")

        logger.info(
            "Placing STOP_LIMIT order | symbol=%s side=%s qty=%s "
            "price=%s stop_price=%s tif=%s",
            symbol, side, quantity, price, stop_price, time_in_force,
        )

        params = {
            "symbol": symbol,
            "side": side,
            "type": "STOP",          # Binance Futures uses "STOP" for stop-limit
            "quantity": quantity,
            "price": price,
            "stopPrice": stop_price,
            "timeInForce": time_in_force,
        }
        return self._execute(params)

    def place_stop_market_order(
        self,
        symbol: str,
        side: str,
        quantity: str,
        stop_price: str,
    ) -> OrderResult:
        """Place a STOP_MARKET order."""
        symbol = validators.validate_symbol(symbol)
        side = validators.validate_side(side)
        quantity = validators.validate_quantity(quantity)
        stop_price = validators.validate_stop_price(stop_price, "STOP_MARKET")

        logger.info(
            "Placing STOP_MARKET order | symbol=%s side=%s qty=%s stop_price=%s",
            symbol, side, quantity, stop_price,
        )

        params = {
            "symbol": symbol,
            "side": side,
            "type": "STOP_MARKET",
            "quantity": quantity,
            "stopPrice": stop_price,
        }
        return self._execute(params)

    # ── private ────────────────────────────────────────────────────────────────

    def _execute(self, params: Dict[str, Any]) -> OrderResult:
        try:
            raw = self._client.place_order(**params)
            result = OrderResult(raw)
            logger.info(
                "Order placed successfully | orderId=%s status=%s",
                result.order_id,
                result.status,
            )
            return result
        except BinanceAPIError as exc:
            logger.error("Binance API error | code=%s msg=%s", exc.code, exc.message)
            raise
        except ConnectionError as exc:
            logger.error("Network error placing order: %s", exc)
            raise
        except Exception as exc:
            logger.exception("Unexpected error placing order: %s", exc)
            raise
