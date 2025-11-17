from urllib.parse import quote_plus

from playwright.sync_api import sync_playwright
from tracker import Tracker
from filters import title_matches, salary_flag
from config import CONFIG

BASE_URL = "https://www.indeed.com/jobs"

# Focused queries for v1
SEARCH_QUERIES = [
    "creative producer",
    "content producer",
    "video producer",
    "content strategist",
    "brand strategist"
]


def build_search_url(query: str) -> str:
    q = quote_plus(query)
    loc = quote_plus(CONFIG["location"])
    return f"{BASE_URL}?q={q}&l={loc}&jt=fulltime"


def fetch_indeed_jobs_browser():
    tracker = Tracker()
    total_added = 0

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=False)
        page = browser.new_page()

        for query in SEARCH_QUERIES:
            search_url = build_search_url(query)
            print(f"\n=== Searching Indeed for '{query}' in {CONFIG['location']} ===")
            print(f"Opening {search_url}")
            page.goto(search_url)

            # Let YOU solve any Cloudflare / human verification
            input(
                "\nIf you see 'Additional Verification Required' or CAPTCHA in the browser:\n"
                "1) Solve it in the Chromium window\n"
                "2) Wait until job results appear\n"
                "3) Return here and press ENTER to continue...\n"
            )

            page.wait_for_timeout(2000)

            # Select job cards
            cards = page.query_selector_all("div.job_seen_beacon")
            print(f"Found {len(cards)} cards for query '{query}'")

            added_for_query = 0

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

                # Your filters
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
                    "notes": f"Found via Indeed query '{query}'"
                }

                tracker.add_job(job)
                added_for_query += 1
                total_added += 1

            print(f"Added {added_for_query} jobs for query '{query}'")

        print(f"\nDone. Total new jobs added from Indeed: {total_added}")

        browser.close()


if __name__ == "__main__":
    fetch_indeed_jobs_browser()

