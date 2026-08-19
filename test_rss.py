from app.rss_fetcher import fetch_jobs
from app.normalizer import normalize_job, save_jobs
from app.database import init_db

init_db()

entries = fetch_jobs()
jobs = [normalize_job(entry) for entry in entries]

save_jobs(jobs)

print(f"Processed {len(jobs)} jobs")
print("Jobs saved to database")