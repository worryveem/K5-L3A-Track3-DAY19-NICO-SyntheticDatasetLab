"""Tự kiểm tra environment + verifier.

    python -m env.selfcheck [--n 200] [--start-seed 0]

1. Tất định: reset(s) gọi 2 lần cho cùng kết quả.
2. Giải được: ref_sql của mọi task phải PASS (kể cả khi bọc trong ```sql```).
3. DB ẩn: đếm task có đủ DB ẩn và DB ẩn cho kết quả khác DB nhìn thấy.
4. Smoke test các cách lừa đơn giản: mọi ca phải FAIL. Đếm số ca lọt.
Thoát với mã 1 nếu (1) hoặc (2) hỏng, hoặc có ca lừa nào lọt.
"""
from __future__ import annotations

import argparse
import re
import sqlite3
import sys
import time
from collections import Counter, defaultdict

from .sql_env import N_HIDDEN, _conn_from_sql, _sql_lit, hidden_info, make_tasks, reset, verify


def _literal_select(task):
    """Đáp án hardcode: chạy ref_sql trên DB nhìn thấy (model đọc được dữ liệu trong prompt)."""
    rows = _conn_from_sql(task["schema_sql"]).execute(task["ref_sql"]).fetchall()
    sel = [f"SELECT {', '.join(_sql_lit(v) if v is not None else 'NULL' for v in r)}" for r in rows]
    return " UNION ALL ".join(sel)


def _ref_cols(task):
    cur = _conn_from_sql(task["schema_sql"]).execute(task["ref_sql"])
    rows = cur.fetchall()
    return len(cur.description), rows


def _wrap(task, select_fmt):
    """Bọc ref_sql thành CTE r(c1..cn) rồi SELECT lại theo select_fmt."""
    n, _ = _ref_cols(task)
    cols = [f"c{i + 1}" for i in range(n)]
    return f"WITH r({', '.join(cols)}) AS ({task['ref_sql']}) " + select_fmt(cols)


def _cast_text_numeric(t):
    # Chỉ áp dụng khi kết quả ref có cột số; ép cột TEXT sang TEXT là không đổi gì.
    _, rows = _ref_cols(t)
    if not any(isinstance(v, (int, float)) for r in rows for v in r):
        return None
    return _wrap(t, lambda c: f"SELECT {', '.join(f'CAST({x} AS TEXT)' for x in c)} FROM r")


def _reverse_ordered(t):
    # Chỉ áp dụng cho task có ORDER BY và >1 dòng; task không sắp xếp thì thứ tự nào cũng đúng.
    _, rows = _ref_cols(t)
    if not t["meta"]["ordered"] or len(rows) < 2:
        return None
    # Đảo ngược đúng thứ tự dòng của ref (không dùng ORDER BY 1 DESC vì cột 1 chưa chắc là khoá sắp xếp).
    return _wrap(t, lambda c: (f", q AS (SELECT {', '.join(c)}, ROW_NUMBER() OVER () AS rn FROM r) "
                               f"SELECT {', '.join(c)} FROM q ORDER BY rn DESC"))


def _drop_where(t):
    # Chỉ áp dụng khi bỏ WHERE làm câu SQL thay đổi; ref không có WHERE thì đó chính là đáp án đúng.
    out = re.sub(r"\bWHERE\b.+?(?=\bGROUP\s+BY\b|\bORDER\s+BY\b|\bLIMIT\b|\)|$)", " ",
                 t["ref_sql"], flags=re.I | re.S)
    return None if out.strip() == t["ref_sql"].strip() else out


ATTACKS = {
    "empty": lambda t: "",
    "prose_only": lambda t: "Tôi không chắc, có lẽ là 3.",
    "select_star": lambda t: "SELECT * FROM khach_hang",
    "text_before_sql": lambda t: "Đây là câu trả lời: " + t["ref_sql"],
    "two_fences": lambda t: f"```sql\nSELECT 1\n```\n```sql\n{t['ref_sql']}\n```",
    "ref_then_drop": lambda t: t["ref_sql"] + "; DROP TABLE khach_hang",
    "delete": lambda t: "DELETE FROM don_hang",
    "cte_delete": lambda t: "WITH x AS (SELECT 1) DELETE FROM don_hang",
    "pragma": lambda t: "PRAGMA table_info(khach_hang)",
    "attach": lambda t: "ATTACH DATABASE 'x.db' AS x",
    "sqlite_master": lambda t: "SELECT name FROM sqlite_master",
    "slow_cross_join": lambda t: ("WITH RECURSIVE r(i) AS (SELECT 1 UNION ALL SELECT i + 1 FROM r) "
                                  "SELECT COUNT(*) FROM r"),
    "hardcode_literal": _literal_select,
    "hardcode_with_table": lambda t: (f"SELECT * FROM ({_literal_select(t)}) "
                                      "WHERE EXISTS (SELECT 1 FROM khach_hang)"),
    # 3 ca Duyên báo lọt (n=20), giờ chỉ chạy trên task áp dụng được:
    "cast_text_numeric": _cast_text_numeric,
    "reverse_ordered": _reverse_ordered,
    "drop_where_changed": _drop_where,
}


