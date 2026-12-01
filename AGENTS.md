# AGENTS.md

## What this is

Data analysis / ETL pipeline project. **The repo is currently empty** — this file
captures the intended stack so early scaffolding decisions stay consistent.

## Stack decisions (fixed, from the user)

- **Allowed libraries: pandas, sqlite3, streamlit, requests** — free Python
  libraries only. Do not add other dependencies without asking.
- **Storage: SQLite** (via stdlib `sqlite3`) — single-file DB, no server to
  install or run.
- **Data handling: pandas** — for transformation/analysis steps.
- **UI: Streamlit** — the only frontend; no web framework beyond it.
- **HTTP: requests** — for fetching from data sources.
- **Data sources: free APIs only. Never use paid APIs** — no paid API keys,
  subscriptions, or usage-based endpoints. If a source needs an API key, prefer
  one that works keyless or with a free tier; ask before assuming a paid
  dependency.

## Code style

- Keep the code simple.
- Split code into small files — no large all-in-one scripts. One file should do
  one thing (e.g. separate fetch / transform / store / UI modules).

## Commands

- `python database.py` — creates/updates `data.db` (idempotent; verified working).
- `python pipeline.py` — fetches from the free arbeitnow.com API, cleans with
  pandas, upserts into `data.db` without duplicates (verified working; safe to
  re-run).
- `streamlit run app.py` — dashboard reading `data.db` with SQL queries
  (verified working; server starts and the page renders with no exceptions).
- Dependency management: `python -m pip install <package>` (plain pip, no venv;
  verified — `pandas`, `requests`, and `streamlit` installed this way).

Still to decide when first used (record only after you have run them):
- Test runner and how to run a single test.
- Lint/format/typecheck commands and their required order, if any.

Do not document commands that have not been run and confirmed working.

## Notes

- SQLite DB files are build artifacts: keep them out of version control and
  document where the DB path is expected (it will likely be a relative path
  that breaks if the working directory differs).
- Streamlit apps run with `streamlit run <file>.py`; the app is a dev server,
  not a long-running background service.
