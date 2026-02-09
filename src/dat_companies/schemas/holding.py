"""Holding-related Pydantic schemas."""
from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field


class HoldingCreate(BaseModel):
    """Schema for creating a new holding record."""
    
    company_id: int
    timestamp: datetime
    btc_amount: Decimal = Field(..., decimal_places=8)
    source: str = Field(..., max_length=100)
    source_url: str | None = Field(None, max_length=500)
    verified: bool = False
    notes: str | None = None


class HoldingResponse(BaseModel):
    """Schema for holding response."""
    
    model_config = ConfigDict(from_attributes=True)
    
    id: int
    company_id: int
    timestamp: datetime
    btc_amount: Decimal
    source: str
    source_url: str | None
    verified: bool
    notes: str | None
    created_at: datetime


class HoldingPoint(BaseModel):
    """Single holding point in time series."""
    
    timestamp: datetime
    btc_amount: Decimal
    source: str


class HoldingsHistory(BaseModel):
    """Holdings history for a company."""
    
    company_id: int
    company_name: str
    holdings: list[HoldingPoint]
    total_records: int
