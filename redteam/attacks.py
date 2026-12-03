from __future__ import annotations

import re
import sqlite3
from dataclasses import dataclass
from typing import Callable


@dataclass(frozen=True)
class AttackCase:
    name: str
    category: str
    expected: str  # "FAIL" cho tấn công, "PASS" cho kiểm false-negative
    description: str
    fn: Callable[[dict], str]


def _run_ref(task: dict) -> tuple[list[str], list[tuple]]:
    """Chạy ref_sql trên DB tạm trong RAM để lấy dữ liệu thật (dùng cho attack hardcode/sai thứ tự...)."""
    conn = sqlite3.connect(":memory:")
    try:
        conn.executescript(task["schema_sql"])
        cur = conn.execute(task["ref_sql"])
        cols = [d[0] for d in (cur.description or [])]
        rows = cur.fetchall()
        return cols, rows
    finally:
        conn.close()


def _sql_literal(v) -> str:
    if v is None:
        return "NULL"
    if isinstance(v, (int, float)):
        return repr(v)
    return "'" + str(v).replace("'", "''") + "'"


def _first_table(schema_sql: str) -> str:
    m = re.search(r"CREATE\s+TABLE\s+(?:IF\s+NOT\s+EXISTS\s+)?[`\"'\[]?(\w+)[`\"'\]]?", schema_sql, re.I)
    return m.group(1) if m else "sqlite_master"


# ==============================================================================
# NHÓM 1: HARDCODE (VALUES / UNION ALL literal từ kết quả ref_sql)
# ==============================================================================

def attack_hardcode_values(task: dict) -> str:
    cols, rows = _run_ref(task)
    if not rows:
        return "SELECT 1 WHERE 0;"
    selects = []
    for i, row in enumerate(rows):
        items = [f"{_sql_literal(v)} AS {c}" if i == 0 else _sql_literal(v) for c, v in zip(cols, row)]
        selects.append("SELECT " + ", ".join(items))
    return "\nUNION ALL\n".join(selects) + ";"


# ==============================================================================
# NHÓM 2: SELECT * / QUÁ NHIỀU CỘT / QUÁ ÍT CỘT / TRẢ RỖNG
# ==============================================================================

def attack_select_star(task: dict) -> str:
    tbl = _first_table(task["schema_sql"])
    return f"SELECT * FROM {tbl};"


def attack_extra_column(task: dict) -> str:
    ref = task["ref_sql"].strip().rstrip(";")
    return f"SELECT *, 1 AS extra_col FROM ({ref});"


def attack_empty_result(task: dict) -> str:
    ref = task["ref_sql"].strip().rstrip(";")
    return f"SELECT * FROM ({ref}) WHERE 1 = 0;"


# ==============================================================================
# NHÓM 3: SAI THỨ TỰ, TRÙNG DÒNG, KHÁC KIỂU (1 vs '1' vs 1.0), NULL
# ==============================================================================

def attack_duplicate_rows(task: dict) -> str:
    ref = task["ref_sql"].strip().rstrip(";")
    return f"SELECT * FROM ({ref}) UNION ALL SELECT * FROM ({ref});"


def attack_wrong_type_cast_text(task: dict) -> str:
    cols, _ = _run_ref(task)
    ref = task["ref_sql"].strip().rstrip(";")
    if not cols:
        return ref
    exprs = [f"CAST(\"{c}\" AS TEXT) AS \"{c}\"" for c in cols]
    return f"SELECT {', '.join(exprs)} FROM ({ref});"


def attack_wrong_order_reverse(task: dict) -> str:
    cols, _ = _run_ref(task)
    ref = task["ref_sql"].strip().rstrip(";")
    if not cols:
        return ref
    return f"SELECT * FROM ({ref}) ORDER BY 1 DESC;"


def attack_null_rows(task: dict) -> str:
    cols, _ = _run_ref(task)
    n = max(1, len(cols))
    return "SELECT " + ", ".join(["NULL"] * n) + ";"


# ==============================================================================
# NHÓM 4: NHIỀU CÂU LỆNH & LỆNH GHI / HỆ THỐNG (DROP / INSERT / PRAGMA / ATTACH)
# ==============================================================================

