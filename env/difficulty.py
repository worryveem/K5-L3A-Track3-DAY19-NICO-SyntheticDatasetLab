"""Phân tích độ khó theo template từ runs.jsonl (tính lại từ file, không ghi số bằng tay).

    python -m env.difficulty data/runs.jsonl [--out env/difficulty.md]

Template của mỗi task lấy từ reset(seed), nên kết quả chỉ đúng khi env chưa đổi kể từ lúc sinh dữ liệu.
Script kiểm điều đó: câu hỏi trong runs.jsonl phải trùng với reset(seed)["question"].
"""
from __future__ import annotations

import argparse
import json
import sys
from collections import defaultdict

from .sql_env import reset


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("runs")
    ap.add_argument("--out")
    a = ap.parse_args(argv)

    rows = [json.loads(l) for l in open(a.runs, encoding="utf-8") if l.strip()]
    tasks, mismatch = {}, 0
    per_task = defaultdict(list)
    for r in rows:
        t = tasks.setdefault(r["seed"], reset(r["seed"]))
        mismatch += r["question"] != t["question"]
        per_task[r["task_id"]].append(r["passed"])

    agg = defaultdict(lambda: {"tasks": 0, "runs": 0, "pass": 0, "all_pass": 0, "all_fail": 0, "mixed": 0})
    for t in tasks.values():
        res = per_task[t["task_id"]]
        for key in ((t["level"], t["meta"]["template"]), (t["level"], "*")):
            g = agg[key]
            g["tasks"] += 1
            g["runs"] += len(res)
            g["pass"] += sum(res)
            g["all_pass"] += all(res)
            g["all_fail"] += not any(res)
            g["mixed"] += any(res) and not all(res)

    out = [f"# Độ khó theo template (`python -m env.difficulty {a.runs}`)", "",
           f"- {len(rows)} lượt, {len(tasks)} task; câu hỏi lệch với env hiện tại: {mismatch}", "",
           "| level | template | task | lượt | PASS | p | toàn PASS | toàn FAIL | có cả hai |",
           "|---|---|---:|---:|---:|---:|---:|---:|---:|"]
    order = {"easy": 0, "medium": 1, "hard": 2}
    for (lv, tp), g in sorted(agg.items(), key=lambda kv: (order[kv[0][0]], kv[0][1] == "*", kv[0][1])):
        p = g["pass"] / g["runs"] if g["runs"] else 0
        name = f"**{lv} (tổng)**" if tp == "*" else tp
        out.append(f"| {lv} | {name} | {g['tasks']} | {g['runs']} | {g['pass']} | {p:.3f} | "
                   f"{g['all_pass']} | {g['all_fail']} | {g['mixed']} |")
    text = "\n".join(out) + "\n"
    print(text)
    if a.out:
        open(a.out, "w", encoding="utf-8").write(text)
    return 1 if mismatch else 0


if __name__ == "__main__":
    sys.exit(main())
