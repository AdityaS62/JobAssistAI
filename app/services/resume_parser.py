"""Resume parsing service — extracts structured data from PDF/DOCX files."""

import logging
from pathlib import Path
import json
from PyPDF2 import PdfReader
from docx import Document

from app.services.ai_client import get_ai_client, CHAT_MODEL, extract_json

logger = logging.getLogger(__name__)


async def extract_text(file_path: str) -> str:
    """Extract raw text from a PDF or DOCX file."""
    path = Path(file_path)
    ext = path.suffix.lower()

    if ext == ".pdf":
        return _extract_pdf(path)
    elif ext in (".docx", ".doc"):
        return _extract_docx(path)
    else:
        raise ValueError(f"Unsupported file format: {ext}")


def _extract_pdf(path: Path) -> str:
    """Extract text from PDF."""
    reader = PdfReader(str(path))
    text_parts = []
    for page in reader.pages:
        text = page.extract_text()
        if text:
            text_parts.append(text)
    return "\n".join(text_parts)


def _extract_docx(path: Path) -> str:
    """Extract text from DOCX."""
    doc = Document(str(path))
    return "\n".join(para.text for para in doc.paragraphs if para.text.strip())


async def parse_resume_with_ai(raw_text: str) -> dict:
    """
    Use Gemini to extract structured data from resume text.
    Returns: {"skills": [...], "experience": [...], "projects": [...], "keywords": [...]}
    """
    client = get_ai_client()

    prompt = f"""Analyze this resume and extract structured information. Return ONLY valid JSON.

Resume text:
---
{raw_text[:8000]}
---

Return JSON in exactly this format:
{{
  "skills": ["skill1", "skill2", ...],
  "experience": [
    {{
      "title": "Job Title",
      "company": "Company Name",
      "duration": "Start - End",
      "highlights": ["bullet1", "bullet2"]
    }}
  ],
  "projects": [
    {{
      "name": "Project Name",
      "description": "Brief description",
      "technologies": ["tech1", "tech2"]
    }}
  ],
  "keywords": ["keyword1", "keyword2", ...]
}}

Extract ALL skills, experiences, projects, and relevant keywords. Be thorough."""

    try:
        response = await client.chat.completions.create(
            model=CHAT_MODEL,
            messages=[
                {"role": "system", "content": "You are a resume parsing expert. Return only valid JSON."},
                {"role": "user", "content": prompt},
            ],
            temperature=0.1,
        )

        content = response.choices[0].message.content
        parsed = extract_json(content)

        # Ensure expected keys exist
        return {
            "skills": parsed.get("skills", []),
            "experience": parsed.get("experience", []),
            "projects": parsed.get("projects", []),
            "keywords": parsed.get("keywords", []),
        }

    except Exception as e:
        logger.error(f"AI resume parsing failed: {e}")
        # Fallback: basic extraction
        return {
            "skills": [],
            "experience": [],
            "projects": [],
            "keywords": raw_text.split()[:50],
        }
