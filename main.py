import csv
import io
import json
import uuid
from urllib.parse import urlparse

from openpyxl import Workbook

from fastapi import (
    FastAPI,
    HTTPException,
    UploadFile,
    File,
)

from fastapi.middleware.cors import CORSMiddleware

from fastapi.responses import (
    FileResponse,
    StreamingResponse,
)

from app.config import settings
from app.db import (
    init_db,
    get_connection,
    get_job_details,
)

from app.queue import add_job
from app.schemas import ScrapeRequest


# =========================================================
# APPLICATION
# =========================================================

app = FastAPI(
    title=settings.APP_NAME,
    version="1.0.0",
)


# =========================================================
# CORS
# =========================================================

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:3000",
        "http://localhost:5173",
        "http://localhost:5500",
        "http://127.0.0.1:5500",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# =========================================================
# STARTUP
# =========================================================

@app.on_event("startup")
def startup():
    init_db()


# =========================================================
# NORMALIZE LINKEDIN URL
# =========================================================

def normalize_linkedin_url(url: str):

    if not url:
        return None

    url = url.strip()

    if not url:
        return None

    if not url.lower().startswith(
        ("http://", "https://")
    ):
        url = "https://" + url

    try:
        parsed = urlparse(url)
    except Exception:
        return None

    hostname = (
        parsed.hostname or ""
    ).lower()

    if hostname.startswith("www."):
        hostname = hostname[4:]

    if hostname != "linkedin.com":
        return None

    path = parsed.path.strip("/")

    if not path.lower().startswith("in/"):
        return None

    profile_id = path[3:].strip("/")

    if not profile_id:
        return None

    return (
        "https://www.linkedin.com/in/"
        + profile_id
    )


# =========================================================
# ROOT
# =========================================================

@app.get("/")
def root():

    return {
        "name": settings.APP_NAME,
        "status": "running",
    }


# =========================================================
# HEALTH
# =========================================================

@app.get("/health")
def health():

    return {
        "status": "healthy",
    }


# =========================================================
# DEMO
# =========================================================

@app.get("/demo")
def demo():

    return FileResponse(
        "demo/index.html"
    )


# =========================================================
# SINGLE PROFILE
# =========================================================

@app.post("/scrape")
def create_scrape_job(
    request: ScrapeRequest
):

    profile_url = normalize_linkedin_url(
        str(request.profile_url)
    )

    if not profile_url:

        raise HTTPException(
            status_code=400,
            detail="Invalid LinkedIn profile URL.",
        )

    connection = get_connection()

    try:

        # Prevent duplicate active/completed jobs
        existing = connection.execute(
            """
            SELECT id, status
            FROM jobs
            WHERE profile_url = ?
              AND status IN (
                  'queued',
                  'processing',
                  'completed'
              )
            ORDER BY id DESC
            LIMIT 1
            """,
            (profile_url,),
        ).fetchone()

        if existing:

            return {
                "status": "duplicate",
                "message": (
                    "Profile already exists."
                ),
                "job_id": existing["id"],
                "profile_url": profile_url,
                "existing_status": existing["status"],
            }

        cursor = connection.execute(
            """
            INSERT INTO jobs (
                profile_url,
                status
            )
            VALUES (?, 'queued')
            """,
            (profile_url,),
        )

        job_id = cursor.lastrowid

        connection.commit()

    finally:

        connection.close()

    add_job(job_id)

    return {
        "job_id": job_id,
        "status": "queued",
        "profile_url": profile_url,
    }


# =========================================================
# BULK CSV UPLOAD
# =========================================================

