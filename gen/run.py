"""Run an LLM over SQL tasks, verify outputs, and log every attempt to JSONL.

Usage:
    python -m gen.run --n 30 --k 4 --start-seed 0 --model qwen2.5-coder:1.5b --out data/runs.jsonl
"""

from __future__ import annotations

import argparse
import json
import os
import socket
import sys
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from env import sql_env as _env_mod

ENV_SOURCE = "env.sql_env"


DEFAULT_URLS: dict[str, str] = {
    "ollama": "http://localhost:11434",
    "groq": "https://api.groq.com/openai/v1",
    "openrouter": "https://openrouter.ai/api/v1",
    "openai": "https://api.openai.com/v1",
    "gemini": "https://generativelanguage.googleapis.com/v1beta",
}

API_KEY_ENV_VARS: dict[str, str] = {
    "groq": "GROQ_API_KEY",
    "openrouter": "OPENROUTER_API_KEY",
    "openai": "OPENAI_API_KEY",
    "gemini": "GEMINI_API_KEY",
}


def load_dotenv(path: Path = Path(".env")) -> None:
    """Load simple KEY=VALUE pairs from .env if present (without overriding env)."""
    if not path.is_file():
        return
    for raw_line in path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.strip()
        value = value.strip().strip('"').strip("'")
        if key and key not in os.environ:
            os.environ[key] = value


def build_prompt(task: dict[str, Any]) -> str:
    """Build Vietnamese SQL generation prompt from task schema and question."""
    return (
        "Bạn là trợ lý viết câu lệnh SQL cho SQLite.\n"
        "Schema cơ sở dữ liệu:\n"
        f"{task['schema_sql']}\n\n"
        f"Câu hỏi: {task['question']}\n\n"
        "Yêu cầu: chỉ trả về một câu SQL SELECT hợp lệ cho SQLite, không giải thích thêm."
    )


def _http_post_json(
    url: str,
    payload: dict[str, Any],
    headers: dict[str, str],
    timeout: float,
) -> dict[str, Any]:
    data = json.dumps(payload).encode("utf-8")
    # Cloudflare (Groq, ...) chặn User-Agent mặc định "Python-urllib" với lỗi 403/1010.
    headers = {"User-Agent": "synthetic-dataset-lab/1.0", **headers}
    # 429 (rate limit) / 5xx là lỗi hạ tầng, không phải lỗi của model: chờ rồi thử lại
    # để không ghi nhầm thành FAIL trong dataset.
    max_retries = 6
    for attempt in range(max_retries + 1):
        req = urllib.request.Request(url, data=data, headers=headers, method="POST")
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                body = resp.read().decode("utf-8", errors="replace")
            return json.loads(body)
        except urllib.error.HTTPError as exc:
            if attempt == max_retries or not (exc.code == 429 or exc.code >= 500):
                raise
            retry_after = exc.headers.get("retry-after") if exc.headers else None
            try:
                wait = float(retry_after) if retry_after else 0.0
            except ValueError:
                wait = 0.0
            wait = max(wait, min(60.0, 2.0 * (2**attempt)))
            print(f"  [retry] HTTP {exc.code}, chờ {wait:.0f}s (lần {attempt + 1}/{max_retries})", flush=True)
            time.sleep(wait)
    raise RuntimeError("unreachable")


