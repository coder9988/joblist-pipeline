from fastapi import FastAPI, Query
from fastapi.responses import HTMLResponse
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
@app.get("/", response_class=HTMLResponse)
def home():
    return """
    <!DOCTYPE html>
    <html>
    <head>
        <title>Job Ingestion Pipeline</title>
        <style>
            body {
                font-family: Arial, sans-serif;
                max-width: 900px;
                margin: 60px auto;
                padding: 0 20px;
                line-height: 1.6;
            }

            h1 {
                margin-bottom: 5px;
            }

            .subtitle {
                color: #555;
            }

            .links {
                display: flex;
                gap: 15px;
                margin: 30px 0;
            }

            .button {
                padding: 12px 18px;
                background: #222;
                color: white;
                text-decoration: none;
                border-radius: 6px;
            }

            .section {
                margin-top: 35px;
            }

            code {
                background: #f3f3f3;
                padding: 3px 6px;
                border-radius: 4px;
            }
        </style>
    </head>

    <body>

        <h1>Job Ingestion Pipeline</h1>

        <p class="subtitle">
            A resilient Python-based job ingestion service using
            FastAPI, RSS, HTTPX and SQLite.
        </p>

        <div class="links">
            <a class="button" href="/api/jobs">
                View Jobs
            </a>

            <a class="button" href="/docs">
                API Documentation
            </a>

            <a class="button" href="/health">
                Health Check
            </a>
        </div>

        <div class="section">
            <h2>Live Data Source</h2>
            <p>
                Job listings are ingested from the public Jobicy RSS feed
                and normalized into a common internal job model.
            </p>
        </div>

        <div class="section">
            <h2>Architecture</h2>

            <p>
                Jobicy RSS → HTTPX → RSS Parser →
                Validation → Normalization → SQLite → FastAPI
            </p>
        </div>

        <div class="section">
            <h2>Resilience Features</h2>

            <ul>
                <li>Bounded retries</li>
                <li>Exponential backoff with jitter</li>
                <li>Conservative request pacing</li>
                <li>Circuit breaker</li>
                <li>Last-known-good data retention</li>
                <li>Input validation</li>
                <li>Duplicate prevention</li>
            </ul>
        </div>

        <div class="section">
            <h2>API Endpoints</h2>

            <ul>
                <li><code>GET /api/jobs</code> — retrieve stored jobs</li>
                <li><code>POST /api/ingest</code> — trigger ingestion</li>
                <li><code>GET /health</code> — service health</li>
                <li><code>GET /docs</code> — interactive API documentation</li>
            </ul>
        </div>

        <div class="section">
            <h2>Scope</h2>

            <p>
                The live demonstration uses a public RSS source rather
                than attempting to bypass anti-bot protections on
                restricted production job platforms.
            </p>
        </div>

    </body>
    </html>
    """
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