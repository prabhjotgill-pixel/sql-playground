"""Load database/employer_database.sql into your DB, then run every prepared query in queries.json as a self-test.

    DB_HOST=... DB_PORT=4000 DB_USER=... DB_PASSWORD=... python seed.py
Use your ADMIN credentials here (not the read-only user). Add --check-only to skip loading the data.
"""
import json, os, sys
import certifi, pymysql

LEVELS = {"Beginner", "Intermediate", "Advanced"}
TRACKS = {"Finance & business analytics", "SQL fundamentals"}

root = os.path.dirname(os.path.abspath(__file__))
queries = json.load(open(os.path.join(root, "queries.json"), encoding="utf-8"))

# 1) Check queries.json itself before touching the database.
problems = []
ids = [q["id"] for q in queries]
if len(ids) != len(set(ids)):
    problems.append("duplicate query ids")
for q in queries:
    for key in ("id", "level", "title", "shows", "topic", "source", "sql"):
        if key not in q:
            problems.append(f"#{q.get('id', '?')} is missing '{key}'")
    if q.get("level") not in LEVELS:
        problems.append(f"#{q.get('id', '?')} has an invalid level: {q.get('level')!r}")
    if q.get("track", "SQL fundamentals") not in TRACKS:
        problems.append(f"#{q.get('id', '?')} has an invalid track: {q.get('track')!r}")
if problems:
    print("queries.json problems:\n  " + "\n  ".join(problems))
    sys.exit(1)

# 2) Connect, optionally load the data, then run every query.
ssl = {"ca": os.environ.get("DB_SSL_CA") or certifi.where()} if os.environ.get("DB_SSL", "true") == "true" else None
conn = pymysql.connect(host=os.environ["DB_HOST"], port=int(os.environ.get("DB_PORT", 3306)),
                       user=os.environ["DB_USER"], password=os.environ["DB_PASSWORD"], ssl=ssl, autocommit=True)
cur = conn.cursor()
if "--check-only" not in sys.argv:
    script = open(os.path.join(root, "database", "employer_database.sql"), encoding="utf-8").read()
    stmts = [s.strip() for s in script.split(";\n") if s.strip()]  # no ';' appears inside the data
    for s in stmts:
        cur.execute(s)
    print(f"Loaded {len(stmts)} statements.")
cur.execute("USE employer_database")
bad = 0
for q in queries:
    try:
        cur.execute(q["sql"]); n = len(cur.fetchall()); print(f"ok   #{q['id']:<2} {n:>3} rows  {q['title']}")
    except Exception as e:
        bad += 1; print(f"FAIL #{q['id']:<2} {q['title']}: {e}")
print(f"All {len(queries)} queries passed." if not bad else f"{bad} query(ies) failed.")
sys.exit(1 if bad else 0)
