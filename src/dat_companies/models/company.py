"""Company model."""
from datetime import datetime
from typing import TYPE_CHECKING, Any

from sqlalchemy import CheckConstraint, DateTime, String, func
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from dat_companies.models.base import Base

if TYPE_CHECKING:
    from dat_companies.models.holding import Holding
    from dat_companies.models.transaction import Transaction
    from dat_companies.models.filing import Filing


class Company(Base):
    """Company entity that holds BTC."""
    
    __tablename__ = "companies"
    __table_args__ = (
        CheckConstraint(
            "entity_type IN ('public_company', 'private_company', 'government', 'etf', 'other')",
            name="check_entity_type"
        ),
    )
    
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    ticker: Mapped[str | None] = mapped_column(String(20))
    entity_type: Mapped[str] = mapped_column(String(50), nullable=False)
    cik: Mapped[str | None] = mapped_column(String(20))
    country: Mapped[str] = mapped_column(String(3), nullable=False)
    website: Mapped[str | None] = mapped_column(String(255))
    ir_url: Mapped[str | None] = mapped_column(String(255))
    metadata_: Mapped[dict[str, Any]] = mapped_column(
        "metadata", JSONB, default=dict, server_default="{}"
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )
    
    # Relationships
    holdings: Mapped[list["Holding"]] = relationship(back_populates="company")
    transactions: Mapped[list["Transaction"]] = relationship(back_populates="company")
    filings: Mapped[list["Filing"]] = relationship(back_populates="company")
    
    def __repr__(self) -> str:
        return f"<Company(id={self.id}, name='{self.name}', ticker='{self.ticker}')>"
