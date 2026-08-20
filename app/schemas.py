from pydantic import BaseModel, HttpUrl


class ScrapeRequest(BaseModel):
    profile_url: HttpUrl


class ExperienceResponse(BaseModel):
    company_name: str | None = None
    job_title: str | None = None
    employment_type: str | None = None
    start_date: str | None = None
    end_date: str | None = None
    duration: str | None = None
    location: str | None = None
    location_type: str | None = None
    currently_working: bool = False