"""DataSource model - tracking external data sources."""
from datetime import datetime
from typing import Any

from sqlalchemy import Boolean, DateTime, Integer, String
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from dat_companies.models.base import Base


class DataSource(Base):
    """External data source configuration and tracking."""
    
    __tablename__ = "data_sources"
    
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(100), unique=True, nullable=False)
    base_url: Mapped[str | None] = mapped_column(String(255))
    api_key_required: Mapped[bool] = mapped_column(Boolean, default=False, server_default="false")
    rate_limit_per_min: Mapped[int | None] = mapped_column(Integer)
    last_successful_fetch: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    error_count: Mapped[int] = mapped_column(Integer, default=0, server_default="0")
    metadata_: Mapped[dict[str, Any]] = mapped_column(
        "metadata", JSONB, default=dict, server_default="{}"
    )
    
    def __repr__(self) -> str:
        return f"<DataSource(name='{self.name}')>"
