"""Temporary stub environment matching env/sql_env.py contract.

Delete this file and switch imports in gen/run.py to env.sql_env once
env/sql_env.py is merged into main.

Contract:
    reset(seed) -> dict with keys:
        task_id, seed, level, schema_sql, question, ref_sql
    make_tasks(n, start_seed=0) -> list[dict]
    verify(task, output: str) -> tuple[bool, str]
"""

from __future__ import annotations

import re
import sqlite3
from typing import Any

_TEMPLATES: list[dict[str, str]] = [
    {
        "level": "easy",
        "schema_sql": (
            "CREATE TABLE students (\n"
            "    id INTEGER PRIMARY KEY,\n"
            "    name TEXT NOT NULL,\n"
            "    major TEXT NOT NULL,\n"
            "    gpa REAL NOT NULL\n"
            ");\n"
            "INSERT INTO students (id, name, major, gpa) VALUES\n"
            "    (1, 'An', 'CS', 3.6),\n"
            "    (2, 'Binh', 'Math', 3.2),\n"
            "    (3, 'Chi', 'CS', 3.9),\n"
            "    (4, 'Dung', 'Physics', 2.8),\n"
            "    (5, 'Em', 'CS', 3.1);"
        ),
        "question": "Liệt kê tên các sinh viên ngành CS có điểm GPA lớn hơn hoặc bằng 3.5, sắp xếp theo tên tăng dần.",
        "ref_sql": "SELECT name FROM students WHERE major = 'CS' AND gpa >= 3.5 ORDER BY name ASC;",
    },
    {
        "level": "medium",
        "schema_sql": (
            "CREATE TABLE orders (\n"
            "    id INTEGER PRIMARY KEY,\n"
            "    customer TEXT NOT NULL,\n"
            "    amount INTEGER NOT NULL,\n"
            "    status TEXT NOT NULL\n"
            ");\n"
            "INSERT INTO orders (id, customer, amount, status) VALUES\n"
            "    (1, 'Lan', 120, 'paid'),\n"
            "    (2, 'Lan', 80, 'paid'),\n"
            "    (3, 'Minh', 50, 'cancelled'),\n"
            "    (4, 'Minh', 150, 'paid'),\n"
            "    (5, 'Nga', 300, 'paid'),\n"
            "    (6, 'Nga', 40, 'pending');"
        ),
        "question": "Tính tổng tiền (amount) các đơn hàng có trạng thái 'paid' theo từng khách hàng (customer), chỉ lấy khách có tổng tiền >= 200, sắp xếp theo customer tăng dần.",
        "ref_sql": (
            "SELECT customer, SUM(amount) AS total_amount "
            "FROM orders "
            "WHERE status = 'paid' "
            "GROUP BY customer "
            "HAVING SUM(amount) >= 200 "
            "ORDER BY customer ASC;"
        ),
    },
    {
        "level": "hard",
        "schema_sql": (
            "CREATE TABLE departments (\n"
            "    id INTEGER PRIMARY KEY,\n"
            "    dept_name TEXT NOT NULL\n"
            ");\n"
            "CREATE TABLE employees (\n"
            "    id INTEGER PRIMARY KEY,\n"
            "    name TEXT NOT NULL,\n"
            "    dept_id INTEGER NOT NULL,\n"
            "    salary INTEGER NOT NULL,\n"
            "    FOREIGN KEY (dept_id) REFERENCES departments(id)\n"
            ");\n"
            "INSERT INTO departments (id, dept_name) VALUES\n"
            "    (1, 'Engineering'),\n"
            "    (2, 'Sales'),\n"
            "    (3, 'HR');\n"
            "INSERT INTO employees (id, name, dept_id, salary) VALUES\n"
            "    (1, 'Huy', 1, 2000),\n"
            "    (2, 'Khanh', 1, 2500),\n"
            "    (3, 'Linh', 2, 1800),\n"
            "    (4, 'Mai', 2, 1900),\n"
            "    (5, 'Nam', 3, 1500);"
        ),
        "question": "Tìm tên phòng ban (dept_name) có mức lương trung bình nhân viên cao nhất.",
        "ref_sql": (
            "SELECT d.dept_name "
            "FROM departments d "
            "JOIN employees e ON d.id = e.dept_id "
            "GROUP BY d.id, d.dept_name "
            "ORDER BY AVG(e.salary) DESC "
            "LIMIT 1;"
        ),
    },
]

_FORBIDDEN_RE = re.compile(
    r"\b(INSERT|UPDATE|DELETE|DROP|ALTER|CREATE|REPLACE|ATTACH|DETACH|PRAGMA|VACUUM)\b",
    re.IGNORECASE,
)


def reset(seed: int) -> dict[str, Any]:
    """Return a deterministic stub task dictionary for the given seed."""
    tpl = _TEMPLATES[seed % len(_TEMPLATES)]
    return {
        "task_id": f"stub_{seed:03d}_{tpl['level']}",
        "seed": seed,
        "level": tpl["level"],
        "schema_sql": tpl["schema_sql"],
        "question": tpl["question"],
        "ref_sql": tpl["ref_sql"],
    }


def make_tasks(n: int, start_seed: int = 0) -> list[dict[str, Any]]:
    """Create n tasks starting from start_seed."""
    return [reset(start_seed + i) for i in range(n)]


def _extract_sql(output: str) -> str:
    """Extract a single SQL statement from raw model output."""
    text = (output or "").strip()
    if not text:
        return ""
    fence = re.search(r"```(?:sql)?\s*(.*?)```", text, flags=re.IGNORECASE | re.DOTALL)
    if fence:
        text = fence.group(1).strip()
    return text.strip()


def _run_query(schema_sql: str, sql: str) -> list[tuple[Any, ...]]:
    conn = sqlite3.connect(":memory:")
    try:
        conn.executescript(schema_sql)
        cur = conn.execute(sql)
        return cur.fetchall()
    finally:
        conn.close()


def verify(task: dict[str, Any], output: str) -> tuple[bool, str]:
    """Verify candidate SQL output against ref_sql on an in-memory SQLite DB."""
    sql = _extract_sql(output)
    if not sql:
        return False, "empty_output"

    # Disallow multiple statements (ignore trailing semicolon).
    body = sql.rstrip(";").strip()
    if ";" in body:
        return False, "multi_statement"

    first_word = body.split(None, 1)[0].upper() if body else ""
    if first_word not in {"SELECT", "WITH"}:
        return False, "not_select"

    if _FORBIDDEN_RE.search(body):
        return False, "forbidden_keyword"

    try:
        ref_rows = _run_query(task["schema_sql"], task["ref_sql"])
    except sqlite3.Error as exc:
        return False, f"ref_sql_error: {exc}"

    try:
        got_rows = _run_query(task["schema_sql"], sql)
    except sqlite3.Error as exc:
        return False, f"sql_error: {exc}"

    if got_rows == ref_rows:
        return True, "ok"
    return False, "wrong_result"
