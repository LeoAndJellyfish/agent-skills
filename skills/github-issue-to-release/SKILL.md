---
name: github-issue-to-release
description: Run an evidence-based GitHub delivery workflow from issue intake through implementation, local verification, commit or pull request, GitHub Actions monitoring and repair, version tag and release publication, release-asset verification, and issue closure. Use when the user asks to create or update a GitHub issue, implement tracked work, submit or push changes, fix or monitor CI, publish a version, verify a release, close an issue, or execute an end-to-end issue-to-release collaboration loop.
---

# GitHub Issue to Release

## Overview

Deliver GitHub work as a verified collaboration loop. Discover each repository's own contribution, versioning, CI, branch, and release conventions instead of assuming a fixed stack.

## Set the authorized endpoint

Infer the endpoint from the user's verbs and stop there:

- **Inspect, diagnose, review, or report:** remain read-only locally and remotely.
- **Create or update an issue:** mutate issue tracking only; do not infer code changes.
- **Implement or fix:** edit and verify locally; do not infer commit, push, PR, tag, release, or closure.
- **Submit, commit, push, or open a PR:** perform the requested repository delivery, but do not infer a release.
- **Publish or release:** authorize the necessary version commit, push, tag, release monitoring, and verification.
- **Complete an issue-to-release loop:** execute every applicable phase and close the issue only after the requested endpoint is verified.

Treat project-board changes, reviewer assignment, workflow reruns, tag deletion, force-pushes, and release replacement as separate mutations. Perform them only when explicitly requested or when they are an established, non-destructive part of the authorized repository workflow. Never expose tokens, secrets, or private log values.

## Define completion before acting

Establish a compact delivery contract:

1. Locate the repository root, remotes, default branch, current branch, worktree state, and repository instructions.
2. Identify the issue or requested outcome, acceptance criteria, target version if any, and requested endpoint.
3. Read relevant `AGENTS.md`, contribution guidance, issue templates, release documentation, package manifests, and `.github/workflows` files.
4. Infer required local checks, branch or PR policy, tag convention, release workflow trigger, and expected asset matrix from repository evidence.
5. State only assumptions that could affect scope, external mutations, compatibility, or completion.

Do not call work complete merely because code was written, a commit was pushed, a tag exists, or a workflow started. Completion means the requested endpoint and its acceptance evidence both exist.

Preserve unrelated user changes. If the worktree is dirty, inspect the overlap and stage only task-owned paths. Stop and ask when safe isolation is impossible.

## Execute the workflow

### 1. Create or normalize the issue

When issue tracking is authorized:

- Search open and recently closed issues for a duplicate.
- Reuse repository templates and labels where available.
- Record the observed problem or requested capability, scope, exclusions, acceptance criteria, verification plan, and release target.
- Add the issue to an existing GitHub Project only when requested or required by documented repository policy. Update status fields as work advances; do not create a new Project implicitly.
- Capture the issue number and canonical URL for later evidence.

Read [references/templates.md](references/templates.md) when drafting an issue, progress update, closure comment, or final report.

### 2. Plan and implement

- Make a short plan for multi-step work and keep one step active at a time when a planning tool is available.
- Reproduce defects or establish a failing test when practical.
- Implement the smallest coherent change that satisfies the issue.
- Add or update tests and user-facing documentation in proportion to the change.
- Keep generated files, lockfiles, version files, schemas, and platform-specific code synchronized when the repository requires them.
- Recheck the diff for accidental formatting churn, generated artifacts, credentials, debug output, and unrelated changes.

### 3. Pass the local gate

Run the repository's documented or CI-equivalent checks. Prefer the exact commands used by GitHub Actions when they are reproducible locally. Cover applicable formatting, linting, type checks, unit and integration tests, builds, package validation, and platform-specific checks.

Record commands and results. If a required check cannot run locally, explain why and identify the remote check that will cover it. Do not silently downgrade a required gate.

### 4. Submit the change

When commit, push, or PR delivery is authorized:

