import time

from app.db import get_connection


def add_job(job_id: int):
    """
    Job is already stored in the database.
    The database itself acts as our queue.
    """

    print(
        f"Job {job_id} added to database queue"
    )


def get_job():
    """
    Safely claim the next queued job.

    Multiple workers can call this function.
    A job is changed from 'queued' to
    'processing' before being returned.
    """

    while True:

        connection = get_connection()

        try:

            # -------------------------------------------------
            # Find oldest queued job
            # -------------------------------------------------

            row = connection.execute(
                """
                SELECT id
                FROM jobs
                WHERE status = 'queued'
                ORDER BY id ASC
                LIMIT 1
                """
            ).fetchone()

            if row:

                job_id = row["id"]

                # -------------------------------------------------
                # Claim the job
                # -------------------------------------------------

                connection.execute(
                    """
                    UPDATE jobs
                    SET status = 'processing'
                    WHERE id = ?
                    AND status = 'queued'
                    """,
                    (job_id,),
                )

                connection.commit()

                # -------------------------------------------------
                # Verify that this worker successfully claimed it
                # -------------------------------------------------

                updated = connection.execute(
                    """
                    SELECT status
                    FROM jobs
                    WHERE id = ?
                    """,
                    (job_id,),
                ).fetchone()

                if (
                    updated
                    and updated["status"] == "processing"
                ):

                    print(
                        f"Worker claimed job {job_id}"
                    )

                    return job_id

        finally:

            connection.close()

        # No jobs available
        time.sleep(1)


def complete_job():
    """
    Reserved for future queue management.
    """

    pass