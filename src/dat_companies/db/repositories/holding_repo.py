"""Holding repository for database operations."""
from datetime import datetime

from sqlalchemy import select, desc
from sqlalchemy.ext.asyncio import AsyncSession

from dat_companies.models import Holding


class HoldingRepository:
    """Repository for Holding database operations."""
    
    def __init__(self, session: AsyncSession) -> None:
        """Initialize repository with database session."""
        self.session = session
    
    async def get_by_company(
        self,
        company_id: int,
        start: datetime | None = None,
        end: datetime | None = None,
        limit: int = 100,
    ) -> list[Holding]:
        """Get holdings history for a company."""
        stmt = (
            select(Holding)
            .where(Holding.company_id == company_id)
            .order_by(desc(Holding.timestamp))
            .limit(limit)
        )
        
        if start:
            stmt = stmt.where(Holding.timestamp >= start)
        if end:
            stmt = stmt.where(Holding.timestamp <= end)
        
        result = await self.session.execute(stmt)
        return list(result.scalars().all())
    
    async def get_latest(self, company_id: int) -> Holding | None:
        """Get the latest holding for a company."""
        stmt = (
            select(Holding)
            .where(Holding.company_id == company_id)
            .order_by(desc(Holding.timestamp))
            .limit(1)
        )
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()
    
    async def get_all_latest(self) -> list[Holding]:
        """Get the latest holding for each company."""
        from sqlalchemy import func
        
        # Subquery to get max timestamp per company
        subq = (
            select(
                Holding.company_id,
                func.max(Holding.timestamp).label("max_ts")
            )
            .group_by(Holding.company_id)
            .subquery()
        )
        
        # Main query joining with subquery
        stmt = (
            select(Holding)
            .join(
                subq,
                (Holding.company_id == subq.c.company_id) & 
                (Holding.timestamp == subq.c.max_ts)
            )
        )
        
        result = await self.session.execute(stmt)
        return list(result.scalars().all())
    
    async def create(self, holding: Holding) -> Holding:
        """Create a new holding record."""
        self.session.add(holding)
        await self.session.commit()
        await self.session.refresh(holding)
        return holding
    
    async def get_by_id(self, holding_id: int) -> Holding | None:
        """Get holding by ID."""
        stmt = select(Holding).where(Holding.id == holding_id)
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()
