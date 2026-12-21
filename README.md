# SQL Playground for Business & Finance Analytics

**Live app: <https://sql-playground-prabhjot-singh.streamlit.app/>**

A browser-based SQL playground where anyone can run, edit and write read-only queries against a live relational database of employees, clients, projects, orders, bonuses and salary history. It ships with **26 prepared queries** in two tracks: **11 finance and business-analytics queries** (revenue, budget utilisation, payroll cost, growth, concentration) and **15 core-SQL queries** (filters, joins, subqueries, window functions, CTEs).

> Built by Prabhjot Singh as a portfolio project. It runs on a small sample dataset, not on real company data.

<!--
Add screenshots here after you take them (save the images in docs/screenshots/), then remove the comment markers:
![Finance track, budget vs billed](docs/screenshots/finance-budget-vs-billed.png)
![Month-over-month growth](docs/screenshots/mom-growth.png)
![Blocked query example](docs/screenshots/blocked-query.png)
-->

## What this project is

- A **Streamlit** web app (`streamlit_app.py`) connected to a **MySQL-compatible database** (TiDB Cloud) holding nine linked tables.
- A **query library** (`queries.json`): every query has a plain-English business question, the SQL concept it demonstrates, and runnable SQL.
- A **query editor** with SQL highlighting and suggestions for keywords, tables and columns (`sql_editor/`, based on the Ace editor).
- **Safeguards** so the public can run queries safely (see below).

## The business problem

Finance roles such as FP&A, business finance and supply-chain finance spend much of their time answering questions like: *what did we bill against each project budget, which clients does our revenue depend on, how is payroll cost split across departments, and how is revenue trending month on month?* The data sits in relational databases, and an analyst who can write the SQL can answer these without waiting for a data team.

This project demonstrates that skill in a form anyone can check in two minutes: each finance question is written as SQL, runs live, and returns a result table. It is a demonstration on sample data, not a production system or a real company's numbers.

## What the application outputs

For every query, the app shows:

1. **The business question** and the SQL concept it illustrates.
2. **An editable SQL box** pre-filled with the query (run it with the button or Ctrl/⌘ + Enter, or write your own).
3. **A result table** (up to 500 rows) with the **row count and execution time** in milliseconds.
4. **Clear messages** instead of raw errors: a blocked or invalid query, a query stopped by the 5-second timeout, an empty result, or a database that can't be reached.

Example: the app's output for *Project budget vs billed revenue* (#20), amounts in ₹:

| project_name | client_name | project_budget | billed_completed | pending_amount | pct_of_budget_billed |
|---|---|---:|---:|---:|---:|
| Analytics Dashboard | TCS | 300000 | 191000 | 45000 | 63.7 |
| HR Management System | Wipro | 250000 | 104000 | 0 | 41.6 |
| CRM System | Infosys | 500000 | 197000 | 0 | 39.4 |
| Ecommerce Platform | Amazon | 650000 | 232000 | 68000 | 35.7 |
| Banking App | HDFC | 800000 | 120000 | 47000 | 15.0 |

