import json
import os
import re
import textwrap
import webbrowser
from datetime import datetime

import gspread
from google.oauth2.service_account import Credentials
from reportlab.lib.pagesizes import LETTER
from reportlab.pdfgen import canvas

# ---- CONFIG ----
SHEET_ID = "1DvcJKLKeyda1__TdQeJWbDAc-DZylbHbByUCF205XQ8"
SCOPES = ["https://www.googleapis.com/auth/spreadsheets"]
SHEET_NAME = "Applications"
PROFILE_PATH = "profile.json"

# Folder on Desktop for cover letters
COVER_LETTER_DIR = os.path.expanduser("~/Desktop/CoverLetters")


# ---- HELPERS ----
def load_profile(path=PROFILE_PATH):
    with open(path, "r") as f:
        return json.load(f)


def get_worksheet():
    creds = Credentials.from_service_account_file("credentials.json", scopes=SCOPES)
    client = gspread.authorize(creds)
    sh = client.open_by_key(SHEET_ID)
    return sh.worksheet(SHEET_NAME)


def get_apply_ready_jobs():
    """
    Fetch jobs from the Applications sheet that are 'apply-ish'.

    For now:
    - Normalize casing/whitespace
    - Any status containing the word 'apply' counts
      (e.g. 'Apply Ready', 'apply ready', 'apply', 'ready to apply')
    - Require a non-empty job_url
    """
    ws = get_worksheet()
    records = ws.get_all_records()
    jobs = []

    sources_seen = set()
    statuses_seen = set()

    for idx, rec in enumerate(records):
        sheet_row = idx + 2  # row 1 is header

        raw_source = rec.get("source", "")
        raw_status = rec.get("status", "")
        raw_url = rec.get("job_url", "")

        source = str(raw_source).strip().lower()
        status = str(raw_status).strip().lower()
        job_url = str(raw_url).strip()

        if source:
            sources_seen.add(source)
        if status:
            statuses_seen.add(status)

        # Skip rows with no URL
        if not job_url:
            continue

        # We only care about statuses that mean "ready to apply",
        # not ones that mean "already applied".
        if not status:
            continue

        # If the status includes "applied", we do NOT want to show it again
        # e.g. "applied", "already applied", etc.
        if "applied" in status:
            continue

        # Only keep statuses that mention "apply" in some way:
        # e.g. "apply ready", "ready to apply", "apply", etc.
        if "apply" not in status:
            continue

        rec["sheet_row"] = sheet_row
        jobs.append(rec)

    print("Debug: distinct sources in sheet:", sorted(sources_seen))
    print("Debug: distinct statuses in sheet:", sorted(statuses_seen))
    print(f"Debug: Found {len(jobs)} row(s) whose status contains 'apply' and have a job_url.")
    return jobs, ws


def update_job_status(ws, sheet_row: int, new_status: str):
    """
    Update status and date_applied (if Applied) for a given sheet row.

    Columns (1-based):
    A job_id
    B source
    C company
    D job_title
    E location
    F salary_text
    G salary_meets_threshold
    H title_matches_whitelist
    I status
    J date_saved
    K date_applied
    L job_url
    M notes
    """
    status_col_idx = 9  # I
    ws.update_cell(sheet_row, status_col_idx, new_status)

    if new_status.lower() == "applied":
        date_applied_col_idx = 11  # K
        today = datetime.today().strftime("%Y-%m-%d")
        ws.update_cell(sheet_row, date_applied_col_idx, today)


# ---- ANSWER & COVER LETTER GENERATORS ----
def generate_short_answers(profile, job):
    """
    Build a set of reusable short answers tailored lightly to the job.
    """
    sa = profile.get("short_answers", {})
    role = job.get("job_title", "this role")
    company = job.get("company", "your team")

    why = sa.get("why_role_generic", "")
    if "this role" in why:
        why = why.replace("this role", role)

    strengths = sa.get("greatest_strengths", "")
    project = sa.get("lead_project_example", "")

    text = []
    text.append(f"--- Short Answer: Why are you interested in this role at {company}? ---\n")
    if why:
        text.append(textwrap.fill(why, width=80))
    else:
        text.append("(No generic 'why' answer found in profile.json)")

    text.append("\n\n--- Short Answer: What are your greatest strengths? ---\n")
    if strengths:
        text.append(textwrap.fill(strengths, width=80))
    else:
        text.append("(No 'greatest_strengths' answer found in profile.json)")

    text.append("\n\n--- Short Answer: Example of a project you led ---\n")
    if project:
        text.append(textwrap.fill(project, width=80))
    else:
        text.append("(No 'lead_project_example' answer found in profile.json)")

    return "\n".join(text)


