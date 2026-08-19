import httpx
import feedparser

RSS_URL = "https://jobicy.com/jobs/feed"

# RSS_URL = "https://jobicy.com/jobs/nonexistent-feed"

def fetch_jobs():
    response = httpx.get(
        RSS_URL,
        timeout=10.0,
        headers={
            "User-Agent": "JobIngestionDemo/1.0"
        }
    )

    response.raise_for_status()

    feed = feedparser.parse(response.text)

    return feed.entries  