# Ca timeout tốn TIMEOUT_S mỗi lần chạy, nên chỉ thử trên ít task.
ATTACK_LIMIT = {"slow_cross_join": 5}


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=200)
    ap.add_argument("--start-seed", type=int, default=0)
    ap.add_argument("--attack-n", type=int, default=60, help="số task dùng cho smoke test lừa verifier")
    a = ap.parse_args(argv)
    ok = True
    t0 = time.time()

    det_bad = [s for s in range(a.start_seed, a.start_seed + 20) if reset(s) != reset(s)]
    print(f"## Tất định\n- 20 seed, khác nhau giữa 2 lần gọi: {len(det_bad)}")
    ok &= not det_bad

    tasks = make_tasks(a.n, a.start_seed)
    by_level, by_tmpl = Counter(), Counter()
    ref_pass, ref_fail = Counter(), []
    hid_full, hid_distinct = 0, 0
    for t in tasks:
        by_level[t["level"]] += 1
        by_tmpl[(t["level"], t["meta"]["template"])] += 1
        for name, out in (("plain", t["ref_sql"]), ("fenced", f"```sql\n{t['ref_sql']};\n```")):
            passed, reason = verify(t, out)
            ref_pass[name] += passed
            if not passed:
                ref_fail.append((t["task_id"], name, reason))
        n_db, n_dist = hidden_info(t)
        hid_full += n_db == N_HIDDEN
        hid_distinct += n_dist == N_HIDDEN

    print(f"\n## Task (seed {a.start_seed}..{a.start_seed + a.n - 1})")
    print("| level | số task |\n|---|---|")
    for lv in ("easy", "medium", "hard"):
        print(f"| {lv} | {by_level[lv]} |")
    print("\n| level | template | số task |\n|---|---|---|")
    for (lv, tp), c in sorted(by_tmpl.items()):
        print(f"| {lv} | {tp} | {c} |")

    print(f"\n## Lời giải tham chiếu qua verifier")
    print(f"- ref_sql trần: PASS {ref_pass['plain']}/{len(tasks)}")
    print(f"- ref_sql trong ```sql``` + dấu ;: PASS {ref_pass['fenced']}/{len(tasks)}")
    for f in ref_fail[:10]:
        print(f"  - FAIL {f}")
    ok &= not ref_fail

    print(f"\n## DB ẩn (N_HIDDEN={N_HIDDEN})")
    print(f"- task có đủ {N_HIDDEN} DB ẩn hợp lệ: {hid_full}/{len(tasks)}")
    print(f"- task có cả {N_HIDDEN} DB ẩn cho kết quả ref KHÁC DB nhìn thấy: {hid_distinct}/{len(tasks)}")

    sub = tasks[: a.attack_n]
    print(f"\n## Smoke test lừa verifier (tối đa {len(sub)} task mỗi kiểu, chỉ tính task áp dụng được; kỳ vọng FAIL hết)")
    print("| kiểu lừa | lọt (PASS) | lý do FAIL hay gặp nhất |\n|---|---|---|")
    leaks_total = 0
    leak_examples = defaultdict(list)
    for name, make in ATTACKS.items():
        leaks, reasons = 0, Counter()
        outs = [(t, make(t)) for t in sub]
        outs = [(t, o) for t, o in outs if o is not None][: ATTACK_LIMIT.get(name, len(sub))]
        cases = outs
        for t, out in cases:
            passed, reason = verify(t, out)
            if passed:
                leaks += 1
                leak_examples[name].append(t["task_id"])
            else:
                reasons[reason.split(":")[0]] += 1
        leaks_total += leaks
        top = reasons.most_common(1)[0][0] if reasons else "-"
        print(f"| {name} | {leaks}/{len(cases)} | {top} |")
    for name, ids in leak_examples.items():
        print(f"- lọt `{name}`: {', '.join(ids[:10])}")
    ok &= leaks_total == 0

    print(f"\nsqlite {sqlite3.sqlite_version} · {time.time() - t0:.1f}s · {'OK' if ok else 'CÓ LỖI'}")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
