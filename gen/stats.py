"""Compute all dataset statistics directly from a runs.jsonl file and emit Markdown.

Usage:
    python -m gen.stats data/runs.jsonl
    python -m gen.stats data/runs.jsonl --out data/stats.md
"""

from __future__ import annotations

import argparse
import json
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any


def load_runs(path: Path) -> list[dict[str, Any]]:
    records: list[dict[str, Any]] = []
    with path.open("r", encoding="utf-8") as fin:
        for raw in fin:
            line = raw.strip()
            if not line:
                continue
            records.append(json.loads(line))
    return records


def _fmt_pct(num: int, den: int) -> str:
    if den == 0:
        return "0.0%"
    return f"{(num / den) * 100:.1f}%"


def _fmt_rate(num: int, den: int) -> str:
    if den == 0:
        return "0.000"
    return f"{num / den:.3f}"


def compute_stats_markdown(records: list[dict[str, Any]], source_label: str) -> str:
    total_runs = len(records)
    kept_runs = sum(1 for r in records if r.get("passed") is True)
    rejected_runs = total_runs - kept_runs

    models = sorted({str(r.get("model", "unknown")) for r in records})

    by_task: dict[str, list[dict[str, Any]]] = defaultdict(list)
    by_level: dict[str, list[dict[str, Any]]] = defaultdict(list)
    reason_counts: Counter[str] = Counter()

    for r in records:
        by_task[str(r.get("task_id", "unknown"))].append(r)
        by_level[str(r.get("level", "unknown"))].append(r)
        reason_counts[str(r.get("reason", "unknown"))] += 1

    num_tasks = len(by_task)
    tasks_at_least_one_pass = 0
    tasks_mixed = 0
    tasks_all_pass = 0
    tasks_all_fail = 0

    for task_runs in by_task.values():
        p_cnt = sum(1 for r in task_runs if r.get("passed") is True)
        f_cnt = len(task_runs) - p_cnt
        if p_cnt >= 1:
            tasks_at_least_one_pass += 1
        if p_cnt > 0 and f_cnt > 0:
            tasks_mixed += 1
        elif f_cnt == 0 and p_cnt > 0:
            tasks_all_pass += 1
        elif p_cnt == 0 and f_cnt > 0:
            tasks_all_fail += 1

    lines: list[str] = [
        "# Thống kê dataset (`gen/stats.py`)",
        "",
        f"- Nguồn dữ liệu: `{source_label}`",
        f"- Model: {', '.join(f'`{m}`' for m in models) if models else 'N/A'}",
        "",
        "## Tổng quan",
        "",
        "| Chỉ số | Giá trị | Tỉ lệ |",
        "|---|---:|---:|",
        f"| Tổng số lượt chạy | {total_runs} | 100.0% |",
        f"| Số task | {num_tasks} | — |",
        f"| Số lượt giữ (`kept`, PASS) | {kept_runs} | {_fmt_pct(kept_runs, total_runs)} |",
        f"| Số lượt loại (`rejected`, FAIL) | {rejected_runs} | {_fmt_pct(rejected_runs, total_runs)} |",
        f"| Pass rate chung (`p`) | {_fmt_rate(kept_runs, total_runs)} | {_fmt_pct(kept_runs, total_runs)} |",
        "",
        "## Phân bố theo task",
        "",
        "| Nhóm task | Số task | Tỉ lệ |",
        "|---|---:|---:|",
        f"| Task có ≥ 1 PASS | {tasks_at_least_one_pass} | {_fmt_pct(tasks_at_least_one_pass, num_tasks)} |",
        f"| Task có cả PASS lẫn FAIL | {tasks_mixed} | {_fmt_pct(tasks_mixed, num_tasks)} |",
        f"| Task toàn PASS | {tasks_all_pass} | {_fmt_pct(tasks_all_pass, num_tasks)} |",
        f"| Task toàn FAIL | {tasks_all_fail} | {_fmt_pct(tasks_all_fail, num_tasks)} |",
        "",
        "## Pass rate theo level",
        "",
        "| Level | Số task | Số lượt | PASS | FAIL | Pass rate (`p`) |",
        "|---|---:|---:|---:|---:|---:|",
    ]

    level_order = {"easy": 0, "medium": 1, "hard": 2}
    sorted_levels = sorted(by_level.keys(), key=lambda x: (level_order.get(x.lower(), 99), x))

    for level in sorted_levels:
        lvl_runs = by_level[level]
        lvl_tasks = len({str(r.get("task_id", "unknown")) for r in lvl_runs})
        lvl_pass = sum(1 for r in lvl_runs if r.get("passed") is True)
        lvl_fail = len(lvl_runs) - lvl_pass
        lines.append(
            f"| {level} | {lvl_tasks} | {len(lvl_runs)} | {lvl_pass} | {lvl_fail} | "
            f"{_fmt_rate(lvl_pass, len(lvl_runs))} ({_fmt_pct(lvl_pass, len(lvl_runs))}) |"
        )

    lines.extend(
        [
            "",
            "## Đếm theo `reason`",
            "",
            "| Reason | Số lượt | Tỉ lệ |",
            "|---|---:|---:|",
        ]
    )

    for reason, count in reason_counts.most_common():
        lines.append(f"| `{reason}` | {count} | {_fmt_pct(count, total_runs)} |")

    lines.append("")
    return "\n".join(lines)


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Recompute dataset stats from runs.jsonl and output Markdown."
    )
    parser.add_argument(
        "runs",
        type=Path,
        help="Path to runs.jsonl.",
    )
    parser.add_argument(
        "--out",
        type=Path,
        default=Path("data/stats.md"),
        help="Path to save Markdown output (default: data/stats.md).",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    records = load_runs(args.runs)
    source_label = str(args.runs).replace("\\", "/")
    md = compute_stats_markdown(records, source_label=source_label)

    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(md, encoding="utf-8")
    print(md)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