@app.post("/scrape-csv")
async def scrape_csv(
    file: UploadFile = File(...)
):

    # -----------------------------------------------------
    # Validate file
    # -----------------------------------------------------

    if not file.filename:

        raise HTTPException(
            status_code=400,
            detail="No file provided.",
        )

    if not file.filename.lower().endswith(".csv"):

        raise HTTPException(
            status_code=400,
            detail="Please upload a CSV file.",
        )

    # -----------------------------------------------------
    # Read CSV
    # -----------------------------------------------------

    contents = await file.read()

    if not contents:

        raise HTTPException(
            status_code=400,
            detail="CSV file is empty.",
        )

    try:

        text = contents.decode(
            "utf-8-sig"
        )

    except UnicodeDecodeError:

        raise HTTPException(
            status_code=400,
            detail="CSV must be UTF-8 encoded.",
        )

    reader = csv.DictReader(
        io.StringIO(text)
    )

    if not reader.fieldnames:

        raise HTTPException(
            status_code=400,
            detail="CSV file has no header.",
        )

    # -----------------------------------------------------
    # Find linkedin_url column
    # -----------------------------------------------------

    linkedin_column = None

    for field in reader.fieldnames:

        if (
            field
            and field.strip().lower()
            == "linkedin_url"
        ):

            linkedin_column = field
            break

    if linkedin_column is None:

        raise HTTPException(
            status_code=400,
            detail=(
                "CSV must contain a "
                "'linkedin_url' column."
            ),
        )

    # =====================================================
    # INPUT PROCESSING
    # =====================================================

    input_urls = []
    seen_urls = set()

    total_input_rows = 0
    invalid_urls = 0
    duplicate_urls = 0

    for row in reader:

        total_input_rows += 1

        raw_url = row.get(
            linkedin_column
        )

        normalized_url = normalize_linkedin_url(
            raw_url or ""
        )

        # Invalid URL
        if not normalized_url:

            invalid_urls += 1
            continue

        # Duplicate inside THIS CSV
        if normalized_url in seen_urls:

            duplicate_urls += 1
            continue

        seen_urls.add(
            normalized_url
        )

        # Preserve input order
        input_urls.append(
            normalized_url
        )

    if not input_urls:

        raise HTTPException(
            status_code=400,
            detail="No valid LinkedIn URLs found.",
        )

    # =====================================================
    # CREATE BATCH
    # =====================================================

    batch_id = str(
        uuid.uuid4()
    )

    connection = get_connection()

    created_jobs = []

    try:

        for profile_url in input_urls:

            # -------------------------------------------------
            # Check existing job from previous batches.
            #
            # We DO NOT copy previous results.
            #
            # The current batch must represent the current
            # uploaded input.
            # -------------------------------------------------

            existing = connection.execute(
                """
                SELECT id, status
                FROM jobs
                WHERE profile_url = ?
                  AND status IN (
                      'queued',
                      'processing'
                  )
                ORDER BY id DESC
                LIMIT 1
                """,
                (profile_url,),
            ).fetchone()

            if existing:

                # There is already an active job.
                # Create a failed job in this batch instead
                # of creating another scraping request.
                cursor = connection.execute(
                    """
                    INSERT INTO jobs (
                        profile_url,
                        status,
                        batch_id,
                        error,
                        completed_at
                    )
                    VALUES (
                        ?,
                        'failed',
                        ?,
                        ?,
                        CURRENT_TIMESTAMP
                    )
                    """,
                    (
                        profile_url,
                        batch_id,
                        (
                            "Profile already has an active "
                            "scraping job."
                        ),
                    ),
                )

                job_id = cursor.lastrowid

                created_jobs.append(
                    {
                        "job_id": job_id,
                        "profile_url": profile_url,
                        "batch_id": batch_id,
                        "status": "failed",
                    }
                )

                continue

            # -------------------------------------------------
            # Create fresh job for THIS batch
            # -------------------------------------------------

            cursor = connection.execute(
                """
                INSERT INTO jobs (
                    profile_url,
                    status,
                    batch_id
                )
                VALUES (
                    ?,
                    'queued',
                    ?
                )
                """,
                (
                    profile_url,
                    batch_id,
                ),
            )

            job_id = cursor.lastrowid

            created_jobs.append(
                {
                    "job_id": job_id,
                    "profile_url": profile_url,
                    "batch_id": batch_id,
                    "status": "queued",
                }
            )

        connection.commit()

    finally:

        connection.close()

    # =====================================================
    # ADD ONLY QUEUED JOBS TO WORKER QUEUE
    # =====================================================

    for job in created_jobs:

        if job["status"] == "queued":

            add_job(
                job["job_id"]
            )

    # =====================================================
    # RESPONSE
    # =====================================================

    return {
        "batch_id": batch_id,
        "status": "queued",
        "summary": {
            "input_rows": total_input_rows,
            "valid_urls": len(input_urls),
            "duplicates_removed": duplicate_urls,
            "invalid_urls": invalid_urls,
            "output_rows": len(created_jobs),
        },
        "jobs": created_jobs,
    }


