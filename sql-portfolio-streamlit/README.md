# Employer Database · Streamlit SQL Playground

One Python file, hosted free on Streamlit Community Cloud. Visitors pick one of 15 prepared queries (beginner → advanced) or write their own `SELECT`, and see results instantly.

```
Streamlit app (streamlit_app.py)  →  MySQL-compatible DB (TiDB Cloud Starter, free)
```

## Deploy (free)

**1. Database.** Create a [TiDB Cloud Starter](https://tidbcloud.com) instance (MySQL-compatible), keep the spending limit at 0, and note host, port (4000), user and password from *Connect*.

**2. Load the data and self-test the queries** (on your machine, with admin credentials):
```bash
pip install pymysql certifi
DB_HOST=... DB_PORT=4000 DB_USER=... DB_PASSWORD=... python seed.py
```
It should end with `All queries passed.`

**3. Read-only user.** Change the password in `database/readonly_user.sql` and run it in TiDB's SQL editor. The app connects only with this account.

**4. Streamlit Community Cloud.** Push this folder to a GitHub repo → [share.streamlit.io](https://share.streamlit.io) → *Create app* → pick the repo, main file `streamlit_app.py`. In *Advanced settings → Secrets*, paste the contents of `.streamlit/secrets.toml.example` with your read-only user's details.

## Run locally
```bash
pip install -r requirements.txt
cp .streamlit/secrets.toml.example .streamlit/secrets.toml   # then edit it (ssl = false for a local MySQL)
streamlit run streamlit_app.py
```

## Safeguards
Read-only DB user (the real protection) · single SELECT/WITH/SHOW/DESCRIBE/EXPLAIN statement · blocks INTO OUTFILE, SLEEP, FOR UPDATE, hint comments · 5 s timeout · 500-row cap · 30 queries/min per browser session.

## Notes
- Community Cloud puts apps to sleep after 12 hours without traffic; any visitor can wake it with one button. Free-tier terms change, so check current limits.
- TiDB is MySQL-compatible, not MySQL itself. All 15 queries were also tested on MySQL 8.0.
- Dataset dates fall between 2024-01-01 and 2026-09-30.
