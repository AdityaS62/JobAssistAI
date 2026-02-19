"""Base scraper class with common functionality."""

from __future__ import annotations

import logging
from abc import ABC, abstractmethod
from typing import Optional
import httpx

logger = logging.getLogger(__name__)


class BaseScraper(ABC):
    """Abstract base class for all job scrapers."""

    MAX_RETRIES = 3
    TIMEOUT = 30.0

    def __init__(self, keywords: list[str] | None = None):
        self.keywords = [k.lower() for k in (keywords or [])]

    @abstractmethod
    async def fetch_jobs(self, company: str) -> list[dict]:
        """Fetch jobs from a specific company. Returns normalized job dicts."""
        ...

    async def _get_json(self, url: str) -> Optional[dict | list]:
        """HTTP GET with retries, returns parsed JSON or None."""
        for attempt in range(1, self.MAX_RETRIES + 1):
            try:
                async with httpx.AsyncClient(timeout=self.TIMEOUT) as client:
                    resp = await client.get(url)
                    resp.raise_for_status()
                    return resp.json()
            except httpx.HTTPStatusError as e:
                logger.warning(f"HTTP {e.response.status_code} for {url} (attempt {attempt})")
                if attempt == self.MAX_RETRIES:
                    return None
            except Exception as e:
                logger.error(f"Request error for {url}: {e} (attempt {attempt})")
                if attempt == self.MAX_RETRIES:
                    return None
        return None

    def _matches_keywords(self, title: str) -> bool:
        """Check if a job title matches any configured keywords."""
        if not self.keywords:
            return True
        title_lower = title.lower()
        return any(kw in title_lower for kw in self.keywords)

    @staticmethod
    def _normalize_job(
        company: str,
        role: str,
        location: str,
        description: str,
        skills: list[str],
        apply_url: str,
        source: str,
        posted_date: str,
    ) -> dict:
        """Create a normalized job dictionary."""
        return {
            "company": company.strip(),
            "role": role.strip(),
            "location": location.strip() if location else "Remote / Not specified",
            "description": description.strip() if description else "",
            "skills": skills,
            "apply_url": apply_url.strip(),
            "source": source,
            "posted_date": posted_date,
        }
