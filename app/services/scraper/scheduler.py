"""Job scraping scheduler using APScheduler."""

from __future__ import annotations

import logging
import yaml
from pathlib import Path
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.services.scraper.greenhouse import GreenhouseScraper
from app.services.scraper.lever import LeverScraper
from app.models.job import Job
from app.database import async_session

logger = logging.getLogger(__name__)

SOURCES_FILE = Path(__file__).resolve().parent.parent.parent.parent / "job_sources.yaml"


def load_job_sources() -> dict:
    """Load job sources configuration from YAML file."""
    if not SOURCES_FILE.exists():
        logger.warning(f"Job sources file not found: {SOURCES_FILE}")
        return {}
    with open(SOURCES_FILE, "r") as f:
        return yaml.safe_load(f) or {}


async def run_scrape_cycle() -> dict:
    """
    Execute a full scraping cycle across all configured sources.
    Returns summary of results.
    """
    sources = load_job_sources()
    results = {"greenhouse": 0, "lever": 0, "duplicates_skipped": 0, "errors": []}

    # Greenhouse
    gh_config = sources.get("greenhouse", {})
    gh_companies = gh_config.get("companies", [])
    gh_keywords = gh_config.get("keywords", [])
    gh_scraper = GreenhouseScraper(keywords=gh_keywords)

    for company in gh_companies:
        try:
            jobs = await gh_scraper.fetch_jobs(company)
            saved = await _save_jobs(jobs)
            results["greenhouse"] += saved
            results["duplicates_skipped"] += len(jobs) - saved
        except Exception as e:
            msg = f"Greenhouse/{company}: {e}"
            logger.error(msg)
            results["errors"].append(msg)

    # Lever
    lv_config = sources.get("lever", {})
    lv_companies = lv_config.get("companies", [])
    lv_keywords = lv_config.get("keywords", [])
    lv_scraper = LeverScraper(keywords=lv_keywords)

    for company in lv_companies:
        try:
            jobs = await lv_scraper.fetch_jobs(company)
            saved = await _save_jobs(jobs)
            results["lever"] += saved
            results["duplicates_skipped"] += len(jobs) - saved
        except Exception as e:
            msg = f"Lever/{company}: {e}"
            logger.error(msg)
            results["errors"].append(msg)

    total = results["greenhouse"] + results["lever"]
    logger.info(
        f"Scrape cycle complete: {total} new jobs, "
        f"{results['duplicates_skipped']} duplicates skipped"
    )
    return results


async def _save_jobs(jobs: list[dict]) -> int:
    """Save new jobs to database, skip duplicates by apply_url. Returns count saved."""
    saved = 0
    async with async_session() as session:
        for job_data in jobs:
            # Check for duplicate
            result = await session.execute(
                select(Job).where(Job.apply_url == job_data["apply_url"])
            )
            if result.scalar_one_or_none() is not None:
                continue

            job = Job(**job_data)
            session.add(job)
            saved += 1

        await session.commit()
    return saved
