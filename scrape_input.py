import asyncio
import csv
import json
from pathlib import Path
from urllib.parse import urlparse

from playwright.async_api import async_playwright


OUTPUT_CSV = "scraped_profiles.csv"
OUTPUT_JSON = "scraped_profiles.json"


def validate_url(url: str) -> bool:
    """
    Basic URL validation.
    """
    try:
        parsed = urlparse(url)

        return parsed.scheme in ("http", "https") and bool(parsed.netloc)

    except Exception:
        return False


def read_csv_urls(csv_path: str) -> list[str]:
    """
    Read profile URLs from a CSV file.

    Expected column:
    profile_url
    """

    urls = []

    path = Path(csv_path)

    if not path.exists():
        raise FileNotFoundError(
            f"CSV file not found: {csv_path}"
        )

    with path.open(
        "r",
        encoding="utf-8-sig",
        newline=""
    ) as file:

        reader = csv.DictReader(file)

        if not reader.fieldnames:
            raise ValueError(
                "CSV file does not contain headers."
            )

        # Support a few common column names
        possible_columns = [
            "profile_url",
            "url",
            "linkedin_url",
            "profile"
        ]

        selected_column = None

        for column in possible_columns:

            if column in reader.fieldnames:
                selected_column = column
                break

        if selected_column is None:
            raise ValueError(
                "CSV must contain one of these columns: "
                "profile_url, url, linkedin_url, profile"
            )

        for row in reader:

            url = (row.get(selected_column) or "").strip()

            if not url:
                continue

            if validate_url(url):
                urls.append(url)
            else:
                print(f"Skipping invalid URL: {url}")

    return urls


def get_urls_from_input(
    url: str | None = None,
    csv_path: str | None = None
) -> list[str]:

    if url and csv_path:
        raise ValueError(
            "Provide either URL or CSV, not both."
        )

    if not url and not csv_path:
        raise ValueError(
            "Provide either a URL or CSV file."
        )

    if url:

        url = url.strip()

        if not validate_url(url):
            raise ValueError(
                "Invalid URL."
            )

        return [url]

    return read_csv_urls(csv_path)


