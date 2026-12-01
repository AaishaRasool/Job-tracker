"""Clean raw API records into rows for the jobs table, using pandas."""

import json
import math
from datetime import datetime, timezone

import pandas as pd

SOURCE = "arbeitnow"

# Every field we read from the feed; reindex() gives missing ones a NULL column.
EXPECTED_COLUMNS = (
    "slug",
    "company_name",
    "title",
    "description",
    "remote",
    "url",
    "tags",
    "job_types",
    "location",
    "created_at",
)

# Columns the jobs table cannot live without (NOT NULL in the schema).
REQUIRED_TEXT = ("slug", "company_name", "title", "url")

# Optional text: missing stays NULL instead of "" or NaN.
OPTIONAL_TEXT = ("location", "description")

OUTPUT_COLUMNS = (
    "company_name",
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


def clean(raw_jobs: list[dict], fetched_at: str) -> list[dict]:
    """Drop unusable rows, fill missing optional fields, and shape rows for SQLite."""
    records = [job for job in raw_jobs if isinstance(job, dict)]
    if not records:
        return []

    df = pd.DataFrame(records).reindex(columns=list(EXPECTED_COLUMNS))

    # Required text: keep only non-empty strings, anything else becomes missing.
    for column in REQUIRED_TEXT:
        df[column] = df[column].map(_text)

    # created_at is a unix timestamp; invalid values become missing.
    df["created_at"] = pd.to_numeric(df["created_at"], errors="coerce")
    df["published_at"] = df["created_at"].map(_iso_utc)

    for column in OPTIONAL_TEXT:
        df[column] = df[column].map(_text)

    # List fields arrive as lists (or not at all); store as JSON text or NULL.
    df["tags"] = df["tags"].map(_tags_json)
    df["job_types"] = df["job_types"].map(_tags_json)

    df["remote"] = df["remote"].map(lambda value: 1 if value in (True, 1) else 0)

    df = df.dropna(subset=[*REQUIRED_TEXT, "created_at", "published_at"])
    if df.empty:
        return []

    # A page (or two fetched pages) can repeat a job: keep one copy per slug.
    df = df.drop_duplicates(subset=["slug"], keep="first")

    df = df.rename(
        columns={
            "slug": "external_id",
            "description": "description_text",
            "remote": "is_remote",
        }
    )
    df["source"] = SOURCE
    df["fetched_at"] = fetched_at
    df["salary_min"] = None  # the feed publishes no salary figures
    df["salary_max"] = None

    return [
        {column: _plain(row[column]) for column in OUTPUT_COLUMNS}
        for row in df.to_dict(orient="records")
    ]


def _text(value):
    """Trim a string; missing, blank or wrong-typed values become None."""
    if isinstance(value, str):
        value = value.strip()
        return value or None
    return None


def _iso_utc(timestamp):
    """Convert a unix timestamp to an ISO-8601 UTC string, or None if invalid."""
    try:
        return datetime.fromtimestamp(int(timestamp), tz=timezone.utc).isoformat()
    except (OverflowError, OSError, ValueError):
        return None


def _tags_json(value):
    """Turn a list of tags into JSON text; missing or empty becomes None."""
    if isinstance(value, str):
        items = [value.strip()] if value.strip() else []
    elif isinstance(value, list):
        items = [str(item).strip() for item in value if str(item).strip()]
    else:
        return None
    return json.dumps(items, ensure_ascii=False) if items else None


def _plain(value):
    """Replace pandas' NaN/NA with None so sqlite3 can bind the value."""
    if value is None or value is pd.NA:
        return None
    if isinstance(value, float) and math.isnan(value):
        return None
    return value
