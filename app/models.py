from pydantic import BaseModel
from datetime import datetime


class Job(BaseModel):
    source: str
    external_id: str
    title: str
    company: str | None = None
    location: str | None = None
    job_type: str | None = None
    category: str | None = None
    url: str
    description: str | None = None
    published_at: datetime | None = None