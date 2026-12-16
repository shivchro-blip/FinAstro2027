# Shared task queue — Phase 3B.2
Owner: Chat reviewer. Read latest STATUS, REVIEW, ACCEPTANCE and docs/Phase3B2.md.
## Active task B2-EVIDENCE-04 — Validate independent roots and complete historical reconciliation
1. Inspect existing D9 run 49892956584 and artifact independent-d9-and-calendar-ledgers when available. Verify exact 11 expected case identities, actual flags, pinned hashes, source dataset hashes, each entry/exit and residual. Current scan is one-second sampled start-only; add explicit expected-case assertions, fail on missing/ambiguous roots, classify baseline/candidate against bracket not just right endpoint, verify complete intervals and clipping. Do not claim subsecond completeness. Add targeted tests for missing cases, multiple roots and false agreement.
2. Independently verify K-B2 Jan 14 2006 using primitive geometry and waxing condition, then original 500 observations/7018 probes. Continue bounded independent work while CI runs.
3. Existing integration 49877571768 both jobs succeeded: download both artifacts, inspect steps and protected hashes, record scoped integration PASS only after content review. 49883885032 candidate still running. Existing capture 49886761304 baseline historical succeeded, candidate running; download baseline now, verify manifest and count, compare when candidate available. Preserve durable ledgers and ambiguity. Do not regenerate completed datasets.
4. Redundant CI: cumulative PR path filters explain repeated expensive jobs. Inspect required-check policy and propose exact safe per-push diff gating with explicit manual dispatch and auditable skip reason; do not switch to manual-only or cancel active jobs without approval. Keep required checks and final exact-code evidence. Batch coordination updates.
5. Update STATUS and research log with exact code SHA, evidence URLs, actual outcomes and blockers. No waiting for routine approval for bounded scientific work.
## Queue
Astronomy completion; ephemeris/cache determinism; ICS continuity; historical financial impact; full integration/frozen compatibility; Phase 3C protocol only; final evidence.
## Guardrails
PR 98 draft, no merge without explicit approval, no main changes, force push, production refit/optimization, frozen forecast/archive changes or Phase 3C outcome research. Work owns STATUS; Chat owns TASKS, REVIEW, ACCEPTANCE. Preserve concurrent changes.
