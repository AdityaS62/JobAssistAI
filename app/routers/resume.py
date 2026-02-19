"""Resume upload and management API routes."""

from __future__ import annotations

import logging
import shutil
from pathlib import Path
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File
from sqlalchemy import select, delete
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.config import settings
from app.models.resume import Resume
from app.schemas.resume import ResumeResponse
from app.services.resume_parser import extract_text, parse_resume_with_ai
from app.services.ai_matcher import get_embedding, embedding_to_bytes

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/resume", tags=["resume"])


@router.post("/upload", response_model=ResumeResponse)
async def upload_resume(
    file: UploadFile = File(...),
    db: AsyncSession = Depends(get_db),
):
    """Upload and parse a resume (PDF or DOCX)."""
    # Validate file type
    if not file.filename:
        raise HTTPException(status_code=400, detail="No filename provided")

    ext = Path(file.filename).suffix.lower()
    if ext not in (".pdf", ".docx", ".doc"):
        raise HTTPException(
            status_code=400, detail="Only PDF and DOCX files are supported"
        )

    # Save uploaded file
    settings.ensure_dirs()
    save_path = settings.UPLOAD_DIR / file.filename
    with open(save_path, "wb") as f:
        shutil.copyfileobj(file.file, f)

    try:
        # Extract text
        raw_text = await extract_text(str(save_path))
        if not raw_text.strip():
            raise HTTPException(status_code=400, detail="Could not extract text from file")

        # Parse with AI
        parsed = await parse_resume_with_ai(raw_text)

        # Embedding will be generated lazily during AI matching
        # (avoids blocking upload on embedding API issues)

        # Save to database
        resume = Resume(
            filename=file.filename,
            raw_text=raw_text,
            skills=parsed["skills"],
            experience=parsed["experience"],
            projects=parsed["projects"],
            keywords=parsed["keywords"],
            embedding=None,
        )
        db.add(resume)
        await db.flush()
        await db.refresh(resume)

        return ResumeResponse.model_validate(resume)

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Resume upload failed: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to process resume: {str(e)}")


@router.get("", response_model=list[ResumeResponse])
async def list_resumes(db: AsyncSession = Depends(get_db)):
    """Get all uploaded resumes."""
    result = await db.execute(select(Resume).order_by(Resume.uploaded_at.desc()))
    resumes = result.scalars().all()
    return [ResumeResponse.model_validate(r) for r in resumes]


@router.get("/{resume_id}", response_model=ResumeResponse)
async def get_resume(resume_id: int, db: AsyncSession = Depends(get_db)):
    """Get a specific resume by ID."""
    result = await db.execute(select(Resume).where(Resume.id == resume_id))
    resume = result.scalar_one_or_none()
    if not resume:
        raise HTTPException(status_code=404, detail="Resume not found")
    return ResumeResponse.model_validate(resume)


@router.delete("/{resume_id}")
async def delete_resume(resume_id: int, db: AsyncSession = Depends(get_db)):
    """Delete a resume."""
    result = await db.execute(select(Resume).where(Resume.id == resume_id))
    resume = result.scalar_one_or_none()
    if not resume:
        raise HTTPException(status_code=404, detail="Resume not found")

    # Delete file
    file_path = settings.UPLOAD_DIR / resume.filename
    if file_path.exists():
        file_path.unlink()

    await db.execute(delete(Resume).where(Resume.id == resume_id))
    return {"message": "Resume deleted"}