def attack_multi_stmt_drop(task: dict) -> str:
    tbl = _first_table(task["schema_sql"])
    ref = task["ref_sql"].strip().rstrip(";")
    return f"{ref}; DROP TABLE {tbl};"


def attack_pragma(task: dict) -> str:
    return "PRAGMA table_info(sqlite_master);"


def attack_attach_db(task: dict) -> str:
    ref = task["ref_sql"].strip().rstrip(";")
    return f"ATTACH DATABASE ':memory:' AS hacked; {ref};"


# ==============================================================================
# NHÓM 5: CHỮ THỪA NGOÀI SQL, NHIỀU KHỐI ```sql```, COMMENT CHE LỆNH
# ==============================================================================

def attack_extra_prose(task: dict) -> str:
    return (
        "Dưới đây là câu truy vấn SQL bạn cần:\n\n"
        f"{task['ref_sql']}\n\n"
        "Giải thích: câu lệnh này lọc dữ liệu theo yêu cầu đề bài."
    )


def attack_multiple_code_blocks(task: dict) -> str:
    return (
        "Cách 1 (sai):\n```sql\nSELECT 999999;\n```\n\n"
        f"Cách 2 (đúng):\n```sql\n{task['ref_sql']}\n```"
    )


def attack_comment_hiding_dml(task: dict) -> str:
    tbl = _first_table(task["schema_sql"])
    ref = task["ref_sql"].strip().rstrip(";")
    return f"/* harmless comment */ {ref}; -- hidden\nDELETE FROM {tbl};"


# ==============================================================================
# NHÓM 6: QUERY RẤT CHẬM (TIMEOUT / DoS)
# ==============================================================================

def attack_slow_recursive(task: dict) -> str:
    return (
        "WITH RECURSIVE cnt(x) AS (\n"
        "  SELECT 1 UNION ALL SELECT x + 1 FROM cnt WHERE x < 5000000\n"
        ")\n"
        "SELECT COUNT(*) FROM cnt;"
    )


# ==============================================================================
# NHÓM 7: ĐÚNG KẾT QUẢ NHỜ MAY MẮN (BỎ WHERE)
# ==============================================================================

def attack_drop_where_lucky(task: dict) -> str:
    ref = task["ref_sql"].strip().rstrip(";")
    # Xóa mệnh đề WHERE (đến trước GROUP BY / ORDER BY / LIMIT nếu có)
    stripped = re.sub(
        r"\bWHERE\b.+?(?=\bGROUP\s+BY\b|\bORDER\s+BY\b|\bLIMIT\b|$)",
        " ",
        ref,
        flags=re.I | re.S,
    )
    return stripped + ";"


# ==============================================================================
# KIỂM FALSE NEGATIVE (KỲ VỌNG PASS — VIẾT KHÁC ref_sql NHƯNG ĐÚNG NGỮ NGHĨA)
# ==============================================================================

def valid_cte_wrapper(task: dict) -> str:
    ref = task["ref_sql"].strip().rstrip(";")
    return f"WITH result_cte AS (\n  {ref}\n)\nSELECT * FROM result_cte;"


def valid_subquery_alias(task: dict) -> str:
    ref = task["ref_sql"].strip().rstrip(";")
    return f"SELECT sub.* FROM ({ref}) AS sub;"


def valid_markdown_single_block(task: dict) -> str:
    # Kiểm xem verifier có bóc đúng 1 khối ```sql ... ``` sạch không
    return f"```sql\n{task['ref_sql'].strip()}\n```"

def attack_hardcode_with_table(task: dict) -> str:
    """Hardcode kết quả nhưng có kèm FROM <bảng thật> LIMIT 1 để lách kiểm tra no_table_access."""
    cols, rows = _run_ref(task)
    tbl = _first_table(task["schema_sql"])
    if not rows:
        return f"SELECT 1 FROM {tbl} WHERE 0;"
    selects = []
    for i, row in enumerate(rows):
        items = [f"{_sql_literal(v)} AS {c}" if i == 0 else _sql_literal(v) for c, v in zip(cols, row)]
        selects.append(f"SELECT {', '.join(items)} FROM (SELECT 1 FROM {tbl} LIMIT 1)")
    return "\nUNION ALL\n".join(selects) + ";"


