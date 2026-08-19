# Architecture Decisions

## 1. Detection Surface

Production job platforms can identify automated clients through multiple signals rather than a single bot-detection mechanism.

Relevant detection surfaces include:

- Browser automation indicators such as `navigator.webdriver` and other headless-browser characteristics.
- TLS/client fingerprints such as JA3-style fingerprinting.
- IP reputation and excessive request volume.
- Missing or inconsistent HTTP headers and cookies.
- Unusual request timing, repeated navigation patterns, and high-frequency pagination.
- CAPTCHA and other automated-access challenges.

The live demonstration does not attempt to bypass these controls. It uses Jobicy's public RSS feed as a low-risk, machine-readable source.

The ingestion client identifies itself with a stable User-Agent and uses conservative request pacing rather than attempting to disguise automation.

## 2. Ingestion Strategy

The demo uses the Jobicy public RSS feed as its primary source.

The ingestion flow is:

```text
Jobicy RSS
    ↓
HTTPX
    ↓
RSS Parser
    ↓
Validation
    ↓
Normalization
    ↓
SQLite
    ↓
FastAPI
```

HTTPX is responsible for HTTP communication, while `feedparser` converts the RSS response into structured Python entries.

The application uses bounded retries with exponential backoff and jitter for transient failures. Requests are paced to avoid unnecessary load on the source.

The system does not use proxy rotation or stealth plugins in the live demo. Those mechanisms are not necessary for the permitted RSS source and would not be used to circumvent access controls.

For a production system supporting multiple authorized sources, each source would be isolated behind its own source adapter so that one source's failure does not require changes to the downstream normalization and storage layers.

## 3. Resilience

Several failure modes are explicitly handled.

### Transient failures

HTTP failures such as server errors and rate limiting trigger bounded retries with exponential backoff and jitter.

### Persistent failures

A circuit breaker tracks consecutive ingestion failures.

```text
CLOSED
  ↓ repeated failures
OPEN
  ↓ recovery timeout
HALF_OPEN
  ↓
success → CLOSED
failure → OPEN
```

When the circuit is open, the application stops repeatedly contacting the failing source.

### Empty or invalid responses

A successful HTTP response is not automatically considered a successful ingestion.

The pipeline validates that:

- The RSS feed contains entries.
- Jobs have a title.
- Jobs have a URL.
- Jobs have an external identifier.

An empty or invalid result is treated as an ingestion failure rather than replacing previously valid data.

### Last-known-good data

SQLite retains previously ingested jobs. If the source becomes unavailable, the existing dataset remains available to the API rather than being overwritten by an empty response.

### Duplicate prevention

Jobs use a unique `(source, external_id)` constraint. Re-ingesting the same RSS entries therefore updates existing records instead of creating duplicates.

## 4. Where I Would Stop

The project deliberately does not attempt to bypass platform protections on restricted services such as LinkedIn, Indeed, or other production job platforms that prohibit or restrict automated access.

The live demo uses a public RSS source specifically because it provides a permitted and low-risk way to demonstrate the ingestion architecture.

The technical boundary is:

- Prefer official APIs, public RSS feeds, exports, or explicitly authorized access.
- Respect published rate limits and access policies.
- Do not bypass CAPTCHA or authentication controls.
- Do not use stealth techniques or proxy rotation specifically to defeat access restrictions.
- If a source begins blocking automated access and no authorized fallback exists, stop ingestion for that source and continue serving previously obtained data where appropriate.

The architecture is designed so that restricted sources can be disabled or replaced without affecting the downstream normalization, storage, and API layers.

## Production Considerations

SQLite was selected for the demonstration because the dataset is small and it keeps deployment simple.

For production, persistent managed PostgreSQL storage would be preferable to support durable storage, concurrent workers, and horizontal scaling.

Similarly, the in-memory circuit breaker used by the single-instance demo would need shared state or a distributed mechanism if the application were deployed across multiple workers or instances.
