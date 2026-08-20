import csv
import io
import json
import uuid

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

    connection = get_connection()

    try:

        cursor = connection.execute(
            """
            INSERT INTO jobs (
                profile_url,
                status
            )
            VALUES (?, 'queued')
            """,
            (
                str(request.profile_url),
            ),
        )

        job_id = cursor.lastrowid

        connection.commit()

    finally:

        connection.close()

    add_job(job_id)

    return {
        "job_id": job_id,
        "status": "queued",
        "profile_url": str(
            request.profile_url
        ),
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
    # Read file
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

    # -----------------------------------------------------
    # Parse CSV
    # -----------------------------------------------------

    reader = csv.DictReader(
        io.StringIO(text)
    )

    if not reader.fieldnames:

        raise HTTPException(
            status_code=400,
            detail="CSV file has no header.",
        )

    # -----------------------------------------------------
    # Find LinkedIn URL column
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

    # -----------------------------------------------------
    # Generate batch ID
    #
    # We use a UUID so every CSV upload gets
    # a unique batch identifier.
    # -----------------------------------------------------

    batch_id = str(
        uuid.uuid4()
    )

    # -----------------------------------------------------
    # Create jobs
    # -----------------------------------------------------

    connection = get_connection()

    created_jobs = []

    try:

        for row in reader:

            profile_url = row.get(
                linkedin_column
            )

            if not profile_url:
                continue

            profile_url = profile_url.strip()

            if not profile_url:
                continue

            cursor = connection.execute(
                """
                INSERT INTO jobs (
                    profile_url,
                    status,
                    batch_id
                )
                VALUES (?, 'queued', ?)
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
                }
            )

        connection.commit()

    finally:

        connection.close()

    # -----------------------------------------------------
    # No valid URLs
    # -----------------------------------------------------

    if not created_jobs:

        raise HTTPException(
            status_code=400,
            detail=(
                "No valid LinkedIn URLs "
                "were found in the CSV."
            ),
        )

    # -----------------------------------------------------
    # Add jobs to queue
    # -----------------------------------------------------

    for job in created_jobs:

        add_job(
            job["job_id"]
        )

    # -----------------------------------------------------
    # Response
    # -----------------------------------------------------

    return {
        "batch_id": batch_id,
        "status": "queued",
        "total_jobs": len(
            created_jobs
        ),
        "jobs": created_jobs,
    }


# =========================================================
# GET INDIVIDUAL JOB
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

@app.get("/batches/{batch_id}")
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
            ORDER BY id
            """,
            (
                batch_id,
            ),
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
            (completed + failed)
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
            batch_status = "completed_with_errors"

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
# EXPORT CSV
# =========================================================

@app.get("/export")
def export_results():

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
            WHERE status = 'completed'
            ORDER BY id
            """
        ).fetchall()

    finally:

        connection.close()

    output = io.StringIO()

    writer = csv.writer(
        output
    )

    writer.writerow([
        "job_id",
        "profile_url",
        "company_name",
        "job_title",
        "employment_type",
        "start_date",
        "end_date",
        "duration",
        "location",
        "location_type",
        "currently_working",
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
            row["id"],
            row["profile_url"],
            result.get("company_name"),
            result.get("job_title"),
            result.get("employment_type"),
            result.get("start_date"),
            result.get("end_date"),
            result.get("duration"),
            result.get("location"),
            result.get("location_type"),
            result.get("currently_working"),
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
# EXPORT EXCEL
# =========================================================

@app.get("/export-excel")
def export_excel():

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
            WHERE status = 'completed'
            ORDER BY id
            """
        ).fetchall()

    finally:

        connection.close()

    workbook = Workbook()

    worksheet = workbook.active

    worksheet.title = "LinkedIn Results"

    worksheet.append([
        "Job ID",
        "Profile URL",
        "Company Name",
        "Job Title",
        "Employment Type",
        "Start Date",
        "End Date",
        "Duration",
        "Location",
        "Location Type",
        "Currently Working",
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
            row["id"],
            row["profile_url"],
            result.get("company_name"),
            result.get("job_title"),
            result.get("employment_type"),
            result.get("start_date"),
            result.get("end_date"),
            result.get("duration"),
            result.get("location"),
            result.get("location_type"),
            result.get("currently_working"),
        ])

    # -----------------------------------------------------
    # Column widths
    # -----------------------------------------------------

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