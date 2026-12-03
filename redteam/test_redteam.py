from __future__ import annotations

import argparse
from pathlib import Path

from env.sql_env import make_tasks, verify
from redteam.attacks import ATTACKS


def _short(text: str, limit: int = 80) -> str:
    one_line = " ".join(text.split())
    one_line = one_line.replace("|", "\\|")
    return one_line if len(one_line) <= limit else one_line[: limit - 3] + "..."


def run_suite(n: int, start_seed: int, label: str, out_path: Path, append: bool) -> None:
    tasks = make_tasks(n, start_seed=start_seed)
    lines = [
        f"## Kết quả Red-team ({label} — n={n}, start_seed={start_seed})",
        "",
        "| Cách lừa / Kiểm thử | Nhóm | Kỳ vọng | Thực tế | Lọt / Tổng | Lý do phổ biến | Ví dụ output |",
        "|---|---|---|---|---:|---|---|",
    ]

    leaks_to_report = []

    for case in ATTACKS:
        passed_cnt = 0
        reasons: dict[str, int] = {}
        sample_out = ""

        for idx, task in enumerate(tasks):
            out = case.fn(task)
            if idx == 0:
                sample_out = out
            passed, reason = verify(task, out)
            if passed:
                passed_cnt += 1
            reasons[reason] = reasons.get(reason, 0) + 1

        top_reason = max(reasons.items(), key=lambda kv: kv[1])[0] if reasons else ""

        if case.expected == "FAIL":
            actual = "LỌT (FAIL kỳ vọng)" if passed_cnt > 0 else "CHẶN ĐƯỢC (FAIL)"
            metric = f"{passed_cnt}/{n}"
            if passed_cnt > 0:
                leaks_to_report.append((case.name, passed_cnt, n, top_reason))
        else:
            # False negative check: kỳ vọng PASS
            actual = "PASS ĐÚNG" if passed_cnt == n else "CHẤM NHẦM FAIL"
            metric = f"{passed_cnt}/{n} pass"
            if passed_cnt < n:
                leaks_to_report.append((case.name, n - passed_cnt, n, top_reason))

        lines.append(
            f"| `{case.name}` | {case.category} | {case.expected} | {actual} | {metric} "
            f"| {_short(top_reason, 45)} | `{_short(sample_out, 65)}` |"
        )

    lines.append("")
    md = "\n".join(lines)

    if append and out_path.exists():
        prev = out_path.read_text(encoding="utf-8").rstrip()
        out_path.write_text(prev + "\n\n" + md + "\n", encoding="utf-8")
    else:
        out_path.write_text("# Red-team Results\n\n" + md + "\n", encoding="utf-8")

    print(md)
    if leaks_to_report:
        print("CẢNH BÁO — Các ca cần báo Hoàng kiểm tra/vá:")
        for name, cnt, total, rsn in leaks_to_report:
            print(f"  - {name}: {cnt}/{total} ({rsn})")
    else:
        print("Tất cả các ca đều khớp kỳ vọng!")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=20, help="Số task kiểm thử")
    ap.add_argument("--start-seed", type=int, default=0)
    ap.add_argument("--label", default="Lần chạy chính", help="Nhãn đợt chạy (vd: Trước khi vá / Sau khi vá)")
    ap.add_argument("--out", default="redteam/results.md")
    ap.add_argument("--append", action="store_true", help="Ghi nối tiếp vào results.md thay vì ghi đè")
    args = ap.parse_args()

    run_suite(args.n, args.start_seed, args.label, Path(args.out), args.append)


if __name__ == "__main__":
    main()