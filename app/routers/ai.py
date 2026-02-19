"""AI-powered routes — matching, tailoring, cover letters, cold emails."""

from __future__ import annotations

import asyncio
import logging
from datetime import datetime, timezone
from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import FileResponse
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models.job import Job
from app.models.resume import Resume, TailoredResume, CoverLetter
from app.models.application import Application
from app.schemas.resume import (
    TailoredResumeResponse,
    CoverLetterResponse,
    ColdEmailRequest,
    ColdEmailResponse,
)
from app.services.ai_matcher import (
    get_embedding,
    score_job,
    embedding_to_bytes,
    bytes_to_embedding,
)
from app.services.resume_tailor import tailor_resume
from app.services.cover_letter import generate_cover_letter
from app.services.cold_email import generate_cold_email
from app.services.document_gen import generate_docx, generate_pdf
from app.config import settings

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/ai", tags=["ai"])


@router.post("/match")
async def match_jobs(db: AsyncSession = Depends(get_db)):
    """Score all unscored jobs against the latest resume."""
    # Get latest resume
    result = await db.execute(select(Resume).order_by(Resume.uploaded_at.desc()).limit(1))
    resume = result.scalar_one_or_none()
    if not resume:
        raise HTTPException(status_code=400, detail="No resume uploaded. Please upload a resume first.")

    resume_text = resume.raw_text
    resume_emb = bytes_to_embedding(resume.embedding) if resume.embedding else None

    if resume_emb is None:
        resume_emb = await get_embedding(resume_text)
        resume.embedding = embedding_to_bytes(resume_emb)

    # Get all jobs without scores
    result = await db.execute(select(Job).where(Job.match_score == None))  # noqa: E711
    jobs = result.scalars().all()

    if not jobs:
        return {"message": "No unscored jobs found", "scored": 0}

    scored_count = 0
    for job in jobs:
        try:
            job_emb = bytes_to_embedding(job.embedding) if job.embedding else None
            match = await score_job(
                resume_text=resume_text,
                resume_embedding=resume_emb,
                job_description=job.description,
                job_embedding=job_emb,
            )

            job.match_score = match["score"]
            job.match_details = {
                "strong_matches": match["strong_matches"],
                "missing_skills": match["missing_skills"],
            }
            if job.embedding is None:
                job.embedding = embedding_to_bytes(match["job_embedding"])

            scored_count += 1

            # Delay between API calls to respect Gemini free tier rate limits
            await asyncio.sleep(4)

        except Exception as e:
            logger.error(f"Failed to score job {job.id}: {e}")
            # On rate limit, wait and continue
            if "429" in str(e) or "RESOURCE_EXHAUSTED" in str(e):
                logger.info("Rate limited, waiting 30 seconds...")
                await asyncio.sleep(30)
            continue

    await db.flush()
    return {
        "message": f"Scored {scored_count} of {len(jobs)} jobs",
        "scored": scored_count,
        "total": len(jobs),
        "threshold": settings.MATCH_THRESHOLD,
    }


@router.post("/tailor/{job_id}", response_model=TailoredResumeResponse)
async def tailor_for_job(job_id: int, db: AsyncSession = Depends(get_db)):
    """Generate a tailored resume for a specific job."""
    # Get job
    result = await db.execute(select(Job).where(Job.id == job_id))
    job = result.scalar_one_or_none()
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")

    # Get latest resume
    result = await db.execute(select(Resume).order_by(Resume.uploaded_at.desc()).limit(1))
    resume = result.scalar_one_or_none()
    if not resume:
        raise HTTPException(status_code=400, detail="No resume uploaded")

    resume_data = {
        "skills": resume.skills,
        "experience": resume.experience,
        "projects": resume.projects,
        "keywords": resume.keywords,
    }

    # Tailor
    tailored_data = await tailor_resume(resume_data, job.description, job.role)

    # Generate documents
    timestamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
    safe_company = "".join(c for c in job.company if c.isalnum() or c in "._- ")[:30]
    base_name = f"resume_{safe_company}_{timestamp}"

    docx_path = generate_docx(tailored_data, f"{base_name}.docx")
    pdf_path = generate_pdf(tailored_data, f"{base_name}.pdf")

    # Save to DB
    tailored = TailoredResume(
        job_id=job_id,
        content_json=tailored_data,
        docx_path=docx_path,
        pdf_path=pdf_path,
    )
    db.add(tailored)
    await db.flush()
    await db.refresh(tailored)

    # Update application if exists
    app_result = await db.execute(
        select(Application).where(Application.job_id == job_id)
    )
    app = app_result.scalar_one_or_none()
    if app:
        app.resume_version = docx_path

    return TailoredResumeResponse.model_validate(tailored)


