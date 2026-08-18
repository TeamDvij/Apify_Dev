
import re
from datetime import datetime


EMPLOYMENT_TYPES = {
    "Full-time",
    "Part-time",
    "Self-employed",
    "Freelance",
    "Internship",
    "Apprenticeship",
    "Contract",
}


LOCATION_TYPES = {
    "Remote",
    "Hybrid",
    "On-site",
}


def clean_lines(text):
    if not text:
        return []

    return [
        re.sub(r"\s+", " ", line.strip())
        for line in text.splitlines()
        if line.strip()
    ]


def extract_date_range(text):
    if not text:
        return None, None, False

    text = text.replace("–", "-")
    text = text.replace("—", "-")

    month_pattern = (
        r"(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)"
        r"[a-z]*\s+\d{4}"
    )

    full_month_pattern = (
        r"(?:January|February|March|April|May|June|July|August|"
        r"September|October|November|December)\s+\d{4}"
    )

    combined = rf"(?:{month_pattern}|{full_month_pattern})"

    match = re.search(
        rf"({combined})\s*-\s*"
        rf"(Present|Current|{combined})",
        text,
        re.IGNORECASE,
    )

    if match:
        start = match.group(1).strip()
        end = match.group(2).strip()

        if end.lower() in ("present", "current"):
            return start, "Present", True

        return start, end, False

    year_match = re.search(
        r"\b(\d{4})\s*-\s*(Present|Current|\d{4})\b",
        text,
        re.IGNORECASE,
    )

    if year_match:
        start = year_match.group(1)
        end = year_match.group(2)

        if end.lower() in ("present", "current"):
            return start, "Present", True

        return start, end, False

    return None, None, False


def parse_month_year(value):
    if not value:
        return None, None

    match = re.search(
        r"(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)"
        r"[a-z]*\s+(\d{4})",
        value,
        re.IGNORECASE,
    )

    if match:
        months = {
            "Jan": 1,
            "Feb": 2,
            "Mar": 3,
            "Apr": 4,
            "May": 5,
            "Jun": 6,
            "Jul": 7,
            "Aug": 8,
            "Sep": 9,
            "Oct": 10,
            "Nov": 11,
            "Dec": 12,
        }

        month = months.get(match.group(1).title())
        year = int(match.group(2))

        return month, year

    return None, None


def parse_year(value):
    if not value:
        return None

    match = re.search(r"\b(\d{4})\b", value)

    if match:
        return int(match.group(1))

    return None


def calculate_duration(start_date, end_date):
    if not start_date:
        return None

    start_month, start_year = parse_month_year(
        start_date
    )

    # Month/year format
    if start_month and start_year:

        if end_date == "Present":
            now = datetime.now()

            total_months = (
                (now.year - start_year) * 12
                + (now.month - start_month)
            )

        else:
            end_month, end_year = parse_month_year(
                end_date
            )

            if not end_month or not end_year:
                return None

            total_months = (
                (end_year - start_year) * 12
                + (end_month - start_month)
            )

        if total_months < 0:
            return None

        years = total_months // 12
        months = total_months % 12

        if years == 0:
            return (
                f"{months} month"
                if months == 1
                else f"{months} months"
            )

        if months == 0:
            return (
                "1 year"
                if years == 1
                else f"{years} years"
            )

        year_text = (
            "1 year"
            if years == 1
            else f"{years} years"
        )

        month_text = (
            "1 month"
            if months == 1
            else f"{months} months"
        )

        return f"{year_text} {month_text}"

    # Year-only format
    start_year = parse_year(start_date)

    if not start_year:
        return None

    if end_date == "Present":
        end_year = datetime.now().year
    else:
        end_year = parse_year(end_date)

    if not end_year:
        return None

    years = end_year - start_year

    if years < 0:
        return None

    return (
        "1 year"
        if years == 1
        else f"{years} years"
    )


def find_employment_type(lines):
    for line in lines:
        for employment in EMPLOYMENT_TYPES:
            if employment.lower() in line.lower():
                return employment

    return None


def find_location_type(lines):
    for line in lines:
        for location_type in LOCATION_TYPES:
            if location_type.lower() in line.lower():
                return location_type

    return None


def find_location(lines, job_title):
    for line in lines:

        if line == job_title:
            continue

        lower = line.lower()

        if "skills:" in lower:
            continue

        if "remote" in lower:
            continue

        location_words = [
            "united states",
            "ohio",
            "maine",
            "portland",
            "new york",
            "california",
            "texas",
            "area",
            "metropolitan",
        ]

        if any(
            word in lower
            for word in location_words
        ):
            return line

    return None


def parse_experience(raw_text):
    """
    Parse the first LinkedIn Experience entry.

    Supports:

    Job Title
    Company
    Date
    Location

    and:

    Company
    Employment Type
    Job Title
    Date
    Location
    """

    if not raw_text:
        return None

    lines = clean_lines(raw_text)

    if not lines:
        return None

    print("Parsing structured Experience data...")

    print()
    print("========== PARSER INPUT ==========")

    for index, line in enumerate(lines):
        print(f"{index}: {line}")

    print("===================================")

    company_name = None
    job_title = None
    employment_type = None
    start_date = None
    end_date = None
    location = None
    location_type = None
    currently_working = False

    # -----------------------------------------
    # Find date range
    # -----------------------------------------

    date_line_index = None

    for index, line in enumerate(lines):

        start, end, current = extract_date_range(
            line
        )

        if start:
            start_date = start
            end_date = end
            currently_working = current
            date_line_index = index
            break

    if date_line_index is None:
        print("No date range found")
        return None

    # -----------------------------------------
    # Employment type
    # -----------------------------------------

    employment_type = find_employment_type(
        lines
    )

    # -----------------------------------------
    # Location type
    # -----------------------------------------

    location_type = find_location_type(
        lines
    )

    # -----------------------------------------
    # Determine company and job title
    # -----------------------------------------

    if date_line_index >= 2:

        before_date = lines[:date_line_index]

        # Pattern:
        #
        # Job Title
        # Company
        # Date
        #
        # Example:
        #
        # Founding Director...
        # University of Southern Maine
        # 1997 - Present

        job_title = before_date[0]
        company_name = before_date[1]

    if date_line_index >= 3:

        # Pattern:
        #
        # Company
        # Full-time
        # Job Title
        # Date
        #
        # Example:
        #
        # Nations Lending
        # Full-time
        # Vice President...
        # Oct 2025 - Present

        if employment_type:

            company_name = lines[0]
            job_title = lines[2]

    # -----------------------------------------
    # Prevent employment type being used
    # as job title
    # -----------------------------------------

    if job_title in EMPLOYMENT_TYPES:
        job_title = None

    # -----------------------------------------
    # Find location
    # -----------------------------------------

    location = find_location(
        lines[date_line_index + 1:],
        job_title,
    )

    if not location:

        location = find_location(
            lines,
            job_title,
        )

    # -----------------------------------------
    # Calculate duration
    # -----------------------------------------

    duration = calculate_duration(
        start_date,
        end_date,
    )

    # -----------------------------------------
    # Final result
    # -----------------------------------------

    result = {
        "company_name": company_name,
        "job_title": job_title,
        "employment_type": employment_type,
        "start_date": start_date,
        "end_date": end_date,
        "duration": duration,
        "location": location,
        "location_type": location_type,
        "currently_working": currently_working,
    }

    print()
    print("========== STRUCTURED EXPERIENCE ==========")

    for key, value in result.items():
        print(f"{key}: {value}")

    print("============================================")

    return result
