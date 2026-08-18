
import re
from datetime import datetime


MONTHS = {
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
    "On-site",
    "Hybrid",
    "Remote",
}


MONTH_NAMES = (
    "Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec"
    "|January|February|March|April|May|June|July|August"
    "|September|October|November|December"
)


def clean_lines(text: str):
    """Return non-empty cleaned lines."""

    lines = []

    for line in text.splitlines():

        line = line.strip()

        if not line:
            continue

        lines.append(line)

    return lines


def parse_date(date_text: str):
    """Parse LinkedIn dates such as 'Jan 2024' or 'January 2024'."""

    if not date_text:
        return None, None

    short_match = re.search(
        r"\b(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\s+(\d{4})\b",
        date_text,
        re.IGNORECASE,
    )

    if short_match:

        month_text = short_match.group(1).title()
        year = int(short_match.group(2))

        month = MONTHS.get(month_text)

        if month:
            return month, year

    long_match = re.search(
        r"\b(January|February|March|April|May|June|July|August|September|October|November|December)\s+(\d{4})\b",
        date_text,
        re.IGNORECASE,
    )

    if long_match:

        month_text = long_match.group(1)
        year = int(long_match.group(2))

        try:

            month = datetime.strptime(
                month_text,
                "%B",
            ).month

            return month, year

        except ValueError:
            pass

    return None, None


def extract_dates(text: str):
    """Extract month/year dates from text."""

    pattern = re.compile(
        r"\b("
        r"Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec"
        r"|January|February|March|April|May|June|July|August"
        r"|September|October|November|December"
        r")\s+\d{4}\b",
        re.IGNORECASE,
    )

    return pattern.findall(text)


def extract_year_ranges(text: str):
    """
    Extract simple LinkedIn year ranges such as:

        1997 – Present
        2001 - 2005
        1997–Present
    """

    pattern = re.compile(
        r"\b(19|20)\d{2}\s*[–—-]\s*(Present|Current|\b(?:19|20)\d{2})\b",
        re.IGNORECASE,
    )

    matches = pattern.finditer(text)

    results = []

    for match in matches:

        full_text = match.group(0)

        results.append(full_text.strip())

    return results


def calculate_duration(
    start_month,
    start_year,
    end_month=None,
    end_year=None,
):
    """Calculate employment duration."""

    if not start_year:
        return None

    if not start_month:
        start_month = 1

    if end_year:

        if not end_month:
            end_month = 1

        total_months = (
            (end_year - start_year) * 12
            + (end_month - start_month)
        )

    else:

        now = datetime.now()

        total_months = (
            (now.year - start_year) * 12
            + (now.month - start_month)
        )

    if total_months < 0:
        return None

    years = total_months // 12
    months = total_months % 12

    if years == 0:

        if months == 1:
            return "1 month"

        return f"{months} months"

    if months == 0:

        if years == 1:
            return "1 year"

        return f"{years} years"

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


