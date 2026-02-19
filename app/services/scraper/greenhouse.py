"""Greenhouse job board scraper using public API."""

import logging
from bs4 import BeautifulSoup
from app.services.scraper.base import BaseScraper

logger = logging.getLogger(__name__)

# Greenhouse exposes a public JSON API for job boards
GREENHOUSE_API = "https://boards-api.greenhouse.io/v1/boards/{company}/jobs"


class GreenhouseScraper(BaseScraper):
    """Scrapes job listings from Greenhouse public API."""

    async def fetch_jobs(self, company: str) -> list[dict]:
        """Fetch all matching jobs for a company from Greenhouse."""
        url = GREENHOUSE_API.format(company=company) + "?content=true"
        data = await self._get_json(url)

        if not data or "jobs" not in data:
            logger.info(f"No jobs found for {company} on Greenhouse")
            return []

        jobs = []
        for item in data["jobs"]:
            title = item.get("title", "")
            if not self._matches_keywords(title):
                continue

            # Extract location
            location_data = item.get("location", {})
            location = location_data.get("name", "") if isinstance(location_data, dict) else ""

            # Extract description (HTML -> text)
            description_html = item.get("content", "")
            description = ""
            if description_html:
                soup = BeautifulSoup(description_html, "html.parser")
                description = soup.get_text(separator="\n", strip=True)

            # Extract departments as rough skill categories
            departments = [d.get("name", "") for d in item.get("departments", [])]

            apply_url = item.get("absolute_url", "")
            updated_at = item.get("updated_at", "")

            jobs.append(
                self._normalize_job(
                    company=company,
                    role=title,
                    location=location,
                    description=description,
                    skills=departments,
                    apply_url=apply_url,
                    source="greenhouse",
                    posted_date=updated_at[:10] if updated_at else "",
                )
            )

        logger.info(f"Found {len(jobs)} matching jobs for {company} on Greenhouse")
        return jobs
