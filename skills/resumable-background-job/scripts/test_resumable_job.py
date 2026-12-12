import json
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path

from resumable_job import JsonlCheckpoint, atomic_write_json, retry_call, run_fingerprint


class ResumableJobTests(unittest.TestCase):
    def test_checkpoint_round_trip_and_duplicate_rejection(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "progress.jsonl"
            checkpoint = JsonlCheckpoint(path)
            checkpoint.append({"unit_id": "1", "status": "ok"})
            self.assertEqual(JsonlCheckpoint(path).records["1"]["status"], "ok")
            with self.assertRaises(ValueError):
                checkpoint.append({"unit_id": "1", "status": "ok"})

    def test_fingerprint_changes_with_input(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "input.txt"
            path.write_text("a", encoding="utf-8")
            first = run_fingerprint(input_files=[path], config={"x": 1})["sha256"]
            path.write_text("b", encoding="utf-8")
            second = run_fingerprint(input_files=[path], config={"x": 1})["sha256"]
            self.assertNotEqual(first, second)

    def test_atomic_json_and_retry(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "summary.json"
            atomic_write_json(path, {"done": True})
            self.assertIn('"done": true', path.read_text(encoding="utf-8"))
        attempts = []

        def operation():
            attempts.append(1)
            if len(attempts) < 3:
                raise TimeoutError("temporary")
            return "ok"

        self.assertEqual(retry_call(operation, attempts=3, base_delay=0), "ok")
        self.assertEqual(len(attempts), 3)

    def test_detached_launcher_and_status_snapshot(self):
        scripts = Path(__file__).resolve().parent
        with tempfile.TemporaryDirectory() as folder_name:
            folder = Path(folder_name)
            progress = folder / "progress.jsonl"
            summary = folder / "summary.json"
            worker = """
import json, pathlib, sys, time
folder = pathlib.Path(sys.argv[1])
progress = folder / 'progress.jsonl'
for i in range(2):
    with progress.open('a', encoding='utf-8') as handle:
        handle.write(json.dumps({'unit_id': str(i), 'status': 'ok'}) + '\\n')
        handle.flush()
    time.sleep(0.2)
(folder / 'summary.json').write_text(json.dumps({'done': True}), encoding='utf-8')
"""
            launch = subprocess.run(
                [
                    sys.executable,
                    str(scripts / "launch_background.py"),
                    "--run-dir",
                    str(folder),
                    "--name",
                    "test-job",
                    "--progress",
                    str(progress),
                    "--summary",
                    str(summary),
                    "--expected-total",
                    "2",
                    "--startup-wait",
                    "0.1",
                    "--",
                    sys.executable,
                    "-c",
                    worker,
                    str(folder),
                ],
                check=True,
                capture_output=True,
                text=True,
            )
            launch_snapshot = json.loads(launch.stdout)
            self.assertEqual(launch_snapshot["expected_total"], 2)
            deadline = time.time() + 10
            while not summary.exists() and time.time() < deadline:
                time.sleep(0.1)
            self.assertTrue(summary.exists())
            self.assertEqual(len(progress.read_text(encoding="utf-8").splitlines()), 2)
            status = subprocess.run(
                [
                    sys.executable,
                    str(scripts / "check_background.py"),
                    str(folder / "test-job.launch.json"),
                ],
                check=True,
                capture_output=True,
                text=True,
            )
            self.assertEqual(json.loads(status.stdout)["state"], "complete")


if __name__ == "__main__":
    unittest.main()
