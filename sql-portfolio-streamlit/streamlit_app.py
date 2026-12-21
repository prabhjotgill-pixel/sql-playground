"""SQL Playground (Streamlit). Read-only: connects with a SELECT-only DB user."""
import html, json, os, time
from collections import deque

import certifi
import pandas as pd
import pymysql
import streamlit as st
import streamlit.components.v1 as components

from sqlguard import validate

MAX_ROWS, TIMEOUT_MS, RATE_LIMIT, RATE_WINDOW = 500, 5000, 30, 60
TRACKS = ["Finance & business analytics", "SQL fundamentals"]   # sidebar order; queries without a track count as fundamentals
LEVELS = ["Beginner", "Intermediate", "Advanced"]
HERE = os.path.dirname(os.path.abspath(__file__))

_editor = components.declare_component("sql_editor", path=os.path.join(HERE, "sql_editor"))

st.set_page_config(page_title="SQL Playground · Prabhjot Singh", page_icon="🗄️", layout="wide")

# Visual polish. Streamlit's own markup can change between versions, so these rules only adjust spacing and type.
st.markdown("""<style>
@import url('https://fonts.googleapis.com/css2?family=Newsreader:wght@500;600&display=swap');
.block-container, [data-testid="stMainBlockContainer"] { padding-top: 2rem; padding-bottom: 3rem; }
@media (max-width: 640px) { .block-container, [data-testid="stMainBlockContainer"] { padding-top: 3.5rem; } }
footer { visibility: hidden; }
[data-testid="stSidebarHeader"] { height: 2rem; min-height: 0; padding-bottom: 0; }
[data-testid="stSidebar"] h2 { font-size: 1.05rem; font-weight: 600; }
.pg-title { font-family: "Newsreader", Georgia, serif; font-size: 2.5rem; font-weight: 600; letter-spacing: -0.01em; line-height: 1.1; margin: 0; }
.pg-byline { margin: 0.3rem 0 1.8rem 0; font-size: 0.9rem; opacity: 0.6; }
.q-title { font-family: "Newsreader", Georgia, serif; font-size: 1.6rem; font-weight: 600; line-height: 1.25; margin: 0 0 0.8rem 0; }
.q-ask { border-left: 3px solid #2FA084; padding: 0.15rem 0 0.15rem 0.9rem; margin: 0 0 0.7rem 0; font-size: 1.05rem; line-height: 1.5; max-width: 70ch; }
.q-note { margin: 0 0 1rem 0; font-size: 0.85rem; line-height: 1.5; opacity: 0.65; max-width: 70ch; }
.stButton > button { border-radius: 6px; font-weight: 600; }
</style>""", unsafe_allow_html=True)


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
                tables.setdefault(t, []).append((col, ty))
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
st.session_state.setdefault("result", None)
st.session_state.setdefault("seen_runs", {})

try:
    schema = load_schema()
except Exception:
    schema = {}

# ---- sidebar: prepared queries + schema ----
with st.sidebar:
    st.header("Prepared queries")
    track = st.radio("Track", TRACKS)
    in_track = [x for x in queries if x.get("track", TRACKS[1]) == track]
    level = st.radio("Level", [l for l in LEVELS if any(x["level"] == l for x in in_track)])
    q = st.radio("Query", [x for x in in_track if x["level"] == level], format_func=lambda x: x["title"])
    st.divider()
    with st.expander("Tables and columns"):
        for table, cols in schema.items():
            st.markdown(f"**{table}**")
            st.caption("\n\n".join(f"{c}  ·  {t}" for c, t in cols))

# ---- main ----
st.markdown('<h1 class="pg-title">SQL Playground</h1><div class="pg-byline">Built by Prabhjot Singh</div>', unsafe_allow_html=True)

_esc = lambda text: html.escape(str(text))
st.markdown(f'<h2 class="q-title">{_esc(q["title"])}</h2>'
            + (f'<div class="q-ask">{_esc(q["business"])}</div>' if q.get("business") else "")
            + f'<div class="q-note">{_esc(q["shows"])}<br>{_esc(q["source"])}</div>', unsafe_allow_html=True)

if st.session_state.get("last_q") != q["id"]:   # new query selected: clear old results
    st.session_state.last_q, st.session_state.result = q["id"], None

ekey = f"ed_{q['id']}_{st.session_state.reset}"
state = _editor(value=q["sql"], schema={t: [c for c, _ in cols] for t, cols in schema.items()},
                height=260, key=ekey, default={"text": q["sql"], "runs": 0})
sql, runs = state["text"], state["runs"]

c1, c2, _ = st.columns([1, 1, 5])
clicked = c1.button("Run query", type="primary")
if c2.button("Reset"):
    st.session_state.reset += 1
    st.session_state.result = None
    st.rerun()
st.caption("Ctrl/⌘ + Enter also runs the query.")

seen = st.session_state.seen_runs
shortcut = runs > seen.get(ekey, 0)
seen[ekey] = runs

if clicked or shortcut:
    err = validate(sql)
    if err:
        st.session_state.result = ("error", err)
    elif rate_limited():
        st.session_state.result = ("error", "Too many queries, give it a minute and try again.")
    else:
        try:
            with st.spinner("Running…"):
                st.session_state.result = ("ok", *run_query(sql))
        except pymysql.MySQLError as e:
            code = e.args[0] if e.args else 0
            msg = e.args[1] if len(e.args) > 1 else str(e)
            if code in (3024, 1317) or "max_execution_time" in str(msg):
                msg = f"Query stopped after {TIMEOUT_MS // 1000}s. Try narrowing it down."
            if code in (2003, 2013, 2006):
                msg = "Couldn't reach the database. Try again in a few seconds."
            st.session_state.result = ("error", msg)
        except Exception:
            st.session_state.result = ("error", "Something went wrong running that query.")

res = st.session_state.result
if res is None:
    st.caption("Results appear here after you run a query.")
elif res[0] == "error":
    st.error(res[1])
else:
    _, df, truncated, ms = res
    st.caption(f"{len(df)}{'+' if truncated else ''} rows · {ms} ms" + (f" · showing the first {MAX_ROWS}" if truncated else ""))
    if df.empty:
        st.info("The query ran but returned no rows.")
    else:
        st.dataframe(df, width="stretch", hide_index=True)
