import asyncio

from apify import Actor
from playwright.async_api import async_playwright

from extract_experience import extract_experience


async def main():
    async with Actor:

        # =====================================================
        # 1. GET ACTOR INPUT
        # =====================================================

        actor_input = await Actor.get_input()

        print("Actor input:", actor_input)

        if not actor_input or not actor_input.get("profile_url"):
            raise ValueError("profile_url is required in Actor input")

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

            context = await browser.new_context(
                storage_state="auth.json"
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
            print(experience_url)

            await page.goto(
                experience_url,
                wait_until="domcontentloaded",
                timeout=60000
            )

            await page.wait_for_timeout(3000)

            # =================================================
            # 5. EXTRACT EXPERIENCE
            # =================================================

            print("Extracting experience...")

            result = await extract_experience(page)

            # =================================================
            # 6. OUTPUT RESULT TO APIFY DATASET
            # =================================================

            if result:

                print("\n========== RESULT ==========")

                for key, value in result.items():
                    print(f"{key}: {value}")

                print("============================")

                await Actor.push_data(result)

            else:

                print("Experience not found.")

                await Actor.push_data({
                    "profile_url": profile_url,
                    "error": "Experience not found"
                })

            # =================================================
            # 7. CLOSE BROWSER
            # =================================================

            await browser.close()


if __name__ == "__main__":
    asyncio.run(main())