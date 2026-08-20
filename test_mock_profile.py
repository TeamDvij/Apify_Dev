import asyncio
from playwright.async_api import async_playwright


PROFILE_URL = "http://127.0.0.1:8001/profile/1"


async def main():

    async with async_playwright() as p:

        browser = await p.chromium.launch(
            headless=False
        )

        page = await browser.new_page()

        print("Opening mock profile...")

        await page.goto(
            PROFILE_URL,
            wait_until="domcontentloaded"
        )

        print("Mock profile loaded.")

        # -----------------------------
        # BASIC PROFILE
        # -----------------------------

        name = await page.locator("h1").inner_text()

        headline = await page.locator(
            ".headline"
        ).inner_text()

        print("\n========== BASIC PROFILE ==========")

        print("Name:", name)
        print("Headline:", headline)

        # -----------------------------
        # ABOUT
        # -----------------------------

        about_card = page.locator(
            "div.card"
        ).filter(
            has_text="About"
        ).first

        about = await about_card.locator(
            "p"
        ).last.inner_text()

        print("\n========== ABOUT ==========")

        print(about)

        # -----------------------------
        # EXPERIENCE
        # -----------------------------

        experience_card = page.locator(
            "div.card"
        ).filter(
            has_text="Experience"
        ).first

        experience_items = experience_card.locator(
            ".item"
        )

        experience_count = await experience_items.count()

        print("\n========== EXPERIENCE ==========")
        print("Experience count:", experience_count)

        experience_data = []

        for i in range(experience_count):

            item = experience_items.nth(i)

            title = await item.locator(
                ".job-title"
            ).inner_text()

            company = await item.locator(
                ".company"
            ).inner_text()

            location = await item.locator(
                "p"
            ).nth(0).inner_text()

            description = await item.locator(
                "p"
            ).last.inner_text()

            experience_data.append({
                "title": title,
                "company": company,
                "location": location,
                "description": description
            })

        for item in experience_data:
            print(item)

        # -----------------------------
        # EDUCATION
        # -----------------------------

        education_card = page.locator(
            "div.card"
        ).filter(
            has_text="Education"
        ).first

        education_items = education_card.locator(
            ".item"
        )

        education_count = await education_items.count()

        print("\n========== EDUCATION ==========")
        print("Education count:", education_count)

        education_data = []

        for i in range(education_count):

            item = education_items.nth(i)

            school = await item.locator(
                ".job-title"
            ).inner_text()

            paragraphs = item.locator("p")

            degree = await paragraphs.nth(0).inner_text()

            field = await paragraphs.nth(1).inner_text()

            education_data.append({
                "school": school,
                "degree": degree,
                "field_of_study": field
            })

        for item in education_data:
            print(item)

        # -----------------------------
        # SKILLS
        # -----------------------------

        skills_card = page.locator(
            "div.card"
        ).filter(
            has_text="Skills"
        ).first

        skills = await skills_card.locator(
            ".skill"
        ).all_inner_texts()

        print("\n========== SKILLS ==========")

        for skill in skills:
            print("-", skill)

        # -----------------------------
        # FOLLOWERS / CONNECTIONS
        # -----------------------------

        stats = await page.locator(
            ".stat"
        ).all_inner_texts()

        print("\n========== STATS ==========")

        for stat in stats:
            print(stat)

        # -----------------------------
        # SAVE HTML
        # -----------------------------

        html = await page.locator(
            "body"
        ).inner_html()

        with open(
            "mock_profile_debug.html",
            "w",
            encoding="utf-8"
        ) as file:
            file.write(html)

        print("\nSaved mock_profile_debug.html")

        input("\nPress ENTER to close...")

        await browser.close()


if __name__ == "__main__":
    asyncio.run(main())