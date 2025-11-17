import gspread
from google.oauth2.service_account import Credentials
from datetime import date

# 1. Auth setup
SCOPES = ["https://www.googleapis.com/auth/spreadsheets"]
creds = Credentials.from_service_account_file("credentials.json", scopes=SCOPES)
client = gspread.authorize(creds)

# 2. Open the sheet by its ID
SHEET_ID = "1DvcJKLKeyda1__TdQeJWbDAc-DZylbHbByUCF205XQ8"  # your sheet ID
sh = client.open_by_key(SHEET_ID)
ws = sh.worksheet("Applications")  # tab name

# 3. Append a test row
today = str(date.today())

row = [
    "test_job_id_123",      # job_id
    "manual_test",          # source
    "Test Company",         # company
    "Creative Producer",    # job_title
    "New York, NY",         # location
    "$80,000 - $100,000",   # salary_text
    "Yes",                  # salary_meets_threshold
    "Yes",                  # title_matches_whitelist
    "Saved",                # status
    today,                  # date_saved
    "",                     # date_applied
    "https://example.com",  # job_url
    "This is a test row"    # notes
]

ws.append_row(row)
print("Row appended successfully.")

