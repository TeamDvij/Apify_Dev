import asyncio
import os

from playwright.async_api import async_playwright

from app.scraper.browser import create_browser_context


PROFILE_URL = "https://www.linkedin.com/in/david-o-b37763142/"
EXPERIENCE_URL = "https://www.linkedin.com/in/david-o-b37763142/details/experience/"


async def main():

    async with async_playwright() as playwright:

        browser, context = await create_browser_context(playwright)

        page = await context.new_page()

        try:

            # =====================================================
            # STEP 1 - OPEN PROFILE
            # =====================================================

            print()
            print("=" * 60)
            print("STEP 1: OPENING PROFILE")
            print("=" * 60)

            await page.goto(
                PROFILE_URL,
                wait_until="domcontentloaded",
                timeout=60000
            )

            await page.wait_for_timeout(5000)

            print("PROFILE URL:")
            print(page.url)

            print()
            print("TITLE:")
            print(await page.title())

            # Save profile HTML
            await page.content()

            with open(
                "profile_debug.html",
                "w",
                encoding="utf-8"
            ) as f:
                f.write(await page.content())

            print()
            print("Saved: profile_debug.html")

            # =====================================================
            # STEP 2 - CHECK LOGIN
            # =====================================================

            print()
            print("=" * 60)
            print("STEP 2: CHECKING PAGE")
            print("=" * 60)

            body_text = await page.locator("body").inner_text()

            print()
            print("BODY TEXT FIRST 3000 CHARACTERS:")
            print("-" * 60)
            print(body_text[:3000])
            print("-" * 60)

            # =====================================================
            # STEP 3 - OPEN EXPERIENCE DIRECTLY
            # =====================================================

            print()
            print("=" * 60)
            print("STEP 3: OPENING EXPERIENCE PAGE DIRECTLY")
            print("=" * 60)

            await page.goto(
                EXPERIENCE_URL,
                wait_until="domcontentloaded",
                timeout=60000
            )

            await page.wait_for_timeout(5000)

            print()
            print("EXPERIENCE PAGE URL:")
            print(page.url)

            print()
            print("EXPERIENCE PAGE TITLE:")
            print(await page.title())

            # =====================================================
            # STEP 4 - SAVE EXPERIENCE PAGE
            # =====================================================

            html = await page.content()

            with open(
                "experience_debug.html",
                "w",
                encoding="utf-8"
            ) as f:
                f.write(html)

            print()
            print("Saved: experience_debug.html")

            # =====================================================
            # STEP 5 - SAVE SCREENSHOT
            # =====================================================

            await page.screenshot(
                path="experience_debug.png",
                full_page=True
            )

            print("Saved: experience_debug.png")

            # =====================================================
            # STEP 6 - BODY TEXT
            # =====================================================

            print()
            print("=" * 60)
            print("STEP 6: EXPERIENCE PAGE BODY TEXT")
            print("=" * 60)

            experience_body = await page.locator(
                "body"
            ).inner_text()

            print()
            print(experience_body[:10000])

            # =====================================================
            # STEP 7 - CHECK IMPORTANT ELEMENTS
            # =====================================================

            print()
            print("=" * 60)
            print("STEP 7: ELEMENT COUNTS")
            print("=" * 60)

            selectors = [
                "input",
                "select",
                "textarea",
                "button",
                "a",
                '[role="dialog"]',
                '[role="main"]',
            ]

            for selector in selectors:

                try:

                    count = await page.locator(
                        selector
                    ).count()

                    print(
                        f"{selector}: {count}"
                    )

                except Exception as exc:

                    print(
                        f"{selector}: ERROR {exc}"
                    )

            # =====================================================
            # STEP 8 - INPUT DETAILS
            # =====================================================

            print()
            print("=" * 60)
            print("STEP 8: INPUTS")
            print("=" * 60)

            inputs = page.locator("input")

            input_count = await inputs.count()

            for i in range(input_count):

                try:

                    element = inputs.nth(i)

                    print()
                    print(f"INPUT {i}")

                    print(
                        "type:",
                        await element.get_attribute("type")
                    )

                    print(
                        "name:",
                        await element.get_attribute("name")
                    )

                    print(
                        "placeholder:",
                        await element.get_attribute(
                            "placeholder"
                        )
                    )

                    print(
                        "value:",
                        await element.input_value()
                    )

                except Exception as exc:

                    print(
                        "ERROR:",
                        exc
                    )

            # =====================================================
            # STEP 9 - SELECT DETAILS
            # =====================================================

            print()
            print("=" * 60)
            print("STEP 9: SELECTS")
            print("=" * 60)

            selects = page.locator("select")

            select_count = await selects.count()

            for i in range(select_count):

                try:

                    select = selects.nth(i)

                    print()
                    print(f"SELECT {i}")

                    print(
                        "value:",
                        await select.input_value()
                    )

                    print(
                        "text:",
                        await select.inner_text()
                    )

                except Exception as exc:

                    print(
                        "ERROR:",
                        exc
                    )

            # =====================================================
            # STEP 10 - EXPERIENCE WORD SEARCH
            # =====================================================

            print()
            print("=" * 60)
            print("STEP 10: SEARCHING EXPERIENCE TEXT")
            print("=" * 60)

            experience_count = await page.get_by_text(
                "Experience",
                exact=True
            ).count()

            print(
                "Exact Experience count:",
                experience_count
            )

            # =====================================================
            # STEP 11 - KEEP BROWSER OPEN
            # =====================================================

            print()
            print("=" * 60)
            print("DEBUG COMPLETE")
            print("=" * 60)

            print()
            print("Browser will remain open for 30 seconds.")

            await page.wait_for_timeout(30000)

        finally:

            await context.close()
            await browser.close()

            print()
            print("Browser closed.")


if __name__ == "__main__":
    asyncio.run(main())