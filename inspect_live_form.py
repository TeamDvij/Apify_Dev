import asyncio
from playwright.async_api import async_playwright

PROFILE_URL = "https://www.linkedin.com/in/shatakshi-t-p-51a1ab429"


async def main():

    async with async_playwright() as p:

        browser = await p.chromium.launch(
            headless=False
        )

        context = await browser.new_context(
            storage_state="auth.json"
        )

        page = await context.new_page()

        experience_url = PROFILE_URL.rstrip("/") + "/details/experience/"

        print("Opening Experience page...")

        await page.goto(
            experience_url,
            wait_until="domcontentloaded",
            timeout=60000
        )

        await page.wait_for_timeout(3000)

        # Find first Experience edit link
        link = page.locator(
            'a[href*="/details/experience/edit/forms/"]'
        ).first

        if await link.count() == 0:
            print("Experience edit link not found")
            await browser.close()
            return

        edit_url = await link.get_attribute("href")

        print("\nFound Experience edit URL:")
        print(edit_url)

        print("\nOpening Experience edit form...")

        await page.goto(
            edit_url,
            wait_until="domcontentloaded",
            timeout=60000
        )

        await page.wait_for_timeout(3000)

        print("\n========== LIVE FORM VALUES ==========\n")

        # Job title
        job_title = await page.locator(
            'input[placeholder="Role title"]'
        ).input_value()

        print("Job Title:", job_title)

        # Organization
        organization = await page.locator(
            'input[placeholder="Organization name"]'
        ).input_value()

        print("Organization:", organization)

        # Location
        location = await page.locator(
            'input[placeholder="City, region, or Remote"]'
        ).input_value()

        print("Location:", location)

        # Select values
        selects = page.locator("select")

        count = await selects.count()

        print("\nSELECT FIELDS:")

        for i in range(count):

            select = selects.nth(i)

            try:
                value = await select.input_value()

                print(
                    f"Select {i}:",
                    value
                )

            except Exception as e:
                print(
                    f"Select {i}: could not read"
                )

        # Checkboxes
        checkboxes = page.locator(
            'input[type="checkbox"]'
        )

        checkbox_count = await checkboxes.count()

        print("\nCHECKBOXES:")

        for i in range(checkbox_count):

            checkbox = checkboxes.nth(i)

            checked = await checkbox.is_checked()

            print(
                f"Checkbox {i}:",
                checked
            )

        print("\n======================================")

        input("\nPress ENTER to close...")

        await browser.close()


asyncio.run(main())