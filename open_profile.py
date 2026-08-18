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

        print("Initial page loaded.")

        await page.wait_for_timeout(3000)

        # Scroll so LinkedIn renders the experience entry
        for i in range(5):
            await page.mouse.wheel(0, 1000)
            await page.wait_for_timeout(1000)

        print("Scrolling completed.")

        # Save Experience page
        html = await page.locator("body").inner_html()

        with open("experience.html", "w", encoding="utf-8") as f:
            f.write(html)

        print("Updated experience.html")

        # Find the first Experience edit-form link
        experience_link = page.locator(
            'a[href*="/details/experience/edit/forms/"]'
        ).first

        count = await experience_link.count()

        if count == 0:
            print("ERROR: Experience edit-form link not found.")
            input("Press ENTER to close...")
            await browser.close()
            return

        edit_url = await experience_link.get_attribute("href")

        print("\nFound Experience edit URL:")
        print(edit_url)

        # Open the edit form
        print("\nOpening Experience edit form...")

        await page.goto(
            edit_url,
            wait_until="domcontentloaded",
            timeout=60000
        )

        await page.wait_for_timeout(3000)

        print("Experience edit form loaded.")

        # Save edit form HTML
        form_html = await page.locator("body").inner_html()

        with open("experience_form.html", "w", encoding="utf-8") as f:
            f.write(form_html)

        print("Saved experience_form.html")

        # Print visible text from the form
        form_text = await page.locator("body").inner_text()

        print("\n========== EXPERIENCE FORM ==========\n")
        print(form_text)
        print("\n=====================================")

        input("Press ENTER to close...")

        await browser.close()


asyncio.run(main())