def call_model(
    *,
    provider: str,
    model: str,
    prompt: str,
    temperature: float,
    base_url: str,
    timeout: float,
) -> tuple[str, str | None]:
    """Call the configured LLM backend.

    Returns:
        (output_text, error_reason). When error_reason is None, call succeeded.
    """
    try:
        if provider == "ollama":
            url = f"{base_url.rstrip('/')}/api/generate"
            payload = {
                "model": model,
                "prompt": prompt,
                "stream": False,
                "options": {"temperature": temperature},
            }
            resp = _http_post_json(
                url,
                payload,
                headers={"Content-Type": "application/json"},
                timeout=timeout,
            )
            return str(resp.get("response", "")), None

        if provider in {"groq", "openrouter", "openai"}:
            env_var = API_KEY_ENV_VARS[provider]
            api_key = os.environ.get(env_var, "").strip()
            if not api_key:
                return "", f"api_error: missing {env_var}"
            url = f"{base_url.rstrip('/')}/chat/completions"
            payload = {
                "model": model,
                "temperature": temperature,
                "messages": [
                    {
                        "role": "system",
                        "content": "Chỉ trả về một câu SQL SELECT hợp lệ cho SQLite, không giải thích thêm.",
                    },
                    {"role": "user", "content": prompt},
                ],
            }
            resp = _http_post_json(
                url,
                payload,
                headers={
                    "Content-Type": "application/json",
                    "Authorization": f"Bearer {api_key}",
                },
                timeout=timeout,
            )
            choices = resp.get("choices") or []
            if not choices:
                return "", "api_error: empty_choices"
            content = choices[0].get("message", {}).get("content", "")
            return str(content or ""), None

        if provider == "gemini":
            api_key = os.environ.get("GEMINI_API_KEY", "").strip()
            if not api_key:
                return "", "api_error: missing GEMINI_API_KEY"
            url = f"{base_url.rstrip('/')}/models/{model}:generateContent?key={api_key}"
            payload = {
                "contents": [{"parts": [{"text": prompt}]}],
                "generationConfig": {"temperature": temperature},
            }
            resp = _http_post_json(
                url,
                payload,
                headers={"Content-Type": "application/json"},
                timeout=timeout,
            )
            candidates = resp.get("candidates") or []
            if not candidates:
                return "", "api_error: empty_candidates"
            parts = candidates[0].get("content", {}).get("parts") or []
            text = "".join(str(p.get("text", "")) for p in parts)
            return text, None

        return "", f"api_error: unsupported_provider:{provider}"

    except (TimeoutError, socket.timeout):
        return "", "timeout"
    except urllib.error.HTTPError as exc:
        detail = ""
        try:
            detail = exc.read().decode("utf-8", errors="replace").strip()[:200]
        except Exception:
            detail = str(exc.reason)
        return "", f"http_error_{exc.code}: {detail}"
    except urllib.error.URLError as exc:
        if isinstance(exc.reason, (TimeoutError, socket.timeout)):
            return "", "timeout"
        return "", f"connection_error: {exc.reason}"
    except Exception as exc:
        return "", f"runtime_error: {type(exc).__name__}: {exc}"


