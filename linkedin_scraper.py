from urllib.parse import quote_plus

from playwright.sync_api import sync_playwright
from tracker import Tracker
from filters import title_matches, salary_flag
from config import CONFIG

BASE_URL = "https://www.linkedin.com/jobs/search/"
STATE_PATH = "linkedin_state.json"

JOB_TITLES = [
    "creative producer",
    "content producer",
    "video producer",
    "content strategist",
    "brand strategist",
]


def build_linkedin_url(job_title: str) -> str:
    keywords = quote_plus(job_title)
    location = quote_plus("New York, New York, United States")
    url = (
        f"{BASE_URL}"
        f"?keywords={keywords}"
        f"&location={location}"
        f"&position=1"
        f"&pageNum=0"
    )
    return url


def scrape_linkedin_for_title(page, tracker: Tracker, job_title: str):
    search_url = build_linkedin_url(job_title)
    print(f"\n=== Searching LinkedIn for '{job_title}' in NYC ===")
    print(f"Opening {search_url}")
    page.goto(search_url)

    input(
        "\nMake sure you see a list of job cards for this search in the browser.\n"
        "You can scroll a bit to load more.\n"
        "When you're ready for me to scrape them, press ENTER here...\n"
    )

    page.wait_for_timeout(2000)

    cards = page.query_selector_all("li[data-occludable-job-id]")
    print(f"Found {len(cards)} cards for '{job_title}'")

    added_for_title = 0

    for card in cards:
        title_el = card.query_selector("h3")
        if not title_el:
            continue
        title = title_el.inner_text().strip()

        company_el = card.query_selector("h4")
        company = company_el.inner_text().strip() if company_el else ""

        location_el = card.query_selector("span.job-search-card__location")
        location = location_el.inner_text().strip() if location_el else ""

        link_el = card.query_selector("a.base-card__full-link")
        if not link_el:
            continue
        url = link_el.get_attribute("href") or ""
        url = url.split("?")[0]

        salary_text = ""
        salary_meets = salary_flag(salary_text)  # "Unknown"

        if not title_matches(title):
            continue

        job = {
            "source": "linkedin",
            "company": company,
            "title": title,
            "location": location,
            "salary_text": salary_text,
            "salary_meets_threshold": salary_meets,
            "title_matches_whitelist": "Yes",
            "url": url,
            "notes": f"Found via LinkedIn search '{job_title}'",
        }

        tracker.add_job(job)
        added_for_title += 1

    print(f"Added {added_for_title} jobs for '{job_title}' from LinkedIn.")


def main():
    tracker = Tracker()

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=False)

        # 👇 THIS LINE IS THE IMPORTANT PART
        context = browser.new_context(storage_state=STATE_PATH)
        page = context.new_page()

        print(
            "\nI'll reuse the LinkedIn session saved in linkedin_state.json.\n"
            "If LinkedIn has logged you out or asks you to log in again in the browser,\n"
            "you can log in manually and then re-run the login-save script.\n"
        )

        for title in JOB_TITLES:
            scrape_linkedin_for_title(page, tracker, title)

        browser.close()
        print("\nDone. All LinkedIn job titles processed.")


if __name__ == "__main__":
    main()

