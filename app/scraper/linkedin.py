from playwright.async_api import async_playwright

from app.scraper.browser import create_browser_context
from extract_experience import parse_experience


# =========================================================
# PERMANENT PROFILE ERROR
# =========================================================

class ProfileNotFoundError(Exception):
    """Raised when LinkedIn returns a 404/non-existent profile."""

    pass


# =========================================================
# SCRAPE PROFILE
# =========================================================

async def scrape_profile(profile_url: str):

    print(f"Starting scrape: {profile_url}")

    async with async_playwright() as playwright:

        browser, context = await create_browser_context(
            playwright
        )

        page = await context.new_page()

        try:

            # -----------------------------------------
            # Open LinkedIn profile
            # -----------------------------------------

            print("Opening LinkedIn profile...")

            await page.goto(
                profile_url,
                wait_until="domcontentloaded",
                timeout=60000,
            )

            await page.wait_for_timeout(3000)

            print("Current URL:", page.url)
            print("Page title:", await page.title())

            # -----------------------------------------
            # Detect LinkedIn 404
            # -----------------------------------------

            if "/404/" in page.url.lower():

                print()
                print("LINKEDIN PROFILE NOT FOUND")
                print("Profile URL:", profile_url)
                print("LinkedIn redirected to:", page.url)

                raise ProfileNotFoundError(
                    "LinkedIn profile not found"
                )

            # -----------------------------------------
            # Open Experience details page
            # -----------------------------------------

            experience_url = (
                profile_url.rstrip("/")
                + "/details/experience/"
            )

            print()
            print(
                "Extracting Experience from details page..."
            )

            print("Opening Experience URL:")
            print(experience_url)

            await page.goto(
                experience_url,
                wait_until="domcontentloaded",
                timeout=60000,
            )

            await page.wait_for_timeout(3000)

            print("Experience page URL:", page.url)

            # -----------------------------------------
            # Detect LinkedIn 404 on Experience page
            # -----------------------------------------

            if "/404/" in page.url.lower():

                print()
                print(
                    "LINKEDIN PROFILE / EXPERIENCE PAGE NOT FOUND"
                )

                print(
                    "Profile URL:",
                    profile_url
                )

                print(
                    "LinkedIn redirected to:",
                    page.url
                )

                raise ProfileNotFoundError(
                    "LinkedIn profile not found"
                )

            # -----------------------------------------
            # Get page body text
            # -----------------------------------------

            body_text = await page.locator(
                "body"
            ).inner_text()

            # -----------------------------------------
            # Find Experience heading
            # -----------------------------------------

            lines = [
                line.strip()
                for line in body_text.splitlines()
                if line.strip()
            ]

            print(
                f"Total cleaned lines: {len(lines)}"
            )

            experience_index = None

            for index, line in enumerate(lines):

                if line.strip().lower() == "experience":

                    experience_index = index

                    print(
                        "Experience heading found "
                        f"at line: {index}"
                    )

                    break

            if experience_index is None:

                print(
                    "Experience heading not found"
                )

                return None

            # -----------------------------------------
            # Extract Experience section
            # -----------------------------------------

            experience_lines = []

            for line in lines[
                experience_index + 1:
            ]:

                # Stop at common sections after Experience
                if line.lower() in {
                    "more profiles for you",
                    "education",
                    "skills",
                    "interests",
                    "recommendations",
                }:
                    break

                experience_lines.append(line)

            # -----------------------------------------
            # Remove obvious navigation/footer content
            # -----------------------------------------

            cleaned_experience_lines = []

            for line in experience_lines:

                if line in {
                    "Message",
                    "Connect",
                    "Follow",
                }:
                    continue

                cleaned_experience_lines.append(
                    line
                )

            experience_lines = (
                cleaned_experience_lines
            )

            print()
            print(
                "========== EXPERIENCE LINES =========="
            )

            for index, line in enumerate(
                experience_lines
            ):

                print(
                    f"{index}: {line}"
                )

            print(
                "======================================="
            )

            # -----------------------------------------
            # Convert lines back to text
            # -----------------------------------------

            raw_experience_text = "\n".join(
                experience_lines
            )

            if not raw_experience_text.strip():

                print(
                    "Experience section is empty"
                )

                return None

            # -----------------------------------------
            # Parse structured Experience
            # -----------------------------------------

            result = parse_experience(
                raw_experience_text
            )

            if not result:

                print(
                    "Experience data not found"
                )

                return None

            # -----------------------------------------
            # Print final result
            # -----------------------------------------

            print()
            print(
                "========== SCRAPER RESULT =========="
            )

            for key, value in result.items():

                print(
                    f"{key}: {value}"
                )

            print(
                "===================================="
            )

            return result

        # =================================================
        # IMPORTANT:
        # Do NOT swallow ProfileNotFoundError.
        # Worker needs to know this is a permanent failure.
        # =================================================

        except ProfileNotFoundError:

            print()
            print(
                "PERMANENT ERROR: LinkedIn profile not found"
            )

            raise

        # =================================================
        # Other scraper errors
        # =================================================

        except Exception as exc:

            print()
            print(
                "SCRAPER ERROR:"
            )

            print(exc)

            return None

        # =================================================
        # CLEANUP
        # =================================================

        finally:

            await context.close()
            await browser.close()

            print("Browser closed.")