from sheet_utils import get_worksheet, build_existing_key_set, append_job_if_new


def add_agency_job(
    company,
    job_title,
    location,
    job_url,
    notes="",
    salary_text="",
    salary_meets_threshold="Unknown",
    title_matches_whitelist="Yes",
    status="Saved",
):
    """
    Add a single agency job to the Applications sheet, if it's not a duplicate.
    """
    ws = get_worksheet()
    existing_keys = build_existing_key_set(ws)

    ok = append_job_if_new(
        ws,
        existing_keys,
        source="agency",
        company=company,
        job_title=job_title,
        location=location,
        job_url=job_url,
        salary_text=salary_text,
        salary_meets_threshold=salary_meets_threshold,
        title_matches_whitelist=title_matches_whitelist,
        status=status,
        notes=notes,
    )

    if ok:
        print(f"Added new agency job: {job_title} @ {company}")
    else:
        print(f"Skipped duplicate agency job: {job_title} @ {company}")


def prompt_add_agency_job():
    """
    Simple CLI prompt to add an agency job by typing details into the terminal.
    """
    print("Add a new agency job to the Applications sheet.")
    company = input("Company / Agency name: ").strip()
    job_title = input("Job title: ").strip()
    location = input("Location: ").strip()
    job_url = input("Job URL: ").strip()
    notes = input("Notes (optional): ").strip()

    add_agency_job(
        company=company,
        job_title=job_title,
        location=location,
        job_url=job_url,
        notes=notes,
    )


if __name__ == "__main__":
    prompt_add_agency_job()
