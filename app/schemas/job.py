"""Pydantic schemas for Job endpoints."""

from pydantic import BaseModel
from typing import Optional
from datetime import datetime


class JobBase(BaseModel):
    company: str
    role: str
    location: str = ""
    description: str = ""
    skills: list[str] = []
    apply_url: str
    source: str
    posted_date: str = ""


class JobCreate(JobBase):
    pass


class JobResponse(JobBase):
    id: int
    match_score: Optional[float] = None
    match_details: Optional[dict] = None
    created_at: datetime

    model_config = {"from_attributes": True}


class JobListResponse(BaseModel):
    jobs: list[JobResponse]
    total: int
