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

        print("Opening Experience page...")

        await page.goto(
            PROFILE_URL + "/details/experience/",
            wait_until="domcontentloaded",
            timeout=60000
        )

        await page.wait_for_timeout(3000)

        # Find Experience edit link
        link = page.locator(
            'a[href*="/details/experience/edit/forms/"]'
        ).first

        if await link.count() == 0:
            print("Experience edit link not found")
            return

        edit_url = await link.get_attribute("href")

        if edit_url.startswith("/"):
            edit_url = (
                "https://www.linkedin.com" + edit_url
            )

        print("Opening:", edit_url)

        await page.goto(
            edit_url,
            wait_until="domcontentloaded",
            timeout=60000
        )

        await page.wait_for_timeout(3000)

        # =====================================================
        # INSPECT ALL SELECT ELEMENTS
        # =====================================================

        selects = page.locator("select")

        count = await selects.count()

        print("\nTOTAL SELECTS:", count)

        for i in range(count):

            select = selects.nth(i)

            print("\n")
            print("==========================================")
            print("SELECT INDEX:", i)
            print("==========================================")

            # Current value
            try:
                value = await select.input_value()

                print(
                    "CURRENT VALUE:",
                    repr(value)
                )

            except Exception as e:

                print(
                    "CURRENT VALUE ERROR:",
                    e
                )

            # Selected option
            try:

                selected = select.locator(
                    "option:checked"
                )

                if await selected.count() > 0:

                    selected_text = (
                        await selected.inner_text()
                    ).strip()

                    selected_value = (
                        await selected.get_attribute(
                            "value"
                        )
                    )

                    print(
                        "SELECTED TEXT:",
                        repr(selected_text)
                    )

                    print(
                        "SELECTED VALUE:",
                        repr(selected_value)
                    )

                else:

                    print("NO SELECTED OPTION")

            except Exception as e:

                print(
                    "SELECTED OPTION ERROR:",
                    e
                )

            # All options
            print("\nALL OPTIONS:")

            options = select.locator("option")

            option_count = await options.count()

            for j in range(option_count):

                option = options.nth(j)

                text = (
                    await option.inner_text()
                ).strip()

                value = await option.get_attribute(
                    "value"
                )

                print(
                    f"{j}: "
                    f"TEXT={text!r} "
                    f"VALUE={value!r}"
                )

        print("\n")
        print("==========================================")
        print("END SELECT DEBUG")
        print("==========================================")

        input("\nPress ENTER to close...")

        await browser.close()


if __name__ == "__main__":

    asyncio.run(main())