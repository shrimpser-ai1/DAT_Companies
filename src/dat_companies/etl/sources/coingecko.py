"""CoinGecko API client."""
import time
from decimal import Decimal
from typing import Any

import httpx
import structlog

from dat_companies.config import get_settings

logger = structlog.get_logger()
settings = get_settings()


class CoinGeckoClient:
    """Client for CoinGecko API."""
    
    BASE_URL = "https://api.coingecko.com/api/v3"
    
    def __init__(self) -> None:
        """Initialize client."""
        self.api_key = settings.coingecko_api_key
        self._last_request_time = 0.0
        self._min_interval = 60.0 / settings.coingecko_rate_limit  # seconds between requests
    
    def _rate_limit(self) -> None:
        """Enforce rate limiting."""
        elapsed = time.time() - self._last_request_time
        if elapsed < self._min_interval:
            time.sleep(self._min_interval - elapsed)
        self._last_request_time = time.time()
    
    def _get_headers(self) -> dict[str, str]:
        """Get request headers."""
        headers = {
            "Accept": "application/json",
        }
        if self.api_key:
            headers["x-cg-demo-api-key"] = self.api_key
        return headers
    
    def _request(self, endpoint: str, params: dict | None = None) -> dict[str, Any]:
        """Make API request."""
        self._rate_limit()
        
        url = f"{self.BASE_URL}{endpoint}"
        
        with httpx.Client(timeout=30.0) as client:
            response = client.get(url, headers=self._get_headers(), params=params)
            response.raise_for_status()
            return response.json()
    
    def get_current_price(self) -> dict[str, Decimal]:
        """Get current BTC price."""
        logger.info("Fetching current BTC price from CoinGecko")
        
        data = self._request(
            "/simple/price",
            params={
                "ids": "bitcoin",
                "vs_currencies": "usd",
                "include_market_cap": "true",
                "include_24hr_vol": "true",
            },
        )
        
        btc_data = data.get("bitcoin", {})
        
        return {
            "price_usd": Decimal(str(btc_data.get("usd", 0))),
            "market_cap": Decimal(str(btc_data.get("usd_market_cap", 0))),
            "volume_24h": Decimal(str(btc_data.get("usd_24h_vol", 0))),
        }
    
    def get_price_history(
        self,
        from_timestamp: int,
        to_timestamp: int,
    ) -> list[dict]:
        """Get historical BTC prices."""
        logger.info("Fetching BTC price history", from_ts=from_timestamp, to_ts=to_timestamp)
        
        data = self._request(
            "/coins/bitcoin/market_chart/range",
            params={
                "vs_currency": "usd",
                "from": from_timestamp,
                "to": to_timestamp,
            },
        )
        
        prices = []
        for timestamp_ms, price in data.get("prices", []):
            prices.append({
                "timestamp": timestamp_ms / 1000,
                "price_usd": Decimal(str(price)),
            })
        
        return prices
