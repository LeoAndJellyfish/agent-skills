# GitHub delivery templates

Load only the sections needed for the current phase. Adapt labels and headings to the repository's templates and language.

## Issue body

```markdown
## Background

<Observed problem, user need, or requested capability>

## Scope

- <Included change>
- <Included platform or component>

## Out of scope

- <Explicit boundary>

## Acceptance criteria

- [ ] <Observable behavior>
- [ ] <Compatibility or regression requirement>
- [ ] <Required tests/builds pass>
- [ ] <Release asset or documentation requirement, if applicable>

## Verification

- <Local command or manual check>
- <Required GitHub Actions workflow or platform matrix>

## Delivery target

<Commit/PR only, milestone, or version tag>
```

For a defect, add minimal reproduction steps, expected behavior, actual behavior, environment, and relevant sanitized logs. For a feature, describe the user-visible outcome and compatibility boundary rather than prescribing an implementation prematurely.

## Progress comment

```markdown
Implementation is available at <commit-or-PR-link>.

- Local checks: <summary>
- GitHub Actions: <run-link-and-state>
- Remaining: <release, review, assets, or none>
```

Post progress comments only at meaningful milestones. Avoid turning the issue into a polling log.

## CI failure classification

| Class | Evidence | Action |
| --- | --- | --- |
| Code/configuration | Reproducible failure, compiler/test/lint error, invalid workflow input | Fix the cause, rerun locally, submit a new SHA |
| Platform/environment | OS-specific toolchain, path, permission, packaging, or SDK failure | Reproduce where possible, patch the platform path, verify the affected job |
| Transient infrastructure | Runner/image outage, network registry failure, service 5xx, exhausted ephemeral resource | Confirm external/transient evidence, rerun once, then investigate if repeated |
| Cancellation/supersession | Run cancelled manually or by concurrency rules | Verify the replacing run covers the same SHA and required matrix |
| Permission/secrets | Missing token scope, environment approval, unavailable signing secret | Stop mutation, report the exact permission or secret owner action required |

Never classify a failure as transient solely because it disappeared after a rerun.

## Release verification matrix

Build the rows from repository workflows, release documentation, and prior successful releases.

| Requirement | Expected | Observed | Evidence | Result |
| --- | --- | --- | --- | --- |
| Tag target | `<release SHA>` | `<observed SHA>` | `<tag/API link>` | Pass/Fail |
| Release state | Published, correct prerelease state | `<state>` | `<release link>` | Pass/Fail |
| Platform asset | `<OS/arch/package>` | `<asset name/size>` | `<download link>` | Pass/Fail |
| Integrity metadata | `<checksum/signature>` | `<asset>` | `<download link>` | Pass/Fail |
| Updater metadata | `<manifest/signature>` | `<asset or endpoint>` | `<link>` | Pass/Fail |
| Download test | Successful response and non-empty content | `<result>` | `<request evidence>` | Pass/Fail |

If the workflow matrix and historical release assets disagree, treat the current workflow plus explicit release requirements as authoritative and call out the discrepancy.

## Closure comment

```markdown
Completed and verified.

- Change: <commit-or-PR-link>
- CI: <successful-run-link>
- Release: <release-link, if requested>
- Assets: <verified platform/architecture summary, if requested>
- Validation: <concise local and remote checks>

Acceptance criteria are satisfied. <Any deliberate exclusions or follow-up issue links.>
```

Do not use this wording when any required check or asset is unresolved.

## Final handoff

```markdown
<Outcome-first sentence.>

- Issue: <URL and state>
- Delivery: <branch/PR/commit SHA>
- Verification: <local checks and required CI>
- Release: <tag, URL, target SHA, and asset result>
- Remaining: <none or explicit blocker/follow-up>
```