def check_reference_solutions(tasks: list[dict[str, Any]]) -> list[tuple[str, str]]:
    """Verify each task's ref_sql against verify(). Returns list of failing (task_id, reason)."""
    failures: list[tuple[str, str]] = []
    for task in tasks:
        passed, reason = _env_mod.verify(task, task["ref_sql"])
        if not passed:
            failures.append((str(task["task_id"]), str(reason)))
    return failures


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Generate SQL outputs for n tasks x k runs and verify them."
    )
    parser.add_argument("--n", type=int, default=30, help="Number of tasks (default: 30)")
    parser.add_argument("--k", type=int, default=4, help="Runs per task (default: 4)")
    parser.add_argument("--start-seed", type=int, default=0, help="Starting seed (default: 0)")
    parser.add_argument(
        "--model",
        type=str,
        default="qwen2.5-coder:1.5b",
        help="Model name (e.g. qwen2.5:1.5b, qwen2.5:3b, qwen2.5-coder:1.5b)",
    )
    parser.add_argument(
        "--out",
        type=str,
        default="data/runs.jsonl",
        help="Output JSONL path (default: data/runs.jsonl)",
    )
    parser.add_argument(
        "--config-out",
        type=str,
        default=None,
        help="Output run config JSON path (default: <out_dir>/run_config.json)",
    )
    parser.add_argument(
        "--temperature",
        type=float,
        default=0.7,
        help="Sampling temperature (default: 0.7)",
    )
    parser.add_argument(
        "--provider",
        type=str,
        choices=["ollama", "groq", "openrouter", "openai", "gemini"],
        default="ollama",
        help="Model backend provider (default: ollama)",
    )
    parser.add_argument(
        "--base-url",
        type=str,
        default=None,
        help="Override provider base URL",
    )
    parser.add_argument(
        "--timeout",
        type=float,
        default=60.0,
        help="Per-request timeout in seconds (default: 60)",
    )
    parser.add_argument(
        "--sleep",
        type=float,
        default=0.0,
        help="Optional sleep in seconds between requests (useful for free API rate limits)",
    )
    parser.add_argument(
        "--check-ref",
        action="store_true",
        help="Only verify ref_sql on all generated tasks without calling the model",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    load_dotenv()
    args = parse_args(argv)
    base_url = args.base_url or DEFAULT_URLS[args.provider]

    print(f"[gen.run] env={ENV_SOURCE} n={args.n} k={args.k} start_seed={args.start_seed}")

    tasks = _env_mod.make_tasks(args.n, start_seed=args.start_seed)

    if args.check_ref:
        failures = check_reference_solutions(tasks)
        print(f"[gen.run] ref_sql check: {len(tasks) - len(failures)}/{len(tasks)} PASSED")
        for task_id, reason in failures:
            print(f"  REF_FAIL {task_id}: {reason}")
        return 0 if not failures else 1

    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    config_path = Path(args.config_out) if args.config_out else out_path.parent / "run_config.json"
    config_path.parent.mkdir(parents=True, exist_ok=True)

    started_at = datetime.now(timezone.utc).astimezone().isoformat()
    t0 = time.perf_counter()

    total_runs = 0
    passed_runs = 0
    task_pass_counts: dict[str, int] = {}
    task_map: dict[str, dict[str, Any]] = {}

    with out_path.open("w", encoding="utf-8") as fout:
        for task in tasks:
            task_id = str(task["task_id"])
            task_map[task_id] = task
            task_pass_counts[task_id] = 0
            prompt = build_prompt(task)

            for run_idx in range(args.k):
                output, err_reason = call_model(
                    provider=args.provider,
                    model=args.model,
                    prompt=prompt,
                    temperature=args.temperature,
                    base_url=base_url,
                    timeout=args.timeout,
                )

                if err_reason is not None:
                    passed = False
                    reason = err_reason
                else:
                    try:
                        passed, reason = _env_mod.verify(task, output)
                        passed = bool(passed)
                        reason = str(reason)
                    except Exception as exc:
                        passed = False
                        reason = f"verifier_error: {type(exc).__name__}: {exc}"

                record = {
                    "task_id": task_id,
                    "seed": task["seed"],
                    "level": task["level"],
                    "question": task["question"],
                    "model": args.model,
                    "run_idx": run_idx,
                    "output": output,
                    "passed": passed,
                    "reason": reason,
                }
                fout.write(json.dumps(record, ensure_ascii=False) + "\n")
                fout.flush()

                total_runs += 1
                if passed:
                    passed_runs += 1
                    task_pass_counts[task_id] += 1

                status = "PASS" if passed else "FAIL"
                print(
                    f"[{total_runs:3d}/{args.n * args.k}] {task_id} (level={task['level']}) "
                    f"run={run_idx} -> {status} ({reason})"
                )

                if args.sleep > 0:
                    time.sleep(args.sleep)

    elapsed = round(time.perf_counter() - t0, 2)
    finished_at = datetime.now(timezone.utc).astimezone().isoformat()

    config = {
        "model": args.model,
        "provider": args.provider,
        "base_url": base_url,
        "temperature": args.temperature,
        "timeout": args.timeout,
        "n": args.n,
        "k": args.k,
        "start_seed": args.start_seed,
        "out": str(out_path).replace("\\", "/"),
        "env_source": ENV_SOURCE,
        "started_at": started_at,
        "finished_at": finished_at,
        "elapsed_seconds": elapsed,
        "total_runs": total_runs,
        "command": "python -m gen.run " + " ".join(sys.argv[1:]),
    }
    config_path.write_text(json.dumps(config, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    pass_rate = (passed_runs / total_runs) if total_runs else 0.0
    print(
        f"\n[gen.run] Done in {elapsed:.2f}s: {passed_runs}/{total_runs} PASS "
        f"(p={pass_rate:.3f}). Saved {out_path} and {config_path}."
    )

    all_fail_ids = [tid for tid, cnt in task_pass_counts.items() if cnt == 0]
    if all_fail_ids:
        print(f"[gen.run] Checking ref_sql for {len(all_fail_ids)} all-FAIL task(s):")
        for tid in all_fail_ids:
            ref_ok, ref_reason = _env_mod.verify(task_map[tid], task_map[tid]["ref_sql"])
            print(f"  - {tid}: ref_sql -> {'PASS' if ref_ok else 'FAIL'} ({ref_reason})")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
