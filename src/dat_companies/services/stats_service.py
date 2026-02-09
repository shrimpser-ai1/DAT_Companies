"""Statistics service."""
from datetime import datetime
from decimal import Decimal

from sqlalchemy import select, desc, func
from sqlalchemy.ext.asyncio import AsyncSession

from dat_companies.models import Company, Holding, BTCPrice
from dat_companies.schemas import SummaryStats, TopHolder, CountryStats, EntityTypeStats


class StatsService:
    """Service for statistics calculations."""
    
    def __init__(self, session: AsyncSession) -> None:
        """Initialize with database session."""
        self.session = session
    
    async def get_current_btc_price(self) -> Decimal:
        """Get the current BTC price."""
        stmt = select(BTCPrice).order_by(desc(BTCPrice.timestamp)).limit(1)
        result = await self.session.execute(stmt)
        price = result.scalar_one_or_none()
        
        if price:
            return price.price_usd
        
        return Decimal("100000")
    
    async def get_summary(self) -> SummaryStats:
        """Get global BTC treasury statistics."""
        btc_price = await self.get_current_btc_price()
        
        # Get latest holdings per company
        subq = (
            select(
                Holding.company_id,
                func.max(Holding.timestamp).label("max_ts")
            )
            .group_by(Holding.company_id)
            .subquery()
        )
        
        stmt = (
            select(
                func.sum(Holding.btc_amount).label("total_btc"),
                func.count(Holding.company_id.distinct()).label("total_companies"),
            )
            .join(
                subq,
                (Holding.company_id == subq.c.company_id) &
                (Holding.timestamp == subq.c.max_ts)
            )
        )
        
        result = await self.session.execute(stmt)
        row = result.one()
        
        total_btc = row.total_btc or Decimal("0")
        
        # Count by entity type
        companies_count = await self._count_by_type("public_company")
        companies_count += await self._count_by_type("private_company")
        governments_count = await self._count_by_type("government")
        etf_count = await self._count_by_type("etf")
        
        return SummaryStats(
            total_btc_tracked=total_btc,
            total_usd_value=total_btc * btc_price,
            companies_count=companies_count,
            governments_count=governments_count,
            etf_count=etf_count,
            btc_price=btc_price,
            last_updated=datetime.utcnow(),
        )
    
    async def _count_by_type(self, entity_type: str) -> int:
        """Count companies by entity type."""
        stmt = select(func.count()).select_from(Company).where(Company.entity_type == entity_type)
        result = await self.session.execute(stmt)
        return result.scalar_one()
    
    async def get_top_holders(self, limit: int = 10) -> list[TopHolder]:
        """Get top N BTC holders."""
        btc_price = await self.get_current_btc_price()
        
        # Get latest holdings per company
        subq = (
            select(
                Holding.company_id,
                func.max(Holding.timestamp).label("max_ts")
            )
            .group_by(Holding.company_id)
            .subquery()
        )
        
        stmt = (
            select(Company, Holding.btc_amount)
            .join(Holding, Company.id == Holding.company_id)
            .join(
                subq,
                (Holding.company_id == subq.c.company_id) &
                (Holding.timestamp == subq.c.max_ts)
            )
            .order_by(desc(Holding.btc_amount))
            .limit(limit)
        )
        
        result = await self.session.execute(stmt)
        rows = result.all()
        
        # Calculate total for percentages
        total_btc = sum(row.btc_amount for row in rows) if rows else Decimal("1")
        
        return [
            TopHolder(
                rank=i + 1,
                company_id=row.Company.id,
                name=row.Company.name,
                ticker=row.Company.ticker,
                entity_type=row.Company.entity_type,
                country=row.Company.country,
                btc_amount=row.btc_amount,
                usd_value=row.btc_amount * btc_price,
                percent_of_total=float(row.btc_amount / total_btc * 100),
            )
            for i, row in enumerate(rows)
        ]
    
    async def get_by_country(self) -> list[CountryStats]:
        """Get holdings grouped by country."""
        btc_price = await self.get_current_btc_price()
        
        subq = (
            select(
                Holding.company_id,
                func.max(Holding.timestamp).label("max_ts")
            )
            .group_by(Holding.company_id)
            .subquery()
        )
        
        stmt = (
            select(
                Company.country,
                func.sum(Holding.btc_amount).label("total_btc"),
                func.count(Company.id.distinct()).label("entity_count"),
            )
            .join(Holding, Company.id == Holding.company_id)
            .join(
                subq,
                (Holding.company_id == subq.c.company_id) &
                (Holding.timestamp == subq.c.max_ts)
            )
            .group_by(Company.country)
            .order_by(desc("total_btc"))
        )
        
        result = await self.session.execute(stmt)
        rows = result.all()
        
        total_btc = sum(row.total_btc for row in rows) if rows else Decimal("1")
        
        return [
            CountryStats(
                country=row.country,
                total_btc=row.total_btc,
                total_usd=row.total_btc * btc_price,
                entity_count=row.entity_count,
                percent_of_total=float(row.total_btc / total_btc * 100),
            )
            for row in rows
        ]
    
    async def get_by_entity_type(self) -> list[EntityTypeStats]:
        """Get holdings grouped by entity type."""
        btc_price = await self.get_current_btc_price()
        
        subq = (
            select(
                Holding.company_id,
                func.max(Holding.timestamp).label("max_ts")
            )
            .group_by(Holding.company_id)
            .subquery()
        )
        
        stmt = (
            select(
                Company.entity_type,
                func.sum(Holding.btc_amount).label("total_btc"),
                func.count(Company.id.distinct()).label("entity_count"),
            )
            .join(Holding, Company.id == Holding.company_id)
            .join(
                subq,
                (Holding.company_id == subq.c.company_id) &
                (Holding.timestamp == subq.c.max_ts)
            )
            .group_by(Company.entity_type)
            .order_by(desc("total_btc"))
        )
        
        result = await self.session.execute(stmt)
        rows = result.all()
        
        total_btc = sum(row.total_btc for row in rows) if rows else Decimal("1")
        
        return [
            EntityTypeStats(
                entity_type=row.entity_type,
                total_btc=row.total_btc,
                total_usd=row.total_btc * btc_price,
                entity_count=row.entity_count,
                percent_of_total=float(row.total_btc / total_btc * 100),
            )
            for row in rows
        ]
