"""Fetch job listings from the free arbeitnow.com API (no API key needed)."""

import requests

API_URL = "https://www.arbeitnow.com/api/job-board-api"
TIMEOUT_SECONDS = 30
HEADERS = {"User-Agent": "python-sql-project/1.0 (data pipeline)"}


def fetch_jobs(page: int = 1) -> list[dict]:
    """Return the raw job dicts from one page of the API (300 jobs per page)."""
    response = requests.get(
        API_URL,
        params={"page": page},
        headers=HEADERS,
        timeout=TIMEOUT_SECONDS,
    )
    response.raise_for_status()
    payload = response.json()
    jobs = payload.get("data")
    if not isinstance(jobs, list):
        raise ValueError(f"Unexpected response from {API_URL}: no 'data' list")
    return jobs
