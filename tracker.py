import gspread
from google.oauth2.service_account import Credentials
from datetime import date
from hashlib import sha1

SHEET_ID = "1DvcJKLKeyda1__TdQeJWbDAc-DZylbHbByUCF205XQ8"
SCOPES = ["https://www.googleapis.com/auth/spreadsheets"]

class Tracker:
    def __init__(self):
        creds = Credentials.from_service_account_file("credentials.json", scopes=SCOPES)
        client = gspread.authorize(creds)
        sh = client.open_by_key(SHEET_ID)
        self.ws = sh.worksheet("Applications")

    def make_job_id(self, title, company, url):
        base = f"{title}|{company}|{url}"
        return sha1(base.encode()).hexdigest()[:12]

    def job_exists(self, job_id):
        # Column A is job_id
        ids = self.ws.col_values(1)
        return job_id in ids

    def add_job(self, job: dict):
        """
        job should have keys:
        source, company, title, location, salary_text,
        salary_meets_threshold, title_matches_whitelist, url
        """
        job_id = self.make_job_id(job["title"], job["company"], job["url"])
        if self.job_exists(job_id):
            print(f"Job already exists: {job['title']} at {job['company']}")
            return

        today = str(date.today())
        row = [
            job_id,                          # job_id
            job["source"],                   # source
            job["company"],                  # company
            job["title"],                    # job_title
            job["location"],                 # location
            job.get("salary_text", ""),      # salary_text
            job.get("salary_meets_threshold", "Unknown"),
            job.get("title_matches_whitelist", "Unknown"),
            "Saved",                         # status
            today,                           # date_saved
            "",                              # date_applied
            job["url"],                      # job_url
            job.get("notes", "")             # notes
        ]

        self.ws.append_row(row)
        print(f"Added job: {job['title']} at {job['company']}")

