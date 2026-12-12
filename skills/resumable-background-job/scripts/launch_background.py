"""Launch a verified command as a detached local process and write a manifest."""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import time
from datetime import datetime, timezone
from pathlib import Path

from resumable_job import atomic_write_json, process_alive


def count_progress(path: Path | None) -> int:
    if path is None or not path.exists():
        return 0
    with path.open("r", encoding="utf-8") as handle:
        return sum(bool(line.strip()) for line in handle)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--run-dir", type=Path, required=True)
    parser.add_argument("--name", required=True)
    parser.add_argument("--cwd", type=Path, default=Path.cwd())
    parser.add_argument("--progress", type=Path)
    parser.add_argument("--summary", type=Path)
    parser.add_argument("--expected-total", type=int)
    parser.add_argument("--startup-wait", type=float, default=3.0)
    parser.add_argument("command", nargs=argparse.REMAINDER)
    args = parser.parse_args()

    command = args.command[1:] if args.command[:1] == ["--"] else args.command
    if not command:
        raise SystemExit("a command is required after --")
    if args.expected_total is not None and args.expected_total < 1:
        raise SystemExit("--expected-total must be positive")

    run_dir = args.run_dir.resolve()
    run_dir.mkdir(parents=True, exist_ok=True)
    manifest_path = run_dir / f"{args.name}.launch.json"
    if manifest_path.exists():
        raise FileExistsError(f"launch manifest already exists: {manifest_path}")
    stdout_path = run_dir / f"{args.name}.stdout.log"
    stderr_path = run_dir / f"{args.name}.stderr.log"

    with stdout_path.open("ab", buffering=0) as stdout, stderr_path.open("ab", buffering=0) as stderr:
        kwargs = {
            "cwd": str(args.cwd.resolve()),
            "stdin": subprocess.DEVNULL,
            "stdout": stdout,
            "stderr": stderr,
            "close_fds": True,
        }
        if os.name == "nt":
            kwargs["creationflags"] = (
                subprocess.CREATE_NEW_PROCESS_GROUP
                | subprocess.DETACHED_PROCESS
                | subprocess.CREATE_NO_WINDOW
            )
        else:
            kwargs["start_new_session"] = True
        process = subprocess.Popen(command, **kwargs)

    manifest = {
        "name": args.name,
        "pid": process.pid,
        "started_at_utc": datetime.now(timezone.utc).isoformat(),
        "command": command,
        "cwd": str(args.cwd.resolve()),
        "run_dir": str(run_dir),
        "stdout_log": str(stdout_path),
        "stderr_log": str(stderr_path),
        "progress": str(args.progress.resolve()) if args.progress else None,
        "summary": str(args.summary.resolve()) if args.summary else None,
        "expected_total": args.expected_total,
    }
    atomic_write_json(manifest_path, manifest)
    time.sleep(max(0.0, args.startup_wait))

    summary_exists = bool(args.summary and args.summary.exists())
    alive = process_alive(process.pid)
    snapshot = {
        **manifest,
        "manifest": str(manifest_path),
        "alive_after_startup_wait": alive,
        "completed_units": count_progress(args.progress),
        "summary_exists": summary_exists,
    }
    print(json.dumps(snapshot, ensure_ascii=False, indent=2))
    if not alive and not summary_exists:
        raise SystemExit(2)


if __name__ == "__main__":
    main()
