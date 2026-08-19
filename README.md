# Job Ingestion Pipeline

A resilient Python-based job ingestion service that consumes a public job-board RSS feed, normalizes listings, stores them in SQLite, and exposes them through a FastAPI API.

## Live Demo

- Health: `https://joblist-pipeline.onrender.com/health`
- Jobs: `https://joblist-pipeline.onrender.com/api/jobs`
- API Docs: `https://joblist-pipeline.onrender.com/docs`

## Architecture

Jobicy RSS Feed
↓
HTTPX Fetcher
↓
Retry + Exponential Backoff
↓
RSS Parser
↓
Validation + Normalization
↓
SQLite
↓
FastAPI
↓
API Consumers

## Features

- Public RSS job ingestion
- Source-specific data normalization
- SQLite persistence
- Duplicate prevention using source + external ID
- Bounded retries
- Exponential backoff with jitter
- Conservative request pacing
- Circuit breaker for persistent source failures
- Last-known-good data retained during source outages
- Input validation
- Structured logging
- FastAPI endpoints and OpenAPI documentation

## API Endpoints

### `GET /health`

Returns application health, stored job count, and circuit-breaker state.

### `GET /api/jobs`

Returns stored job listings.

Optional parameters:

- `limit`
- `category`

Example:

```text
GET /api/jobs?limit=10
GET /api/jobs?category=Engineering
```

### `POST /api/ingest`

Triggers an ingestion run from the configured RSS source.

## Failure Handling

Transient failures are retried using bounded exponential backoff with jitter.

Persistent failures cause the circuit breaker to open. While the circuit is open, the system avoids repeatedly contacting the failing source and continues serving the last known-good dataset stored in SQLite.

After the recovery timeout, the circuit enters a half-open state and probes the source again. A successful request closes the circuit.

## Data Model

Each job is normalized into a common internal structure:

source
external_id
title
company
location
job_type
category
url
description
published_at

This keeps the application independent of the source-specific RSS field names.

## Technology

- Python
- FastAPI
- HTTPX
- feedparser
- Pydantic
- SQLite

## Running Locally

Create and activate a virtual environment:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

Install dependencies:

```powershell
pip install -r requirements.txt
```

Start the API:

```powershell
uvicorn app.main:app --reload
```

Open:

http://127.0.0.1:8000/docs

## Scope and Ethical Boundary

The live demonstration uses a public job-board RSS feed rather than attempting to bypass anti-bot controls on restricted production platforms.

The system is designed around responsible ingestion: conservative pacing, bounded retries, caching of previously obtained data, and explicit failure handling. It does not attempt to defeat CAPTCHA, access controls, or platform restrictions.

For production use against restricted sources, authorized APIs or other permitted access mechanisms should be preferred.