@router.post("/cover-letter/{job_id}", response_model=CoverLetterResponse)
async def generate_cover_letter_for_job(
    job_id: int, db: AsyncSession = Depends(get_db)
):
    """Generate a tailored cover letter for a specific job."""
    # Get job
    result = await db.execute(select(Job).where(Job.id == job_id))
    job = result.scalar_one_or_none()
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")

    # Get latest resume
    result = await db.execute(select(Resume).order_by(Resume.uploaded_at.desc()).limit(1))
    resume = result.scalar_one_or_none()
    if not resume:
        raise HTTPException(status_code=400, detail="No resume uploaded")

    resume_data = {
        "skills": resume.skills,
        "experience": resume.experience,
        "projects": resume.projects,
    }

    content = await generate_cover_letter(
        resume_data=resume_data,
        job_description=job.description,
        company=job.company,
        role=job.role,
    )

    # Save to DB
    cl = CoverLetter(job_id=job_id, content=content)
    db.add(cl)
    await db.flush()
    await db.refresh(cl)

    # Update application if exists
    app_result = await db.execute(
        select(Application).where(Application.job_id == job_id)
    )
    app = app_result.scalar_one_or_none()
    if app:
        app.cover_letter_version = f"cover_letter_{cl.id}"

    return CoverLetterResponse.model_validate(cl)


@router.post("/cold-email/{job_id}", response_model=ColdEmailResponse)
async def generate_cold_email_for_job(
    job_id: int,
    request: ColdEmailRequest,
    db: AsyncSession = Depends(get_db),
):
    """Generate a cold email for a specific job."""
    # Get latest resume for context
    result = await db.execute(select(Resume).order_by(Resume.uploaded_at.desc()).limit(1))
    resume = result.scalar_one_or_none()

    resume_data = None
    if resume:
        resume_data = {
            "skills": resume.skills,
            "projects": resume.projects,
        }

    email = await generate_cold_email(
        company=request.company,
        role=request.role,
        key_projects=request.key_projects,
        email_type=request.email_type,
        resume_data=resume_data,
    )

    return ColdEmailResponse(**email)


@router.get("/download/{job_id}/{format}")
async def download_document(
    job_id: int,
    format: str,
    db: AsyncSession = Depends(get_db),
):
    """Download a tailored resume (docx or pdf)."""
    result = await db.execute(
        select(TailoredResume)
        .where(TailoredResume.job_id == job_id)
        .order_by(TailoredResume.created_at.desc())
        .limit(1)
    )
    tailored = result.scalar_one_or_none()
    if not tailored:
        raise HTTPException(status_code=404, detail="No tailored resume found for this job")

    if format == "docx":
        path = tailored.docx_path
        media_type = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
    elif format == "pdf":
        path = tailored.pdf_path
        media_type = "application/pdf"
    else:
        raise HTTPException(status_code=400, detail="Format must be 'docx' or 'pdf'")

    from pathlib import Path
    if not Path(path).exists():
        raise HTTPException(status_code=404, detail="File not found on disk")

    return FileResponse(path, media_type=media_type, filename=Path(path).name)
