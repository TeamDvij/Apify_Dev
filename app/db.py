import sqlite3
import os

from app.config import settings


DB_PATH = os.path.join(
    settings.STORAGE_DIR,
    "scraper.db"
)


def get_connection():

    os.makedirs(
        settings.STORAGE_DIR,
        exist_ok=True
    )

    connection = sqlite3.connect(
        DB_PATH
    )

    connection.row_factory = sqlite3.Row

    return connection


def init_db():

    connection = get_connection()

    # -----------------------------------------------------
    # Existing jobs table
    # -----------------------------------------------------

    connection.execute("""
        CREATE TABLE IF NOT EXISTS jobs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            profile_url TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'queued',
            result TEXT,
            error TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            completed_at TIMESTAMP
        )
    """)

    # -----------------------------------------------------
    # Add batch_id if it doesn't already exist
    # -----------------------------------------------------

    columns = connection.execute(
        "PRAGMA table_info(jobs)"
    ).fetchall()

    column_names = [
        column["name"]
        for column in columns
    ]

    if "batch_id" not in column_names:

        connection.execute(
            """
            ALTER TABLE jobs
            ADD COLUMN batch_id INTEGER
            """
        )

    connection.commit()

    connection.close()


def get_job_details(job_id: int):

    connection = get_connection()

    row = connection.execute(
        """
        SELECT
            id,
            batch_id,
            profile_url,
            status,
            result,
            error,
            created_at,
            completed_at
        FROM jobs
        WHERE id = ?
        """,
        (job_id,),
    ).fetchone()

    connection.close()

    if row is None:
        return None

    return dict(row)


def get_next_queued_job():

    connection = get_connection()

    row = connection.execute(
        """
        SELECT
            id,
            batch_id,
            profile_url
        FROM jobs
        WHERE status = 'queued'
        ORDER BY created_at ASC
        LIMIT 1
        """
    ).fetchone()

    connection.close()

    if row is None:
        return None

    return dict(row)