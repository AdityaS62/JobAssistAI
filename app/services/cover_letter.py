"""Cover Letter Generation Service."""

import logging

from app.services.ai_client import get_ai_client, CHAT_MODEL

logger = logging.getLogger(__name__)


async def generate_cover_letter(
    resume_data: dict,
    job_description: str,
    company: str,
    role: str,
) -> str:
    """
    Generate a tailored cover letter.
    
    Returns: Cover letter text (250-400 words).
    """
    client = get_ai_client()

    # Build experience summary
    exp_summary = ""
    for exp in resume_data.get("experience", [])[:3]:
        title = exp.get("title", "")
        co = exp.get("company", "")
        highlights = exp.get("highlights", [])
        exp_summary += f"- {title} at {co}: {'; '.join(highlights[:2])}\n"

    # Build projects summary
    proj_summary = ""
    for proj in resume_data.get("projects", [])[:3]:
        name = proj.get("name", "")
        desc = proj.get("description", "")
        proj_summary += f"- {name}: {desc}\n"

    skills = ", ".join(resume_data.get("skills", [])[:15])

    prompt = f"""Write a professional cover letter for the following job application.

COMPANY: {company}
ROLE: {role}

JOB DESCRIPTION:
{job_description[:2500]}

MY BACKGROUND:
Skills: {skills}

Experience:
{exp_summary}

Projects:
{proj_summary}

REQUIREMENTS:
1. 250-400 words
2. Professional but genuine tone
3. NO generic filler phrases like "I am writing to express my interest"
4. Open with a compelling hook related to the company or role
5. Highlight 2-3 specific experiences/projects that match the job
6. Show knowledge of the company
7. End with a clear call to action
8. Do NOT fabricate any experience or skills

Write the cover letter now:"""

    try:
        response = await client.chat.completions.create(
            model=CHAT_MODEL,
            messages=[
                {
                    "role": "system",
                    "content": (
                        "You write compelling, professional cover letters. "
                        "You never use generic phrases or fabricate experience. "
                        "Every letter is specifically tailored to the company and role."
                    ),
                },
                {"role": "user", "content": prompt},
            ],
            temperature=0.5,
        )
        return response.choices[0].message.content.strip()

    except Exception as e:
        logger.error(f"Cover letter generation failed: {e}")
        return f"[Error generating cover letter: {e}]"
