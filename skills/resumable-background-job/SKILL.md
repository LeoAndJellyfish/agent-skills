---
name: resumable-background-job
description: Prepare and launch long-running local batch jobs as detached, checkpointed, resumable processes, then return after a startup health check. Use for model inference, data processing, downloads, indexing, or conversions expected to outlast the agent turn; do not use for short or interactive commands.
---

# Resumable Background Job

Use this pattern when the user wants a long local task started without spending the conversation monitoring it continuously.

## Required outcome

The job keeps running after the turn ends, saves durable per-unit progress, can resume without repeating completed work, and produces a final machine-readable summary. A launch is not a completion claim.

## Workflow

1. Confirm the job is suitable: non-interactive, bounded, and naturally divisible into stable work units. Run short tasks normally.
2. Inspect the task script before launching. If it lacks any required invariant below, implement and test those features first. Read [references/reliability-contract.md](references/reliability-contract.md) for the concrete contract.
3. Verify the script with compilation or syntax checks, focused tests, and a small smoke run. Confirm that the smoke run advances the checkpoint and that a resume skips completed unit IDs.
4. Launch the verified command as a detached process. Prefer `scripts/launch_background.py` when its local-process model fits; otherwise implement equivalent behavior with the platform's native process tools.
5. Perform one bounded startup health check: process exists, logs are writable, and at least one checkpoint appears when the task duration permits. Do not remain in a polling loop unless the user explicitly requested monitoring.
6. End the turn with the PID, completed/total snapshot, progress path, log paths, expected output/summary paths, estimated duration, and exact resume command.
7. On a later status request, use `scripts/check_background.py` or an equivalent single snapshot. If the process is dead and no completion summary exists, inspect the saved error log, fix the cause, and resume from the existing checkpoint.

## Launch invariants

Do not background the job until all applicable items hold:

- Each unit has a stable unique ID.
- A JSONL or equivalent checkpoint is durably appended after each completed unit and flushed to disk.
- `--resume` loads completed IDs and skips them idempotently.
- The checkpoint records the model/tool version and a fingerprint of inputs plus behavior-changing configuration; resume refuses a mismatch.
- Transient failures use bounded retry with backoff. Deterministic per-unit failures are recorded explicitly or fail the run according to the user's accuracy requirements. Schema, fingerprint, and data-integrity failures fail fast.
- Standard output and standard error go to persistent logs.
- Final output is written atomically, followed by a machine-readable summary or done marker.
- Existing progress is never overwritten silently. A fresh run requires a new run directory or explicit user-authorized reset.

The included [scripts/resumable_job.py](scripts/resumable_job.py) provides checkpoint, fingerprint, atomic-JSON, retry, and process-health helpers. Reuse or adapt it instead of recreating these mechanics.

## Boundaries

- Background execution does not broaden authorization. Do not detach external writes, purchases, messages, deployments, or destructive operations unless the user already authorized them.
- Never place secrets or access tokens in launch manifests, command lines, or logs.
- Do not open holdout/test data merely because the job runs unattended.
- If reliable resume cannot be implemented for the task, say so and keep the task foregrounded or split it into safe bounded chunks.
