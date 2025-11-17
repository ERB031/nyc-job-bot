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


def mark_apply_ready():
    ws = get_worksheet()
    records = ws.get_all_records()

    if not records:
        print("No records found in Applications sheet.")
        return

    updated_count = 0

    for idx, rec in enumerate(records):
        sheet_row = idx + 2  # row 1 is header

        status = (rec.get("status") or "").strip()
        source = (rec.get("source") or "").strip().lower()
        title_match = (rec.get("title_matches_whitelist") or "").strip()
        salary_flag = (rec.get("salary_meets_threshold") or "").strip()

        # Only upgrade Saved jobs
        if status != "Saved":
            continue

        # Only consider LinkedIn + Indeed for now
        if source not in ["linkedin", "indeed"]:
            continue

        # Must match your creative/whitelisted title rules
        if title_match != "Yes":
            continue

        # Salary must be Yes or Unknown (we allow unknowns)
        if salary_flag not in ["Yes", "Unknown"]:
            continue

        # If all conditions pass, mark as Apply Ready
        status_col_idx = 9  # "status" is column I (A=1,...,I=9)
        ws.update_cell(sheet_row, status_col_idx, "Apply Ready")
        updated_count += 1
        print(f"Marked row {sheet_row} as Apply Ready: {rec.get('job_title')} @ {rec.get('company')}")

    print(f"\nDone. Updated {updated_count} job(s) to 'Apply Ready'.")


if __name__ == "__main__":
    mark_apply_ready()


