"""Celery application configuration."""
from celery import Celery
from celery.schedules import crontab

from dat_companies.config import get_settings

settings = get_settings()

celery_app = Celery(
    "dat_companies",
    broker=settings.redis_url,
    backend=settings.redis_url,
    include=[
        "dat_companies.etl.tasks.collectors",
        "dat_companies.etl.tasks.parsers",
        "dat_companies.etl.tasks.loaders",
    ],
)

celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="UTC",
    enable_utc=True,
    task_track_started=True,
    task_time_limit=300,  # 5 minutes
    worker_prefetch_multiplier=1,
)

# Scheduled tasks
celery_app.conf.beat_schedule = {
    "fetch-btc-prices": {
        "task": "dat_companies.etl.tasks.collectors.fetch_btc_price",
        "schedule": 300.0,  # Every 5 minutes
    },
    "check-sec-filings": {
        "task": "dat_companies.etl.tasks.collectors.check_sec_filings",
        "schedule": 900.0,  # Every 15 minutes
    },
    "refresh-all-holdings": {
        "task": "dat_companies.etl.tasks.collectors.refresh_all_holdings",
        "schedule": crontab(hour=0, minute=0),  # Daily at midnight UTC
    },
    "refresh-pnl-views": {
        "task": "dat_companies.etl.tasks.loaders.refresh_materialized_views",
        "schedule": 1800.0,  # Every 30 minutes
    },
}
