"""Statistics-related Pydantic schemas."""
from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel


class SummaryStats(BaseModel):
    """Global BTC treasury statistics."""
    
    total_btc_tracked: Decimal
    total_usd_value: Decimal
    companies_count: int
    governments_count: int
    etf_count: int
    btc_price: Decimal
    last_updated: datetime


class TopHolder(BaseModel):
    """Top BTC holder entry."""
    
    rank: int
    company_id: int
    name: str
    ticker: str | None
    entity_type: str
    country: str
    btc_amount: Decimal
    usd_value: Decimal
    percent_of_total: float


class CountryStats(BaseModel):
    """BTC holdings by country."""
    
    country: str
    total_btc: Decimal
    total_usd: Decimal
    entity_count: int
    percent_of_total: float


class EntityTypeStats(BaseModel):
    """BTC holdings by entity type."""
    
    entity_type: str
    total_btc: Decimal
    total_usd: Decimal
    entity_count: int
    percent_of_total: float


class PriceResponse(BaseModel):
    """Current BTC price response."""
    
    price_usd: Decimal
    market_cap: Decimal | None
    volume_24h: Decimal | None
    timestamp: datetime
    source: str


class PriceHistoryPoint(BaseModel):
    """Historical price point."""
    
    timestamp: datetime
    price_usd: Decimal


class PriceHistory(BaseModel):
    """Historical BTC prices."""
    
    prices: list[PriceHistoryPoint]
    total_records: int
