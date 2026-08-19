from fastapi import FastAPI, Query
from app.database import get_connection, init_db
from app.ingestion import ingest_jobs
from app.resilience import circuit_breaker
import logging

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s: %(message)s"
)
app = FastAPI(
    title="Job Ingestion API",
    description="Job ingestion pipeline using a public RSS source",
    version="1.0.0"
)

init_db()

@app.post("/api/ingest")
def trigger_ingestion():
    return ingest_jobs()

@app.get("/health")
def health():

    connection = get_connection()

    result = connection.execute(
        "SELECT COUNT(*) AS count FROM jobs"
    ).fetchone()

    connection.close()

    return {
        "status": "healthy",
        "jobs_stored": result["count"],
        "circuit_breaker": circuit_breaker.state.value
    }

@app.get("/api/jobs")
def get_jobs(
    category: str | None = Query(default=None),
    limit: int = Query(default=20, ge=1, le=100)
):
    connection = get_connection()

    if category:
        rows = connection.execute(
            """
            SELECT *
            FROM jobs
            WHERE category LIKE ?
            ORDER BY published_at DESC
            LIMIT ?
            """,
            (f"%{category}%", limit)
        ).fetchall()
    else:
        rows = connection.execute(
            """
            SELECT *
            FROM jobs
            ORDER BY published_at DESC
            LIMIT ?
            """,
            (limit,)
        ).fetchall()

    connection.close()

    return {
        "count": len(rows),
        "data": [dict(row) for row in rows]
    }