"""Company repository for database operations."""
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from dat_companies.models import Company


class CompanyRepository:
    """Repository for Company database operations."""
    
    def __init__(self, session: AsyncSession) -> None:
        """Initialize repository with database session."""
        self.session = session
    
    async def get_all(self, limit: int = 100, offset: int = 0) -> list[Company]:
        """Get all companies with pagination."""
        stmt = select(Company).offset(offset).limit(limit).order_by(Company.name)
        result = await self.session.execute(stmt)
        return list(result.scalars().all())
    
    async def get_by_id(self, company_id: int) -> Company | None:
        """Get company by ID."""
        stmt = select(Company).where(Company.id == company_id)
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()
    
    async def get_by_id_with_holdings(self, company_id: int) -> Company | None:
        """Get company by ID with holdings loaded."""
        stmt = (
            select(Company)
            .where(Company.id == company_id)
            .options(selectinload(Company.holdings))
        )
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()
    
    async def get_by_ticker(self, ticker: str) -> Company | None:
        """Get company by ticker symbol."""
        stmt = select(Company).where(Company.ticker == ticker.upper())
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()
    
    async def get_by_entity_type(self, entity_type: str) -> list[Company]:
        """Get all companies of a specific entity type."""
        stmt = select(Company).where(Company.entity_type == entity_type)
        result = await self.session.execute(stmt)
        return list(result.scalars().all())
    
    async def create(self, company: Company) -> Company:
        """Create a new company."""
        self.session.add(company)
        await self.session.commit()
        await self.session.refresh(company)
        return company
    
    async def update(self, company: Company) -> Company:
        """Update an existing company."""
        await self.session.commit()
        await self.session.refresh(company)
        return company
    
    async def delete(self, company_id: int) -> bool:
        """Delete a company by ID."""
        company = await self.get_by_id(company_id)
        if company:
            await self.session.delete(company)
            await self.session.commit()
            return True
        return False
    
    async def count(self) -> int:
        """Get total count of companies."""
        from sqlalchemy import func
        stmt = select(func.count()).select_from(Company)
        result = await self.session.execute(stmt)
        return result.scalar_one()
    
    async def count_by_entity_type(self, entity_type: str) -> int:
        """Get count of companies by entity type."""
        from sqlalchemy import func
        stmt = select(func.count()).select_from(Company).where(Company.entity_type == entity_type)
        result = await self.session.execute(stmt)
        return result.scalar_one()
