"""Write cleaned job rows into data.db without creating duplicates."""

from datetime import datetime, timezone

import database

JOB_COLUMNS = (
    "company_id",
    "source",
    "external_id",
    "title",
    "location",
    "is_remote",
    "tags",
    "job_types",
    "salary_min",
    "salary_max",
    "url",
    "description_text",
    "published_at",
    "fetched_at",
)


def save_jobs(rows: list[dict]) -> int:
    """Insert rows into jobs, skipping any (source, external_id) already stored.

    Returns the number of rows actually inserted.
    """
    if not rows:
        return 0

    conn = database.connect()
    try:
        _upsert_companies(conn, {row["company_name"] for row in rows})
        company_ids = dict(conn.execute("SELECT name, id FROM companies"))

        columns = ", ".join(JOB_COLUMNS)
        placeholders = ", ".join("?" * len(JOB_COLUMNS))
        sql = (
            f"INSERT INTO jobs ({columns}) VALUES ({placeholders}) "
            "ON CONFLICT (source, external_id) DO NOTHING"
        )
        before = conn.total_changes
        conn.executemany(
            sql,
            [
                (company_ids[row["company_name"]], *(row[c] for c in JOB_COLUMNS[1:]))
                for row in rows
            ],
        )
        conn.commit()
        return conn.total_changes - before
    finally:
        conn.close()


def log_run(source: str, status: str, rows_upserted: int, detail: str) -> None:
    """Record one ingest run ('ok' or 'error') in the ingest_runs table."""
    conn = database.connect()
    try:
        conn.execute(
            "INSERT INTO ingest_runs (run_at, source, status, rows_upserted, detail)"
            " VALUES (?, ?, ?, ?, ?)",
            (
                datetime.now(timezone.utc).isoformat(),
                source,
                status,
                rows_upserted,
                detail,
            ),
        )
        conn.commit()
    finally:
        conn.close()


def _upsert_companies(conn, names) -> None:
    """Add companies that are not stored yet (name is UNIQUE, so IGNORE is safe)."""
    conn.executemany(
        "INSERT OR IGNORE INTO companies (name) VALUES (?)",
        [(name,) for name in sorted(names)],
    )
