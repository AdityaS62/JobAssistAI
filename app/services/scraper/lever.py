"""Lever job board scraper using public API."""

import logging
from bs4 import BeautifulSoup
from app.services.scraper.base import BaseScraper

logger = logging.getLogger(__name__)

# Lever exposes a public postings API
LEVER_API = "https://api.lever.co/v0/postings/{company}"


class LeverScraper(BaseScraper):
    """Scrapes job listings from Lever public API."""

    async def fetch_jobs(self, company: str) -> list[dict]:
        """Fetch all matching jobs for a company from Lever."""
        url = LEVER_API.format(company=company)
        data = await self._get_json(url)

        if not data or not isinstance(data, list):
            logger.info(f"No jobs found for {company} on Lever")
            return []

        jobs = []
        for item in data:
            title = item.get("text", "")
            if not self._matches_keywords(title):
                continue

            # Extract location from categories
            categories = item.get("categories", {})
            location = categories.get("location", "")
            team = categories.get("team", "")
            commitment = categories.get("commitment", "")

            # Description
            description_html = item.get("descriptionPlain", "")
            additional_html = item.get("additionalPlain", "")
            description = f"{description_html}\n\n{additional_html}".strip()

            # Use lists as tags from Lever
            lists = item.get("lists", [])
            skills = []
            for lst in lists:
                skill_text = lst.get("text", "")
                if skill_text:
                    # Extract bullet items from list content
                    content = lst.get("content", "")
                    if content:
                        soup = BeautifulSoup(content, "html.parser")
                        items = [li.get_text(strip=True) for li in soup.find_all("li")]
                        skills.extend(items[:5])

            apply_url = item.get("hostedUrl", "") or item.get("applyUrl", "")
            created_at = item.get("createdAt", 0)

            # Convert epoch ms to date string
            posted_date = ""
            if created_at:
                from datetime import datetime, timezone
                dt = datetime.fromtimestamp(created_at / 1000, tz=timezone.utc)
                posted_date = dt.strftime("%Y-%m-%d")

            dept_tags = [t for t in [team, commitment] if t]

            jobs.append(
                self._normalize_job(
                    company=company,
                    role=title,
                    location=location,
                    description=description,
                    skills=dept_tags + skills[:5],
                    apply_url=apply_url,
                    source="lever",
                    posted_date=posted_date,
                )
            )

        logger.info(f"Found {len(jobs)} matching jobs for {company} on Lever")
        return jobs
