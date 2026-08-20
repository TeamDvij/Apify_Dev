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


# ============================================================
# BASIC TEXT CLEANING
# ============================================================

def clean_lines(text):
    if not text:
        return []

    return [
        line.strip()
        for line in text.splitlines()
        if line.strip()
    ]


# ============================================================
# DATE EXTRACTION
# ============================================================

def extract_date_range(text):
    if not text:
        return None, None, False

    text = text.replace("–", "-")
    text = text.replace("—", "-")
    text = text.replace("·", "-")

    # --------------------------------------------------------
    # Month names
    # --------------------------------------------------------

    month_names = (
        r"(?:Jan(?:uary)?|"
        r"Feb(?:ruary)?|"
        r"Mar(?:ch)?|"
        r"Apr(?:il)?|"
        r"May|"
        r"Jun(?:e)?|"
        r"Jul(?:y)?|"
        r"Aug(?:ust)?|"
        r"Sep(?:tember)?|"
        r"Oct(?:ober)?|"
        r"Nov(?:ember)?|"
        r"Dec(?:ember)?)"
    )

    month_year = rf"{month_names}\s+\d{{4}}"

    # Examples:
    #
    # June 2025 - Present
    # Jun 2025 - Present
    # June 2025 - August 2025
    # Jun 2025 - Aug 2025
    #

    match = re.search(
        rf"({month_year})\s*-\s*"
        rf"(Present|Current|{month_year})",
        text,
        re.IGNORECASE,
    )

    if match:

        start = match.group(1).strip()
        end = match.group(2).strip()

        if end.lower() in ("present", "current"):
            return start, "Present", True

        return start, end, False

    # --------------------------------------------------------
    # Month/year with LinkedIn style separator
    #
    # Example:
    # June 2025 · Present
    # --------------------------------------------------------

    match = re.search(
        rf"({month_year})\s*(?:-|·)\s*"
        rf"(Present|Current|{month_year})",
        text,
        re.IGNORECASE,
    )

    if match:

        start = match.group(1).strip()
        end = match.group(2).strip()

        if end.lower() in ("present", "current"):
            return start, "Present", True

        return start, end, False

    # --------------------------------------------------------
    # Year only
    #
    # Example:
    # 2025 - Present
    # --------------------------------------------------------

    year_match = re.search(
        r"\b(\d{4})\s*(?:-|·)\s*"
        r"(Present|Current|\d{4})\b",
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


# ============================================================
# PARSE MONTH + YEAR
# ============================================================

def parse_month_year(value):
    if not value:
        return None, None

    match = re.search(
        r"(Jan(?:uary)?|"
        r"Feb(?:ruary)?|"
        r"Mar(?:ch)?|"
        r"Apr(?:il)?|"
        r"May|"
        r"Jun(?:e)?|"
        r"Jul(?:y)?|"
        r"Aug(?:ust)?|"
        r"Sep(?:tember)?|"
        r"Oct(?:ober)?|"
        r"Nov(?:ember)?|"
        r"Dec(?:ember)?)"
        r"\s+(\d{4})",
        value,
        re.IGNORECASE,
    )

    if not match:
        return None, None

    month_text = match.group(1).lower()

    months = {
        "jan": 1,
        "january": 1,
        "feb": 2,
        "february": 2,
        "mar": 3,
        "march": 3,
        "apr": 4,
        "april": 4,
        "may": 5,
        "jun": 6,
        "june": 6,
        "jul": 7,
        "july": 7,
        "aug": 8,
        "august": 8,
        "sep": 9,
        "september": 9,
        "oct": 10,
        "october": 10,
        "nov": 11,
        "november": 11,
        "dec": 12,
        "december": 12,
    }

    month = months.get(month_text)

    year = int(match.group(2))

    return month, year


# ============================================================
# PARSE YEAR
# ============================================================

def parse_year(value):
    if not value:
        return None

    match = re.search(r"\b(\d{4})\b", value)

    if match:
        return int(match.group(1))

    return None


# ============================================================
# CALCULATE DURATION
# ============================================================

def calculate_duration(start_date, end_date):

    if not start_date:
        return None

    start_month, start_year = parse_month_year(
        start_date
    )

    # --------------------------------------------------------
    # Month/year format
    # --------------------------------------------------------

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

    # --------------------------------------------------------
    # Year-only format
    # --------------------------------------------------------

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


# ============================================================
# FIND EMPLOYMENT TYPE
# ============================================================

def find_employment_type(lines):

    for line in lines:

        normalized = line.lower().strip()

        for employment in EMPLOYMENT_TYPES:

            if employment.lower() == normalized:
                return employment

    return None


# ============================================================
# FIND LOCATION TYPE
# ============================================================

def find_location_type(lines):

    for line in lines:

        normalized = line.lower().strip()

        for location_type in LOCATION_TYPES:

            if location_type.lower() == normalized:
                return location_type

    return None


# ============================================================
# FIND LOCATION
# ============================================================

def find_location(lines, job_title=None):

    location_words = [
        "united states",
        "india",
        "ohio",
        "maine",
        "portland",
        "new york",
        "california",
        "texas",
        "pune",
        "mumbai",
        "nashik",
        "delhi",
        "bangalore",
        "bengaluru",
        "hyderabad",
        "chennai",
        "area",
        "metropolitan",
    ]

    for line in lines:

        cleaned = line.strip()

        if not cleaned:
            continue

        if job_title and cleaned.lower() == job_title.lower():
            continue

        lower = cleaned.lower()

        if "skills:" in lower:
            continue

        if lower in (
            "remote",
            "hybrid",
            "on-site",
            "onsite",
        ):
            continue

        if any(
            word in lower
            for word in location_words
        ):
            return cleaned

    return None


# ============================================================
# FIND FIRST DATE LINE
# ============================================================

def find_date_information(lines):

    for index, line in enumerate(lines):

        start, end, current = extract_date_range(
            line
        )

        if start:

            return (
                index,
                start,
                end,
                current,
            )

    return (
        None,
        None,
        None,
        False,
    )


# ============================================================
# PARSE EXPERIENCE
# ============================================================

def parse_experience(raw_text):

    """
    Parse the first LinkedIn Experience entry.

    IMPORTANT:
    This is a normal synchronous function.
    Do NOT use:

        await parse_experience(...)

    Call it using:

        parse_experience(...)
    """

    if not raw_text:
        return None

    lines = clean_lines(raw_text)

    if not lines:
        return None

    print()
    print("Parsing structured Experience data...")

    print()
    print("========== PARSER INPUT ==========")

    for index, line in enumerate(lines):

        print(f"{index}: {line}")

    print("===================================")

    # ========================================================
    # FIND DATE
    # ========================================================

    (
        date_line_index,
        start_date,
        end_date,
        currently_working,
    ) = find_date_information(lines)

    if date_line_index is None:

        print()
        print("No date range found.")
        print()
        print(
            "The LinkedIn page text was successfully "
            "read, but no supported experience date "
            "format was detected."
        )

        return None

    # ========================================================
    # EMPLOYMENT TYPE
    # ========================================================

    employment_type = find_employment_type(
        lines
    )

    # ========================================================
    # LOCATION TYPE
    # ========================================================

    location_type = find_location_type(
        lines
    )

    # ========================================================
    # COMPANY + JOB TITLE
    # ========================================================

    company_name = None
    job_title = None

    before_date = lines[:date_line_index]

    # --------------------------------------------------------
    # Try to identify employment type position
    #
    # Company
    # Full-time
    # Job Title
    # Date
    # --------------------------------------------------------

    employment_index = None

    for index, line in enumerate(before_date):

        if (
            employment_type
            and line.lower().strip()
            == employment_type.lower()
        ):

            employment_index = index
            break

    if employment_index is not None:

        if employment_index >= 1:

            company_name = (
                before_date[
                    employment_index - 1
                ]
            )

        if (
            employment_index + 1
            < len(before_date)
        ):

            job_title = (
                before_date[
                    employment_index + 1
                ]
            )

    # --------------------------------------------------------
    # Normal format:
    #
    # Job Title
    # Company
    # Date
    # Location
    # --------------------------------------------------------

    if not company_name or not job_title:

        if len(before_date) >= 2:

            possible_title = before_date[-2]
            possible_company = before_date[-1]

            if (
                possible_title
                not in EMPLOYMENT_TYPES
                and possible_company
                not in EMPLOYMENT_TYPES
            ):

                job_title = (
                    job_title
                    or possible_title
                )

                company_name = (
                    company_name
                    or possible_company
                )

    # --------------------------------------------------------
    # Alternative:
    #
    # Company
    # Job Title
    # Date
    # --------------------------------------------------------

    if (
        (not company_name or not job_title)
        and len(before_date) >= 2
    ):

        company_name = (
            company_name
            or before_date[-2]
        )

        job_title = (
            job_title
            or before_date[-1]
        )

    # ========================================================
    # CLEAN VALUES
    # ========================================================

    if job_title in EMPLOYMENT_TYPES:
        job_title = None

    if company_name in EMPLOYMENT_TYPES:
        company_name = None

    # ========================================================
    # LOCATION
    # ========================================================

    after_date = lines[
        date_line_index + 1:
    ]

    location = find_location(
        after_date,
        job_title,
    )

    if not location:

        location = find_location(
            lines,
            job_title,
        )

    # ========================================================
    # DURATION
    # ========================================================

    duration = calculate_duration(
        start_date,
        end_date,
    )

    # ========================================================
    # RESULT
    # ========================================================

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
    print(
        "========== STRUCTURED EXPERIENCE =========="
    )

    for key, value in result.items():

        print(
            f"{key}: {value}"
        )

    print(
        "============================================"
    )

    return result