"""Company service for business logic."""
from decimal import Decimal
from datetime import datetime

from dat_companies.db.repositories import CompanyRepository, HoldingRepository
from dat_companies.models import Company
from dat_companies.schemas import CompanyWithHoldings, CurrentHoldings


class CompanyService:
    """Service for company-related business logic."""
    
    def __init__(
        self,
        company_repo: CompanyRepository,
        holding_repo: HoldingRepository,
    ) -> None:
        """Initialize service with repositories."""
        self.company_repo = company_repo
        self.holding_repo = holding_repo
    
    async def get_all(self, limit: int = 100, offset: int = 0) -> list[Company]:
        """Get all companies."""
        return await self.company_repo.get_all(limit=limit, offset=offset)
    
    async def get_by_id(self, company_id: int) -> Company | None:
        """Get company by ID."""
        return await self.company_repo.get_by_id(company_id)
    
    async def get_with_holdings(self, company_id: int) -> CompanyWithHoldings | None:
        """Get company with current holdings and P/L data."""
        company = await self.company_repo.get_by_id(company_id)
        if not company:
            return None
        
        # Get latest holding
        latest_holding = await self.holding_repo.get_latest(company_id)
        
        # Build response
        response = CompanyWithHoldings.model_validate(company)
        
        if latest_holding:
            # TODO: Get current BTC price from database
            btc_price = Decimal("100000")  # Placeholder
            
            usd_value = latest_holding.btc_amount * btc_price
            
            response.current_holdings = CurrentHoldings(
                btc_amount=latest_holding.btc_amount,
                usd_value=usd_value,
                as_of=latest_holding.timestamp,
            )
            
            # TODO: Calculate P/L from transactions
            # For now, using placeholder values
            response.avg_cost_basis = Decimal("66357.42")
            response.unrealized_pnl = usd_value - (latest_holding.btc_amount * response.avg_cost_basis)
            if response.avg_cost_basis > 0:
                cost_basis_total = latest_holding.btc_amount * response.avg_cost_basis
                response.unrealized_pnl_percent = float(
                    (usd_value - cost_basis_total) / cost_basis_total * 100
                )
        
        return response
