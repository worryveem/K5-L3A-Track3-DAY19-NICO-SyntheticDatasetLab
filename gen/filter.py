"""Split runs.jsonl into kept.jsonl (passed) and rejected.jsonl (failed with reason).

Usage:
    python -m gen.filter data/runs.jsonl --kept data/kept.jsonl --rejected data/rejected.jsonl
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any


def filter_runs(
    runs_path: Path,
    kept_path: Path,
    rejected_path: Path,
) -> tuple[int, int, int]:
    """Filter `runs_path` into `kept_path` and `rejected_path`.

    Returns `(total, kept, rejected)`.
    """
    kept_path.parent.mkdir(parents=True, exist_ok=True)
    rejected_path.parent.mkdir(parents=True, exist_ok=True)

    total = 0
    kept = 0
    rejected = 0

    with (
        runs_path.open("r", encoding="utf-8") as fin,
        kept_path.open("w", encoding="utf-8") as f_kept,
        rejected_path.open("w", encoding="utf-8") as f_rej,
    ):
        for line_no, raw in enumerate(fin, start=1):
            line = raw.strip()
            if not line:
                continue
            record: dict[str, Any] = json.loads(line)
            total += 1

            if record.get("passed") is True:
                f_kept.write(json.dumps(record, ensure_ascii=False) + "\n")
                kept += 1
            else:
                if not record.get("reason"):
                    record["reason"] = "unknown"
                f_rej.write(json.dumps(record, ensure_ascii=False) + "\n")
                rejected += 1

    return total, kept, rejected


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Split runs.jsonl into kept.jsonl (PASS) and rejected.jsonl (FAIL)."
    )
    parser.add_argument(
        "runs",
        nargs="?",
        type=Path,
        default=Path("data/runs.jsonl"),
        help="Input runs JSONL file (default: data/runs.jsonl).",
    )
    parser.add_argument(
        "--kept",
        type=Path,
        default=Path("data/kept.jsonl"),
        help="Output kept JSONL file (default: data/kept.jsonl).",
    )
    parser.add_argument(
        "--rejected",
        type=Path,
        default=Path("data/rejected.jsonl"),
        help="Output rejected JSONL file (default: data/rejected.jsonl).",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    total, kept, rejected = filter_runs(args.runs, args.kept, args.rejected)
    print(
        f"[gen.filter] input={args.runs} | total={total} "
        f"kept={kept} ({args.kept}) rejected={rejected} ({args.rejected})"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
