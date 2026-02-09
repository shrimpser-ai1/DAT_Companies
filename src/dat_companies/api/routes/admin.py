"""Admin API routes for internal operations."""
from fastapi import APIRouter, BackgroundTasks

from dat_companies.api.deps import DbSession
from dat_companies.etl.celery_app import celery_app

router = APIRouter()


@router.post("/refresh/{company_id}")
async def refresh_company_data(
    company_id: int,
    background_tasks: BackgroundTasks,
):
    """Trigger data refresh for a specific company."""
    # Queue celery task
    task = celery_app.send_task(
        "dat_companies.etl.tasks.collectors.refresh_company",
        args=[company_id],
    )
    
    return {
        "status": "queued",
        "task_id": task.id,
        "company_id": company_id,
    }


@router.post("/etl/run")
async def run_etl_pipeline():
    """Trigger full ETL pipeline run."""
    task = celery_app.send_task(
        "dat_companies.etl.tasks.collectors.run_full_pipeline",
    )
    
    return {
        "status": "queued",
        "task_id": task.id,
    }


@router.get("/etl/status")
async def get_etl_status(db: DbSession):
    """Get status of recent ETL jobs."""
    from sqlalchemy import select, desc
    from dat_companies.models import ETLJob
    
    stmt = select(ETLJob).order_by(desc(ETLJob.started_at)).limit(20)
    result = await db.execute(stmt)
    jobs = result.scalars().all()
    
    return {
        "jobs": [
            {
                "id": job.id,
                "job_type": job.job_type,
                "status": job.status,
                "started_at": job.started_at,
                "completed_at": job.completed_at,
                "error_message": job.error_message,
            }
            for job in jobs
        ]
    }


@router.post("/prices/refresh")
async def refresh_prices():
    """Trigger BTC price update."""
    task = celery_app.send_task(
        "dat_companies.etl.tasks.collectors.fetch_btc_price",
    )
    
    return {
        "status": "queued",
        "task_id": task.id,
    }
