"""API dependency injection."""
from typing import Annotated

from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from dat_companies.db import get_db
from dat_companies.db.repositories import (
    CompanyRepository,
    HoldingRepository,
    TransactionRepository,
)
from dat_companies.services import (
    CompanyService,
    HoldingsService,
    StatsService,
    PnLCalculator,
)


# Database session dependency
DbSession = Annotated[AsyncSession, Depends(get_db)]


# Repository dependencies
async def get_company_repo(db: DbSession) -> CompanyRepository:
    """Get company repository."""
    return CompanyRepository(db)


async def get_holding_repo(db: DbSession) -> HoldingRepository:
    """Get holding repository."""
    return HoldingRepository(db)


async def get_transaction_repo(db: DbSession) -> TransactionRepository:
    """Get transaction repository."""
    return TransactionRepository(db)


CompanyRepo = Annotated[CompanyRepository, Depends(get_company_repo)]
HoldingRepo = Annotated[HoldingRepository, Depends(get_holding_repo)]
TransactionRepo = Annotated[TransactionRepository, Depends(get_transaction_repo)]


# Service dependencies
async def get_company_service(
    company_repo: CompanyRepo,
    holding_repo: HoldingRepo,
) -> CompanyService:
    """Get company service."""
    return CompanyService(company_repo, holding_repo)


async def get_holdings_service(
    holding_repo: HoldingRepo,
    company_repo: CompanyRepo,
) -> HoldingsService:
    """Get holdings service."""
    return HoldingsService(holding_repo, company_repo)


async def get_pnl_calculator(
    db: DbSession,
) -> PnLCalculator:
    """Get P/L calculator."""
    return PnLCalculator(db)


async def get_stats_service(
    db: DbSession,
) -> StatsService:
    """Get stats service."""
    return StatsService(db)


CompanyServiceDep = Annotated[CompanyService, Depends(get_company_service)]
HoldingsServiceDep = Annotated[HoldingsService, Depends(get_holdings_service)]
PnLCalculatorDep = Annotated[PnLCalculator, Depends(get_pnl_calculator)]
StatsServiceDep = Annotated[StatsService, Depends(get_stats_service)]
