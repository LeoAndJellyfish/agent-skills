"""Reusable primitives for checkpointed, resumable local batch jobs."""

from __future__ import annotations

import hashlib
import json
import os
import random
import tempfile
import time
from pathlib import Path
from typing import Any, Callable, Iterable, TypeVar


T = TypeVar("T")


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def run_fingerprint(
    *,
    input_files: Iterable[Path] = (),
    code_files: Iterable[Path] = (),
    config: dict[str, Any] | None = None,
) -> dict[str, Any]:
    payload = {
        "inputs": {str(path.resolve()): sha256_file(path) for path in input_files},
        "code": {str(path.resolve()): sha256_file(path) for path in code_files},
        "config": config or {},
    }
    canonical = json.dumps(payload, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return {
        "sha256": hashlib.sha256(canonical.encode("utf-8")).hexdigest(),
        "payload": payload,
    }


def atomic_write_json(path: Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    descriptor, temporary_name = tempfile.mkstemp(
        prefix=path.name + ".",
        suffix=".tmp",
        dir=path.parent,
    )
    temporary = Path(temporary_name)
    try:
        with os.fdopen(descriptor, "w", encoding="utf-8", newline="\n") as handle:
            json.dump(value, handle, ensure_ascii=False, indent=2)
            handle.write("\n")
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temporary, path)
    finally:
        if temporary.exists():
            temporary.unlink()


class JsonlCheckpoint:
    def __init__(self, path: Path, *, key_field: str = "unit_id") -> None:
        self.path = path
        self.key_field = key_field
        self._records = self.load()

    def load(self) -> dict[str, dict[str, Any]]:
        if not self.path.exists():
            return {}
        records: dict[str, dict[str, Any]] = {}
        with self.path.open("r", encoding="utf-8") as handle:
            for line_number, line in enumerate(handle, start=1):
                if not line.strip():
                    continue
                try:
                    record = json.loads(line)
                except json.JSONDecodeError as exc:
                    raise ValueError(
                        f"invalid checkpoint JSON at line {line_number}: {exc.msg}"
                    ) from exc
                key = record.get(self.key_field)
                if not isinstance(key, str) or not key:
                    raise ValueError(f"checkpoint line {line_number} has no stable key")
                if key in records:
                    raise ValueError(f"duplicate checkpoint key: {key}")
                records[key] = record
        return records

    @property
    def records(self) -> dict[str, dict[str, Any]]:
        return dict(self._records)

    def append(self, record: dict[str, Any]) -> None:
        key = record.get(self.key_field)
        if not isinstance(key, str) or not key:
            raise ValueError(f"record must contain non-empty {self.key_field}")
        if key in self._records:
            raise ValueError(f"checkpoint key already exists: {key}")
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self.path.open("a", encoding="utf-8", newline="\n") as handle:
            handle.write(json.dumps(record, ensure_ascii=False, separators=(",", ":")) + "\n")
            handle.flush()
            os.fsync(handle.fileno())
        self._records[key] = record


def retry_call(
    operation: Callable[[], T],
    *,
    attempts: int = 3,
    retry_on: tuple[type[BaseException], ...] = (TimeoutError, ConnectionError, OSError),
    base_delay: float = 1.0,
    max_delay: float = 30.0,
    jitter: float = 0.1,
    on_retry: Callable[[BaseException, int, float], None] | None = None,
) -> T:
    if attempts < 1:
        raise ValueError("attempts must be at least 1")
    for attempt in range(1, attempts + 1):
        try:
            return operation()
        except retry_on as exc:
            if attempt == attempts:
                raise
            delay = min(max_delay, base_delay * (2 ** (attempt - 1)))
            delay *= 1 + random.uniform(-jitter, jitter)
            delay = max(0.0, delay)
            if on_retry is not None:
                on_retry(exc, attempt, delay)
            time.sleep(delay)
    raise AssertionError("unreachable")


def process_alive(pid: int) -> bool:
    if pid <= 0:
        return False
    try:
        os.kill(pid, 0)
    except (OSError, ProcessLookupError, PermissionError):
        return False
    return True
