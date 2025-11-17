import requests
from bs4 import BeautifulSoup
from datetime import datetime

from sheet_utils import (
    get_worksheet,
    build_existing_key_set,
    append_job_if_new,
)

# ---------------------------------------------------------------------
# CONFIG: add/update agency job board URLs here
# ---------------------------------------------------------------------
AGENCIES = [
    # Greenhouse boards (works with scrape_greenhouse)
    {
        "name": "R/GA",
        "careers_url": "https://boards.greenhouse.io/rga",
        "platform": "greenhouse",
    },
    {
        "name": "Johannes Leonardo",
        "careers_url": "https://job-boards.greenhouse.io/johannesleonardo",
        "platform": "greenhouse",
    },
    {
        "name": "Huge",
        "careers_url": "https://job-boards.greenhouse.io/hugeinc",
        "platform": "greenhouse",
    },

    # Generic HTML boards (uses scrape_generic; may return 0 if markup is weird)
    {
        "name": "Droga5",
        "careers_url": "https://droga5.com/careers/",
        "platform": "generic",
    },
    {
        "name": "Wieden+Kennedy",
        "careers_url": "https://www.wk.com/jobs/",
        "platform": "generic",
    },
    {
        "name": "Anomaly",
        "careers_url": "https://www.anomaly-global.com/careers",
        "platform": "generic",
    },
]

NYC_KEYWORDS = ["new york", "nyc", "new york, ny", "brooklyn, ny", "manhattan, ny"]


# ---------------------------------------------------------------------
# Scraper helpers
# ---------------------------------------------------------------------
def is_nyc_location(text: str) -> bool:
    if not text:
        return False
    t = text.lower()
    return any(keyword in t for keyword in NYC_KEYWORDS)


def safe_get(url: str):
    """
    Basic GET with error handling. No attempts to bypass protections.
    """
    try:
        resp = requests.get(url, timeout=20)
        resp.raise_for_status()
        return resp
    except Exception as e:
        print(f"  !! Error fetching {url}: {e}")
        return None


def scrape_greenhouse(agency, ws, existing_keys):
    """
    Scrape a Greenhouse job board (common for agencies).

    We try multiple patterns:
      - Common "opening" containers
      - Fallback: any <a> with '/jobs/' in href
    """
    name = agency["name"]
    url = agency["careers_url"]
    print(f"\nScraping Greenhouse for {name}: {url}")

    resp = safe_get(url)
    if not resp:
        return 0, 0

    soup = BeautifulSoup(resp.text, "html.parser")

    # Try common container patterns first
    openings = []
    for selector in ["div.opening", "section.opening", "li.opening", "div.job", "div.job-row"]:
        found = soup.select(selector)
        if found:
            openings.extend(found)

    # Fallback: treat <a href="/jobs/..."> as openings if we didn't find any containers
    fallback_mode = False
    if not openings:
        fallback_mode = True
        links = soup.find_all("a", href=True)
        for a in links:
            href = a["href"]
            if "/jobs/" not in href:
                continue
            # avoid nav links (like "View all jobs")
            text = (a.get_text(strip=True) or "").strip()
            if not text:
                continue
            openings.append(a)

    added = 0
    skipped = 0

    for o in openings:
        if fallback_mode:
            # o is an <a> element
            a = o
        else:
            a = o.find("a")
            if not a:
                continue

        job_title = (a.get_text(strip=True) or "").strip()
        job_href = a.get("href") or ""
        job_url = job_href
        if job_href.startswith("/"):
            job_url = requests.compat.urljoin(url, job_href)

        # Try to find a location near the link
        location = ""
        # 1) Direct "location" class nearby
        parent = a.parent
        if parent:
            loc_el = parent.find(class_="location")
            if not loc_el:
                # look a bit broader
                for sibling in parent.find_all(["span", "div"], recursive=True):
                    txt = (sibling.get_text(strip=True) or "").lower()
                    if "new york" in txt or "ny" in txt or "remote" in txt or "united states" in txt:
                        location = sibling.get_text(strip=True)
                        break
            else:
                location = loc_el.get_text(strip=True)

        # Final fallback: leave location blank if we didn't find anything
        # (we've already turned off the NYC-only filter above)

        ok = append_job_if_new(
            ws,
            existing_keys,
            source="agency",
            company=name,
            job_title=job_title or "Unknown Title",
            location=location,
            job_url=job_url,
            salary_text="",
            salary_meets_threshold="Unknown",
            title_matches_whitelist="Yes",
            status="Saved",
            notes="Scraped from Greenhouse board",
        )
        if ok:
            added += 1
        else:
            skipped += 1

    print(
        f"  -> {name}: added {added}, skipped {skipped} (existing)"
        + (" [fallback mode]" if fallback_mode else "")
    )
    return added, skipped