def parse_month_year_from_range(date_text: str):
    """
    Parse ranges such as:

        Oct 2025 - Present
        Jan 2022 - Oct 2025
        1997 – Present
    """

    if not date_text:
        return {
            "start_date": None,
            "end_date": None,
            "start_month": None,
            "start_year": None,
            "end_month": None,
            "end_year": None,
            "currently_working": False,
        }

    current = re.search(
        r"\b(19|20)(\d{2})\s*[–—-]\s*(Present|Current)\b",
        date_text,
        re.IGNORECASE,
    )

    if current:

        start_year = int(
            current.group(1) + current.group(2)
        )

        return {
            "start_date": str(start_year),
            "end_date": "Present",
            "start_month": None,
            "start_year": start_year,
            "end_month": None,
            "end_year": None,
            "currently_working": True,
        }

    month_range = re.search(
        rf"("
        rf"{MONTH_NAMES}"
        rf")\s+(\d{{4}})"
        rf"\s*[–—-]\s*"
        rf"(Present|Current|"
        rf"{MONTH_NAMES}\s+\d{{4}})",
        date_text,
        re.IGNORECASE,
    )

    if month_range:

        start_text = (
            month_range.group(1)
            + " "
            + month_range.group(2)
        )

        end_text = month_range.group(3)

        start_month, start_year = parse_date(
            start_text
        )

        if end_text.lower() in {
            "present",
            "current",
        }:

            return {
                "start_date": start_text,
                "end_date": "Present",
                "start_month": start_month,
                "start_year": start_year,
                "end_month": None,
                "end_year": None,
                "currently_working": True,
            }

        end_month, end_year = parse_date(
            end_text
        )

        return {
            "start_date": start_text,
            "end_date": end_text,
            "start_month": start_month,
            "start_year": start_year,
            "end_month": end_month,
            "end_year": end_year,
            "currently_working": False,
        }

    year_range = re.search(
        r"\b((?:19|20)\d{2})\s*[–—-]\s*(Present|Current|(?:19|20)\d{2})\b",
        date_text,
        re.IGNORECASE,
    )

    if year_range:

        start_year = int(year_range.group(1))
        end_text = year_range.group(2)

        if end_text.lower() in {
            "present",
            "current",
        }:

            return {
                "start_date": str(start_year),
                "end_date": "Present",
                "start_month": None,
                "start_year": start_year,
                "end_month": None,
                "end_year": None,
                "currently_working": True,
            }

        end_year = int(end_text)

        return {
            "start_date": str(start_year),
            "end_date": end_text,
            "start_month": None,
            "start_year": start_year,
            "end_month": None,
            "end_year": end_year,
            "currently_working": False,
        }

    return {
        "start_date": None,
        "end_date": None,
        "start_month": None,
        "start_year": None,
        "end_month": None,
        "end_year": None,
        "currently_working": False,
    }


def is_date_line(line: str):
    """Return True when a line contains an experience date range."""

    if not line:
        return False

    if re.search(
        r"\b(?:19|20)\d{2}\s*[–—-]\s*(?:Present|Current|(?:19|20)\d{2})\b",
        line,
        re.IGNORECASE,
    ):
        return True

    if re.search(
        rf"\b(?:{MONTH_NAMES})\s+\d{{4}}\s*[–—-]\s*(?:Present|Current|(?:{MONTH_NAMES})\s+\d{{4}})\b",
        line,
        re.IGNORECASE,
    ):
        return True

    return False


def remove_duration_from_date(line: str):
    """
    Remove LinkedIn's duration suffix.

    Example:

        Oct 2025 - Present · 11 mos

    becomes:

        Oct 2025 - Present
    """

    if not line:
        return line

    return re.split(
        r"\s+·\s+",
        line,
        maxsplit=1,
    )[0].strip()


def extract_duration_from_line(line: str):
    """
    Extract LinkedIn's displayed duration.

    Example:

        Oct 2025 - Present · 11 mos

    returns:

        11 mos
    """

    if not line:
        return None

    match = re.search(
        r"·\s*(.+)$",
        line,
    )

    if match:

        value = match.group(1).strip()

        if value:
            return value

    return None


