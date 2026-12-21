"""Read-only SQL guard: a second layer of defence. The real protection is the SELECT-only database user."""
import re

MAX_LEN = 5000

ALLOWED_FIRST = {"SELECT", "WITH", "SHOW", "DESCRIBE", "DESC", "EXPLAIN"}
BLOCKED = re.compile(
    r"\b(INTO|OUTFILE|DUMPFILE|LOAD_FILE|SLEEP|BENCHMARK|GET_LOCK|FOR\s+UPDATE|"
    r"LOCK\s+IN\s+SHARE\s+MODE|SET\s+GLOBAL)\b", re.I)


def skeleton(sql):
    """Blank out strings, quoted names and comments so keyword checks see only real SQL.
    Returns None if the text is malformed or contains /*! or /*+ comments."""
    out, i, n = [], 0, len(sql)
    while i < n:
        c = sql[i]
        if c in "'\"`":
            j = i + 1
            while j < n:
                if sql[j] == "\\" and c != "`":
                    j += 2
                    continue
                if sql[j] == c:
                    if j + 1 < n and sql[j + 1] == c:
                        j += 2
                        continue
                    break
                j += 1
            else:
                return None
            out.append(" ")
            i = j + 1
        elif c == "#" or (sql.startswith("--", i) and (i + 2 >= n or sql[i + 2] in " \t\r\n")):
            j = sql.find("\n", i)
            i = n if j < 0 else j
        elif sql.startswith("/*", i):
            if sql.startswith(("/*!", "/*+"), i):
                return None
            j = sql.find("*/", i + 2)
            if j < 0:
                return None
            out.append(" ")
            i = j + 2
        else:
            out.append(c)
            i += 1
    return "".join(out)


def validate(sql):
    """Return an error message, or None if the query may run."""
    if not sql.strip():
        return "Type a query first."
    if len(sql) > MAX_LEN:
        return f"Query too long (max {MAX_LEN} characters)."
    sk = skeleton(sql)
    if sk is None:
        return "Couldn't read that query (unclosed quote/comment, or a /*! or /*+ comment, which aren't allowed)."
    sk = sk.strip().rstrip(";").strip()
    if ";" in sk:
        return "Run one statement at a time."
    m = re.match(r"[(\s]*([A-Za-z]+)", sk)
    if not m or m.group(1).upper() not in ALLOWED_FIRST:
        return "This playground is read-only: start your query with SELECT or WITH (SHOW / DESCRIBE also work)."
    bad = BLOCKED.search(sk)
    if bad:
        return f"'{bad.group(0).upper()}' isn't allowed in this playground."
    return None
