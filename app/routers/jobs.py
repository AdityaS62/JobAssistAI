"""Job listing and management API routes."""

from __future__ import annotations

import logging
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select, func, delete
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models.job import Job
from app.schemas.job import JobResponse, JobListResponse
from app.services.scraper.scheduler import run_scrape_cycle

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/jobs", tags=["jobs"])


@router.get("", response_model=JobListResponse)
async def list_jobs(
    source: str | None = Query(None, description="Filter by source"),
    company: str | None = Query(None, description="Filter by company"),
    keyword: str | None = Query(None, description="Search in role title"),
    min_score: float | None = Query(None, description="Min match score"),
    limit: int = Query(50, le=200),
    offset: int = Query(0, ge=0),
    db: AsyncSession = Depends(get_db),
):
    """List jobs with optional filters."""
    query = select(Job)

    if source:
        query = query.where(Job.source == source)
    if company:
        query = query.where(Job.company.ilike(f"%{company}%"))
    if keyword:
        query = query.where(Job.role.ilike(f"%{keyword}%"))
    if min_score is not None:
        query = query.where(Job.match_score >= min_score)

    # Total count
    count_query = select(func.count()).select_from(query.subquery())
    total = (await db.execute(count_query)).scalar() or 0

    # Paginate
    query = query.order_by(Job.match_score.desc().nullslast(), Job.created_at.desc())
    query = query.offset(offset).limit(limit)

    result = await db.execute(query)
    jobs = result.scalars().all()

    return JobListResponse(
        jobs=[JobResponse.model_validate(j) for j in jobs],
        total=total,
    )


@router.get("/{job_id}", response_model=JobResponse)
async def get_job(job_id: int, db: AsyncSession = Depends(get_db)):
    """Get a single job by ID."""
    result = await db.execute(select(Job).where(Job.id == job_id))
    job = result.scalar_one_or_none()
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    return JobResponse.model_validate(job)


@router.post("/fetch")
async def fetch_jobs():
    """Manually trigger a job scraping cycle."""
    results = await run_scrape_cycle()
    return {
        "message": "Scraping complete",
        "results": results,
    }


@router.delete("/{job_id}")
async def delete_job(job_id: int, db: AsyncSession = Depends(get_db)):
    """Delete a job by ID."""
    result = await db.execute(select(Job).where(Job.id == job_id))
    job = result.scalar_one_or_none()
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    await db.execute(delete(Job).where(Job.id == job_id))
    return {"message": "Job deleted"}