# =========================================================
# GET SINGLE JOB
# =========================================================

@app.get("/jobs/{job_id}")
def get_job(
    job_id: int
):

    job = get_job_details(
        job_id
    )

    if job is None:

        raise HTTPException(
            status_code=404,
            detail="Job not found",
        )

    if job.get("result"):

        try:

            job["result"] = json.loads(
                job["result"]
            )

        except (
            json.JSONDecodeError,
            TypeError,
        ):

            pass

    return job


# =========================================================
# GET BATCH STATUS
# =========================================================

@app.get(
    "/batches/{batch_id}"
)
def get_batch_status(
    batch_id: str
):

    connection = get_connection()

    try:

        rows = connection.execute(
            """
            SELECT
                id,
                profile_url,
                status,
                result,
                error,
                created_at,
                completed_at
            FROM jobs
            WHERE batch_id = ?
            ORDER BY id ASC
            """,
            (batch_id,),
        ).fetchall()

    finally:

        connection.close()

    if not rows:

        raise HTTPException(
            status_code=404,
            detail="Batch not found",
        )

    total = len(rows)

    completed = sum(
        1
        for row in rows
        if row["status"] == "completed"
    )

    processing = sum(
        1
        for row in rows
        if row["status"] == "processing"
    )

    queued = sum(
        1
        for row in rows
        if row["status"] == "queued"
    )

    failed = sum(
        1
        for row in rows
        if row["status"] == "failed"
    )

    progress = round(
        (
            (
                completed
                + failed
            )
            / total
        ) * 100,
        2,
    )

    if completed + failed == total:

        if failed == 0:

            batch_status = "completed"

        elif completed == 0:

            batch_status = "failed"

        else:

            batch_status = (
                "completed_with_errors"
            )

    elif processing > 0:

        batch_status = "processing"

    else:

        batch_status = "queued"

    return {
        "batch_id": batch_id,
        "status": batch_status,
        "total": total,
        "queued": queued,
        "processing": processing,
        "completed": completed,
        "failed": failed,
        "progress_percent": progress,
    }


# =========================================================
# GET ALL JOBS IN BATCH
# =========================================================

@app.get(
    "/batches/{batch_id}/jobs"
)
def get_batch_jobs(
    batch_id: str
):

    connection = get_connection()

    try:

        rows = connection.execute(
            """
            SELECT
                id,
                batch_id,
                profile_url,
                status,
                retry_count,
                max_retries,
                result,
                error,
                created_at,
                completed_at
            FROM jobs
            WHERE batch_id = ?
            ORDER BY id ASC
            """,
            (batch_id,),
        ).fetchall()

    finally:

        connection.close()

    if not rows:

        raise HTTPException(
            status_code=404,
            detail="Batch not found",
        )

    jobs = []

    for row in rows:

        result = None

        if row["result"]:

            try:

                result = json.loads(
                    row["result"]
                )

            except (
                json.JSONDecodeError,
                TypeError,
            ):

                result = row["result"]

        jobs.append(
            {
                "job_id": row["id"],
                "batch_id": row["batch_id"],
                "profile_url": row["profile_url"],
                "status": row["status"],
                "retry_count": row["retry_count"],
                "max_retries": row["max_retries"],
                "result": result,
                "error": row["error"],
                "created_at": row["created_at"],
                "completed_at": row["completed_at"],
            }
        )

    return {
        "batch_id": batch_id,
        "total_jobs": len(jobs),
        "jobs": jobs,
    }


# =========================================================
# EXPORT CURRENT BATCH TO CSV
# =========================================================

