"""Company-related Pydantic schemas."""
from datetime import datetime
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


EntityType = Literal["public_company", "private_company", "government", "etf", "other"]


class CompanyCreate(BaseModel):
    """Schema for creating a new company."""
    
    name: str = Field(..., max_length=255)
    ticker: str | None = Field(None, max_length=20)
    entity_type: EntityType
    cik: str | None = Field(None, max_length=20)
    country: str = Field(..., min_length=3, max_length=3)
    website: str | None = Field(None, max_length=255)
    ir_url: str | None = Field(None, max_length=255)
    metadata: dict | None = None


class CurrentHoldings(BaseModel):
    """Current holdings snapshot."""
    
    btc_amount: Decimal
    usd_value: Decimal
    as_of: datetime


class CompanyResponse(BaseModel):
    """Schema for company response."""
    
    model_config = ConfigDict(from_attributes=True)
    
    id: int
    name: str
    ticker: str | None
    entity_type: EntityType
    cik: str | None
    country: str
    website: str | None
    ir_url: str | None
    created_at: datetime
    updated_at: datetime


class CompanyWithHoldings(CompanyResponse):
    """Company with current holdings data."""
    
    current_holdings: CurrentHoldings | None = None
    avg_cost_basis: Decimal | None = None
    unrealized_pnl: Decimal | None = None
    unrealized_pnl_percent: float | None = None


class CompanyPnL(BaseModel):
    """Company P/L analysis."""
    
    company_id: int
    company_name: str
    ticker: str | None
    current_btc_holdings: Decimal
    holdings_as_of: datetime
    total_cost_basis: Decimal
    avg_cost_per_btc: Decimal
    current_btc_price: Decimal
    current_value: Decimal
    unrealized_pnl: Decimal
    unrealized_pnl_percent: float
    realized_pnl: Decimal = Decimal("0")
    total_btc_bought: Decimal = Decimal("0")
    total_btc_sold: Decimal = Decimal("0")
