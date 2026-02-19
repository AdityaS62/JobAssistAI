"""Pydantic schemas for Application endpoints."""

from pydantic import BaseModel
from typing import Optional
from datetime import datetime


class ApplicationCreate(BaseModel):
    job_id: int
    notes: str = ""


class ApplicationUpdate(BaseModel):
    status: Optional[str] = None
    notes: Optional[str] = None
    follow_up_date: Optional[datetime] = None


class ApplicationResponse(BaseModel):
    id: int
    job_id: int
    status: str
    resume_version: str
    cover_letter_version: str
    follow_up_date: Optional[datetime] = None
    notes: str
    approved: bool
    created_at: datetime
    updated_at: datetime
    # Joined fields
    company: Optional[str] = None
    role: Optional[str] = None

    model_config = {"from_attributes": True}


class ApplicationStats(BaseModel):
    total_saved: int
    total_applied: int
    total_interviews: int
    total_rejected: int
    total_offers: int
    response_rate: float
    follow_ups_pending: int
