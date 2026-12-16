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
| Ephemeris hash pinning | IMPLEMENTED | Final-commit regression pending |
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
