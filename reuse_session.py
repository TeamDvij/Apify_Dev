import asyncio
from playwright.async_api import async_playwright


async def main():
    async with async_playwright() as p:

        browser = await p.chromium.launch(
            headless=False
        )

        context = await browser.new_context(
            storage_state="auth.json"
        )

        page = await context.new_page()

        await page.goto(
            "https://www.linkedin.com/",
            wait_until="domcontentloaded"
        )

        print("Browser opened using saved session.")

        input("Press ENTER to close...")

        await browser.close()


asyncio.run(main())