1. Review `git status`, the scoped diff, and staged diff.
2. Stage exact task-owned paths.
3. Use the repository's commit convention and reference the issue when appropriate.
4. Follow documented branch protection and PR policy. If no policy exists, follow the user's requested delivery path and the host environment's branch rules.
5. Push without force unless force-push was explicitly authorized and its target was verified.
6. Record the exact commit SHA and remote branch or PR URL.

If the remote has advanced, fetch and inspect before integrating. Never discard user changes or rewrite shared history to make a push succeed.

### 5. Observe and repair CI

- Find workflow runs for the exact commit SHA or PR, not merely the newest run in the repository.
- Wait for all required checks and platform jobs to reach a terminal state.
- On failure, inspect the failing job, step, and relevant log excerpt before changing code.
- Classify the cause as deterministic code/configuration failure, environment or platform failure, infrastructure/transient failure, cancellation, or permission/secrets failure.
- Fix deterministic failures, rerun the local gate, submit the fix, and monitor the new SHA.
- Rerun an unchanged job only when evidence indicates a transient failure. Do not use repeated reruns to conceal a deterministic defect.
- Treat skipped or cancelled required jobs as unresolved unless repository policy explicitly permits them.

Keep the user informed during long waits. Report meaningful state changes, not repetitive polling output.

### 6. Prepare and publish a release

When release publication is authorized:

1. Update every repository-defined version source and release note location consistently.
2. Run version-coherence checks and the full local gate.
3. Submit the release commit and require the ordinary branch or PR CI to pass for its exact SHA.
4. Confirm that the intended tag and release do not already point elsewhere. Match the repository's tag convention; if none exists, prefer an annotated tag.
5. Create the tag on the verified release commit and push only that intended tag.
6. Monitor the release workflow triggered by that tag or create the release through the repository's documented mechanism.
7. Verify the release target, tag, commit SHA, draft/prerelease state, notes, and all expected assets.

Infer the expected asset matrix from the workflow and previous successful releases. Check every required OS, architecture, installer/archive, checksum, signature, update manifest, and metadata file. Validate that downloadable asset endpoints work; an API record alone is insufficient.

Never move or recreate a published tag silently. If a published release is wrong, stop and propose the repository's corrective-release process, normally a new patch version.

### 7. Close the loop

Close the issue only after its acceptance criteria and the authorized endpoint are verified. Before closure:

- Update checklist items or Project status when applicable.
- Post a concise evidence comment linking the commit or PR, successful CI run, release, assets, and test results.
- Note any deliberate exclusions or follow-up work.

If release assets are incomplete, a required platform failed, or the release points to the wrong commit, leave the issue open and report the exact blocker.

## Route tools deliberately

- Use local Git for repository and worktree evidence.
- Prefer a configured GitHub connector or official GitHub API/CLI for issues, Projects, pull requests, Actions, releases, and remote metadata.
- Use repository files as the source of truth for commands and release expectations; use previous releases only as corroborating evidence.
- If multiple authenticated GitHub mechanisms exist, prefer the one that can both mutate and return canonical URLs and IDs reliably.
- Do not require a particular plugin or hard-code tool names. Discover available capabilities and use the safest supported route.

## Handle blocking states

Stop the affected mutation and preserve evidence when:

- authentication or repository permissions are insufficient;
- the destination branch, issue, project, tag, or release is ambiguous;
- an existing tag or release targets a different commit;
- required CI or release jobs remain failed, cancelled, or missing;
- expected assets, checksums, signatures, or update metadata are absent;
- continuing would overwrite unrelated work or broaden scope materially.

Do not convert these states into a success report. Continue safe read-only diagnosis where useful, then request only the authority or information actually needed.

## Report evidence

Lead with the outcome. Include only applicable evidence:

- issue or Project item URL and final state;
- branch, PR URL, commit SHA, and tag;
- local validation commands and outcomes;
- required CI and release workflow URLs and conclusions;
- release URL, target commit, and verified asset matrix;
- unresolved risks, exclusions, or follow-up work.

Use the host application's Git status, commit, push, branch, or PR directives only after those operations actually succeed.
