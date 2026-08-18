import os


class Settings:
    APP_NAME = "Custom LinkedIn Scraper Platform"
    HOST = "127.0.0.1"
    PORT = 8000

    AUTH_FILE = os.getenv("AUTH_FILE", "auth.json")

    STORAGE_DIR = os.path.join(os.getcwd(), "storage")

    MAX_CONCURRENT_JOBS = 2
    JOB_TIMEOUT_SECONDS = 120


settings = Settings()