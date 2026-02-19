"""Job database model."""

from datetime import datetime, timezone
from sqlalchemy import Column, Integer, String, Text, Float, DateTime, JSON, LargeBinary
from app.database import Base


class Job(Base):
    """Represents a job posting fetched from external sources."""

    __tablename__ = "jobs"

    id = Column(Integer, primary_key=True, autoincrement=True)
    company = Column(String(255), nullable=False, index=True)
    role = Column(String(500), nullable=False)
    location = Column(String(255), default="")
    description = Column(Text, default="")
    skills = Column(JSON, default=list)
    apply_url = Column(String(1000), nullable=False, unique=True)
    source = Column(String(100), nullable=False)  # greenhouse, lever, etc.
    posted_date = Column(String(50), default="")
    match_score = Column(Float, default=None)
    match_details = Column(JSON, default=None)  # {"strong": [...], "missing": [...]}
    embedding = Column(LargeBinary, default=None)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))
