"""Dashboard and HTML page routes (Jinja2 templates)."""

from __future__ import annotations

import logging
from fastapi import APIRouter, Depends, Request
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models.job import Job
from app.models.application import Application
from app.models.resume import Resume, TailoredResume, CoverLetter

logger = logging.getLogger(__name__)
router = APIRouter(tags=["dashboard"])

templates = Jinja2Templates(directory="app/templates")


@router.get("/", response_class=HTMLResponse)
async def dashboard(request: Request, db: AsyncSession = Depends(get_db)):
    """Main dashboard page with stats overview."""
    # Gather stats
    total_jobs = (await db.execute(select(func.count()).select_from(Job))).scalar() or 0
    total_apps = (await db.execute(select(func.count()).select_from(Application))).scalar() or 0
    saved = (await db.execute(
        select(func.count()).select_from(Application).where(Application.status == "saved")
    )).scalar() or 0
    applied = (await db.execute(
        select(func.count()).select_from(Application).where(Application.status == "applied")
    )).scalar() or 0
    interviews = (await db.execute(
        select(func.count()).select_from(Application).where(Application.status == "interview")
    )).scalar() or 0
    offers = (await db.execute(
        select(func.count()).select_from(Application).where(Application.status == "offer")
    )).scalar() or 0
    rejected = (await db.execute(
        select(func.count()).select_from(Application).where(Application.status == "rejected")
    )).scalar() or 0
    has_resume = (await db.execute(select(func.count()).select_from(Resume))).scalar() or 0

    total_decided = applied + interviews + rejected + offers
    response_rate = round((interviews + offers) / total_decided * 100, 1) if total_decided > 0 else 0

    # Recent jobs (top matched)
    result = await db.execute(
        select(Job).order_by(Job.match_score.desc().nullslast()).limit(5)
    )
    recent_jobs = result.scalars().all()

    return templates.TemplateResponse("dashboard.html", {
        "request": request,
        "total_jobs": total_jobs,
        "total_apps": total_apps,
        "saved": saved,
        "applied": applied,
        "interviews": interviews,
        "offers": offers,
        "rejected": rejected,
        "response_rate": response_rate,
        "has_resume": has_resume > 0,
        "recent_jobs": recent_jobs,
        "page": "dashboard",
    })


@router.get("/jobs", response_class=HTMLResponse)
async def jobs_page(
    request: Request,
    source: str | None = None,
    keyword: str | None = None,
    db: AsyncSession = Depends(get_db),
):
    """Jobs listing page."""
    query = select(Job)
    if source:
        query = query.where(Job.source == source)
    if keyword:
        query = query.where(Job.role.ilike(f"%{keyword}%"))
    query = query.order_by(Job.match_score.desc().nullslast(), Job.created_at.desc()).limit(100)

    result = await db.execute(query)
    jobs = result.scalars().all()

    return templates.TemplateResponse("jobs.html", {
        "request": request,
        "jobs": jobs,
        "source_filter": source or "",
        "keyword_filter": keyword or "",
        "page": "jobs",
    })


@router.get("/jobs/{job_id}", response_class=HTMLResponse)
async def job_detail_page(
    request: Request,
    job_id: int,
    db: AsyncSession = Depends(get_db),
):
    """Single job detail page."""
    result = await db.execute(select(Job).where(Job.id == job_id))
    job = result.scalar_one_or_none()
    if not job:
        return HTMLResponse("<h1>Job not found</h1>", status_code=404)

    # Check for existing tailored resume and cover letter
    tr_result = await db.execute(
        select(TailoredResume).where(TailoredResume.job_id == job_id).order_by(TailoredResume.created_at.desc()).limit(1)
    )
    tailored_resume = tr_result.scalar_one_or_none()

    cl_result = await db.execute(
        select(CoverLetter).where(CoverLetter.job_id == job_id).order_by(CoverLetter.created_at.desc()).limit(1)
    )
    cover_letter = cl_result.scalar_one_or_none()

    # Check for application
    app_result = await db.execute(
        select(Application).where(Application.job_id == job_id)
    )
    application = app_result.scalar_one_or_none()

    return templates.TemplateResponse("job_detail.html", {
        "request": request,
        "job": job,
        "tailored_resume": tailored_resume,
        "cover_letter": cover_letter,
        "application": application,
        "page": "jobs",
    })


@router.get("/resume", response_class=HTMLResponse)
async def resume_page(request: Request, db: AsyncSession = Depends(get_db)):
    """Resume upload and management page."""
    result = await db.execute(select(Resume).order_by(Resume.uploaded_at.desc()))
    resumes = result.scalars().all()

    return templates.TemplateResponse("resume.html", {
        "request": request,
        "resumes": resumes,
        "page": "resume",
    })


@router.get("/applications", response_class=HTMLResponse)
async def applications_page(
    request: Request,
    status: str | None = None,
    db: AsyncSession = Depends(get_db),
):
    """Application tracker page."""
    query = select(Application, Job).join(Job, Application.job_id == Job.id)
    if status:
        query = query.where(Application.status == status)
    query = query.order_by(Application.updated_at.desc())

    result = await db.execute(query)
    rows = result.all()

    return templates.TemplateResponse("applications.html", {
        "request": request,
        "applications": rows,
        "status_filter": status or "",
        "page": "applications",
    })


@router.get("/review/{app_id}", response_class=HTMLResponse)
async def review_package_page(
    request: Request,
    app_id: int,
    db: AsyncSession = Depends(get_db),
):
    """Application package review page (human approval)."""
    result = await db.execute(
        select(Application, Job).join(Job, Application.job_id == Job.id).where(Application.id == app_id)
    )
    row = result.one_or_none()
    if not row:
        return HTMLResponse("<h1>Application not found</h1>", status_code=404)

    app, job = row

    # Get tailored resume
    tr_result = await db.execute(
        select(TailoredResume).where(TailoredResume.job_id == job.id).order_by(TailoredResume.created_at.desc()).limit(1)
    )
    tailored_resume = tr_result.scalar_one_or_none()

    # Get cover letter
    cl_result = await db.execute(
        select(CoverLetter).where(CoverLetter.job_id == job.id).order_by(CoverLetter.created_at.desc()).limit(1)
    )
    cover_letter = cl_result.scalar_one_or_none()

    return templates.TemplateResponse("review_package.html", {
        "request": request,
        "application": app,
        "job": job,
        "tailored_resume": tailored_resume,
        "cover_letter": cover_letter,
        "page": "applications",
    })