And for *Month-over-month growth in completed revenue* (#24):

| order_month | revenue | prev_month_revenue | change_amount | mom_growth_pct |
|---|---:|---:|---:|---:|
| 2026-07 | 215000 | NULL | NULL | NULL |
| 2026-08 | 251000 | 215000 | 36000 | 16.7 |
| 2026-09 | 378000 | 251000 | 127000 | 50.6 |

## Finance & business analytics track

| # | Level | Business question | SQL concept |
|---|---|---|---|
| 16 | Beginner | How much revenue is realised (Completed), still in the pipeline (Pending) and lost (Cancelled)? | GROUP BY with COUNT and SUM on a status column |
| 17 | Beginner | Which cost centres carry the largest salary base, and what is the average cost per head? | Filter first (active, department known), then COUNT, SUM and AVG per group |
| 18 | Beginner | What did each kind of bonus (Performance, Diwali, Joining, Referral) cost in total? | GROUP BY with COUNT, SUM and AVG on a category column |
| 19 | Intermediate | Which client segments generate the realised revenue? | INNER JOIN, a WHERE filter on status, then GROUP BY two columns |
| 20 | Intermediate | How much of each project's budget has been billed (Completed orders), and how much is still pending? | Aggregate orders in a derived table first, then LEFT JOIN to avoid double counting |
| 21 | Intermediate | What does each department cost in salary base and in bonuses paid (all employees on record, any status)? | Pre-aggregate bonuses per employee, LEFT JOIN, then SUM per department |
| 22 | Intermediate | How much did the recorded salary increments add to each department's pay, and at what average rate? | JOIN, arithmetic across two columns inside SUM, and AVG of a percentage |
| 23 | Intermediate | For each month, how much was completed, pending and cancelled? | Conditional aggregation: SUM(CASE WHEN ...) turns rows into columns |
| 24 | Advanced | Is realised revenue growing month on month, and by how much? | LAG() inside a CTE, with NULLIF to avoid dividing by zero |
| 25 | Advanced | How dependent is realised revenue on a few clients? | SUM() OVER () for share of total, and an ordered running SUM() for cumulative share |
| 26 | Advanced | Who brings in the completed order value, and how concentrated is it across people? | CTE, then RANK() and SUM() OVER () together for rank and share of total |

## SQL fundamentals track

15 queries on the same database, from `WHERE` filters up to window functions and chained CTEs. Each is framed as a business question too (for example, *who is paid above their own department's average?* as a pay-variance screen). The topics follow the lesson order of the MySQL course credited below, and the SQL was written by me.

## SQL skills demonstrated

| Topic | Queries |
|---|---|
| Filtering | #1 |
| Aggregates & GROUP BY | #3, #4, #16, #17, #18 |
| JOINs | #5, #6, #7, #8, #19, #20, #21, #22 |
| Subqueries | #10, #11 |
| Window functions | #12, #13, #24, #25 |
| CTEs | #14, #15, #26 |
| String, Date & CASE | #2, #9, #23 |

The advanced queries combine these (for example #24 uses a CTE with `LAG()`; #25 and #26 use CTEs with window functions).

## About the data

Nine tables: `employees` (52 rows), `bonuses` (22), `attendance` (35), `projects` (5), `employee_projects` (19), `salary_history` (16), `leaves_data` (15), `clients` (5) and `orders_data` (18).

- Amounts are in **₹ (rupees)**. The dataset does not say whether `salary` is monthly or annual, so figures are shown as stored.
- Orders cover **July to September 2026** only, so the month-over-month query has just three months.
- **Each project belongs to a different client**, so "budget vs billed" per client is the same as per project. The orders table does not link to a project directly.
- The dataset is small by design. The queries show technique, not statistically meaningful trends.

## How it works

```
Browser  ->  Streamlit app (streamlit_app.py)  ->  sqlguard.py (query checks)  ->  TiDB Cloud (MySQL-compatible), read-only user
```

### Safeguards

- **Read-only database user (the real protection):** the app connects with an account that can only `SELECT`.
- **Query guard (`sqlguard.py`, second layer):** one statement at a time, starting with `SELECT`, `WITH`, `SHOW`, `DESCRIBE` or `EXPLAIN`; blocks `INTO OUTFILE`, `SLEEP`, `FOR UPDATE` and similar; rejects `/*!` and `/*+` hint comments.
- **Limits:** 5-second query timeout, 500-row cap, 30 queries per minute per browser session. The per-session limit is a courtesy limit, not a hard security control, since a visitor can open a new session.

## Run it yourself

**1. Database.** Create a [TiDB Cloud Starter](https://tidbcloud.com) instance (MySQL-compatible), keep the spending limit at 0, and note host, port (4000), user and password from *Connect*.

**2. Load the data and self-test the queries** (on your machine, with admin credentials):
```bash
pip install pymysql certifi
DB_HOST=... DB_PORT=4000 DB_USER=... DB_PASSWORD=... python seed.py
```
It validates `queries.json`, loads the data, runs every query and ends with `All 26 queries passed.` Use `--check-only` to skip loading the data.

**3. Read-only user.** Open `database/readonly_user.sql`, replace the two placeholders (cluster prefix and a strong password) and run it in TiDB's SQL editor. **Never commit the real password.** The app connects only with this account.

**4. Streamlit Community Cloud.** Push the repo to GitHub, go to [share.streamlit.io](https://share.streamlit.io), choose *Create app*, pick the repo and `streamlit_app.py`. Under *Advanced settings → Secrets*, paste the contents of `.streamlit/secrets.toml.example` filled with the read-only user's details.

**Locally:**
```bash
pip install -r requirements.txt
cp .streamlit/secrets.toml.example .streamlit/secrets.toml   # then edit it (ssl = false for a local MySQL)
streamlit run streamlit_app.py
```

## Adding or changing queries

Edit `queries.json`. Each entry looks like:
```json
{ "id": 27, "track": "Finance & business analytics", "level": "Advanced",
  "title": "Short title shown in the sidebar",
  "business": "The business question in one sentence",
  "shows": "One line on the SQL concept", "topic": "Window functions",
  "source": "Finance scenario written for this project",
  "sql": "SELECT *\nFROM employees\nLIMIT 5;" }
```
`id` must be unique; `level` is Beginner, Intermediate or Advanced; `track` is `Finance & business analytics` or `SQL fundamentals`; line breaks in `sql` are written as `\n`. Test the query in the app's editor first, then run `python seed.py --check-only` to test them all.

## Tests

```bash
pip install -r requirements-dev.txt
pytest
```
These offline tests check the guard's rules and the structure of `queries.json`, and also confirm that every prepared query passes the guard. They run automatically on GitHub through `.github/workflows/tests.yml`. They don't touch the database; `seed.py --check-only` does that.

## Notes

- Community Cloud puts apps to sleep after a period without traffic; the first visitor may need to click a button to wake it. Free-tier terms change, so check current limits.
- TiDB is MySQL-compatible, not MySQL itself. The original 15 queries were also tested on MySQL 8.0.

## Credits and licence

The sample database comes from the open-source **[Mysql-course](https://github.com/vivekpandey76/Mysql-course)** repository by vivekpandey76, released under the MIT licence. See `NOTICE.md`. The prepared queries, the finance track, the app, the SQL guard and the tests are my own work.
