"""Pydantic schemas for Resume endpoints."""

from pydantic import BaseModel
from typing import Optional
from datetime import datetime


class ResumeResponse(BaseModel):
    id: int
    filename: str
    skills: list[str] = []
    experience: list[dict] = []
    projects: list[dict] = []
    keywords: list[str] = []
    uploaded_at: datetime

    model_config = {"from_attributes": True}


class TailoredResumeResponse(BaseModel):
    id: int
    job_id: int
    content_json: dict = {}
    docx_path: str = ""
    pdf_path: str = ""
    created_at: datetime

    model_config = {"from_attributes": True}


class CoverLetterResponse(BaseModel):
    id: int
    job_id: int
    content: str = ""
    created_at: datetime

    model_config = {"from_attributes": True}


class ColdEmailRequest(BaseModel):
    company: str
    role: str
    key_projects: list[str] = []
    email_type: str = "recruiter"  # recruiter, hiring_manager, follow_up


class ColdEmailResponse(BaseModel):
    subject: str
    body: str
    signature: str
    email_type: str