async def extract_profile(page, url: str) -> dict:

    print(f"\nScraping: {url}")

    try:

        await page.goto(
            url,
            wait_until="domcontentloaded",
            timeout=60000
        )

        await page.wait_for_timeout(500)

        # -------------------------------
        # Basic profile
        # -------------------------------

        name = ""

        if await page.locator("h1").count():
            name = (
                await page.locator("h1")
                .first
                .inner_text()
            )

        headline = ""

        if await page.locator(".headline").count():
            headline = (
                await page.locator(".headline")
                .first
                .inner_text()
            )

        # -------------------------------
        # About
        # -------------------------------

        about = ""

        about_card = page.locator(
            "div.card"
        ).filter(
            has_text="About"
        ).first

        if await about_card.count():

            paragraphs = about_card.locator("p")

            if await paragraphs.count():

                about = (
                    await paragraphs.last.inner_text()
                )

        # -------------------------------
        # Location
        # -------------------------------

        location = ""

        if await page.locator(
            ".profile-header .muted"
        ).count():

            location = (
                await page.locator(
                    ".profile-header .muted"
                )
                .first
                .inner_text()
            )

        # -------------------------------
        # Industry
        # -------------------------------

        industry = ""

        header_texts = await page.locator(
            ".profile-header p"
        ).all_inner_texts()

        if len(header_texts) >= 2:
            industry = header_texts[-1].strip()

        # -------------------------------
        # Current Position
        # -------------------------------

        current_position = {}

        current_card = page.locator(
            "div.card"
        ).filter(
            has_text="Current Position"
        ).first

        if await current_card.count():

            title_locator = current_card.locator(
                ".job-title"
            )

            company_locator = current_card.locator(
                ".company"
            )

            paragraphs = current_card.locator("p")

            current_position = {
                "title": (
                    await title_locator.first.inner_text()
                    if await title_locator.count()
                    else ""
                ),
                "company": (
                    await company_locator.first.inner_text()
                    if await company_locator.count()
                    else ""
                ),
                "location": (
                    await paragraphs.first.inner_text()
                    if await paragraphs.count()
                    else ""
                )
            }

        # -------------------------------
        # Experience
        # -------------------------------

        experience = []

        experience_card = page.locator(
            "div.card"
        ).filter(
            has_text="Experience"
        ).first

        if await experience_card.count():

            items = experience_card.locator(
                ".item"
            )

            count = await items.count()

            for i in range(count):

                item = items.nth(i)

                title = ""
                company = ""
                location_value = ""
                dates = ""
                description = ""

                title_locator = item.locator(
                    ".job-title"
                )

                company_locator = item.locator(
                    ".company"
                )

                paragraphs = item.locator("p")

                if await title_locator.count():
                    title = await title_locator.first.inner_text()

                if await company_locator.count():
                    company = await company_locator.first.inner_text()

                paragraph_count = await paragraphs.count()

                if paragraph_count >= 1:
                    location_value = (
                        await paragraphs.nth(0).inner_text()
                    )

                if paragraph_count >= 2:
                    dates = (
                        await paragraphs.nth(1).inner_text()
                    )

                if paragraph_count >= 3:
                    description = (
                        await paragraphs.nth(2).inner_text()
                    )

                experience.append({
                    "title": title,
                    "company": company,
                    "location": location_value,
                    "dates": dates,
                    "description": description
                })

        # -------------------------------
        # Education
        # -------------------------------

        education = []

        education_card = page.locator(
            "div.card"
        ).filter(
            has_text="Education"
        ).first

        if await education_card.count():

            items = education_card.locator(
                ".item"
            )

            count = await items.count()

            for i in range(count):

                item = items.nth(i)

                school = ""
                degree = ""
                field_of_study = ""

                school_locator = item.locator(
                    ".job-title"
                )

                paragraphs = item.locator("p")

                if await school_locator.count():
                    school = (
                        await school_locator.first.inner_text()
                    )

                paragraph_count = await paragraphs.count()

                if paragraph_count >= 1:
                    degree = (
                        await paragraphs.nth(0).inner_text()
                    )

                if paragraph_count >= 2:
                    field_of_study = (
                        await paragraphs.nth(1).inner_text()
                    )

                education.append({
                    "school": school,
                    "degree": degree,
                    "field_of_study": field_of_study
                })

        # -------------------------------
        # Skills
        # -------------------------------

        skills = []

        skills_card = page.locator(
            "div.card"
        ).filter(
            has_text="Skills"
        ).first

        if await skills_card.count():

            skills = await skills_card.locator(
                ".skill"
            ).all_inner_texts()

            skills = [
                skill.strip()
                for skill in skills
                if skill.strip()
            ]

        # -------------------------------
        # Certifications
        # -------------------------------

        certifications = []

        cert_card = page.locator(
            "div.card"
        ).filter(
            has_text="Certifications"
        ).first

        if await cert_card.count():

            items = cert_card.locator(
                ".item"
            )

            count = await items.count()

            for i in range(count):

                item = items.nth(i)

                strong = item.locator("strong")
                paragraphs = item.locator("p")

                name = ""
                issuer = ""

                if await strong.count():
                    name = await strong.first.inner_text()

                if await paragraphs.count():
                    issuer = await paragraphs.first.inner_text()

                certifications.append({
                    "name": name,
                    "issuer": issuer
                })

        # -------------------------------
        # Languages
        # -------------------------------

        languages = []

        languages_card = page.locator(
            "div.card"
        ).filter(
            has_text="Languages"
        ).first

        if await languages_card.count():

            languages = await languages_card.locator(
                ".skill"
            ).all_inner_texts()

        # -------------------------------
        # Courses
        # -------------------------------

        courses = []

        courses_card = page.locator(
            "div.card"
        ).filter(
            has_text="Courses"
        ).first

        if await courses_card.count():

            items = courses_card.locator(
                ".item"
            )

            count = await items.count()

            for i in range(count):

                item = items.nth(i)

                strong = item.locator("strong")
                paragraphs = item.locator("p")

                name = ""
                provider = ""

                if await strong.count():
                    name = await strong.first.inner_text()

                if await paragraphs.count():
                    provider = await paragraphs.first.inner_text()

                courses.append({
                    "name": name,
                    "provider": provider
                })

        # -------------------------------
        # Projects
        # -------------------------------

        projects = []

        projects_card = page.locator(
            "div.card"
        ).filter(
            has_text="Projects"
        ).first

        if await projects_card.count():

            items = projects_card.locator(
                ".item"
            )

            count = await items.count()

            for i in range(count):

                item = items.nth(i)

                strong = item.locator("strong")
                paragraphs = item.locator("p")

                project_name = ""
                description = ""

                if await strong.count():
                    project_name = await strong.first.inner_text()

                if await paragraphs.count():
                    description = await paragraphs.first.inner_text()

                projects.append({
                    "name": project_name,
                    "description": description
                })

        # -------------------------------
        # Stats
        # -------------------------------

        followers = ""
        connections = ""

        stat_blocks = page.locator(
            ".stat"
        )

        stat_count = await stat_blocks.count()

        for i in range(stat_count):

            stat = stat_blocks.nth(i)

            text = (
                await stat.inner_text()
            ).strip()

            if "Followers" in text:
                parts = text.splitlines()

                if parts:
                    followers = parts[0].strip()

            elif "Connections" in text:
                parts = text.splitlines()

                if parts:
                    connections = parts[0].strip()

        # -------------------------------
        # Final result
        # -------------------------------

        result = {
            "profile_url": url,
            "full_name": name,
            "headline": headline,
            "location": location,
            "industry": industry,
            "about": about,

            "current_position": current_position,

            "experience": experience,
            "education": education,
            "skills": skills,
            "certifications": certifications,
            "languages": languages,
            "courses": courses,
            "projects": projects,

            "followers": followers,
            "connections": connections
        }

        print(
            f"Successfully scraped: {name}"
        )

        return result

    except Exception as exc:

        print(
            f"Failed to scrape {url}: {exc}"
        )

        return {
            "profile_url": url,
            "error": str(exc)
        }


