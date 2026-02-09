"""Holdings-related API routes."""
from datetime import datetime

from fastapi import APIRouter, Query

from dat_companies.api.deps import HoldingsServiceDep, HoldingRepo
from dat_companies.schemas import HoldingResponse

router = APIRouter()


@router.get("", response_model=list[HoldingResponse])
async def list_holdings(
    holdings_service: HoldingsServiceDep,
    limit: int = Query(100, ge=1, le=500),
) -> list[HoldingResponse]:
    """List all latest holdings (one per company)."""
    holdings = await holdings_service.get_all_latest()
    return [HoldingResponse.model_validate(h) for h in holdings[:limit]]


@router.get("/snapshot")
async def get_holdings_snapshot(
    holdings_service: HoldingsServiceDep,
    as_of: datetime | None = None,
):
    """Get point-in-time snapshot of all company holdings."""
    return await holdings_service.get_snapshot(as_of=as_of)


@router.get("/history")
async def get_holdings_history(
    holding_repo: HoldingRepo,
    company_id: int | None = None,
    start: datetime | None = None,
    end: datetime | None = None,
    limit: int = Query(100, ge=1, le=1000),
):
    """Get time series of holdings aggregates."""
    if company_id:
        holdings = await holding_repo.get_by_company(
            company_id, start=start, end=end, limit=limit
        )
    else:
        holdings = await holding_repo.get_all_latest()
    
    return {
        "holdings": [HoldingResponse.model_validate(h) for h in holdings],
        "total": len(holdings),
    }
