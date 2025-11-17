from playwright.sync_api import sync_playwright

STATE_PATH = "linkedin_state.json"


def main():
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=False)
        context = browser.new_context()
        page = context.new_page()

        print(
            "\nA Chromium window is opening to LinkedIn.\n"
            "1) Log into your LinkedIn account in that window (email, password, 2FA).\n"
            "2) Once you're fully logged in and can see your feed or the Jobs tab,\n"
            "   come back here and press ENTER to save your session.\n"
        )

        page.goto("https://www.linkedin.com/")

        input("After you're fully logged in on LinkedIn in the browser, press ENTER here... ")

        context.storage_state(path=STATE_PATH)
        print(f"\nSaved LinkedIn session state to {STATE_PATH}")

        browser.close()


if __name__ == "__main__":
    main()