def scrape_generic(agency, ws, existing_keys):
    """
    Very generic scraper for sites with custom HTML.
    This WILL need tweaking per agency once you see their markup.
    For now, we look for links that contain 'job' or 'career' and try to
    find nearby location text.

    This is intentionally simple and conservative.
    """
    name = agency["name"]
    url = agency["careers_url"]
    print(f"\nScraping generic board for {name}: {url}")

    resp = safe_get(url)
    if not resp:
        return 0, 0

    soup = BeautifulSoup(resp.text, "html.parser")
    links = soup.find_all("a", href=True)

    added = 0
    skipped = 0

    for a in links:
        text = (a.get_text(strip=True) or "").strip()
        href = a["href"]

        # Heuristic: likely job posting link
        href_lower = href.lower()
        text_lower = text.lower()
        if not any(keyword in href_lower for keyword in ["job", "career", "position", "opening"]):
            if not any(keyword in text_lower for keyword in ["producer", "strategist", "writer", "creative", "content"]):
                continue

        # Try to get nearby location text (parent/sibling)
        location = ""
        parent = a.parent
        if parent:
            # Look for any span/div nearby that contains NY text
            for sibling in parent.find_all(["span", "div"], recursive=True):
                s_txt = sibling.get_text(strip=True).lower()
                if is_nyc_location(s_txt):
                    location = sibling.get_text(strip=True)
                    break

        if not is_nyc_location(location):
            # If we couldn't confirm NYC, skip it for now
            continue

        job_title = text or "Unknown Title"
        job_url = href
        if href.startswith("/"):
            job_url = requests.compat.urljoin(url, href)

        ok = append_job_if_new(
            ws,
            existing_keys,
            source="agency",
            company=name,
            job_title=job_title,
            location=location,
            job_url=job_url,
            salary_text="",
            salary_meets_threshold="Unknown",
            title_matches_whitelist="Yes",
            status="Saved",
            notes="Scraped from generic careers page",
        )
        if ok:
            added += 1
        else:
            skipped += 1

    print(f"  -> {name}: added {added}, skipped {skipped} (existing)")
    return added, skipped


def scrape_lever(agency, ws, existing_keys):
    """
    Scraper for Lever boards (if any agencies you add use Lever).
    Typical structure:
      - <div class="posting">
          <a class="posting-title" href="...">
             <h5>Title</h5>
             <div class="posting-categories"><span>Location</span> ...</div>
          </a>
    """
    name = agency["name"]
    url = agency["careers_url"]
    print(f"\nScraping Lever for {name}: {url}")

    resp = safe_get(url)
    if not resp:
        return 0, 0

    soup = BeautifulSoup(resp.text, "html.parser")
    postings = soup.select("div.posting")

    added = 0
    skipped = 0

    for p in postings:
        a = p.find("a", class_="posting-title")
        if not a:
            continue

        job_title = (a.get_text(strip=True) or "").strip()
        job_href = a.get("href") or ""
        job_url = job_href
        if job_href.startswith("/"):
            job_url = requests.compat.urljoin(url, job_href)

        loc_el = p.select_one(".posting-categories span")
        location = (loc_el.get_text(strip=True) if loc_el else "").strip()

        if not is_nyc_location(location):
            continue

        ok = append_job_if_new(
            ws,
            existing_keys,
            source="agency",
            company=name,
            job_title=job_title,
            location=location,
            job_url=job_url,
            salary_text="",
            salary_meets_threshold="Unknown",
            title_matches_whitelist="Yes",
            status="Saved",
            notes="Scraped from Lever board",
        )
        if ok:
            added += 1
        else:
            skipped += 1

    print(f"  -> {name}: added {added}, skipped {skipped} (existing)")
    return added, skipped


# ---------------------------------------------------------------------
# Main entry point
# ---------------------------------------------------------------------
def scrape_all_agencies():
    ws = get_worksheet()
    existing_keys = build_existing_key_set(ws)

    total_added = 0
    total_skipped = 0

    for agency in AGENCIES:
        platform = agency.get("platform", "generic").lower()
        if platform == "greenhouse":
            added, skipped = scrape_greenhouse(agency, ws, existing_keys)
        elif platform == "lever":
            added, skipped = scrape_lever(agency, ws, existing_keys)
        else:
            added, skipped = scrape_generic(agency, ws, existing_keys)

        total_added += added
        total_skipped += skipped

    print("\n=== Summary ===")
    print(f"Total new agency jobs added: {total_added}")
    print(f"Total duplicates skipped: {total_skipped}")


if __name__ == "__main__":
    scrape_all_agencies()
