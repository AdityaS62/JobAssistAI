"""Cold Email Generation Service for recruiter/hiring manager outreach."""

from __future__ import annotations

import logging
import json

from app.services.ai_client import get_ai_client, CHAT_MODEL, extract_json

logger = logging.getLogger(__name__)

EMAIL_TYPES = {
    "recruiter": "Write a cold outreach email to a recruiter at the company.",
    "hiring_manager": "Write a cold outreach email to the hiring manager for this role.",
    "follow_up": "Write a professional follow-up email after applying for this role.",
}


async def generate_cold_email(
    company: str,
    role: str,
    key_projects: list[str],
    email_type: str = "recruiter",
    resume_data: dict | None = None,
) -> dict:
    """
    Generate a cold email with subject, body, and signature.
    
    Args:
        company: Target company name.
        role: Target role title. 
        key_projects: List of the user's key projects to highlight.
        email_type: One of "recruiter", "hiring_manager", "follow_up".
        resume_data: Optional parsed resume data for context.
    
    Returns: {"subject": "...", "body": "...", "signature": "...", "email_type": "..."}
    """
    client = get_ai_client()

    type_instruction = EMAIL_TYPES.get(email_type, EMAIL_TYPES["recruiter"])

    skills_ctx = ""
    if resume_data:
        skills = resume_data.get("skills", [])[:10]
        skills_ctx = f"My key skills: {', '.join(skills)}"

    projects_text = "\n".join(f"- {p}" for p in key_projects[:5]) if key_projects else "Not specified"

    prompt = f"""{type_instruction}

COMPANY: {company}
ROLE: {role}

MY KEY PROJECTS:
{projects_text}

{skills_ctx}

REQUIREMENTS:
1. Subject line: Concise, specific, NOT generic or clickbaity
2. Body: 100-200 words max
3. Professional but personable tone
4. Mention 1-2 specific projects that are relevant
5. Show genuine interest in the company's work
6. Clear ask (e.g., "Would love to connect" or "Looking forward to hearing back")
7. Do NOT be pushy or overly salesy
8. Include a simple signature block with [Your Name] placeholder

Return ONLY valid JSON:
{{
  "subject": "email subject line",
  "body": "full email body",
  "signature": "signature block"
}}"""

    try:
        response = await client.chat.completions.create(
            model=CHAT_MODEL,
            messages=[
                {
                    "role": "system",
                    "content": (
                        "You write professional networking emails. "
                        "You are concise, genuine, and never pushy. Return only valid JSON."
                    ),
                },
                {"role": "user", "content": prompt},
            ],
            temperature=0.5,
        )

        result = extract_json(response.choices[0].message.content)
        result["email_type"] = email_type
        return result

    except Exception as e:
        logger.error(f"Cold email generation failed: {e}")
        return {
            "subject": f"Regarding {role} position at {company}",
            "body": f"[Error generating email: {e}]",
            "signature": "[Your Name]",
            "email_type": email_type,
        }
