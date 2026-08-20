import asyncio
import json
from pathlib import Path

from apify import Actor
from playwright.async_api import async_playwright

from extract_experience import parse_experience


async def main():

    async with Actor:

        # =====================================================
        # 1. GET ACTOR INPUT
        # =====================================================

        actor_input = await Actor.get_input()

        if not actor_input:

            input_file = Path("input.json")

            if not input_file.exists():
                raise FileNotFoundError(
                    "Actor input not found and input.json does not exist."
                )

            with open(
                input_file,
                "r",
                encoding="utf-8"
            ) as f:
                actor_input = json.load(f)

        print("Actor input:", actor_input)

        # =====================================================
        # 2. VALIDATE INPUT
        # =====================================================

        if not actor_input:
            raise ValueError("Actor input is empty.")

        profile_url = actor_input.get("profile_url")

        if not profile_url:
            raise ValueError(
                "profile_url is required in Actor input or input.json"
            )

        print("Profile URL:", profile_url)

        # =====================================================
        # 3. START PLAYWRIGHT
        # =====================================================

        print()
        print("Launching browser...")

        async with async_playwright() as p:

            browser = await p.chromium.launch(
                headless=False
            )

            # =================================================
            # 4. LOAD LINKEDIN SESSION
            # =================================================

            auth_file = Path("auth.json")

            if not auth_file.exists():

                await browser.close()

                raise FileNotFoundError(
                    "auth.json not found.\n"
                    "Please run login.py first."
                )

            print("Loading LinkedIn session...")

            context = await browser.new_context(
                storage_state=str(auth_file),
                viewport={
                    "width": 1366,
                    "height": 768
                }
            )

            page = await context.new_page()

            try:

                # =================================================
                # 5. OPEN EXPERIENCE PAGE
                # =================================================

                experience_url = (
                    profile_url.rstrip("/")
                    + "/details/experience/"
                )

                print()
                print("Opening Experience page...")
                print(
                    "Experience URL:",
                    experience_url
                )

                await page.goto(
                    experience_url,
                    wait_until="domcontentloaded",
                    timeout=60000
                )

                # =================================================
                # 6. WAIT FOR LINKEDIN
                # =================================================

                print()
                print(
                    "Waiting for LinkedIn to render..."
                )

                await page.wait_for_timeout(10000)

                # =================================================
                # 7. RELOAD PAGE
                # =================================================

                print(
                    "Reloading Experience page..."
                )

                try:

                    await page.reload(
                        wait_until="domcontentloaded",
                        timeout=60000
                    )

                except Exception as e:

                    print(
                        "Reload warning:",
                        str(e)
                    )

                await page.wait_for_timeout(10000)

                # =================================================
                # 8. PAGE CHECK
                # =================================================

                print()
                print(
                    "========== PAGE CHECK =========="
                )

                print(
                    "Current URL:",
                    page.url
                )

                try:
                    page_title = await page.title()
                except Exception:
                    page_title = "Unable to get page title"

                print(
                    "Page title:",
                    page_title
                )

                print(
                    "================================"
                )
                print()

                # =================================================
                # 9. AUTHENTICATION CHECK
                # =================================================

                current_url = page.url.lower()
                current_title = page_title.lower()

                authentication_failed = (
                    "authwall" in current_url
                    or "login" in current_url
                    or "signup" in current_url
                    or "sign up" in current_title
                    or "log in" in current_title
                )

                if authentication_failed:

                    print()
                    print(
                        "========== AUTHENTICATION ERROR =========="
                    )

                    print(
                        "LinkedIn redirected to authentication page."
                    )

                    print(
                        "Current URL:",
                        page.url
                    )

                    print(
                        "Page title:",
                        page_title
                    )

                    print()
                    print(
                        "Please recreate auth.json using login.py."
                    )

                    print(
                        "=========================================="
                    )
                    print()

                    screenshot_path = (
                        "linkedin_auth_error.png"
                    )

                    await page.screenshot(
                        path=screenshot_path,
                        full_page=True
                    )

                    print(
                        "Screenshot saved:",
                        screenshot_path
                    )

                    error_result = {
                        "profile_url": profile_url,
                        "error": (
                            "LinkedIn authentication required"
                        ),
                        "current_url": page.url,
                        "page_title": page_title
                    }

                    await Actor.push_data(
                        error_result
                    )

                    return

                # =================================================
                # 10. SAVE DEBUG SCREENSHOT
                # =================================================

                screenshot_path = (
                    "linkedin_experience_debug.png"
                )

                try:

                    await page.screenshot(
                        path=screenshot_path,
                        full_page=True
                    )

                    print(
                        "Debug screenshot saved:",
                        screenshot_path
                    )

                except Exception as e:

                    print(
                        "Screenshot warning:",
                        str(e)
                    )

                # =================================================
                # 11. CHECK FOR LINKEDIN ERROR PAGE
                # =================================================

                body_text = ""

                try:

                    body_text = await page.locator(
                        "body"
                    ).inner_text(
                        timeout=30000
                    )

                except Exception as e:

                    print(
                        "Could not read page body:",
                        str(e)
                    )

                body_lower = body_text.lower()

                linkedin_error = (
                    "something went wrong" in body_lower
                    and "refresh the page" in body_lower
                )

                if linkedin_error:

                    print()
                    print(
                        "========== LINKEDIN PAGE ERROR =========="
                    )

                    print(
                        "LinkedIn loaded the page but returned:"
                    )

                    print(
                        "Something went wrong / Refresh the page"
                    )

                    print()
                    print(
                        "The parser cannot extract Experience "
                        "because LinkedIn did not provide "
                        "the Experience content."
                    )

                    print(
                        "=========================================="
                    )

                    error_result = {
                        "profile_url": profile_url,
                        "error": (
                            "LinkedIn returned "
                            "'Something went wrong'"
                        ),
                        "current_url": page.url
                    }

                    await Actor.push_data(
                        error_result
                    )

                    return

                # =================================================
                # 12. GET PAGE TEXT
                # =================================================

                print()
                print(
                    "Reading LinkedIn page..."
                )

                try:

                    raw_text = await page.locator(
                        "body"
                    ).inner_text(
                        timeout=30000
                    )

                except Exception as e:

                    print(
                        "Could not extract page text:",
                        str(e)
                    )

                    error_result = {
                        "profile_url": profile_url,
                        "error": (
                            "Unable to extract page text"
                        ),
                        "details": str(e)
                    }

                    await Actor.push_data(
                        error_result
                    )

                    return

                # =================================================
                # 13. VALIDATE PAGE TEXT
                # =================================================

                if not raw_text.strip():

                    print(
                        "LinkedIn page contains "
                        "no readable text."
                    )

                    error_result = {
                        "profile_url": profile_url,
                        "error": (
                            "LinkedIn page text is empty"
                        )
                    }

                    await Actor.push_data(
                        error_result
                    )

                    return

                print(
                    f"Page text extracted successfully "
                    f"({len(raw_text)} characters)."
                )

                # =================================================
                # 14. SAVE PAGE TEXT
                # =================================================

                debug_text_file = Path(
                    "linkedin_page_text.txt"
                )

                with open(
                    debug_text_file,
                    "w",
                    encoding="utf-8"
                ) as f:

                    f.write(raw_text)

                print(
                    "Page text saved to:",
                    debug_text_file
                )

                # =================================================
                # 15. EXTRACT EXPERIENCE
                # =================================================

                print()
                print(
                    "Extracting experience..."
                )

                try:

                    # IMPORTANT:
                    #
                    # parse_experience() is a normal
                    # synchronous function.
                    #
                    # DO NOT use:
                    #
                    # await parse_experience(...)
                    #
                    result = parse_experience(
                        raw_text
                    )

                except Exception as e:

                    print()
                    print(
                        "========== EXTRACTION ERROR =========="
                    )

                    print(
                        "Error:",
                        str(e)
                    )

                    print(
                        "======================================"
                    )

                    error_result = {
                        "profile_url": profile_url,
                        "error": (
                            "Experience extraction failed"
                        ),
                        "details": str(e)
                    }

                    await Actor.push_data(
                        error_result
                    )

                    return

                # =================================================
                # 16. OUTPUT RESULT
                # =================================================

                if result:

                    print()
                    print(
                        "========== RESULT =========="
                    )

                    if isinstance(
                        result,
                        dict
                    ):

                        result.setdefault(
                            "profile_url",
                            profile_url
                        )

                        for key, value in result.items():

                            print(
                                f"{key}: {value}"
                            )

                    else:

                        print(result)

                    print(
                        "============================"
                    )
                    print()

                    # =================================================
                    # PUSH TO APIFY DATASET
                    # =================================================

                    await Actor.push_data(
                        result
                    )

                    print(
                        "Result pushed to Apify Dataset."
                    )

                else:

                    print()
                    print(
                        "Experience not found."
                    )
                    print()

                    error_result = {
                        "profile_url": profile_url,
                        "error": (
                            "Experience not found"
                        )
                    }

                    await Actor.push_data(
                        error_result
                    )

                    print(
                        "Error result pushed to "
                        "Apify Dataset."
                    )

            finally:

                # =================================================
                # 17. CLOSE BROWSER
                # =================================================

                print()
                print(
                    "Closing browser..."
                )

                try:

                    await context.close()

                except Exception as e:

                    print(
                        "Context close error:",
                        str(e)
                    )

                try:

                    await browser.close()

                except Exception as e:

                    print(
                        "Browser close error:",
                        str(e)
                    )

                print(
                    "Browser closed."
                )


# =============================================================
# 18. RUN ACTOR
# =============================================================

if __name__ == "__main__":

    asyncio.run(main())