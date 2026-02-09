"""Company-related API routes."""
from datetime import datetime

from fastapi import APIRouter, HTTPException, Query

from dat_companies.api.deps import (
    CompanyServiceDep,
    HoldingsServiceDep,
    PnLCalculatorDep,
    TransactionRepo,
)
from dat_companies.schemas import (
    CompanyResponse,
    CompanyWithHoldings,
    CompanyPnL,
    HoldingsHistory,
)

router = APIRouter()


@router.get("", response_model=list[CompanyResponse])
async def list_companies(
    service: CompanyServiceDep,
    limit: int = Query(100, ge=1, le=500),
    offset: int = Query(0, ge=0),
) -> list[CompanyResponse]:
    """List all tracked companies."""
    companies = await service.get_all(limit=limit, offset=offset)
    return [CompanyResponse.model_validate(c) for c in companies]


@router.get("/{company_id}", response_model=CompanyWithHoldings)
async def get_company(
    company_id: int,
    service: CompanyServiceDep,
) -> CompanyWithHoldings:
    """Get company details with current holdings."""
    result = await service.get_with_holdings(company_id)
    if not result:
        raise HTTPException(status_code=404, detail="Company not found")
    return result


@router.get("/{company_id}/holdings", response_model=HoldingsHistory)
async def get_company_holdings(
    company_id: int,
    holdings_service: HoldingsServiceDep,
    start: datetime | None = None,
    end: datetime | None = None,
    limit: int = Query(100, ge=1, le=1000),
) -> HoldingsHistory:
    """Get holdings history for a company."""
    result = await holdings_service.get_company_history(
        company_id, start=start, end=end, limit=limit
    )
    if not result:
        raise HTTPException(status_code=404, detail="Company not found")
    return result


@router.get("/{company_id}/holdings/latest")
async def get_company_latest_holdings(
    company_id: int,
    holdings_service: HoldingsServiceDep,
):
    """Get latest holdings for a company."""
    holding = await holdings_service.get_latest(company_id)
    if not holding:
        raise HTTPException(status_code=404, detail="No holdings found")
    return holding


@router.get("/{company_id}/transactions")
async def get_company_transactions(
    company_id: int,
    transaction_repo: TransactionRepo,
    tx_type: str | None = None,
    limit: int = Query(100, ge=1, le=1000),
):
    """Get transaction history for a company."""
    transactions = await transaction_repo.get_by_company(
        company_id, tx_type=tx_type, limit=limit
    )
    return transactions


@router.get("/{company_id}/pnl", response_model=CompanyPnL)
async def get_company_pnl(
    company_id: int,
    pnl_calculator: PnLCalculatorDep,
) -> CompanyPnL:
    """Get P/L analysis for a company."""
    result = await pnl_calculator.calculate(company_id)
    if not result:
        raise HTTPException(status_code=404, detail="Company not found")
    return result
