# Shared task queue — Phase 3B.2
Owner: Chat reviewer. Read latest STATUS, REVIEW, ACCEPTANCE and docs/Phase3B2.md.
## Active task B2-EVIDENCE-05 — Execute evidence and remove CI bottlenecks
1. Inspect existing D9 runs 49892956584 and 49896972156, historical capture 49886761304, integration 49883885032. Reuse existing artifacts. No new full generation. Verify actual D9 output, exact case identities, expected family counts, both boundaries, flags, hashes and unresolved cases. Check tolerance semantics: one-second bracket plus one-second external distance is not absolute one-second accuracy. Handle clipping and incomplete sampled coverage explicitly.
2. While queued, implement independent K-B2 Jan 14 2006 primitive verification and bounded original 500/7018 reconciliation tooling; run targeted tests locally if dependencies available or reuse existing bounded CI. Do not simply repeat status updates. Preserve independent method and actual backend.
3. Candidate historical capture: when available compare against artifact 17044725436 (baseline 161252, reported checksum in STATUS); publish durable ledgers, classify ambiguity conservatively, check comparator complexity and memory. No financial refit.
4. CI bottleneck: inspect branch protection/required-check policy and actual triggers. Propose concrete per-push gating retaining mandatory checks and explicit final/manual full runs. Avoid further duplicate full jobs; no cancellations or manual-only switch without authorization. Batch updates and record actual tested code SHA.
5. Performance: record 17.94/47.84s and 123.18/298.26s stage timings as preliminary (2.67x/2.42x). Profile comparable pinned revisions, identical inputs/environment, cold/warm caches, repeated measurements, resource usage; do not optimize until scientific equivalence established. Expand protected inventory to before prerequisites and all frozen archives/weights; distinguish merge checkout from exact head.
6. Update STATUS and research log once a substantive unit is complete or a specific actionable blocker exists. Continue independent work rather than wait for historical CI.
## Queue
Astronomy completion; ephemeris/cache determinism; ICS continuity; historical financial impact; full integration/frozen compatibility; Phase 3C protocol only; final evidence.
## Guardrails
PR 98 draft, no merge without explicit approval, no main changes, force push, production refit/optimization, frozen forecast/archive changes or Phase 3C outcome research. Work owns STATUS; Chat owns TASKS, REVIEW, ACCEPTANCE. Preserve concurrent changes.
