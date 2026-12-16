# Phase 3B.2 — Astronomical integrity execution ledger

Status: **IN PROGRESS — DRAFT PR #98; do not merge**.

Foundation: main `78a23a361e2ccb4c1bce0ddf485d493115795a74`.
This document records implementation and actual verification, not an assurance that
Phase 3B.2 has been completed.

## Verified observations
- The pre-existing run 49790345553 passed 258 tests, skipped one conditional
  export test, and reported two ERFA warnings.
- On head `2f15fc54...`, run 49816052711 passed full regression.
  The initial Phase 3B.2 boundary workflow 49816053089 failed its
  `boundary-midpoints` job at startup: missing module import from the script path.
- A subsequent run 49817312626 succeeded: 500/500 original flagged midpoint
  observations matched their predicate direct evaluation and historical recorded
  values, across 73 rule IDs; the separate ephemeris/ICS subset passed 20 tests.
  The 500-case replay does NOT independently re-enumerate the original 7,018
  competing-transition probes or certify the 137 non-window/entry rules.
- Swiss Ephemeris `sepl_18.se1`, `semo_18.se1` and `seas_18.se1` have verified,
  pinned SHA-256 values; production initialization additionally checks the bytes
  against the downloader's shared manifest and rejects mismatches.
- Direct Swiss Ephemeris call inventory and catalogue traceability are generated
  into CI artifacts by `tools/phase3b2_static_audit.py`; no direct-call inventory
  should be mistaken for numerical cross-validation.

## Acceptance-gate record
| Gate | Classification | Reason |
|---|---|---|
| Repo branch and PR separation | VERIFIED PASS | PR #98 draft; main unchanged |
| Prior 500 flagged midpoints | VERIFIED PASS for recorded sample only | Run 49817312626 |
| All 7,018 original probes | NOT VERIFIED | Original generation needs independent replay |
| Full catalogue completeness | NOT VERIFIED | Additional root and non-catalogue checks outstanding |
| Ephemeris hash pinning | VERIFIED PASS for tested scope | Runs 49818347194 and 49818347198 |
| Historical 1792 natal backend | BLOCKED FOR SCIENTIFIC REVIEW | Before Swiss file range; preserve legacy positions |
| Cross-process deterministic cache compatibility | NOT VERIFIED | Requires cache-specific migration |
| Stable fast-trigger UID | IMPLEMENTED | Subscriber migration still needed |
| Historical multi-market financial replay | NOT STARTED | Do not substitute old results |
| Final 2027 frozen forecast equality | NOT VERIFIED | Must execute staging comparison |
| Phase 3C protocol | DRAFT | No Phase 3C financial test authorized |

## Safety
Do not refit Aurum or other production models, adjust predictive weights,
rewrite original forecasts, replace archived records, or merge the PR.
Record every new CI run and attach its precise head SHA.

## Additional implementation checkpoint

- Source and full 2000–2027 astronomy input digests are now verified
  before reusing the historical general-market event cache.
- An unversioned cache explicitly requires regeneration, rather than
  being silently reused. A staged regeneration has **not yet been executed**.
- Cache compatibility tests cover missing metadata, changed source inputs,
  corrupted cache bytes and unavailable astronomy inputs.
- The complete model/forecast cache lineage remains unverified.

## Checkpoint recovery — 2026-12-16

Implementation head: `376b5446db25ddc6bb994c55f8c951595fdb5ce2`.
Actual runner logs: 49818347194: 278 passed, 1 skipped, 2 warnings;
49818347198: 22 ephemeris/ICS tests passed, 500/500 recorded midpoint
probes resolved across 73 rule IDs. Static inventory: 745 catalogue entries,
678 mapped factories, 674 unregistered predicates, 71 direct Swiss calls.
Inventory is not independent validation. Both workflows succeeded.

Resume with independent primitive-boundary coverage and full original probe
reconciliation, remaining direct Swiss calls and historical natal backend,
then complete cache provenance/cold-warm replay, ICS migration verification,
isolated four-market historical impact, frozen forecast comparison, final
Phase 3C protocol and evidence package. No Phase 3C financial research or merge.
This checkpoint is documentation only; no calculations repeated.

