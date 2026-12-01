"""Create the SQLite schema for the job listings tracker.

Run directly to build data.db (idempotent, safe to re-run):
    python database.py
"""

import sqlite3
from pathlib import Path

# Anchor to this file, not the CWD: Streamlit is launched from elsewhere.
DB_PATH = Path(__file__).resolve().parent / "data.db"

SCHEMA = """
CREATE TABLE IF NOT EXISTS companies (
    id   INTEGER PRIMARY KEY,
    name TEXT NOT NULL UNIQUE
);

CREATE TABLE IF NOT EXISTS jobs (
    id               INTEGER PRIMARY KEY,
    company_id       INTEGER NOT NULL,
    source           TEXT NOT NULL CHECK (source IN ('arbeitnow', 'remoteok')),
    external_id      TEXT NOT NULL,
    title            TEXT NOT NULL,
    location         TEXT,
    is_remote        INTEGER NOT NULL DEFAULT 0 CHECK (is_remote IN (0, 1)),
    tags             TEXT,
    job_types        TEXT,
    salary_min       REAL,
    salary_max       REAL,
    url              TEXT NOT NULL,
    description_text TEXT,
    published_at     TEXT NOT NULL,
    fetched_at       TEXT NOT NULL,
    UNIQUE (source, external_id),
    FOREIGN KEY (company_id) REFERENCES companies (id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS ingest_runs (
    id            INTEGER PRIMARY KEY,
    run_at        TEXT NOT NULL,
    source        TEXT NOT NULL,
    status        TEXT NOT NULL CHECK (status IN ('ok', 'error')),
    rows_upserted INTEGER NOT NULL DEFAULT 0,
    detail        TEXT
);
"""


def connect() -> sqlite3.Connection:
    """Open a connection with foreign keys enabled (off by default in sqlite3)."""
    conn = sqlite3.connect(DB_PATH)
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db() -> None:
    """Create the tables if they do not exist yet."""
    conn = connect()
    try:
        conn.executescript(SCHEMA)
        conn.commit()
    finally:
        conn.close()


if __name__ == "__main__":
    init_db()
    print(f"Database ready: {DB_PATH}")
