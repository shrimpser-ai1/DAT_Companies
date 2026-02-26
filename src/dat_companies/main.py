"""FastAPI application entry point."""
import structlog
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from dat_companies.api.router import api_router
from dat_companies.config import get_settings

structlog.configure(
    processors=[
        structlog.processors.TimeStamper(fmt="iso"),
        structlog.processors.JSONRenderer(),
    ]
)

logger = structlog.get_logger()

settings = get_settings()

app = FastAPI(
    title="DAT_Companies API",
    description="BlockLens Module: Corporate BTC Holdings Tracker",
    version="0.1.0",
    docs_url="/docs",
    redoc_url="/redoc",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(api_router, prefix="/api/v1")


@app.get("/health")
async def health_check() -> dict:
    """Health check endpoint."""
    return {"status": "healthy", "version": "0.1.0"}


@app.on_event("startup")
async def startup_event() -> None:
    """Application startup event."""
    from dat_companies.db import create_schema
    await create_schema()
    logger.info("Starting DAT_Companies API", debug=settings.debug, schema=settings.db_schema)


@app.on_event("shutdown")
async def shutdown_event() -> None:
    """Application shutdown event."""
    logger.info("Shutting down DAT_Companies API")
