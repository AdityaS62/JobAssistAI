"""Resume Tailoring Engine — rewrites resume bullets to match job descriptions."""

import logging
import json

from app.services.ai_client import get_ai_client, CHAT_MODEL, extract_json

logger = logging.getLogger(__name__)


async def tailor_resume(resume_data: dict, job_description: str, job_role: str) -> dict:
    """
    Tailor resume content to a specific job description.
    
    Args:
        resume_data: Parsed resume dict with skills, experience, projects, keywords.
        job_description: The target job description text.
        job_role: The job title/role.
    
    Returns:
        Tailored resume data dict with rewritten bullet points.
    """
    client = get_ai_client()

    prompt = f"""You are a professional resume writer. Tailor this resume for the specific job below.

RULES:
1. NEVER fabricate or invent experience, skills, or achievements
2. Only rewrite existing bullet points to better align with the job description
3. Use keywords from the job description where they truthfully apply
4. Keep the resume ATS-friendly (no tables, columns, graphics references)
5. Preserve all factual information (companies, dates, project names)
6. Quantify achievements where the original data supports it
7. Prioritize the most relevant experiences

TARGET JOB:
Role: {job_role}
Description: {job_description[:3000]}

CURRENT RESUME DATA:
{json.dumps(resume_data, indent=2)[:4000]}

Return ONLY valid JSON in this exact format:
{{
  "summary": "2-3 sentence professional summary tailored to this role",
  "skills": ["skill1", "skill2", ...],
  "experience": [
    {{
      "title": "Original Job Title",
      "company": "Original Company",
      "duration": "Original Duration",
      "highlights": ["rewritten bullet 1", "rewritten bullet 2", ...]
    }}
  ],
  "projects": [
    {{
      "name": "Original Project Name",
      "description": "Rewritten description emphasizing relevant aspects",
      "technologies": ["tech1", "tech2"]
    }}
  ]
}}"""

    try:
        response = await client.chat.completions.create(
            model=CHAT_MODEL,
            messages=[
                {
                    "role": "system",
                    "content": (
                        "You are an expert resume writer. You NEVER fabricate experience. "
                        "You tailor existing content to better match job descriptions while "
                        "maintaining complete factual accuracy."
                    ),
                },
                {"role": "user", "content": prompt},
            ],
            temperature=0.3,
        )

        content = response.choices[0].message.content
        tailored = extract_json(content)
        return tailored

    except Exception as e:
        logger.error(f"Resume tailoring failed: {e}")
        # Return original data if AI fails
        return resume_data
