from urllib.parse import quote_plus

from playwright.sync_api import sync_playwright
from tracker import Tracker
from filters import title_matches, salary_flag
from config import CONFIG

BASE_URL = "https://www.indeed.com/jobs"

# You can change or shrink this list as you like
JOB_TITLES = [
    "creative producer",
    "content producer",
    "video producer",
    "content strategist",
    "brand strategist",
]


def build_search_url(job_title: str) -> str:
    q = quote_plus(job_title)
    loc = quote_plus(CONFIG["location"])
    return f"{BASE_URL}?q={q}&l={loc}&jt=fulltime"


def scrape_single_title(job_title: str):
    """
    Launches Chromium, searches Indeed for a single job title,
    scrapes cards, writes to sheet, then closes Chromium.
    """
    tracker = Tracker()
    search_url = build_search_url(job_title)

    print(f"\n=== Searching Indeed for '{job_title}' in {CONFIG['location']} ===")
    print(f"Opening {search_url}")

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=False)
        page = browser.new_page()
        page.goto(search_url)

        # Let YOU handle any "verify you're human" / CAPTCHA
        input(
            "\nIf you see verification in the browser:\n"
            "  1) Solve it in the Chromium window\n"
            "  2) Wait until job results are visible\n"
            "  3) Come back here and press ENTER to continue...\n"
        )

        page.wait_for_timeout(2000)

        cards = page.query_selector_all("div.job_seen_beacon")
        print(f"Found {len(cards)} cards for '{job_title}'")

        added_for_title = 0

        for card in cards:
            title_el = card.query_selector("h2 span")
            if not title_el:
                continue
            title = title_el.inner_text().strip()

            company_el = card.query_selector("span.companyName")
            company = company_el.inner_text().strip() if company_el else ""

            location_el = card.query_selector("div.companyLocation")
            location = location_el.inner_text().strip() if location_el else ""

            salary_el = card.query_selector("div.salary-snippet-container")
            salary_text = salary_el.inner_text().strip() if salary_el else ""

            link_el = card.query_selector("a[data-jk]")
            if not link_el:
                continue
            job_path = link_el.get_attribute("href")
            if not job_path:
                continue

            url = "https://www.indeed.com" + job_path

            # Apply your filters
            if not title_matches(title):
                continue

            salary_meets = salary_flag(salary_text)
            if salary_meets == "No":
                continue

            job = {
                "source": "indeed",
                "company": company,
                "title": title,
                "location": location,
                "salary_text": salary_text,
                "salary_meets_threshold": salary_meets,
                "title_matches_whitelist": "Yes",
                "url": url,
                "notes": f"Found via single-title search '{job_title}'",
            }

            tracker.add_job(job)
            added_for_title += 1

        print(f"Added {added_for_title} jobs for '{job_title}'")
        browser.close()


def main():
    for job_title in JOB_TITLES:
        scrape_single_title(job_title)
    print("\nAll job titles processed.")


if __name__ == "__main__":
    main()