## Workstream B — independent review checkpoint
- Existing 500-case replay uses the production predicate and snapshot; it is a detector concordance check, not independent astronomical validation.
- Equal endpoint primitive states can conceal reversible crossings. No completeness certification is justified.
- Commits a735c4370ed5058721e9705eaa30dae5e1126bae and e5175e0df0635d21fd8f62888c58c6cf25dcb8db honor opt-in final boundary resolution and add seven subsecond/reversed-bracket cases. New CI pending.
- Full 7,018 probe reconciliation, independent roots, K-B2 specific verification, new discrepancy ledger and catalogue-wide coverage remain outstanding.

## Workstream C checkpoint
- Cache schema v2, 1999 input coverage, atomic sidecars, deterministic JSON/gzip and market label history content validation implemented (dba0dfd, eb55ee7).
- Interrupted publication and recovery regression added (6bf9df3); bounded cache CI with JUnit artifact (6e8f0ce).
- Migration: regenerate derived caches lacking v2 sidecars in isolated staging; do not replace frozen archives. Actual backend/runtime flags, full dependency closure, metal label histories, astronomy/report caches and cross-process numerical replay remain unverified. Workstream incomplete; CI pending.

## Workstream D checkpoint
Read-only ICS archive/exporter inventory, order/cwd fast UID regression and migration policy added. Master/moon order-dependent collision suffixes and boundary-derived IDs remain unchanged pending archive-backed continuity mapping. Original 29/23 counts and client migration remain unverified; new CI pending.

## Workstream F — integration checkpoint
Latest verified pre-integration CI: 49831159692 (289 passed, 1 skipped, 2 warnings), 49831159813 (32 targeted and 3 cache tests passed; inventories passed). Added isolated baseline/candidate calendar, fast-trigger, export and regression partitions with per-step logs, resource usage and tracked-output hash manifests. These are smoke partitions, not the complete refresh. Model-building and forecast-freezing steps are excluded deliberately; historical replay, dependent weekly/monthly generation, Nitya Yoga and full protected archive verification remain outstanding. No new integration results claimed until actual logs are inspected.

## Focused integration recovery
User inspected run 49835027244 and identified missing market_events cache as common failure. Source confirms market_events.py builds annual astronomy and general events; calendar_rules_backtest.py and test_signal_table.py generate additional ignored prerequisites. Restrict integration matrix to calendar/export, prepare separately per revision, record prerequisite hashes and reject missing/incompatible candidate market cache. Label generation uses existing historical selection protocol in disposable staging only; no production refit authorized. New runs pending. User-reported major 1694→1697 and Moon 4566→4578 counts require individual event reconciliation; not yet attributed.

## Calendar recovery — probability prerequisite
Both source revisions contain a tracked legacy combined_probability_60d_ET.json without method metadata. Existing combined_probability.py main generates phase2 with fixed 2026-11-23 end, 2007 fit start, 2010 selection and 2013 validation. Forward build independently fits retrospective models; this is not a frozen-weight replay. Only disposable CI runs this generator; no production weights or archives committed. Record original hash, validate generated metadata and preserve logs. Run 49858888255 generated 161252/161502 historical events and passed both exports; both calendar jobs failed. Event-level attribution remains outstanding. New calendar-only CI pending.

## Event reconciliation checkpoint
Run 49877571854: 294 passed, 1 skipped, 2 warnings (171.57s); 49877571845: 32 targeted, 4 cache tests passed, midpoint job skipped. 49877571768 both calendar jobs still running, no artifacts yet. Do not restart them. Added conservative multiset/overlap comparison and capture utility, not yet wired into running workflow. Historical export lacks structured geometry/contact facts; carried calendar rows lack UTC fields. Unmatched and ambiguous components remain unverified, not asserted corrections. Acceptance: regression PASS at dda672b; calendar, provenance, independent astronomy, all three ledgers, frozen compatibility BLOCKED; comparison tooling pending tests. Next: inspect completed artifacts, then dedicated capture jobs only if raw datasets absent; extend structured geometry and independent roots before classifying causes.

## Dedicated event evidence capture
At 54468ca regression 49883885093: 298 passed, 1 skipped, 2 warnings, 91.32s; astronomical 49883884824: 32 ephemeris/ICS and 4 cache tests passed, midpoint skipped. Older baseline calendar 49877571768 passed; downloaded artifact 17038429210 contains 16 log/manifest files, no raw datasets. Candidate and both 49883885032 jobs still running. Dedicated workflow regenerates only market events or PDF calendars, no model fitting. Runtime backend/flags explicitly unverified. Capture and comparison pending actual CI; no event counts certified. Next inspect artifacts and resolve geometry/attribution ambiguities. Existing calendar runs cannot be retroactively modified to retain raw datasets.
