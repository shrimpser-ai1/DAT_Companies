"""Holdings service for business logic."""
from datetime import datetime
from decimal import Decimal

from dat_companies.db.repositories import HoldingRepository, CompanyRepository
from dat_companies.models import Holding
from dat_companies.schemas import HoldingsHistory, HoldingPoint


class HoldingsService:
    """Service for holdings-related business logic."""
    
    def __init__(
        self,
        holding_repo: HoldingRepository,
        company_repo: CompanyRepository,
    ) -> None:
        """Initialize service with repositories."""
        self.holding_repo = holding_repo
        self.company_repo = company_repo
    
    async def get_all_latest(self) -> list[Holding]:
        """Get latest holding for each company."""
        return await self.holding_repo.get_all_latest()
    
    async def get_latest(self, company_id: int) -> Holding | None:
        """Get latest holding for a company."""
        return await self.holding_repo.get_latest(company_id)
    
    async def get_company_history(
        self,
        company_id: int,
        start: datetime | None = None,
        end: datetime | None = None,
        limit: int = 100,
    ) -> HoldingsHistory | None:
        """Get holdings history for a company."""
        company = await self.company_repo.get_by_id(company_id)
        if not company:
            return None
        
        holdings = await self.holding_repo.get_by_company(
            company_id, start=start, end=end, limit=limit
        )
        
        return HoldingsHistory(
            company_id=company_id,
            company_name=company.name,
            holdings=[
                HoldingPoint(
                    timestamp=h.timestamp,
                    btc_amount=h.btc_amount,
                    source=h.source,
                )
                for h in holdings
            ],
            total_records=len(holdings),
        )
    
    async def get_snapshot(
        self,
        as_of: datetime | None = None,
    ) -> dict:
        """Get point-in-time snapshot of all holdings."""
        # For now, just return latest
        holdings = await self.holding_repo.get_all_latest()
        
        # TODO: Get current BTC price
        btc_price = Decimal("100000")
        
        total_btc = sum(h.btc_amount for h in holdings)
        total_usd = total_btc * btc_price
        
        return {
            "as_of": as_of or datetime.utcnow(),
            "btc_price": btc_price,
            "total_btc": total_btc,
            "total_usd": total_usd,
            "companies": [
                {
                    "company_id": h.company_id,
                    "btc_amount": h.btc_amount,
                    "usd_value": h.btc_amount * btc_price,
                    "timestamp": h.timestamp,
                    "source": h.source,
                }
                for h in holdings
            ],
        }
