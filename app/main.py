"""FastAPI application entry point."""

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger

from app.config import settings
from app.database import init_db
from app.routers import jobs, resume, applications, ai, dashboard
from app.services.scraper.scheduler import run_scrape_cycle

# Configure logging
logging.basicConfig(
    level=logging.DEBUG if settings.DEBUG else logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger(__name__)

# Scheduler
scheduler = AsyncIOScheduler()


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Startup and shutdown lifecycle."""
    # Startup
    settings.ensure_dirs()
    await init_db()
    logger.info("Database initialized")

    # Schedule daily job scraping
    scheduler.add_job(
        run_scrape_cycle,
        CronTrigger(hour=settings.SCRAPE_SCHEDULE_HOUR),
        id="daily_scrape",
        name="Daily Job Scrape",
        replace_existing=True,
    )
    scheduler.start()
    logger.info(f"Scheduler started — daily scrape at {settings.SCRAPE_SCHEDULE_HOUR}:00")

    yield

    # Shutdown
    scheduler.shutdown(wait=False)
    logger.info("Scheduler stopped")


app = FastAPI(
    title=settings.APP_NAME,
    description="Personal AI-powered Job Acquisition Assistant",
    version="1.0.0",
    lifespan=lifespan,
)

# Mount static files
app.mount("/static", StaticFiles(directory="app/static"), name="static")

# Register routers
app.include_router(dashboard.router)
app.include_router(jobs.router)
app.include_router(resume.router)
app.include_router(applications.router)
app.include_router(ai.router)
