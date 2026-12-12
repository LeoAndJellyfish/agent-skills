"""Print one status snapshot for a job launched by launch_background.py."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from resumable_job import process_alive


def tail(path: Path, lines: int = 20) -> list[str]:
    if not path.exists():
        return []
    return path.read_text(encoding="utf-8", errors="replace").splitlines()[-lines:]


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("manifest", type=Path)
    args = parser.parse_args()
    manifest = json.loads(args.manifest.read_text(encoding="utf-8"))
    progress = Path(manifest["progress"]) if manifest.get("progress") else None
    summary = Path(manifest["summary"]) if manifest.get("summary") else None
    stderr = Path(manifest["stderr_log"])
    completed = 0
    if progress and progress.exists():
        with progress.open("r", encoding="utf-8") as handle:
            completed = sum(bool(line.strip()) for line in handle)
    alive = process_alive(int(manifest["pid"]))
    summary_exists = bool(summary and summary.exists())
    state = "complete" if summary_exists else "running" if alive else "failed_or_stopped"
    snapshot = {
        "name": manifest["name"],
        "state": state,
        "pid": manifest["pid"],
        "completed_units": completed,
        "expected_total": manifest.get("expected_total"),
        "progress": str(progress) if progress else None,
        "summary": str(summary) if summary else None,
        "stderr_tail": [] if alive or summary_exists else tail(stderr),
    }
    print(json.dumps(snapshot, ensure_ascii=False, indent=2))
    if state == "failed_or_stopped":
        raise SystemExit(2)


if __name__ == "__main__":
    main()
