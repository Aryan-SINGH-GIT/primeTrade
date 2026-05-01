"""
client.py
Low-level Binance Futures REST API client.
Handles HMAC-SHA256 request signing, error parsing, and retries.
"""

from __future__ import annotations

import hashlib
import hmac
import os
import time
import urllib.parse
from typing import Any, Dict, Optional

import requests
from dotenv import load_dotenv

from bot.logging_config import get_logger

load_dotenv()

logger = get_logger("trading_bot.client")

BASE_URL = os.getenv("BINANCE_BASE_URL", "https://testnet.binancefuture.com")
API_KEY = os.getenv("BINANCE_API_KEY", "")
API_SECRET = os.getenv("BINANCE_API_SECRET", "")

_REQUEST_TIMEOUT = 10  # seconds
_MAX_RETRIES = 3
_RETRY_DELAY = 1.0  # seconds


class BinanceAPIError(Exception):
    """Raised when the Binance API returns a non-200 response or error payload."""

    def __init__(self, code: int, message: str) -> None:
        self.code = code
        self.message = message
        super().__init__(f"Binance API error {code}: {message}")


class BinanceFuturesClient:
    """
    Thin wrapper around the Binance Futures REST API.
    Separates transport/auth concerns from business logic.
    """

    def __init__(
        self,
        api_key: str = API_KEY,
        api_secret: str = API_SECRET,
        base_url: str = BASE_URL,
    ) -> None:
        if not api_key or not api_secret:
            raise EnvironmentError(
                "BINANCE_API_KEY and BINANCE_API_SECRET must be set "
                "(in .env or environment variables)."
            )
        self._api_key = api_key
        self._api_secret = api_secret
        self._base_url = base_url.rstrip("/")
        self._session = requests.Session()
        self._session.headers.update(
            {
                "X-MBX-APIKEY": self._api_key,
                "Content-Type": "application/x-www-form-urlencoded",
            }
        )
        logger.debug("BinanceFuturesClient initialised (base_url=%s)", self._base_url)

    # ── private helpers ────────────────────────────────────────────────────────

    def _sign(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """Append timestamp + HMAC-SHA256 signature to the params dict."""
        params["timestamp"] = int(time.time() * 1000)
        query_string = urllib.parse.urlencode(params)
        signature = hmac.new(
            self._api_secret.encode("utf-8"),
            query_string.encode("utf-8"),
            hashlib.sha256,
        ).hexdigest()
        params["signature"] = signature
        return params

    def _request(
        self,
        method: str,
        endpoint: str,
        params: Optional[Dict[str, Any]] = None,
        signed: bool = False,
    ) -> Dict[str, Any]:
        """Execute an HTTP request with optional retries."""
        url = f"{self._base_url}{endpoint}"
        params = params or {}

        if signed:
            params = self._sign(params)

        logger.debug(">> %s %s  params=%s", method.upper(), endpoint, params)

        last_exc: Optional[Exception] = None
        for attempt in range(1, _MAX_RETRIES + 1):
            try:
                response = self._session.request(
                    method,
                    url,
                    params=params if method.upper() == "GET" else None,
                    data=params if method.upper() != "GET" else None,
                    timeout=_REQUEST_TIMEOUT,
                )

                logger.debug(
                    "<< %s %s  status=%s  body=%s",
                    method.upper(),
                    endpoint,
                    response.status_code,
                    response.text[:500],
                )

                # Binance returns errors as JSON even on non-200
                try:
                    data = response.json()
                except ValueError:
                    response.raise_for_status()
                    return {}

                if isinstance(data, dict) and "code" in data and data["code"] != 200:
                    raise BinanceAPIError(data["code"], data.get("msg", "Unknown error"))

                response.raise_for_status()
                return data

            except BinanceAPIError:
                raise  # never retry API-level errors (4xxx)
            except requests.exceptions.RequestException as exc:
                last_exc = exc
                logger.warning(
                    "Request attempt %d/%d failed: %s", attempt, _MAX_RETRIES, exc
                )
                if attempt < _MAX_RETRIES:
                    time.sleep(_RETRY_DELAY * attempt)

        raise ConnectionError(
            f"All {_MAX_RETRIES} attempts failed for {method.upper()} {endpoint}: "
            f"{last_exc}"
        ) from last_exc

    # ── public API surface ─────────────────────────────────────────────────────

    def get_server_time(self) -> Dict[str, Any]:
        """Ping the server to verify connectivity and return server time."""
        return self._request("GET", "/fapi/v1/time")

    def get_exchange_info(self) -> Dict[str, Any]:
        """Return exchange metadata (symbols, filters, precision rules)."""
        return self._request("GET", "/fapi/v1/exchangeInfo")

    def get_account(self) -> Dict[str, Any]:
        """Return the current account balance & position information."""
        return self._request("GET", "/fapi/v2/account", signed=True)

    def place_order(self, **kwargs: Any) -> Dict[str, Any]:
        """
        Place a new order on Binance Futures.
        `kwargs` are forwarded directly as POST parameters.
        """
        return self._request("POST", "/fapi/v1/order", params=kwargs, signed=True)

    def get_order(self, symbol: str, order_id: int) -> Dict[str, Any]:
        """Retrieve details of an existing order."""
        return self._request(
            "GET",
            "/fapi/v1/order",
            params={"symbol": symbol, "orderId": order_id},
            signed=True,
        )