@app.get(
    "/export/{batch_id}"
)
def export_results(
    batch_id: str
):

    connection = get_connection()

    try:

        rows = connection.execute(
            """
            SELECT
                id,
                profile_url,
                status,
                result,
                error
            FROM jobs
            WHERE batch_id = ?
            ORDER BY id ASC
            """,
            (batch_id,),
        ).fetchall()

    finally:

        connection.close()

    if not rows:

        raise HTTPException(
            status_code=404,
            detail="Batch not found.",
        )

    output = io.StringIO()

    writer = csv.writer(
        output
    )

    writer.writerow([
        "linkedin_url",
        "company_name",
        "job_title",
        "employment_type",
        "start_date",
        "end_date",
        "duration",
        "location",
        "location_type",
        "currently_working",
        "status",
        "error",
    ])

    for row in rows:

        result = {}

        if row["result"]:

            try:

                result = json.loads(
                    row["result"]
                )

            except (
                json.JSONDecodeError,
                TypeError,
            ):

                result = {}

        writer.writerow([
            row["profile_url"],
            result.get(
                "company_name",
                "",
            ),
            result.get(
                "job_title",
                "",
            ),
            result.get(
                "employment_type",
                "",
            ),
            result.get(
                "start_date",
                "",
            ),
            result.get(
                "end_date",
                "",
            ),
            result.get(
                "duration",
                "",
            ),
            result.get(
                "location",
                "",
            ),
            result.get(
                "location_type",
                "",
            ),
            result.get(
                "currently_working",
                "",
            ),
            row["status"],
            row["error"] or "",
        ])

    output.seek(0)

    return StreamingResponse(
        iter([
            output.getvalue()
        ]),
        media_type="text/csv",
        headers={
            "Content-Disposition": (
                "attachment; "
                "filename=linkedin_results.csv"
            )
        },
    )


# =========================================================
# EXPORT CURRENT BATCH TO EXCEL
# =========================================================

@app.get(
    "/export-excel/{batch_id}"
)
def export_excel(
    batch_id: str
):

    connection = get_connection()

    try:

        rows = connection.execute(
            """
            SELECT
                id,
                profile_url,
                status,
                result,
                error
            FROM jobs
            WHERE batch_id = ?
            ORDER BY id ASC
            """,
            (batch_id,),
        ).fetchall()

    finally:

        connection.close()

    if not rows:

        raise HTTPException(
            status_code=404,
            detail="Batch not found.",
        )

    workbook = Workbook()

    worksheet = workbook.active

    worksheet.title = (
        "LinkedIn Results"
    )

    worksheet.append([
        "LinkedIn URL",
        "Company Name",
        "Job Title",
        "Employment Type",
        "Start Date",
        "End Date",
        "Duration",
        "Location",
        "Location Type",
        "Currently Working",
        "Status",
        "Error",
    ])

    for row in rows:

        result = {}

        if row["result"]:

            try:

                result = json.loads(
                    row["result"]
                )

            except (
                json.JSONDecodeError,
                TypeError,
            ):

                result = {}

        worksheet.append([
            row["profile_url"],
            result.get(
                "company_name",
                "",
            ),
            result.get(
                "job_title",
                "",
            ),
            result.get(
                "employment_type",
                "",
            ),
            result.get(
                "start_date",
                "",
            ),
            result.get(
                "end_date",
                "",
            ),
            result.get(
                "duration",
                "",
            ),
            result.get(
                "location",
                "",
            ),
            result.get(
                "location_type",
                "",
            ),
            result.get(
                "currently_working",
                "",
            ),
            row["status"],
            row["error"] or "",
        ])

    # -----------------------------------------------------
    # Formatting
    # -----------------------------------------------------

    worksheet.freeze_panes = "A2"

    for column in worksheet.columns:

        max_length = 0

        column_letter = (
            column[0].column_letter
        )

        for cell in column:

            if cell.value is not None:

                max_length = max(
                    max_length,
                    len(
                        str(cell.value)
                    ),
                )

        worksheet.column_dimensions[
            column_letter
        ].width = min(
            max_length + 2,
            60,
        )

    # -----------------------------------------------------
    # Create Excel in memory
    # -----------------------------------------------------

    output = io.BytesIO()

    workbook.save(
        output
    )

    output.seek(0)

    return StreamingResponse(
        output,
        media_type=(
            "application/vnd.openxmlformats-"
            "officedocument.spreadsheetml.sheet"
        ),
        headers={
            "Content-Disposition": (
                "attachment; "
                "filename=linkedin_results.xlsx"
            )
        },
    )