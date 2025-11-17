import time
from datetime import datetime

import gspread
from google.oauth2.service_account import Credentials

SHEET_ID = "1DvcJKLKeyda1__TdQeJWbDAc-DZylbHbByUCF205XQ8"
SCOPES = ["https://www.googleapis.com/auth/spreadsheets"]
SHEET_NAME = "Applications"


def get_worksheet():
    creds = Credentials.from_service_account_file("credentials.json", scopes=SCOPES)
    client = gspread.authorize(creds)
    sh = client.open_by_key(SHEET_ID)
    return sh.worksheet(SHEET_NAME)


def build_existing_key_set(ws):
    """
    Build a set of keys representing jobs already in the sheet.

    Primary key: job_url (if present)
    Fallback key: (company, job_title, location) triple

    Keys are normalized (lowercased, stripped).
    """
    records = ws.get_all_records()
    keys = set()

    for rec in records:
        url = (rec.get("job_url") or "").strip().lower()
        company = (rec.get("company") or "").strip().lower()
        title = (rec.get("job_title") or "").strip().lower()
        location = (rec.get("location") or "").strip().lower()

        if url:
            keys.add(("url", url))
        else:
            keys.add(("triple", company, title, location))

    return keys


def make_job_key(company, job_title, location, job_url):
    """
    Build a comparable key for a new job row using the same logic
    as build_existing_key_set.
    """
    url = (job_url or "").strip().lower()
    company = (company or "").strip().lower()
    job_title = (job_title or "").strip().lower()
    location = (location or "").strip().lower()

    if url:
        return ("url", url)
    else:
        return ("triple", company, job_title, location)


def generate_job_id():
    """
    Simple unique-ish job_id based on timestamp.
    You can replace this with something fancier later if you want.
    """
    return str(int(time.time() * 1000))


def append_job_if_new(
    ws,
    existing_keys,
    *,
    source,
    company,
    job_title,
    location,
    job_url,
    salary_text="",
    salary_meets_threshold="Unknown",
    title_matches_whitelist="Yes",
    status="Saved",
    notes="",
):
    """
    Append a job row to the Applications sheet ONLY if it does not already exist.

    Returns:
        True if appended, False if skipped as duplicate.
    """
    key = make_job_key(company, job_title, location, job_url)
    if key in existing_keys:
        # Already in sheet – skip
        return False

    today_str = datetime.today().strftime("%Y-%m-%d")
    job_id = generate_job_id()

    # Column order:
    # job_id, source, company, job_title, location,
    # salary_text, salary_meets_threshold, title_matches_whitelist,
    # status, date_saved, date_applied, job_url, notes

    row = [
        job_id,
        source,
        company,
        job_title,
        location,
        salary_text,
        salary_meets_threshold,
        title_matches_whitelist,
        status,
        today_str,  # date_saved
        "",         # date_applied
        job_url,
        notes,
    ]

    ws.append_row(row)
    existing_keys.add(key)  # update set so we don't add this again in same run
    return True
