"""Employer Database SQL playground (Streamlit). Read-only: connects with a SELECT-only DB user."""
import json, os, time
from collections import deque

import certifi
import pandas as pd
import pymysql
import streamlit as st

from sqlguard import validate

MAX_ROWS, TIMEOUT_MS, RATE_LIMIT, RATE_WINDOW = 500, 5000, 30, 60
HERE = os.path.dirname(os.path.abspath(__file__))

st.set_page_config(page_title="Employer Database · SQL Playground", page_icon="🗄️", layout="wide")


@st.cache_data
def load_queries():
    with open(os.path.join(HERE, "queries.json"), encoding="utf-8") as f:
        return json.load(f)


def connect():
    c = st.secrets["db"]
    return pymysql.connect(
        host=c["host"], port=int(c.get("port", 3306)), user=c["user"], password=c["password"],
        database=c.get("name", "employer_database"),
        ssl={"ca": certifi.where()} if c.get("ssl", True) else None,
        connect_timeout=10, read_timeout=15, autocommit=True,
        init_command=f"SET SESSION max_execution_time={TIMEOUT_MS}",
    )


@st.cache_data(ttl=3600, show_spinner=False)
def load_schema():
    conn = connect()
    try:
        with conn.cursor() as cur:
            cur.execute("SELECT table_name, column_name, column_type FROM information_schema.columns "
                        "WHERE table_schema = DATABASE() ORDER BY table_name, ordinal_position")
            tables = {}
            for t, col, ty in cur.fetchall():
                tables.setdefault(t, []).append(f"{col}  ·  {ty}")
            return tables
    finally:
        conn.close()


def run_query(sql):
    start = time.time()
    conn = connect()
    try:
        with conn.cursor(pymysql.cursors.SSCursor) as cur:
            cur.execute(sql)
            cols = [d[0] for d in cur.description] if cur.description else []
            rows = cur.fetchmany(MAX_ROWS + 1)
    finally:
        conn.close()
    truncated = len(rows) > MAX_ROWS
    df = pd.DataFrame(list(rows[:MAX_ROWS]), columns=cols)
    return df, truncated, round((time.time() - start) * 1000)


def rate_limited():
    q = st.session_state.setdefault("hits", deque())
    now = time.time()
    while q and now - q[0] > RATE_WINDOW:
        q.popleft()
    if len(q) >= RATE_LIMIT:
        return True
    q.append(now)
    return False


queries = load_queries()
st.session_state.setdefault("reset", 0)

# ---- sidebar: prepared queries + schema ----
with st.sidebar:
    st.header("Prepared queries")
    level = st.radio("Level", ["Beginner", "Intermediate", "Advanced"], horizontal=False)
    options = [q for q in queries if q["level"] == level]
    q = st.selectbox("Query", options, format_func=lambda x: x["title"])
    st.divider()
    with st.expander("Tables and columns"):
        try:
            for table, cols in load_schema().items():
                st.markdown(f"**{table}**")
                st.caption("\n\n".join(cols))
        except Exception:
            st.caption("Schema unavailable right now.")

# ---- main ----
st.title("Employer database, queryable right here")
st.write("Nine linked tables of employees, bonuses, projects and orders on a live MySQL-compatible database. "
         "Pick a prepared query, edit it, or write your own. Read-only, nothing to install.")

st.subheader(q["title"])
st.caption(f"{q['shows']}  ·  From {q['source']}")

sql = st.text_area("SQL", value=q["sql"], height=240, key=f"sql_{q['id']}_{st.session_state.reset}",
                   label_visibility="collapsed")
c1, c2, _ = st.columns([1, 1, 5])
run = c1.button("Run query", type="primary")
if c2.button("Reset"):
    st.session_state.reset += 1
    st.rerun()

if run:
    err = validate(sql)
    if err:
        st.error(err)
    elif rate_limited():
        st.error("Too many queries, give it a minute and try again.")
    else:
        try:
            with st.spinner("Running…"):
                df, truncated, ms = run_query(sql)
            note = f" · showing the first {MAX_ROWS}" if truncated else ""
            st.caption(f"{len(df)}{'+' if truncated else ''} rows · {ms} ms{note}")
            if df.empty:
                st.info("The query ran but returned no rows.")
            else:
                st.dataframe(df, width="stretch", hide_index=True)
        except pymysql.MySQLError as e:
            code = e.args[0] if e.args else 0
            msg = e.args[1] if len(e.args) > 1 else str(e)
            if code in (3024, 1317) or "max_execution_time" in str(msg):
                msg = f"Query stopped after {TIMEOUT_MS // 1000}s. Try narrowing it down."
            if code in (2003, 2013, 2006):
                msg = "Couldn't reach the database. Try again in a few seconds."
            st.error(msg)
        except Exception:
            st.error("Something went wrong running that query.")
else:
    st.caption("Results appear here after you run a query.")
