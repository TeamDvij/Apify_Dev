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

        experience_url = (
            PROFILE_URL.rstrip("/")
            + "/details/experience/"
        )

        print("Opening Experience page...")

        await page.goto(
            experience_url,
            wait_until="domcontentloaded",
            timeout=60000
        )

        await page.wait_for_timeout(3000)

        # Find first experience edit link
        link = page.locator(
            'a[href*="/details/experience/edit/forms/"]'
        ).first

        if await link.count() == 0:

            print("Experience entry not found")

            await browser.close()

            return

        edit_url = await link.get_attribute("href")

        print("Opening:")
        print(edit_url)

        await page.goto(
            edit_url,
            wait_until="domcontentloaded",
            timeout=60000
        )

        await page.wait_for_timeout(3000)

        # =====================================================
        # FIND EMPLOYMENT SELECT
        # =====================================================

        selects = page.locator("select")

        count = await selects.count()

        print("\n========== ALL SELECTS ==========\n")

        for i in range(count):

            select = selects.nth(i)

            print(f"SELECT {i}")

            print(
                "ID:",
                await select.get_attribute("id")
            )

            print(
                "VALUE:",
                await select.input_value()
            )

            print(
                "TEXT:",
                await select.inner_text()
            )

            print(
                "HTML:"
            )

            print(
                await select.evaluate(
                    "(el) => el.outerHTML"
                )
            )

            print(
                "\n--------------------------------\n"
            )

        # =====================================================
        # EMPLOYMENT SELECT
        # =====================================================

        if count > 1:

            employment = selects.nth(1)

            print(
                "\n========== EMPLOYMENT SELECT ==========\n"
            )

            print(
                "Current value:",
                repr(
                    await employment.input_value()
                )
            )

            print(
                "Selected index:",
                await employment.evaluate(
                    "(el) => el.selectedIndex"
                )
            )

            print(
                "Selected option:",
                await employment.evaluate(
                    """
                    (el) => {
                        const option =
                            el.options[el.selectedIndex];

                        if (!option) {
                            return null;
                        }

                        return {
                            text: option.text,
                            value: option.value,
                            index: el.selectedIndex
                        };
                    }
                    """
                )
            )

            print(
                "\nALL OPTIONS:"
            )

            options = employment.locator("option")

            option_count = await options.count()

            for i in range(option_count):

                option = options.nth(i)

                print(
                    i,
                    "TEXT=",
                    repr(
                        await option.inner_text()
                    ),
                    "VALUE=",
                    repr(
                        await option.get_attribute(
                            "value"
                        )
                    ),
                    "SELECTED=",
                    await option.is_checked()
                    if await option.get_attribute("type")
                    else "N/A"
                )

            print(
                "\n========================================"
            )

        # =====================================================
        # PRINT HTML AROUND EMPLOYMENT LABEL
        # =====================================================

        print(
            "\n========== EMPLOYMENT LABEL HTML ==========\n"
        )

        label = page.get_by_text(
            "Employment type",
            exact=True
        ).first

        if await label.count() > 0:

            print(
                await label.evaluate(
                    """
                    (el) => {
                        let parent = el;

                        for (let i = 0; i < 5; i++) {
                            if (parent.parentElement) {
                                parent =
                                    parent.parentElement;
                            }
                        }

                        return parent.outerHTML;
                    }
                    """
                )
            )

        else:

            print("Employment label not found")

        print(
            "\n============================================"
        )

        input(
            "\nPress ENTER to close..."
        )

        await browser.close()


if __name__ == "__main__":

    asyncio.run(main())