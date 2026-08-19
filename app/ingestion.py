import logging
import time
import feedparser

from app.rss_fetcher import RSS_URL
from app.resilience import fetch_with_retry, FetchError
from app.normalizer import normalize_job, save_jobs
from app.database import get_connection

logger = logging.getLogger(__name__)


def validate_jobs(jobs):
    valid_jobs = []

    for job in jobs:
        if not job.title:
            continue

        if not job.url:
            continue

        if not job.external_id:
            continue

        valid_jobs.append(job)

    if not valid_jobs:
        raise FetchError("No valid jobs after normalization")

    return valid_jobs


def get_cached_job_count():
    connection = get_connection()

    result = connection.execute(
        "SELECT COUNT(*) AS count FROM jobs"
    ).fetchone()

    connection.close()

    return result["count"]


def ingest_jobs():
    start = time.time()

    logger.info("Starting ingestion from Jobicy")

    try:
        xml = fetch_with_retry(RSS_URL)

        feed = feedparser.parse(xml)

        if not feed.entries:
            raise FetchError("Feed returned zero jobs")

        jobs = [
            normalize_job(entry)
            for entry in feed.entries
        ]

        valid_jobs = validate_jobs(jobs)

        save_jobs(valid_jobs)

        duration = time.time() - start

        logger.info(
            "Ingestion successful: %s jobs processed in %.2fs",
            len(valid_jobs),
            duration
        )

        return {
            "status": "success",
            "source": "jobicy",
            "jobs_processed": len(valid_jobs),
            "cached_jobs": get_cached_job_count(),
            "duration_seconds": round(duration, 2)
        }

    except FetchError as error:

        logger.error("Ingestion failed: %s", error)

        return {
            "status": "degraded",
            "source": "jobicy",
            "error": str(error),
            "cached_jobs": get_cached_job_count()
        }