# Phase 3B.2 — CI reliability (Workstream K)

**Status: proposal only. No workflow trigger, required check or cancellation has been changed.** Any change that could skip, cancel or weaken a check needs explicit user approval.

## Observed on 16 December 2026 (GitHub REST API)

- Each push to PR #98 starts about six workflows. The path filters on `pull_request` are evaluated against the **cumulative PR diff**, not the latest commit. Because this PR already changes workflow, tool and test files, even a documentation-only push matches every filter.
- At 22:31 UTC the repository had 32 queued runs: 19 *event evidence*, 10 *isolated integration*, and one each of astronomical verification, D9 roots and research integrity. Another 12 were in progress. Most were for superseded heads (95bd210, f875547, fd03b2d, 10d963a, ba7de7e). The newest head (85167ba) waits behind them.
- The expensive workflows (event evidence, integration) declare no `concurrency` group, so older pending runs are never superseded.
- Reading branch protection returns `403 Resource not accessible by integration`. The required checks are therefore unknown.

## Consequences

- Evidence for the current head arrives hours late, or not at all, while runners work through stale heads.
- Because required checks are unknown, any automatic skip or cancellation risks hiding a required result.

## Proposed changes, in order of safety (none applied)

1. **Batch pushes** (applied as practice, no config change). Commit documentation and STATUS together with substantive work. Avoid status-only pushes.
2. **Manual dispatch for generation-heavy workflows.** Event evidence and integration would keep `workflow_dispatch` and run for the final head and on reviewer request. Regression and research-integrity stay on every push. This needs a decision on required checks.
3. **Concurrency per workflow and ref**, with `cancel-in-progress: false`: `group: ${{ github.workflow }}-${{ github.ref }}`. GitHub then keeps one running and one pending run per group; the oldest pending run is replaced by a newer one. This is a cancellation of superseded *pending* runs, so it needs approval.
4. **Fail-open fingerprint gate** (from B2-EVIDENCE-05). Skip regeneration only when two things are verified: the diff since the last successful run touches coordination or docs files only, and the scientific input fingerprint is identical. Unknown diff, missing prior evidence or manual dispatch always runs the full job. Check names stay the same, and the final head always gets a full run.

## Decisions needed from the user or reviewer

- Which checks are required on `main` (an admin can read branch protection).
- Whether option 2, 3 or 4 may be enabled for PR #98.

## Closure update — 18 Dec 2026
`GET /repos/.../branches/main` returns `protected: false`, `required_status_checks.enforcement_level: off`; `GET /rulesets` and `/rules/branches/main` return `[]`. **No check is required on main**, and no workflow runs on pushes to main. The generation-heavy workflows trigger only when their own workflow file changes, or on dispatch, so ordinary PRs do not start them. No workflow, trigger or check was changed. The settings for the owner are in [Phase 3B.2 closure audit](Phase3B2_Closure.md) §8.
