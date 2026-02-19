"""Application tracking database model."""

from datetime import datetime, timezone
from sqlalchemy import Column, Integer, String, Text, DateTime, Boolean, ForeignKey
from sqlalchemy.orm import relationship
from app.database import Base


class Application(Base):
    """Tracks a job application through its lifecycle."""

    __tablename__ = "applications"

    id = Column(Integer, primary_key=True, autoincrement=True)
    job_id = Column(Integer, ForeignKey("jobs.id"), nullable=False)
    status = Column(
        String(50), default="saved"
    )  # saved, applied, interview, rejected, offer
    resume_version = Column(String(255), default="")
    cover_letter_version = Column(String(255), default="")
    follow_up_date = Column(DateTime, default=None)
    notes = Column(Text, default="")
    approved = Column(Boolean, default=False)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))
    updated_at = Column(
        DateTime,
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
    )

    # Relationships
    job = relationship("Job", backref="applications")
