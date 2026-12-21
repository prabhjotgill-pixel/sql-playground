"""Offline tests (no database needed): the SQL guard's rules and the structure of queries.json.

Run with:  pip install -r requirements-dev.txt && pytest
(or without pytest:  python tests/test_queries_and_guard.py)
"""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from sqlguard import MAX_LEN, validate  # noqa: E402

with open(os.path.join(ROOT, "queries.json"), encoding="utf-8") as f:
    QUERIES = json.load(f)

LEVELS = {"Beginner", "Intermediate", "Advanced"}
TRACKS = {"Finance & business analytics", "SQL fundamentals"}


# ---- queries.json ----
def test_ids_are_unique():
    ids = [q["id"] for q in QUERIES]
    assert len(ids) == len(set(ids))


def test_every_query_has_required_fields_and_valid_values():
    for q in QUERIES:
        for key in ("id", "level", "title", "shows", "topic", "source", "sql"):
            assert key in q, f"#{q.get('id')} is missing {key}"
        assert q["level"] in LEVELS, f"#{q['id']} level"
        assert q.get("track", "SQL fundamentals") in TRACKS, f"#{q['id']} track"


def test_finance_queries_state_a_business_question():
    for q in QUERIES:
        if q.get("track") == "Finance & business analytics":
            assert q.get("business"), f"#{q['id']} has no business question"


def test_every_track_covers_every_level():
    for track in TRACKS:
        levels = {q["level"] for q in QUERIES if q.get("track", "SQL fundamentals") == track}
        assert levels == LEVELS, f"{track} is missing {LEVELS - levels}"


def test_every_prepared_query_passes_the_guard():
    for q in QUERIES:
        assert validate(q["sql"]) is None, f"#{q['id']} is rejected by sqlguard"


# ---- sqlguard ----
def test_allows_normal_read_queries():
    assert validate("SELECT 1") is None
    assert validate("select * from employees;") is None
    assert validate("WITH a AS (SELECT 1 AS x) SELECT * FROM a") is None
    assert validate("SHOW TABLES") is None
    assert validate("EXPLAIN SELECT * FROM employees") is None


def test_keywords_inside_strings_and_comments_are_ignored():
    assert validate("SELECT 'INTO OUTFILE' AS text_only") is None
    assert validate("SELECT 1 -- DROP TABLE employees") is None
    assert validate("SELECT 1 /* SLEEP(5) */") is None


def test_blocks_writes_and_ddl():
    for sql in ("DELETE FROM employees", "UPDATE employees SET salary = 0",
                "DROP TABLE employees", "INSERT INTO bonuses VALUES (1,1,1,'2026-01-01','x')"):
        assert validate(sql) is not None, sql


def test_blocks_multiple_statements():
    assert validate("SELECT 1; DROP TABLE employees") == "Run one statement at a time."


def test_blocks_dangerous_clauses_and_functions():
    for sql in ("SELECT * FROM employees INTO OUTFILE '/tmp/x'", "SELECT SLEEP(10)",
                "SELECT * FROM employees FOR UPDATE", "SELECT BENCHMARK(1000000, MD5('a'))",
                "SELECT LOAD_FILE('/etc/passwd')"):
        assert validate(sql) is not None, sql


def test_blocks_hint_comments_and_malformed_text():
    assert validate("SELECT /*! 1 */ 1") is not None
    assert validate("SELECT /*+ MAX_EXECUTION_TIME(1) */ 1") is not None
    assert validate("SELECT 'unclosed") is not None
    assert validate("SELECT /* unclosed") is not None


def test_blocks_empty_and_oversized_input():
    assert validate("   ") == "Type a query first."
    assert validate("SELECT '" + "x" * MAX_LEN + "'") is not None


if __name__ == "__main__":  # lets you run the tests without pytest installed
    tests = [(n, f) for n, f in sorted(globals().items()) if n.startswith("test_") and callable(f)]
    for name, fn in tests:
        fn()
        print("ok  ", name)
    print(f"{len(tests)} tests passed.")
