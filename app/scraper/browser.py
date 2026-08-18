import os

from playwright.async_api import async_playwright

from app.config import settings


async def create_browser_context(playwright):
    browser = await playwright.chromium.launch(
        headless=False
    )

    context_kwargs = {}

    if os.path.exists(settings.AUTH_FILE):
        context_kwargs["storage_state"] = settings.AUTH_FILE
        print(
            f"Using authentication file: {settings.AUTH_FILE}"
        )
    else:
        print("WARNING: auth.json not found.")

    context = await browser.new_context(
        **context_kwargs
    )

    return browser, context