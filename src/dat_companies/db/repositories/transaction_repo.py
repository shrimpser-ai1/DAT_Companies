"""Transaction repository for database operations."""
from datetime import date

from sqlalchemy import select, desc
from sqlalchemy.ext.asyncio import AsyncSession

from dat_companies.models import Transaction


class TransactionRepository:
    """Repository for Transaction database operations."""
    
    def __init__(self, session: AsyncSession) -> None:
        """Initialize repository with database session."""
        self.session = session
    
    async def get_by_company(
        self,
        company_id: int,
        start: date | None = None,
        end: date | None = None,
        tx_type: str | None = None,
        limit: int = 100,
    ) -> list[Transaction]:
        """Get transactions for a company."""
        stmt = (
            select(Transaction)
            .where(Transaction.company_id == company_id)
            .order_by(desc(Transaction.tx_date))
            .limit(limit)
        )
        
        if start:
            stmt = stmt.where(Transaction.tx_date >= start)
        if end:
            stmt = stmt.where(Transaction.tx_date <= end)
        if tx_type:
            stmt = stmt.where(Transaction.tx_type == tx_type)
        
        result = await self.session.execute(stmt)
        return list(result.scalars().all())
    
    async def get_by_id(self, transaction_id: int) -> Transaction | None:
        """Get transaction by ID."""
        stmt = select(Transaction).where(Transaction.id == transaction_id)
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()
    
    async def create(self, transaction: Transaction) -> Transaction:
        """Create a new transaction."""
        self.session.add(transaction)
        await self.session.commit()
        await self.session.refresh(transaction)
        return transaction
    
    async def get_totals_by_company(self, company_id: int) -> dict:
        """Get total bought/sold BTC for a company."""
        from sqlalchemy import func, case
        from decimal import Decimal
        
        stmt = select(
            func.sum(
                case((Transaction.tx_type == "buy", Transaction.btc_amount), else_=Decimal("0"))
            ).label("total_bought"),
            func.sum(
                case((Transaction.tx_type == "sell", Transaction.btc_amount), else_=Decimal("0"))
            ).label("total_sold"),
            func.sum(
                case((Transaction.tx_type == "buy", Transaction.usd_amount), else_=Decimal("0"))
            ).label("total_cost"),
            func.sum(
                case((Transaction.tx_type == "sell", Transaction.usd_amount), else_=Decimal("0"))
            ).label("total_proceeds"),
        ).where(Transaction.company_id == company_id)
        
        result = await self.session.execute(stmt)
        row = result.one()
        
        return {
            "total_bought": row.total_bought or Decimal("0"),
            "total_sold": row.total_sold or Decimal("0"),
            "total_cost": row.total_cost or Decimal("0"),
            "total_proceeds": row.total_proceeds or Decimal("0"),
        }
