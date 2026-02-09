"""P/L Calculator service."""
from decimal import Decimal

from sqlalchemy import select, desc
from sqlalchemy.ext.asyncio import AsyncSession

from dat_companies.models import Company, Holding, Transaction, BTCPrice
from dat_companies.schemas import CompanyPnL


class PnLCalculator:
    """Service for calculating P/L for companies."""
    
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
        
        # Default price if no data
        return Decimal("100000")
    
    async def calculate(self, company_id: int) -> CompanyPnL | None:
        """Calculate P/L for a company."""
        # Get company
        stmt = select(Company).where(Company.id == company_id)
        result = await self.session.execute(stmt)
        company = result.scalar_one_or_none()
        
        if not company:
            return None
        
        # Get latest holding
        stmt = (
            select(Holding)
            .where(Holding.company_id == company_id)
            .order_by(desc(Holding.timestamp))
            .limit(1)
        )
        result = await self.session.execute(stmt)
        latest_holding = result.scalar_one_or_none()
        
        if not latest_holding:
            return None
        
        # Get transaction totals
        from sqlalchemy import func, case
        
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
        
        total_bought = row.total_bought or Decimal("0")
        total_sold = row.total_sold or Decimal("0")
        total_cost = row.total_cost or Decimal("0")
        total_proceeds = row.total_proceeds or Decimal("0")
        
        # Calculate metrics
        current_btc_price = await self.get_current_btc_price()
        current_holdings = latest_holding.btc_amount
        current_value = current_holdings * current_btc_price
        
        avg_cost_per_btc = total_cost / total_bought if total_bought > 0 else Decimal("0")
        cost_basis = current_holdings * avg_cost_per_btc
        
        unrealized_pnl = current_value - cost_basis
        unrealized_pnl_percent = float(unrealized_pnl / cost_basis * 100) if cost_basis > 0 else 0.0
        
        realized_pnl = total_proceeds - (total_sold * avg_cost_per_btc)
        
        return CompanyPnL(
            company_id=company_id,
            company_name=company.name,
            ticker=company.ticker,
            current_btc_holdings=current_holdings,
            holdings_as_of=latest_holding.timestamp,
            total_cost_basis=cost_basis,
            avg_cost_per_btc=avg_cost_per_btc,
            current_btc_price=current_btc_price,
            current_value=current_value,
            unrealized_pnl=unrealized_pnl,
            unrealized_pnl_percent=unrealized_pnl_percent,
            realized_pnl=realized_pnl,
            total_btc_bought=total_bought,
            total_btc_sold=total_sold,
        )
