"""Statistics-related API routes."""
from fastapi import APIRouter, Query

from dat_companies.api.deps import StatsServiceDep
from dat_companies.schemas import SummaryStats, TopHolder, CountryStats, EntityTypeStats

router = APIRouter()


@router.get("/summary", response_model=SummaryStats)
async def get_summary_stats(
    stats_service: StatsServiceDep,
) -> SummaryStats:
    """Get global BTC treasury statistics."""
    return await stats_service.get_summary()


@router.get("/top-holders", response_model=list[TopHolder])
async def get_top_holders(
    stats_service: StatsServiceDep,
    limit: int = Query(10, ge=1, le=100),
) -> list[TopHolder]:
    """Get top N BTC holders ranking."""
    return await stats_service.get_top_holders(limit=limit)


@router.get("/by-country", response_model=list[CountryStats])
async def get_stats_by_country(
    stats_service: StatsServiceDep,
) -> list[CountryStats]:
    """Get holdings grouped by country."""
    return await stats_service.get_by_country()


@router.get("/by-type", response_model=list[EntityTypeStats])
async def get_stats_by_type(
    stats_service: StatsServiceDep,
) -> list[EntityTypeStats]:
    """Get holdings grouped by entity type."""
    return await stats_service.get_by_entity_type()
