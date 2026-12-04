"""Employer Database SQL playground (Streamlit). Read-only: connects with a SELECT-only DB user."""
import html, json, os, time
from collections import deque

import certifi
import pandas as pd
import pymysql
import streamlit as st
import streamlit.components.v1 as components

from sqlguard import validate

MAX_ROWS, TIMEOUT_MS, RATE_LIMIT, RATE_WINDOW = 500, 5000, 30, 60
HERE = os.path.dirname(os.path.abspath(__file__))

_editor = components.declare_component("sql_editor", path=os.path.join(HERE, "sql_editor"))

st.set_page_config(page_title="Employer Database · SQL Playground by Prabhjot Singh", page_icon="🗄️", layout="wide")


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
    level = st.radio("Level", ["Beginner", "Intermediate", "Advanced"])
    q = st.radio("Query", [x for x in queries if x["level"] == level], format_func=lambda x: x["title"])
    st.divider()
    with st.expander("Tables and columns"):
        for table, cols in schema.items():
            st.markdown(f"**{table}**")
            st.caption("\n\n".join(f"{c}  ·  {t}" for c, t in cols))
    st.caption("Nine linked tables of employees, bonuses, projects and orders on a live MySQL-compatible database. Read-only.")

# ---- main ----
st.markdown("""<style>
.block-container{padding:3.6rem 2rem 1.5rem;max-width:1200px;margin-left:auto;margin-right:auto}
[data-testid="stSidebarHeader"]{height:2rem;min-height:0}
[data-testid="stSidebarUserContent"]{padding-top:.5rem}
div[data-testid="stVerticalBlock"]{gap:.8rem}
.brand{font-size:1.7rem;font-weight:700;line-height:1.1;margin:0 0 .5rem}
.brand span{font-size:.85rem;font-weight:400;opacity:.65;margin-left:.6rem}
.qt{font-size:1.1rem;font-weight:600;line-height:1.35;margin-top:.5rem}
.ql{display:inline-block;font-size:.68rem;font-weight:700;letter-spacing:.06em;text-transform:uppercase;
    color:var(--primary-color,#d6455d);border:1px solid currentColor;border-radius:5px;padding:.05rem .45rem;margin-right:.55rem;vertical-align:.12em}
.qs{font-size:.88rem;opacity:.65;margin:.3rem 0 .2rem}
.hint{font-size:.85rem;opacity:.6}
.tip{display:none;font-size:.85rem;opacity:.7;padding:.5rem .75rem;border-radius:8px;border:1px dashed rgba(128,128,128,.5)}
@media (max-width:640px){
  .block-container{padding:3.4rem 1rem 1rem}
  .brand{font-size:1.45rem}.brand span{display:block;margin:.2rem 0 0}
  .qt{font-size:1.02rem}
  .hint{display:none}.tip{display:block}
  div[data-testid="stHorizontalBlock"]{flex-wrap:nowrap;gap:.6rem}
  div[data-testid="stColumn"]{min-width:0!important;width:auto!important;flex:0 0 auto!important}
}
</style>""", unsafe_allow_html=True)
st.markdown('<div class="brand">SQL-Playground<span>by Prabhjot Singh</span></div>', unsafe_allow_html=True)
st.markdown('<div class="tip">☰ Tap the arrow at the top left to choose another question.</div>', unsafe_allow_html=True)
st.markdown(f'<div class="qt"><span class="ql">Ques</span>{html.escape(q["title"])}</div>'
            f'<div class="qs">{html.escape(q["shows"])}</div>', unsafe_allow_html=True)

if st.session_state.get("last_q") != q["id"]:   # new query selected: clear old results
    st.session_state.last_q, st.session_state.result = q["id"], None

ekey = f"ed_{q['id']}_{st.session_state.reset}"
state = _editor(value=q["sql"], schema={t: [c for c, _ in cols] for t, cols in schema.items()},
                height=190, key=ekey, default={"text": q["sql"], "runs": 0})
sql, runs = state["text"], state["runs"]

c1, c2, c3 = st.columns([1.2, 1, 7], vertical_alignment="center")
clicked = c1.button("Run query", type="primary")
c3.markdown('<div class="hint">Ctrl/⌘ + Enter to Run Query</div>', unsafe_allow_html=True)
if c2.button("Reset"):
    st.session_state.reset += 1
    st.session_state.result = None
    st.rerun()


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
