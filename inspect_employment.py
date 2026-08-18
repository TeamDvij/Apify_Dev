import asyncio
from playwright.async_api import async_playwright

PROFILE_URL = "https://www.linkedin.com/in/shatakshi-t-p-51a1ab429"


async def main():

    async with async_playwright() as p:

        browser = await p.chromium.launch(headless=False)

        context = await browser.new_context(
            storage_state="auth.json"
        )

        page = await context.new_page()

        experience_url = PROFILE_URL.rstrip("/") + "/details/experience/"

        await page.goto(
            experience_url,
            wait_until="domcontentloaded",
            timeout=60000
        )

        await page.wait_for_timeout(3000)

        link = page.locator(
            'a[href*="/details/experience/edit/forms/"]'
        ).first

        edit_url = await link.get_attribute("href")

        await page.goto(
            edit_url,
            wait_until="domcontentloaded",
            timeout=60000
        )

        await page.wait_for_timeout(3000)

        select = page.locator("select").nth(1)

        print("\n========== EMPLOYMENT SELECT ==========\n")

        print("Current value:")
        print(await select.input_value())

        print("\nHTML:")

        print(
            await select.evaluate(
                "(element) => element.outerHTML"
            )
        )

        print("\n========================================")

        input("\nPress ENTER to close...")

        await browser.close()


asyncio.run(main())