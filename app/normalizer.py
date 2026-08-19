from datetime import datetime, timezone
from app.models import Job


def normalize_job(entry) -> Job:
    published_at = None

    if entry.get("published_parsed"):
        published_at = datetime(
            *entry.published_parsed[:6],
            tzinfo=timezone.utc
        )

    return Job(
        source="jobicy",
        external_id=entry.get("id") or entry.get("link"),
        title=entry.get("title", "").strip(),
        company=entry.get("job_listing_company"),
        location=entry.get("job_listing_location"),
        job_type=entry.get("job_listing_job_type"),
        category=entry.get("job_listing_category"),
        url=entry.get("link"),
        description=entry.get("summary")
    )

def save_jobs(jobs):
    from datetime import datetime, timezone
    from app.database import get_connection

    now = datetime.now(timezone.utc).isoformat()

    connection = get_connection()

    for job in jobs:
        connection.execute("""
            INSERT INTO jobs (
                source,
                external_id,
                title,
                company,
                location,
                job_type,
                category,
                url,
                description,
                published_at,
                first_seen_at,
                last_seen_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(source, external_id)
            DO UPDATE SET
                title = excluded.title,
                company = excluded.company,
                location = excluded.location,
                job_type = excluded.job_type,
                category = excluded.category,
                url = excluded.url,
                description = excluded.description,
                published_at = excluded.published_at,
                last_seen_at = excluded.last_seen_at
        """, (
            job.source,
            job.external_id,
            job.title,
            job.company,
            job.location,
            job.job_type,
            job.category,
            job.url,
            job.description,
            job.published_at.isoformat() if job.published_at else None,
            now,
            now
        ))

    connection.commit()
    connection.close()