import asyncio
import json
import os

from app.db import get_connection
from app.queue import get_job
from app.scraper.linkedin import (
    scrape_profile,
    ProfileNotFoundError,
)


# =========================================================
# CONFIGURATION
# =========================================================

WORKER_COUNT = int(
    os.getenv("WORKER_COUNT", "3")
)


# =========================================================
# DATABASE UPDATE
# =========================================================

def update_job(
    job_id: int,
    status: str,
    result=None,
    error=None,
):

    connection = get_connection()

    try:

        connection.execute(
            """
            UPDATE jobs
            SET
                status = ?,
                result = ?,
                error = ?,
                completed_at = CASE
                    WHEN ? IN ('completed', 'failed')
                    THEN CURRENT_TIMESTAMP
                    ELSE NULL
                END
            WHERE id = ?
            """,
            (
                status,
                result,
                error,
                status,
                job_id,
            ),
        )

        connection.commit()

    finally:

        connection.close()


# =========================================================
# GET JOB INFORMATION
# =========================================================

def get_job_info(
    job_id: int
):

    connection = get_connection()

    try:

        row = connection.execute(
            """
            SELECT
                id,
                profile_url,
                retry_count,
                max_retries
            FROM jobs
            WHERE id = ?
            """,
            (job_id,),
        ).fetchone()

        return row

    finally:

        connection.close()


# =========================================================
# RETRY JOB
# =========================================================

def retry_job(
    job_id: int,
    error_message: str,
):

    connection = get_connection()

    try:

        row = connection.execute(
            """
            SELECT
                retry_count,
                max_retries
            FROM jobs
            WHERE id = ?
            """,
            (job_id,),
        ).fetchone()

        if row is None:
            return False

        retry_count = row["retry_count"]
        max_retries = row["max_retries"]

        # -------------------------------------------------
        # Check retry limit
        # -------------------------------------------------

        if retry_count >= max_retries:

            connection.execute(
                """
                UPDATE jobs
                SET
                    status = 'failed',
                    error = ?,
                    completed_at = CURRENT_TIMESTAMP
                WHERE id = ?
                """,
                (
                    error_message,
                    job_id,
                ),
            )

            connection.commit()

            return False

        # -------------------------------------------------
        # Increment retry count
        # -------------------------------------------------

        new_retry_count = retry_count + 1

        connection.execute(
            """
            UPDATE jobs
            SET
                retry_count = ?,
                status = 'queued',
                error = ?,
                completed_at = NULL
            WHERE id = ?
            """,
            (
                new_retry_count,
                error_message,
                job_id,
            ),
        )

        connection.commit()

        return True

    finally:

        connection.close()


# =========================================================
# PROCESS SINGLE JOB
# =========================================================

async def process_job(
    worker_number: int
):

    print(
        f"Worker {worker_number} started"
    )

    while True:

        # -------------------------------------------------
        # Get next queued job
        #
        # IMPORTANT:
        # get_job() is synchronous/blocking.
        # Run it in a background thread so that one worker
        # does not block the asyncio event loop.
        # -------------------------------------------------

        job_id = await asyncio.to_thread(
            get_job
        )

        print(
            f"[Worker {worker_number}] "
            f"Processing job: {job_id}"
        )

        try:

            # -------------------------------------------------
            # Get job information
            # -------------------------------------------------

            job = get_job_info(
                job_id
            )

            if job is None:

                print(
                    f"[Worker {worker_number}] "
                    f"Job {job_id} not found"
                )

                continue

            profile_url = job[
                "profile_url"
            ]

            retry_count = job[
                "retry_count"
            ]

            max_retries = job[
                "max_retries"
            ]

            attempt_number = (
                retry_count + 1
            )

            print(
                f"[Worker {worker_number}] "
                f"Attempt {attempt_number}/"
                f"{max_retries + 1}"
            )

            print(
                f"[Worker {worker_number}] "
                f"Starting scraper: "
                f"{profile_url}"
            )

            # -------------------------------------------------
            # Run scraper
            # -------------------------------------------------

            try:

                result = await scrape_profile(
                    profile_url
                )

            except ProfileNotFoundError:

                # -------------------------------------------------
                # PERMANENT FAILURE
                # -------------------------------------------------

                error_message = (
                    "LinkedIn profile not found"
                )

                update_job(
                    job_id,
                    "failed",
                    result=None,
                    error=error_message,
                )

                print(
                    f"[Worker {worker_number}] "
                    f"Job {job_id} permanently failed: "
                    f"{error_message}"
                )

                continue

            # -------------------------------------------------
            # Scraper returned no result
            # -------------------------------------------------

            if result is None:

                error_message = (
                    "Experience data not found"
                )

                should_retry = retry_job(
                    job_id,
                    error_message,
                )

                if should_retry:

                    print(
                        f"[Worker {worker_number}] "
                        f"Job {job_id} failed. "
                        f"Retry scheduled."
                    )

                else:

                    print(
                        f"[Worker {worker_number}] "
                        f"Job {job_id} permanently failed "
                        f"after maximum retries."
                    )

                continue

            # -------------------------------------------------
            # SUCCESS
            # -------------------------------------------------

            update_job(
                job_id,
                "completed",
                result=json.dumps(
                    result
                ),
                error=None,
            )

            print(
                f"[Worker {worker_number}] "
                f"Job {job_id} completed successfully"
            )

        # -----------------------------------------------------
        # UNEXPECTED ERROR
        # -----------------------------------------------------

        except Exception as exc:

            error_message = str(
                exc
            )

            print(
                f"[Worker {worker_number}] "
                f"Job {job_id} failed: "
                f"{error_message}"
            )

            should_retry = retry_job(
                job_id,
                error_message,
            )

            if should_retry:

                print(
                    f"[Worker {worker_number}] "
                    f"Job {job_id} will be retried."
                )

            else:

                print(
                    f"[Worker {worker_number}] "
                    f"Job {job_id} permanently failed."
                )


# =========================================================
# WORKER MANAGER
# =========================================================

async def worker_manager():

    print(
        f"Starting "
        f"{WORKER_COUNT} "
        f"concurrent workers..."
    )

    workers = []

    for worker_number in range(
        1,
        WORKER_COUNT + 1,
    ):

        workers.append(
            asyncio.create_task(
                process_job(
                    worker_number
                )
            )
        )

    await asyncio.gather(
        *workers
    )


# =========================================================
# START WORKER
# =========================================================

if __name__ == "__main__":

    asyncio.run(
        worker_manager()
    )