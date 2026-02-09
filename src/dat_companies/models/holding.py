"""Holding model - point-in-time BTC holdings snapshot."""
from datetime import datetime
from decimal import Decimal
from typing import TYPE_CHECKING

from sqlalchemy import Boolean, DateTime, ForeignKey, Numeric, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from dat_companies.models.base import Base

if TYPE_CHECKING:
    from dat_companies.models.company import Company


class Holding(Base):
    """Point-in-time snapshot of BTC holdings for a company."""
    
    __tablename__ = "holdings"
    
    id: Mapped[int] = mapped_column(primary_key=True)
    company_id: Mapped[int] = mapped_column(ForeignKey("companies.id"), nullable=False)
    timestamp: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    btc_amount: Mapped[Decimal] = mapped_column(Numeric(18, 8), nullable=False)
    source: Mapped[str] = mapped_column(String(100), nullable=False)
    source_url: Mapped[str | None] = mapped_column(String(500))
    verified: Mapped[bool] = mapped_column(Boolean, default=False, server_default="false")
    notes: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    
    # Relationships
    company: Mapped["Company"] = relationship(back_populates="holdings")
    
    def __repr__(self) -> str:
        return f"<Holding(company_id={self.company_id}, btc={self.btc_amount}, date={self.timestamp.date()})>"
