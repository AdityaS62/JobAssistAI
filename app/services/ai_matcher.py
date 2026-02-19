"""AI Job Matching Engine — semantic similarity scoring."""

from __future__ import annotations

import logging
import json
import numpy as np
from google import genai

from app.config import settings
from app.services.ai_client import get_ai_client, CHAT_MODEL, extract_json

logger = logging.getLogger(__name__)


async def get_embedding(text: str) -> list[float]:
    """Generate an embedding vector using Google Gemini's native API."""
    client = genai.Client(api_key=settings.GEMINI_API_KEY)

    # Truncate to fit token limits
    truncated = text[:8000]

    result = client.models.embed_content(
        model="text-embedding-004",
        contents=truncated,
    )
    return list(result.embeddings[0].values)


def cosine_similarity(a: list[float], b: list[float]) -> float:
    """Compute cosine similarity between two vectors."""
    a_arr = np.array(a, dtype=np.float32)
    b_arr = np.array(b, dtype=np.float32)
    dot = np.dot(a_arr, b_arr)
    norm = np.linalg.norm(a_arr) * np.linalg.norm(b_arr)
    if norm == 0:
        return 0.0
    return float(dot / norm)


def embedding_to_bytes(embedding: list[float]) -> bytes:
    """Serialize embedding to bytes for database storage."""
    return np.array(embedding, dtype=np.float32).tobytes()


def bytes_to_embedding(data: bytes) -> list[float]:
    """Deserialize embedding bytes from database."""
    return np.frombuffer(data, dtype=np.float32).tolist()


async def score_job(
    resume_text: str,
    resume_embedding: list[float] | None,
    job_description: str,
    job_embedding: list[float] | None = None,
) -> dict:
    """
    Score a job against the resume.
    Returns: {"score": 0-100, "strong_matches": [...], "missing_skills": [...]}
    """
    # Get embeddings if not provided
    if resume_embedding is None:
        resume_embedding = await get_embedding(resume_text)
    if job_embedding is None:
        job_embedding = await get_embedding(job_description)

    # Cosine similarity → 0-100 score
    similarity = cosine_similarity(resume_embedding, job_embedding)
    raw_score = max(0, min(100, similarity * 100))

    # Use AI to analyze specific match details
    match_details = await _analyze_match(resume_text, job_description)

    # Blend embedding score with AI's assessment
    final_score = round(raw_score * 0.4 + match_details.get("ai_score", raw_score) * 0.6, 1)

    return {
        "score": final_score,
        "strong_matches": match_details.get("strong_matches", []),
        "missing_skills": match_details.get("missing_skills", []),
        "job_embedding": job_embedding,
    }


async def _analyze_match(resume_text: str, job_description: str) -> dict:
    """Use AI to find strong matches and missing skills."""
    client = get_ai_client()

    prompt = f"""Compare this resume against the job description. Return ONLY valid JSON.

RESUME (first 3000 chars):
{resume_text[:3000]}

JOB DESCRIPTION (first 3000 chars):
{job_description[:3000]}

Return JSON:
{{
  "ai_score": <0-100 relevance score>,
  "strong_matches": ["matched skill/experience 1", "matched skill/experience 2", ...],
  "missing_skills": ["missing skill 1", "missing skill 2", ...]
}}

Be specific. List actual skills and experiences, not vague categories."""

    try:
        response = await client.chat.completions.create(
            model=CHAT_MODEL,
            messages=[
                {"role": "system", "content": "You are a recruiting expert. Return only valid JSON."},
                {"role": "user", "content": prompt},
            ],
            temperature=0.2,
        )
        return extract_json(response.choices[0].message.content)
    except Exception as e:
        logger.error(f"Match analysis failed: {e}")
        return {"ai_score": 50, "strong_matches": [], "missing_skills": []}
