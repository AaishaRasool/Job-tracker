# Job Listings Tracker

A small Python + SQLite + Streamlit project that pulls job listings from the free
[arbeitnow.com API](https://www.arbeitnow.com/api/job-board-api), cleans them with
pandas, stores them in a SQLite database, and visualises them in a dashboard.

No API key, no server, no paid services — just `pandas`, `requests`, `sqlite3`,
and `streamlit`.

## What it does

1. **Fetch** — downloads one page (300 jobs) from the arbeitnow job board API.
2. **Transform** — cleans the raw JSON with pandas: drops broken rows, trims
   text, converts unix timestamps to ISO-8601, serialises tag lists to JSON, and
   de-duplicates within the batch.
3. **Store** — inserts the clean rows into SQLite, skipping anything already
   saved (`ON CONFLICT … DO NOTHING`), so re-runs never create duplicates.
   Every run is logged in an `ingest_runs` table.
4. **Dashboard** — a Streamlit app that queries the database and shows KPIs, a
   daily posting trend, top companies, top locations, and recent pipeline runs.
   Each chart has an expander showing the SQL behind it.

## Project structure

```
fetch.py       # HTTP request to the arbeitnow API (requests)
transform.py   # raw JSON -> clean rows (pandas)
store.py       # upsert rows + run logging (sqlite3)
database.py    # schema creation, idempotent (python database.py)
pipeline.py    # orchestrates fetch -> transform -> store
app.py         # Streamlit dashboard (streamlit run app.py)
data.db        # SQLite database (created by the pipeline)
```

Each file does one thing, so the pipeline is easy to test and extend with new
data sources.

## How to run it

Requires Python 3.10+.

```bash
# 1. Install dependencies
python -m pip install pandas requests streamlit

# 2. Create the database (safe to re-run)
python database.py

# 3. Fetch and store jobs
python pipeline.py

# 4. Open the dashboard
streamlit run app.py
```

The dashboard reads `data.db` and shows a hint if the database is still empty —
run `python pipeline.py` first.

## SQL skills demonstrated

- **Schema design** — three related tables (`companies`, `jobs`, `ingest_runs`)
  with `PRIMARY KEY`, `FOREIGN KEY … ON DELETE CASCADE`, `UNIQUE`, `NOT NULL`,
  and `CHECK` constraints.
- **Idempotent DDL** — `CREATE TABLE IF NOT EXISTS` + `executescript`, so setup
  can be run repeatedly.
- **Upserts without duplicates** — `INSERT … ON CONFLICT (source, external_id)
  DO NOTHING` and `INSERT OR IGNORE` for company names.
- **Parameterised queries** — `?` placeholders and `executemany` everywhere;
  no string-built values, no SQL injection.
- **Aggregations** — `COUNT`, `COUNT(DISTINCT …)`, `ROUND`, `GROUP BY`,
  `ORDER BY`, `LIMIT`.
- **NULL handling** — `COALESCE` for unknown locations, `NULLIF` to avoid
  divide-by-zero in averages.
- **Joins** — `jobs JOIN companies` for per-company rankings.
- **Date grouping** — `date(published_at)` for the daily trend.
- **Pragmas** — `PRAGMA foreign_keys = ON`, since SQLite disables foreign keys
  per connection by default.

## Python skills demonstrated

- **pandas data cleaning** — `reindex` for missing columns, `pd.to_numeric(...,
  errors="coerce")`, `dropna`, `drop_duplicates`, `map`, and `to_dict`.
- **Handling messy data** — helpers that turn blank/NaN/wrong-typed values into
  `None` so sqlite3 can bind them.
- **HTTP with `requests`** — custom `User-Agent`, timeout, `raise_for_status()`,
  and validation of the response shape.
- **Modular design** — one responsibility per module; the pipeline only
  coordinates.
- **Type hints and docstrings** on every function.
- **Resource safety** — `try/finally` closes every database connection.
- **Error logging** — failed runs are recorded in `ingest_runs` before the
  exception is re-raised.
- **Caching** — `@st.cache_data(ttl=300)` on dashboard queries.
- **Path robustness** — the DB path is anchored to the file, not the working
  directory, so it works no matter where you launch Streamlit from.

## Data source

Jobs come from the free arbeitnow.com job board API (no API key required).
The schema also allows a second source (`remoteok`) for future extension.
