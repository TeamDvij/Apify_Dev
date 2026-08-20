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

        # When running locally with:
        #     python actor_main.py
        # Apify may not provide Actor input.
        # In that case, read input.json.
        if not actor_input:

            input_file = Path("input.json")

            if not input_file.exists():
                raise FileNotFoundError(
                    "Actor input not found and input.json does not exist."
                )

            with open(input_file, "r", encoding="utf-8") as f:
                actor_input = json.load(f)

        print("Actor input:", actor_input)

        if not actor_input or not actor_input.get("profile_url"):
            raise ValueError(
                "profile_url is required in Actor input or input.json"
            )

        profile_url = actor_input["profile_url"]

        print("Profile URL:", profile_url)

        # =====================================================
        # 2. START PLAYWRIGHT
        # =====================================================

        print("Launching browser...")

        async with async_playwright() as p:

            browser = await p.chromium.launch(
                headless=False
            )

            # =================================================
            # 3. REUSE LINKEDIN SESSION
            # =================================================

            auth_file = Path("auth.json")

            if not auth_file.exists():
                raise FileNotFoundError(
                    "auth.json not found. Please create your LinkedIn "
                    "session using your login script first."
                )

            print("Loading LinkedIn session...")

            context = await browser.new_context(
                storage_state=str(auth_file)
            )

            page = await context.new_page()

            # =================================================
            # 4. OPEN EXPERIENCE PAGE
            # =================================================

            experience_url = (
                profile_url.rstrip("/")
                + "/details/experience/"
            )

            print("Opening Experience page...")
            print("Experience URL:", experience_url)

            await page.goto(
                experience_url,
                wait_until="domcontentloaded",
                timeout=60000
            )

            # Give LinkedIn time to render the page
            print("Waiting for LinkedIn to render...")

            await page.wait_for_timeout(3000)

            # =================================================
            # 5. CHECK CURRENT PAGE
            # =================================================

            print()
            print("========== PAGE CHECK ==========")

            print("Current URL:", page.url)
            print("Page title:", await page.title())

            print("================================")
            print()

            # =================================================
            # 6. EXTRACT EXPERIENCE
            # =================================================

            print("Extracting experience...")

            result = await parse_experience(page)

            # =================================================
            # 7. OUTPUT RESULT
            # =================================================

            if result:

                print()
                print("========== RESULT ==========")

                for key, value in result.items():
                    print(f"{key}: {value}")

                print("============================")
                print()

                # Send result to Apify Dataset
                await Actor.push_data(result)

                print("Result pushed to Apify Dataset.")

            else:

                print()
                print("Experience not found.")
                print()

                error_result = {
                    "profile_url": profile_url,
                    "error": "Experience not found"
                }

                await Actor.push_data(error_result)

                print("Error result pushed to Apify Dataset.")

            # =================================================
            # 8. CLOSE BROWSER
            # =================================================

            print("Closing browser...")

            await context.close()
            await browser.close()

            print("Browser closed.")


# =============================================================
# 9. RUN ACTOR
# =============================================================

if __name__ == "__main__":
    asyncio.run(main())