def parse_experience(raw_text: str):
    """
    Parse the first Experience entry.

    Supports two common structures.

    Structure A:

        Nations Lending
        Full-time · 4 yrs 8 mos
        Vice President of Information Security
        Oct 2025 - Present · 11 mos
        ...

    Structure B:

        Founding Director Information and Innovation and Maine Cyber Security Cluster
        University of Southern Maine
        1997 – Present
        USM Portland Maine
    """

    if not raw_text:
        return None

    lines = clean_lines(raw_text)

    if not lines:
        return None

    print("Parsing structured Experience data...")

    # =========================================================
    # Remove obvious trailing content
    # =========================================================

    cleaned_lines = []

    stop_words = {
        "More profiles for you",
        "About",
        "Accessibility",
        "Community Guidelines",
        "Privacy & Terms",
    }

    for line in lines:

        if line in stop_words:
            break

        cleaned_lines.append(line)

    lines = cleaned_lines

    if not lines:
        return None

    # =========================================================
    # First try to identify a date line
    # =========================================================

    date_index = None
    date_line = None

    for index, line in enumerate(lines):

        if is_date_line(line):

            date_index = index
            date_line = line

            break

    # =========================================================
    # STRUCTURE B
    #
    # Title
    # Company
    # 1997 – Present
    # Location
    #
    # This is Glenn's format.
    # =========================================================

    if (
        date_index is not None
        and date_index >= 2
        and "·" not in lines[date_index]
    ):

        title_candidate = lines[date_index - 2]
        company_candidate = lines[date_index - 1]

        # Make sure these aren't obvious metadata lines.
        if (
            title_candidate not in EMPLOYMENT_TYPES
            and company_candidate not in EMPLOYMENT_TYPES
            and title_candidate not in LOCATION_TYPES
            and company_candidate not in LOCATION_TYPES
        ):

            parsed_range = parse_month_year_from_range(
                date_line
            )

            location_candidate = None

            if date_index + 1 < len(lines):

                possible_location = lines[
                    date_index + 1
                ]

                if (
                    possible_location
                    not in EMPLOYMENT_TYPES
                    and possible_location
                    not in LOCATION_TYPES
                    and not possible_location.startswith("Skills:")
                    and possible_location
                    not in {
                        "More profiles for you",
                        "About",
                    }
                ):
                    location_candidate = possible_location

            result = {
                "company_name": company_candidate,
                "job_title": title_candidate,
                "employment_type": None,
                "start_date": parsed_range[
                    "start_date"
                ],
                "end_date": parsed_range[
                    "end_date"
                ],
                "duration": None,
                "location": location_candidate,
                "location_type": None,
                "currently_working": parsed_range[
                    "currently_working"
                ],
            }

            # Calculate duration for year-only dates.
            result["duration"] = calculate_duration(
                parsed_range["start_month"],
                parsed_range["start_year"],
                parsed_range["end_month"],
                parsed_range["end_year"],
            )

            print()
            print("========== STRUCTURED EXPERIENCE ==========")

            for key, value in result.items():

                print(f"{key}: {value}")

            print("============================================")

            return result

    # =========================================================
    # STRUCTURE A
    #
    # Find company + employment type + title + date.
    # =========================================================

    employment_type = None
    company_name = None
    job_title = None
    location = None
    location_type = None

    # ---------------------------------------------------------
    # Employment type
    # ---------------------------------------------------------

    for line in lines:

        for employment in EMPLOYMENT_TYPES:

            if line == employment:

                employment_type = employment
                break

            if line.startswith(
                employment + " ·"
            ):

                employment_type = employment
                break

        if employment_type:
            break

    # ---------------------------------------------------------
    # Date information
    # ---------------------------------------------------------

    dates = []

    for line in lines:

        if is_date_line(line):

            dates.append(line)

    start_date = None
    end_date = None
    displayed_duration = None
    currently_working = False

    if dates:

        first_date_line = dates[0]

        displayed_duration = (
            extract_duration_from_line(
                first_date_line
            )
        )

        clean_date_line = remove_duration_from_date(
            first_date_line
        )

        parsed_range = parse_month_year_from_range(
            clean_date_line
        )

        start_date = parsed_range["start_date"]
        end_date = parsed_range["end_date"]

        currently_working = parsed_range[
            "currently_working"
        ]

    # ---------------------------------------------------------
    # Find company/title around first date
    # ---------------------------------------------------------

    if dates:

        first_date_index = lines.index(
            dates[0]
        )

        before_date = lines[
            :first_date_index
        ]

        # Search backwards for employment type.
        employment_index = None

        for index in range(
            len(before_date) - 1,
            -1,
            -1,
        ):

            line = before_date[index]

            if (
                line in EMPLOYMENT_TYPES
                or any(
                    line.startswith(
                        value + " ·"
                    )
                    for value in EMPLOYMENT_TYPES
                )
            ):

                employment_index = index
                break

        if employment_index is not None:

            # Usually company is immediately before
            # employment type.
            if employment_index > 0:

                company_name = before_date[
                    employment_index - 1
                ]

            # Usually title is immediately before
            # date.
            if employment_index + 1 < len(before_date):

                job_title = before_date[
                    employment_index + 1
                ]

        else:

            # David-style current position:
            #
            # Company
            # Full-time · ...
            # Job title
            # Date
            #
            if len(before_date) >= 2:

                possible_employment_line = before_date[
                    -2
                ]

                possible_company = before_date[
                    -3
                ] if len(before_date) >= 3 else None

                possible_title = before_date[
                    -1
                ]

                if possible_employment_line:

                    for employment in EMPLOYMENT_TYPES:

                        if possible_employment_line.startswith(
                            employment
                        ):

                            employment_type = employment

                            if possible_company:
                                company_name = (
                                    possible_company
                                )

                            job_title = possible_title

                            break

    # ---------------------------------------------------------
    # Fallback: company/title from first lines
    # ---------------------------------------------------------

    if not company_name and len(lines) >= 1:

        first_line = lines[0]

        if first_line not in EMPLOYMENT_TYPES:

            company_name = first_line

    if not job_title:

        for index, line in enumerate(lines):

            if is_date_line(line):

                if index > 0:

                    candidate = lines[index - 1]

                    if candidate not in EMPLOYMENT_TYPES:

                        job_title = candidate

                break

    # ---------------------------------------------------------
    # Location
    # ---------------------------------------------------------

    for index, line in enumerate(lines):

        if line in LOCATION_TYPES:

            location_type = line

            continue

        if line.endswith(
            " · Remote"
        ):

            parts = line.split(
                " · ",
                1,
            )

            if len(parts) == 2:

                location = parts[0].strip()
                location_type = parts[1].strip()

                break

        if line.endswith(
            " · Hybrid"
        ):

            parts = line.split(
                " · ",
                1,
            )

            if len(parts) == 2:

                location = parts[0].strip()
                location_type = parts[1].strip()

                break

        if line.endswith(
            " · On-site"
        ):

            parts = line.split(
                " · ",
                1,
            )

            if len(parts) == 2:

                location = parts[0].strip()
                location_type = parts[1].strip()

                break

    # ---------------------------------------------------------
    # Look after date for location
    # ---------------------------------------------------------

    if dates:

        date_index = lines.index(
            dates[0]
        )

        for candidate in lines[
            date_index + 1:
            date_index + 4
        ]:

            if (
                candidate.startswith("Skills:")
                or candidate in LOCATION_TYPES
                or " · " in candidate
            ):
                continue

            if is_date_line(candidate):
                continue

            if (
                candidate != company_name
                and candidate != job_title
                and candidate not in EMPLOYMENT_TYPES
            ):

                # Avoid obvious profile metadata.
                if (
                    len(candidate) < 150
                    and "skills" not in candidate.lower()
                ):

                    location = candidate

                    break

    # ---------------------------------------------------------
    # Calculate duration
    # ---------------------------------------------------------

    start_month = None
    start_year = None
    end_month = None
    end_year = None

    if start_date:

        start_month, start_year = parse_date(
            start_date
        )

    if end_date:

        end_month, end_year = parse_date(
            end_date
        )

    duration = calculate_duration(
        start_month,
        start_year,
        end_month,
        end_year,
    )

    # Prefer LinkedIn's displayed duration
    # because it is what LinkedIn actually shows.
    if displayed_duration:

        duration = displayed_duration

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
