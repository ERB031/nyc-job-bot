#!/usr/bin/env bash

# Always run from the folder this script lives in
cd "$(dirname "$0")"

# Activate virtual environment
source venv/bin/activate

# 1) Scrape agency job boards
python3 agencies_scraper.py

# 2) Update Apply Ready statuses
python3 mark_apply_ready.py

# 3) Run the apply helper (answer + cover letters + status updates)
python3 apply_helper.py
