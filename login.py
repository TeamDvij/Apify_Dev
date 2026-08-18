import asyncio
from playwright.async_api import async_playwright


async def main():
    async with async_playwright() as p:

        browser = await p.chromium.launch(
            headless=False
        )

        context = await browser.new_context()

        page = await context.new_page()

        await page.goto(
            "https://www.linkedin.com/",
            wait_until="domcontentloaded"
        )

        print("Browser opened.")
        print("Please log in manually.")

        input(
            "After you are successfully logged in, "
            "press ENTER here..."
        )

        await context.storage_state(
            path="auth.json"
        )

        print("Authentication state saved!")

        await browser.close()


asyncio.run(main())