def generate_cover_letter_text(profile, job):
    """
    Generate a simple, tailored cover letter for this specific job.
    """
    role = job.get("job_title", "the role")
    company = job.get("company", "your company")
    location = job.get("location", "")
    headline = profile.get("headline", "Creative Producer & Storyteller")
    sa = profile.get("short_answers", {})

    why = sa.get("why_role_generic", "")
    strengths = sa.get("greatest_strengths", "")
    project = sa.get("lead_project_example", "")

    paragraphs = []

    # Greeting
    paragraphs.append(f"Dear Hiring Manager at {company},")

    # Intro paragraph
    intro = (
        f"I am writing to express my interest in the {role} position at {company}. "
        f"As a {headline.lower()}, I bring experience across creative production, "
        f"storytelling, and strategy, and I’m excited about the opportunity to contribute "
        f"to your work in {location or 'New York'}."
    )
    paragraphs.append(intro)

    # Why this role / company
    if why:
        paragraphs.append("I am particularly drawn to this role because " + why)

    # Strengths
    if strengths:
        paragraphs.append("In previous roles, I’ve demonstrated strengths in " + strengths)

    # Project example
    if project:
        paragraphs.append("For example, " + project)

    # Closing
    paragraphs.append(
        "I would welcome the chance to discuss how my background in creative production, "
        "strategy, and execution can support your team’s goals. "
        "Thank you for your time and consideration."
    )

    paragraphs.append("Sincerely,\n" + profile.get("full_name", "Your Name"))

    wrapped = "\n\n".join(textwrap.fill(p, width=80) for p in paragraphs)
    return wrapped


def sanitize_for_filename(text_value: str) -> str:
    """
    Turn job titles into safe filename chunks:
    'Senior Creative Producer (NYC)' -> 'Senior_Creative_Producer_NYC'
    """
    if not text_value:
        return "UnknownRole"
    # Replace non-alphanumeric with space
    cleaned = re.sub(r"[^A-Za-z0-9]+", " ", text_value)
    # Collapse spaces and replace with underscore
    cleaned = "_".join(cleaned.strip().split())
    return cleaned or "UnknownRole"


def save_cover_letter_pdf(letter_text: str, job) -> str:
    """
    Save the cover letter text as a PDF on the Desktop in the CoverLetters folder.
    File name: coverletter_*JOBTITLE*.pdf (sanitized).
    Returns the full file path.
    """
    os.makedirs(COVER_LETTER_DIR, exist_ok=True)

    job_title = job.get("job_title", "Unknown Role")
    safe_title = sanitize_for_filename(job_title)
    filename = f"coverletter_{safe_title}.pdf"
    full_path = os.path.join(COVER_LETTER_DIR, filename)

    c = canvas.Canvas(full_path, pagesize=LETTER)
    width, height = LETTER

    # Simple text rendering with line wrapping
    text_obj = c.beginText(72, height - 72)  # 1 inch margins
    text_obj.setFont("Times-Roman", 11)

    # Wrap each paragraph to ~90 characters and write line by line
    for line in letter_text.splitlines():
        if line.strip() == "":
            text_obj.textLine("")  # blank line
            continue

        wrapped_lines = textwrap.wrap(line, width=90)
        for wl in wrapped_lines:
            text_obj.textLine(wl)

        # Extra blank line between paragraphs
        text_obj.textLine("")

        # Check for page overflow
        if text_obj.getY() < 72:
            c.drawText(text_obj)
            c.showPage()
            text_obj = c.beginText(72, height - 72)
            text_obj.setFont("Times-Roman", 11)

    c.drawText(text_obj)
    c.showPage()
    c.save()

    return full_path


# ---- MAIN ----
def main():
    profile = load_profile()
    jobs, ws = get_apply_ready_jobs()

    if not jobs:
        print("No jobs with status containing 'apply' found.")
        return

    print(f"\nFound {len(jobs)} apply-ready job(s):")
    for i, job in enumerate(jobs, start=1):
        print(f"{i}. {job.get('job_title')} @ {job.get('company')} ({job.get('job_url')})")

    proceed = input("\nProceed to open these jobs one by one in your browser? (y/n): ").strip().lower()
    if proceed != "y":
        print("Aborting.")
        return

    for job in jobs:
        title = job.get("job_title", "Unknown Title")
        company = job.get("company", "Unknown Company")
        url = job.get("job_url")
        sheet_row = job["sheet_row"]

        print(f"\n=== Job: {title} @ {company} ===")
        print(f"Opening in your default browser: {url}")
        webbrowser.open(url)

        # Optional: generate answers / cover letter
        gen = input(
            "\nType 'g' to generate suggested short answers and a cover letter PDF for this job,\n"
            "or just press ENTER to skip: "
        ).strip().lower()

        if gen == "g":
            print("\n================= SUGGESTED SHORT ANSWERS =================\n")
            sa_text = generate_short_answers(profile, job)
            print(sa_text)

            print("\n================= SUGGESTED COVER LETTER (TEXT) ==================\n")
            letter_text = generate_cover_letter_text(profile, job)
            print(letter_text)

            pdf_path = save_cover_letter_pdf(letter_text, job)
            print(f"\nCover letter PDF saved to:\n  {pdf_path}\n")

        print(
            "\nIn your browser:\n"
            "  1) Complete the application (LinkedIn, Indeed, or external ATS).\n"
            "  2) Submit or decide not to apply.\n"
        )

        decision = input(
            "When you're done, press:\n"
            "  'a' to mark as Applied\n"
            "  'r' to mark as Rejected\n"
            "  's' to leave status unchanged\n"
            "Your choice: "
        ).strip().lower()

        if decision == "a":
            update_job_status(ws, sheet_row, "Applied")
            print(f"Marked as Applied in sheet: {title} @ {company}")
        elif decision == "r":
            update_job_status(ws, sheet_row, "Rejected")
            print(f"Marked as Rejected in sheet: {title} @ {company}")
        else:
            print(f"Left status unchanged for: {title} @ {company}")

    print("\nDone processing apply-ready jobs.")


if __name__ == "__main__":
    main()
