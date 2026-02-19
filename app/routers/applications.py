"""Application tracking API routes."""

from __future__ import annotations

import logging
from datetime import datetime, timezone
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models.application import Application
from app.models.job import Job
from app.schemas.application import (
    ApplicationCreate,
    ApplicationUpdate,
    ApplicationResponse,
    ApplicationStats,
)

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/applications", tags=["applications"])

VALID_STATUSES = {"saved", "applied", "interview", "rejected", "offer"}


@router.post("", response_model=ApplicationResponse)
async def create_application(
    data: ApplicationCreate,
    db: AsyncSession = Depends(get_db),
):
    """Create a new application (status: saved)."""
    # Verify job exists
    result = await db.execute(select(Job).where(Job.id == data.job_id))
    job = result.scalar_one_or_none()
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")

    app = Application(job_id=data.job_id, notes=data.notes)
    db.add(app)
    await db.flush()
    await db.refresh(app)

    return _to_response(app, job)


@router.get("", response_model=list[ApplicationResponse])
async def list_applications(
    status: str | None = Query(None),
    db: AsyncSession = Depends(get_db),
):
    """List all applications with optional status filter."""
    query = select(Application, Job).join(Job, Application.job_id == Job.id)
    if status:
        query = query.where(Application.status == status)
    query = query.order_by(Application.updated_at.desc())

    result = await db.execute(query)
    rows = result.all()

    return [_to_response(app, job) for app, job in rows]


@router.get("/stats", response_model=ApplicationStats)
async def get_stats(db: AsyncSession = Depends(get_db)):
    """Get application statistics for the dashboard."""
    total_saved = await _count_status(db, "saved")
    total_applied = await _count_status(db, "applied")
    total_interviews = await _count_status(db, "interview")
    total_rejected = await _count_status(db, "rejected")
    total_offers = await _count_status(db, "offer")

    total = total_applied + total_interviews + total_rejected + total_offers
    responded = total_interviews + total_rejected + total_offers
    response_rate = (responded / total * 100) if total > 0 else 0

    # Follow-ups pending
    now = datetime.now(timezone.utc)
    fu_result = await db.execute(
        select(func.count())
        .select_from(Application)
        .where(
            Application.follow_up_date != None,  # noqa: E711
            Application.follow_up_date <= now,
            Application.status.in_(["applied", "interview"]),
        )
    )
    follow_ups_pending = fu_result.scalar() or 0

    return ApplicationStats(
        total_saved=total_saved,
        total_applied=total_applied,
        total_interviews=total_interviews,
        total_rejected=total_rejected,
        total_offers=total_offers,
        response_rate=round(response_rate, 1),
        follow_ups_pending=follow_ups_pending,
    )


@router.patch("/{app_id}", response_model=ApplicationResponse)
async def update_application(
    app_id: int,
    data: ApplicationUpdate,
    db: AsyncSession = Depends(get_db),
):
    """Update application status, notes, or follow-up date."""
    result = await db.execute(
        select(Application, Job).join(Job, Application.job_id == Job.id).where(Application.id == app_id)
    )
    row = result.one_or_none()
    if not row:
        raise HTTPException(status_code=404, detail="Application not found")

    app, job = row

    if data.status is not None:
        if data.status not in VALID_STATUSES:
            raise HTTPException(status_code=400, detail=f"Invalid status. Must be one of: {VALID_STATUSES}")
        app.status = data.status

    if data.notes is not None:
        app.notes = data.notes

    if data.follow_up_date is not None:
        app.follow_up_date = data.follow_up_date

    app.updated_at = datetime.now(timezone.utc)
    await db.flush()
    await db.refresh(app)

    return _to_response(app, job)


@router.post("/{app_id}/approve", response_model=ApplicationResponse)
async def approve_application(
    app_id: int,
    db: AsyncSession = Depends(get_db),
):
    """Approve an application for submission (human approval gate)."""
    result = await db.execute(
        select(Application, Job).join(Job, Application.job_id == Job.id).where(Application.id == app_id)
    )
    row = result.one_or_none()
    if not row:
        raise HTTPException(status_code=404, detail="Application not found")

    app, job = row
    app.approved = True
    app.status = "applied"
    app.updated_at = datetime.now(timezone.utc)
    await db.flush()
    await db.refresh(app)

    return _to_response(app, job)


async def _count_status(db: AsyncSession, status: str) -> int:
    result = await db.execute(
        select(func.count()).select_from(Application).where(Application.status == status)
    )
    return result.scalar() or 0


def _to_response(app: Application, job: Job) -> ApplicationResponse:
    return ApplicationResponse(
        id=app.id,
        job_id=app.job_id,
        status=app.status,
        resume_version=app.resume_version or "",
        cover_letter_version=app.cover_letter_version or "",
        follow_up_date=app.follow_up_date,
        notes=app.notes or "",
        approved=app.approved,
        created_at=app.created_at,
        updated_at=app.updated_at,
        company=job.company,
        role=job.role,
    )
