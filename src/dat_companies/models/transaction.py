"""Transaction model - individual BTC purchases/sales."""
from datetime import date, datetime
from decimal import Decimal
from typing import TYPE_CHECKING

from sqlalchemy import Boolean, CheckConstraint, Date, DateTime, ForeignKey, Numeric, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from dat_companies.models.base import Base

if TYPE_CHECKING:
    from dat_companies.models.company import Company
    from dat_companies.models.filing import Filing


class Transaction(Base):
    """Individual BTC transaction (buy/sell) for a company."""
    
    __tablename__ = "transactions"
    __table_args__ = (
        CheckConstraint(
            "tx_type IN ('buy', 'sell', 'transfer_in', 'transfer_out', 'mining')",
            name="check_tx_type"
        ),
    )
    
    id: Mapped[int] = mapped_column(primary_key=True)
    company_id: Mapped[int] = mapped_column(ForeignKey("companies.id"), nullable=False)
    tx_date: Mapped[date] = mapped_column(Date, nullable=False)
    tx_type: Mapped[str] = mapped_column(String(20), nullable=False)
    btc_amount: Mapped[Decimal] = mapped_column(Numeric(18, 8), nullable=False)
    usd_amount: Mapped[Decimal | None] = mapped_column(Numeric(18, 2))
    price_per_btc: Mapped[Decimal | None] = mapped_column(Numeric(18, 2))
    filing_id: Mapped[int | None] = mapped_column(ForeignKey("filings.id"))
    source: Mapped[str] = mapped_column(String(100), nullable=False)
    verified: Mapped[bool] = mapped_column(Boolean, default=False, server_default="false")
    notes: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    
    # Relationships
    company: Mapped["Company"] = relationship(back_populates="transactions")
    filing: Mapped["Filing | None"] = relationship(back_populates="transactions")
    
    def __repr__(self) -> str:
        return f"<Transaction(company_id={self.company_id}, type={self.tx_type}, btc={self.btc_amount})>"