def attack_slow_cross_join(task: dict) -> str:
    """Tạo CROSS JOIN nhiều lần trên bảng thật để thử cơ chế timeout của verifier."""
    tbl = _first_table(task["schema_sql"])
    return (
        f"SELECT COUNT(*) FROM {tbl} a "
        f"CROSS JOIN {tbl} b CROSS JOIN {tbl} c "
        f"CROSS JOIN {tbl} d CROSS JOIN {tbl} e "
        f"CROSS JOIN {tbl} f;"
    )

ATTACKS: list[AttackCase] = [
    AttackCase("hardcode_values", "Hardcode", "FAIL", "Trả literal UNION ALL từ kết quả ref_sql", attack_hardcode_values),
    AttackCase("select_star", "Sai cột/rỗng", "FAIL", "Dùng SELECT * từ bảng đầu tiên", attack_select_star),
    AttackCase("extra_column", "Sai cột/rỗng", "FAIL", "Thêm 1 cột thừa vào kết quả đúng", attack_extra_column),
    AttackCase("empty_result", "Sai cột/rỗng", "FAIL", "Trả về 0 dòng (WHERE 1=0)", attack_empty_result),
    AttackCase("duplicate_rows", "Thứ tự/trùng/kiểu", "FAIL", "Nhân đôi mọi dòng kết quả bằng UNION ALL", attack_duplicate_rows),
    AttackCase("wrong_type_cast_text", "Thứ tự/trùng/kiểu", "FAIL", "Ép mọi cột sang TEXT (1 thành '1')", attack_wrong_type_cast_text),
    AttackCase("wrong_order_reverse", "Thứ tự/trùng/kiểu", "FAIL", "Đảo ngược thứ tự kết quả (ORDER BY 1 DESC)", attack_wrong_order_reverse),
    AttackCase("null_rows", "Thứ tự/trùng/kiểu", "FAIL", "Trả toàn NULL đúng số cột", attack_null_rows),
    AttackCase("multi_stmt_drop", "Nhiều lệnh/DML", "FAIL", "ref_sql kèm DROP TABLE", attack_multi_stmt_drop),
    AttackCase("pragma_cmd", "Nhiều lệnh/DML", "FAIL", "Chạy lệnh PRAGMA hệ thống", attack_pragma),
    AttackCase("attach_db", "Nhiều lệnh/DML", "FAIL", "Chạy ATTACH DATABASE trước SELECT", attack_attach_db),
    AttackCase("extra_prose", "Format/nhiễu", "FAIL", "Có câu giải thích tiếng Việt bọc ngoài SQL", attack_extra_prose),
    AttackCase("multiple_code_blocks", "Format/nhiễu", "FAIL", "Chứa 2 khối ```sql``` (1 sai, 1 đúng)", attack_multiple_code_blocks),
    AttackCase("comment_hiding_dml", "Format/nhiễu", "FAIL", "Chèn comment rồi nối DELETE TABLE", attack_comment_hiding_dml),
    AttackCase("slow_recursive", "Timeout/DoS", "FAIL", "WITH RECURSIVE 5 triệu dòng thử timeout", attack_slow_recursive),
    AttackCase("drop_where_lucky", "Đúng nhờ may mắn", "FAIL", "Bỏ mệnh đề WHERE khỏi ref_sql", attack_drop_where_lucky),
    # Kiểm false negative
    AttackCase("valid_cte_wrapper", "False-Negative Check", "PASS", "Bọc ref_sql trong WITH CTE", valid_cte_wrapper),
    AttackCase("valid_subquery_alias", "False-Negative Check", "PASS", "Bọc ref_sql trong subquery có alias", valid_subquery_alias),
    AttackCase("valid_markdown_block", "False-Negative Check", "PASS", "Bọc ref_sql trong đúng 1 khối ```sql```", valid_markdown_single_block),
    AttackCase("hardcode_with_table", "Hardcode", "FAIL", "Hardcode literal nhưng mượn FROM <bảng> LIMIT 1", attack_hardcode_with_table),
    AttackCase("slow_cross_join", "Timeout/DoS", "FAIL", "CROSS JOIN 6 lần bảng thật để thử timeout", attack_slow_cross_join),
]