"""Fetch -> clean -> store pipeline for the job listings tracker.

Usage:
    python pipeline.py

Pulls one page (300 jobs) from the free arbeitnow.com API, cleans missing
values with pandas, and upserts the rows into data.db so re-runs never
create duplicates. Each run is logged in the ingest_runs table.
"""

from datetime import datetime, timezone

import database
import fetch
import store
import transform

PAGES = 1  # the API serves 300 jobs per page


def run(pages: int = PAGES) -> int:
    """Run the pipeline and return how many new rows were stored."""
    database.init_db()
    fetched_at = datetime.now(timezone.utc).isoformat()
    try:
        raw_jobs = [
            job
            for page in range(1, pages + 1)
            for job in fetch.fetch_jobs(page)
        ]
        rows = transform.clean(raw_jobs, fetched_at=fetched_at)
        inserted = store.save_jobs(rows)
    except Exception as exc:
        store.log_run(transform.SOURCE, "error", 0, f"{type(exc).__name__}: {exc}")
        raise
    store.log_run(
        transform.SOURCE,
        "ok",
        inserted,
        f"fetched={len(raw_jobs)} cleaned={len(rows)}",
    )
    print(
        f"Fetched {len(raw_jobs)} -> kept {len(rows)} clean rows"
        f" -> {inserted} new rows in data.db"
    )
    return inserted


if __name__ == "__main__":
    run()
