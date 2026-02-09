"""Bitcoin Treasuries data source client."""
from decimal import Decimal
from typing import Any

import httpx
import structlog

logger = structlog.get_logger()


class BitcoinTreasuriesClient:
    """Client for Bitcoin Treasuries data."""
    
    # Note: This is a placeholder - actual API might differ
    BASE_URL = "https://api.bitcointreasuries.net"
    
    def __init__(self) -> None:
        """Initialize client."""
        pass
    
    def _request(self, endpoint: str) -> dict[str, Any]:
        """Make API request."""
        url = f"{self.BASE_URL}{endpoint}"
        
        try:
            with httpx.Client(timeout=30.0) as client:
                response = client.get(url)
                response.raise_for_status()
                return response.json()
        except Exception as e:
            logger.warning("Bitcoin Treasuries API unavailable", error=str(e))
            return {"entities": []}
    
    def get_all_entities(self) -> list[dict]:
        """Get all entities with BTC holdings."""
        logger.info("Fetching Bitcoin Treasuries data")
        
        try:
            data = self._request("/entities")
            
            entities = []
            for entity in data.get("entities", []):
                entities.append({
                    "name": entity.get("name", "Unknown"),
                    "ticker": entity.get("ticker"),
                    "btc_amount": Decimal(str(entity.get("btc", 0))),
                    "country": entity.get("country", "USA"),
                    "entity_type": self._map_entity_type(entity.get("type", "")),
                })
            
            return entities
            
        except Exception as e:
            logger.error("Failed to fetch Bitcoin Treasuries data", error=str(e))
            return self._get_fallback_data()
    
    def _map_entity_type(self, type_str: str) -> str:
        """Map entity type to our enum."""
        mapping = {
            "public": "public_company",
            "private": "private_company",
            "government": "government",
            "etf": "etf",
        }
        return mapping.get(type_str.lower(), "other")
    
    def _get_fallback_data(self) -> list[dict]:
        """Return fallback data for major known holders."""
        return [
            {
                "name": "Strategy",
                "ticker": "MSTR",
                "btc_amount": Decimal("478740"),
                "country": "USA",
                "entity_type": "public_company",
            },
            {
                "name": "Marathon Digital Holdings",
                "ticker": "MARA",
                "btc_amount": Decimal("44893"),
                "country": "USA",
                "entity_type": "public_company",
            },
            {
                "name": "Tesla",
                "ticker": "TSLA",
                "btc_amount": Decimal("9720"),
                "country": "USA",
                "entity_type": "public_company",
            },
            {
                "name": "Block Inc",
                "ticker": "SQ",
                "btc_amount": Decimal("8027"),
                "country": "USA",
                "entity_type": "public_company",
            },
            {
                "name": "Coinbase Global",
                "ticker": "COIN",
                "btc_amount": Decimal("9480"),
                "country": "USA",
                "entity_type": "public_company",
            },
        ]
