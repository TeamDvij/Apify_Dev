from pathlib import Path
import json

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates


BASE_DIR = Path(__file__).resolve().parent

app = FastAPI(
    title="Mock LinkedIn",
    version="1.0.0"
)

templates = Jinja2Templates(
    directory=str(BASE_DIR / "templates")
)

with open(
    BASE_DIR / "profiles.json",
    "r",
    encoding="utf-8"
) as file:
    profiles = json.load(file)


@app.get("/")
def home():
    return {
        "message": "Mock LinkedIn is running",
        "profiles": len(profiles)
    }


@app.get(
    "/profile/{profile_id}",
    response_class=HTMLResponse
)
async def profile(
    request: Request,
    profile_id: int
):

    profile_data = next(
        (
            profile
            for profile in profiles
            if profile["id"] == profile_id
        ),
        None
    )

    if profile_data is None:
        raise HTTPException(
            status_code=404,
            detail="Profile not found"
        )

    return templates.TemplateResponse(
    request=request,
    name="profile.html",
    context={
        "profile": profile_data
    }
)


@app.get("/api/profile/{profile_id}")
def profile_json(profile_id: int):

    profile_data = next(
        (
            profile
            for profile in profiles
            if profile["id"] == profile_id
        ),
        None
    )

    if profile_data is None:
        raise HTTPException(
            status_code=404,
            detail="Profile not found"
        )

    return profile_data