def save_results(results: list[dict]):

    # ---------------------------
    # JSON
    # ---------------------------

    with open(
        OUTPUT_JSON,
        "w",
        encoding="utf-8"
    ) as file:

        json.dump(
            results,
            file,
            indent=2,
            ensure_ascii=False
        )

    # ---------------------------
    # CSV
    # ---------------------------

    csv_rows = []

    for result in results:

        row = {
            "profile_url":
                result.get("profile_url", ""),

            "full_name":
                result.get("full_name", ""),

            "headline":
                result.get("headline", ""),

            "location":
                result.get("location", ""),

            "industry":
                result.get("industry", ""),

            "about":
                result.get("about", ""),

            "current_position":
                json.dumps(
                    result.get(
                        "current_position",
                        {}
                    ),
                    ensure_ascii=False
                ),

            "experience":
                json.dumps(
                    result.get(
                        "experience",
                        []
                    ),
                    ensure_ascii=False
                ),

            "education":
                json.dumps(
                    result.get(
                        "education",
                        []
                    ),
                    ensure_ascii=False
                ),

            "skills":
                ", ".join(
                    result.get(
                        "skills",
                        []
                    )
                ),

            "certifications":
                json.dumps(
                    result.get(
                        "certifications",
                        []
                    ),
                    ensure_ascii=False
                ),

            "languages":
                ", ".join(
                    result.get(
                        "languages",
                        []
                    )
                ),

            "courses":
                json.dumps(
                    result.get(
                        "courses",
                        []
                    ),
                    ensure_ascii=False
                ),

            "projects":
                json.dumps(
                    result.get(
                        "projects",
                        []
                    ),
                    ensure_ascii=False
                ),

            "followers":
                result.get(
                    "followers",
                    ""
                ),

            "connections":
                result.get(
                    "connections",
                    ""
                ),

            "error":
                result.get(
                    "error",
                    ""
                )
        }

        csv_rows.append(row)

    fieldnames = list(
        csv_rows[0].keys()
    ) if csv_rows else [
        "profile_url"
    ]

    with open(
        OUTPUT_CSV,
        "w",
        encoding="utf-8",
        newline=""
    ) as file:

        writer = csv.DictWriter(
            file,
            fieldnames=fieldnames
        )

        writer.writeheader()

        writer.writerows(csv_rows)

    print(
        f"\nJSON saved to: {OUTPUT_JSON}"
    )

    print(
        f"CSV saved to: {OUTPUT_CSV}"
    )


async def scrape_urls(urls: list[str]):

    results = []

    async with async_playwright() as p:

        browser = await p.chromium.launch(
            headless=False
        )

        page = await browser.new_page()

        for index, url in enumerate(
            urls,
            start=1
        ):

            print(
                f"\n[{index}/{len(urls)}]"
            )

            result = await extract_profile(
                page,
                url
            )

            results.append(result)

        await browser.close()

    save_results(results)


async def main():

    print("\n==============================")
    print("       PROFILE SCRAPER")
    print("==============================")

    print("\n1. Scrape single URL")
    print("2. Scrape URLs from CSV")

    choice = input(
        "\nSelect option (1/2): "
    ).strip()

    if choice == "1":

        url = input(
            "\nEnter profile URL: "
        ).strip()

        urls = get_urls_from_input(
            url=url
        )

    elif choice == "2":

        csv_path = input(
            "\nEnter CSV file path: "
        ).strip()

        urls = get_urls_from_input(
            csv_path=csv_path
        )

    else:

        print("Invalid option.")
        return

    if not urls:

        print(
            "No valid URLs found."
        )

        return

    print(
        f"\nTotal URLs to scrape: {len(urls)}"
    )

    await scrape_urls(urls)


if __name__ == "__main__":

    asyncio.run(main())