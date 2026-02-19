"""Resume, TailoredResume, and CoverLetter database models."""

from datetime import datetime, timezone
from sqlalchemy import Column, Integer, String, Text, DateTime, JSON, LargeBinary, ForeignKey
from sqlalchemy.orm import relationship
from app.database import Base


class Resume(Base):
    """Stores the user's uploaded and parsed resume."""

    __tablename__ = "resumes"

    id = Column(Integer, primary_key=True, autoincrement=True)
    filename = Column(String(255), nullable=False)
    raw_text = Column(Text, default="")
    skills = Column(JSON, default=list)
    experience = Column(JSON, default=list)
    projects = Column(JSON, default=list)
    keywords = Column(JSON, default=list)
    embedding = Column(LargeBinary, default=None)
    uploaded_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))


class TailoredResume(Base):
    """A resume tailored to a specific job description."""

    __tablename__ = "tailored_resumes"

    id = Column(Integer, primary_key=True, autoincrement=True)
    job_id = Column(Integer, ForeignKey("jobs.id"), nullable=False)
    content_json = Column(JSON, default=dict)
    docx_path = Column(String(500), default="")
    pdf_path = Column(String(500), default="")
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))

    job = relationship("Job", backref="tailored_resumes")


class CoverLetter(Base):
    """A cover letter generated for a specific job."""

    __tablename__ = "cover_letters"

    id = Column(Integer, primary_key=True, autoincrement=True)
    job_id = Column(Integer, ForeignKey("jobs.id"), nullable=False)
    content = Column(Text, default="")
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))

    job = relationship("Job", backref="cover_letters")
