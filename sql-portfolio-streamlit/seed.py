"""Load database/employer_database.sql into your DB, then run all 15 prepared queries as a self-test.

    DB_HOST=... DB_PORT=4000 DB_USER=... DB_PASSWORD=... python scripts/seed.py
Use your ADMIN credentials here (not the read-only user). Add --check-only to skip loading.
"""
import json, os, sys
import certifi, pymysql

root = os.path.dirname(os.path.abspath(__file__))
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
for q in json.load(open(os.path.join(root, "queries.json"), encoding="utf-8")):
    try:
        cur.execute(q["sql"]); n = len(cur.fetchall()); print(f"ok   #{q['id']:<2} {n:>3} rows  {q['title']}")
    except Exception as e:
        bad += 1; print(f"FAIL #{q['id']:<2} {q['title']}: {e}")
print("All queries passed." if not bad else f"{bad} query(ies) failed.")
sys.exit(1 if bad else 0)
