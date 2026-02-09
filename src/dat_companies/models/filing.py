"""Filing model - SEC filings."""
from datetime import date, datetime
from typing import TYPE_CHECKING, Any

from sqlalchemy import Boolean, Date, DateTime, ForeignKey, String, Text, func
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from dat_companies.models.base import Base

if TYPE_CHECKING:
    from dat_companies.models.company import Company
    from dat_companies.models.transaction import Transaction


class Filing(Base):
    """SEC filing (10-K, 10-Q, 8-K, etc.)."""
    
    __tablename__ = "filings"
    
    id: Mapped[int] = mapped_column(primary_key=True)
    company_id: Mapped[int] = mapped_column(ForeignKey("companies.id"), nullable=False)
    filing_type: Mapped[str] = mapped_column(String(20), nullable=False)
    filing_date: Mapped[date] = mapped_column(Date, nullable=False)
    accession_number: Mapped[str | None] = mapped_column(String(50), unique=True)
    url: Mapped[str | None] = mapped_column(String(500))
    raw_content: Mapped[str | None] = mapped_column(Text)
    parsed_data: Mapped[dict[str, Any] | None] = mapped_column(JSONB)
    btc_mentioned: Mapped[bool] = mapped_column(Boolean, default=False, server_default="false")
    processing_status: Mapped[str] = mapped_column(String(20), default="pending", server_default="pending")
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    
    # Relationships
    company: Mapped["Company"] = relationship(back_populates="filings")
    transactions: Mapped[list["Transaction"]] = relationship(back_populates="filing")
    
    def __repr__(self) -> str:
        return f"<Filing(company_id={self.company_id}, type={self.filing_type}, date={self.filing_date})>"
