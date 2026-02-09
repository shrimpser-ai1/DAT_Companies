"""Main API router."""
from fastapi import APIRouter

from dat_companies.api.routes import companies, holdings, stats, admin

api_router = APIRouter()

api_router.include_router(companies.router, prefix="/companies", tags=["companies"])
api_router.include_router(holdings.router, prefix="/holdings", tags=["holdings"])
api_router.include_router(stats.router, prefix="/stats", tags=["stats"])
api_router.include_router(admin.router, prefix="/admin", tags=["admin"])
