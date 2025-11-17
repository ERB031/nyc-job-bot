from tracker import Tracker

tracker = Tracker()

fake_job = {
    "source": "manual_test",
    "company": "HomeBody Boxing Creative Studio",
    "title": "Creative Producer",
    "location": "New York, NY",
    "salary_text": "$80,000 - $100,000 a year",
    "salary_meets_threshold": "Yes",
    "title_matches_whitelist": "Yes",
    "url": "https://example.com/homebody-creative-producer",
    "notes": "Inserted via Tracker test script."
}

tracker.add_job(fake_job)

