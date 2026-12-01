"""Streamlit dashboard for the job listings stored in data.db.

Run with:
    streamlit run app.py
"""

import sqlite3
from pathlib import Path

import pandas as pd
import streamlit as st

# Anchor to this file, not the CWD: Streamlit is launched from elsewhere.
DB_PATH = Path(__file__).resolve().parent / "data.db"

# --- SQL queries (one place so the dashboard text can show them) ---

DAILY_TREND = """
SELECT date(published_at) AS day,
       COUNT(*)          AS jobs_posted
FROM jobs
GROUP BY day
ORDER BY day
"""

TOP_COMPANIES = """
SELECT c.name          AS company,
       COUNT(*)        AS jobs_posted
FROM jobs j
JOIN companies c ON c.id = j.company_id
GROUP BY c.id
ORDER BY jobs_posted DESC
LIMIT 10
"""

TOP_LOCATIONS = """
SELECT COALESCE(location, 'Unknown') AS location,
       COUNT(*)                     AS jobs_posted
FROM jobs
GROUP BY location
ORDER BY jobs_posted DESC
LIMIT 10
"""

AVERAGES = """
SELECT COUNT(*)                                   AS total_jobs,
       COUNT(DISTINCT company_id)                 AS companies_hiring,
       ROUND(COUNT(*) * 1.0
             / NULLIF(COUNT(DISTINCT company_id), 0), 2) AS avg_jobs_per_company,
       ROUND(COUNT(*) * 1.0
             / NULLIF(COUNT(DISTINCT date(published_at)), 0), 2) AS avg_jobs_per_day,
       ROUND(100.0 * SUM(is_remote) / NULLIF(COUNT(*), 0), 1)    AS remote_share_pct
FROM jobs
"""

INGEST_RUNS = """
SELECT run_at, source, status, rows_upserted, detail
FROM ingest_runs
ORDER BY id DESC
LIMIT 10
"""


@st.cache_data(ttl=300, show_spinner=False)
def query(sql: str) -> pd.DataFrame:
    """Run one SQL query against data.db and return the rows as a DataFrame."""
    conn = sqlite3.connect(DB_PATH)
    try:
        return pd.read_sql_query(sql, conn)
    finally:
        conn.close()


def show_sql(label: str, sql: str) -> None:
    """Collapse the SQL behind a chart/table so it is easy to inspect."""
    with st.expander("SQL"):
        st.code(sql.strip(), language="sql")
        st.caption(label)


def main() -> None:
    st.set_page_config(page_title="Job Listings Dashboard", layout="wide")
    st.title("Job Listings Dashboard")
    st.caption(f"Source: `{DB_PATH.name}`")

    averages = query(AVERAGES).iloc[0]
    if not averages["total_jobs"]:
        st.info("No jobs stored yet. Run `python pipeline.py` first.")
        st.stop()

    # --- KPI row: averages from one aggregate query ---
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Total jobs", int(averages["total_jobs"]))
    c2.metric("Companies hiring", int(averages["companies_hiring"]))
    c3.metric("Avg jobs per company", averages["avg_jobs_per_company"])
    c4.metric("Remote share", f"{averages['remote_share_pct']}%")
    st.caption(f"Average jobs posted per day: {averages['avg_jobs_per_day']}")

    # --- Trend: jobs posted per day ---
    st.subheader("Posting trend")
    trend = query(DAILY_TREND).set_index("day")
    st.line_chart(trend, height=300)
    show_sql("Jobs grouped by publish date.", DAILY_TREND)

    # --- Rankings: companies and locations side by side ---
    st.subheader("Rankings")
    left, right = st.columns(2)

    with left:
        st.markdown("Top companies")
        companies = query(TOP_COMPANIES)
        st.bar_chart(companies.set_index("company"), height=350)
        show_sql("Most active employers (top 10).", TOP_COMPANIES)

    with right:
        st.markdown("Top locations")
        locations = query(TOP_LOCATIONS)
        st.bar_chart(locations.set_index("location"), height=350)
        show_sql("Most common job locations (top 10).", TOP_LOCATIONS)

    # --- Raw tables under the charts ---
    st.subheader("Tables")
    tab1, tab2, tab3 = st.tabs(["Companies", "Locations", "Recent ingest runs"])
    with tab1:
        st.dataframe(companies, width="stretch", hide_index=True)
    with tab2:
        st.dataframe(locations, width="stretch", hide_index=True)
    with tab3:
        st.dataframe(query(INGEST_RUNS), width="stretch", hide_index=True)
        show_sql("Last 10 pipeline runs.", INGEST_RUNS)


if __name__ == "__main__":
    main()
