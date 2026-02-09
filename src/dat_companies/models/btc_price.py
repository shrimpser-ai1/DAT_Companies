"""BTC Price model - TimescaleDB hypertable."""
from datetime import datetime
from decimal import Decimal

from sqlalchemy import DateTime, Numeric, String
from sqlalchemy.orm import Mapped, mapped_column

from dat_companies.models.base import Base


class BTCPrice(Base):
    """BTC price history (TimescaleDB hypertable)."""
    
    __tablename__ = "btc_prices"
    
    timestamp: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), primary_key=True, nullable=False
    )
    price_usd: Mapped[Decimal] = mapped_column(Numeric(18, 2), nullable=False)
    market_cap: Mapped[Decimal | None] = mapped_column(Numeric(24, 2))
    volume_24h: Mapped[Decimal | None] = mapped_column(Numeric(24, 2))
    source: Mapped[str] = mapped_column(String(50), default="coingecko", server_default="coingecko")
    
    def __repr__(self) -> str:
        return f"<BTCPrice(timestamp={self.timestamp}, price=${self.price_usd})>"
