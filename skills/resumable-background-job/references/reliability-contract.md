# Reliability contract

Read this reference when preparing or reviewing the task script. The exact option names may vary, but the behaviors must be observable.

## Per-unit checkpoint

Use a stable unit key such as `record_id`, file-relative path, or partition ID. Append one JSON object only after that unit reaches a terminal state. Include at least:

```json
{
  "unit_id": "stable-id",
  "status": "ok",
  "attempts": 1,
  "elapsed_seconds": 4.2,
  "result": {}
}
```

Open the JSONL file in append mode, write one line, flush, and call `fsync`. Reject duplicate unit IDs while loading. Do not treat a partially written final line as completed; repair it only through an explicit recovery path.

## Resume and fingerprint

On `--resume`:

1. Load and validate the checkpoint.
2. Verify that every checkpoint ID exists in the current input.
3. Recompute a run fingerprint over behavior-changing inputs, code/model versions, prompt/configuration, and parameters.
4. Refuse to resume if the fingerprint differs.
5. Skip completed IDs and preserve input order when assembling final output.

Do not use modification time alone as a fingerprint. Prefer SHA-256 for files and canonical JSON for configuration.

## Error policy

- Retry transient timeouts, connection resets, temporary file locks, or rate limits a small bounded number of times with exponential backoff and optional jitter.
- Do not retry invalid schemas, changed fingerprints, duplicate IDs, corrupted inputs, or violated invariants; stop immediately.
- For a deterministic per-unit error, either record `status="failed"` and continue or fail the whole run. Choose based on whether silently substituting a result would bias the user's outcome.
- Save the exception type and concise message without secrets.

## Finalization

Assemble final results only after all required units have terminal checkpoint records. Write the final artifact to a temporary sibling path, flush it, and atomically replace the intended output. Then write a summary/done JSON containing counts, failures, elapsed time, fingerprints, output hashes, and evaluation metrics when applicable.

## Startup and handoff

Before ending the agent turn, verify once that the detached PID exists and that logs can be read. If checkpoints are quick, verify that one or more lines appeared. Report:

- PID and start time;
- progress completed/expected;
- checkpoint, stdout, stderr, output, and summary paths;
- exact resume command;
- estimated duration;
- reminder that the job is running, not completed.

Continuous monitoring is a separate user request.
