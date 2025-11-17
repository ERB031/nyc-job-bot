import requests
from bs4 import BeautifulSoup

from tracker import Tracker
from filters import title_matches, salary_flag
from config import CONFIG


BASE_URL = "https://www.indeed.com/jobs"


def fetch_indeed_jobs():
    tracker = Tracker()

    # For v1, just search on a generic creative keyword.
    # Indeed doesn't support huge OR queries nicely, so we start simple.
    query = "creative producer"

    params = {
        "q": query,
        "l": CONFIG["location"],
        "jt": "fulltime"
    }

    print(f"Requesting Indeed jobs for query='{query}' in {CONFIG['location']}...")
    resp = requests.get(BASE_URL, params=params, headers={
        "User-Agent": "Mozilla/5.0"
    })
    resp.raise_for_status()

    soup = BeautifulSoup(resp.text, "html.parser")

    cards = soup.select("div.job_seen_beacon")
    print(f"Found {len(cards)} job cards on page.")

    added_count = 0

    for card in cards:
        # title
        title_el = card.select_one("h2 span")
        if not title_el:
            continue
        title = title_el.get_text(strip=True)

        # company
        company_el = card.select_one("span.companyName")
        company = company_el.get_text(strip=True) if company_el else ""

        # location
        location_el = card.select_one("div.companyLocation")
        location = location_el.get_text(strip=True) if location_el else ""

        # salary
        salary_el = card.select_one("div.salary-snippet-container")
        salary_text = salary_el.get_text(strip=True) if salary_el else ""

        # link
        link_el = card.select_one("a[data-jk]")
        if not link_el:
            continue
        job_path = link_el.get("href")
        if not job_path:
            continue
        url = "https://www.indeed.com" + job_path

        # Apply your filters
        if not title_matches(title):
            # skip titles that don't match your creative patterns
            continue

        salary_meets = salary_flag(salary_text)
        if salary_meets == "No":
            # clearly below threshold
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
            "notes": ""
        }

        tracker.add_job(job)
        added_count += 1

    print(f"Done. Added {added_count} new jobs from Indeed.")


if __name__ == "__main__":
    fetch_indeed_jobs()

