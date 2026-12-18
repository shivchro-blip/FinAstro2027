# FinAstro2027 — Phase 3B.2 Astronomical Integrity: Final Report

**Status: implementation self-assessment, not independent acceptance.** PR #98 was merged on 17 Dec 2026 (`4250967`) and the post-merge refresh followed as PR #99 (`d99018e`, the current main). The [Phase 3B.2 closure audit](Phase3B2_Closure.md) of 17–18 Dec supersedes the status column of §3 (its §9 is the final self-assessed matrix) and corrects three latent defects on branch `phase3b2/closure-audit` (unmerged). What follows is the record as of PR #98. Baseline main 78a23a3. Code revision assessed: f053e89 (later commits add only the A2/A6 evidence tool, its tests and documents). Evidence is from local container runs on 16–17 Dec 2026 UTC unless a GitHub Actions run is cited. Reviewer-owned files (TASKS, REVIEW, ACCEPTANCE) are not edited; this matrix does not replace their findings.

## 1. Summary

Phase 3B.2 found and fixed three classes of astronomical defect and showed they do not change any research conclusion recorded for the project:

1. **Hidden reversible transitions.** The 30-minute window engine missed a primitive that changed and changed back between two grid points, and biased boundaries late by up to ~28 s. The candidate bisects competing edges to 1 s. Effect: all 500 original discrepancies resolved; the full re-enumerated screen has 0 omissions (baseline 500, exactly the original rows); 250 more historical event records (35 splits, 215 fragments under an hour), every one tied to an independent Swiss root. The extended screen of the other 157 detectors found the same defect in 5 Moon vedha rules (13 hidden states at baseline, 0 in the candidate).
2. **Silent Moshier fallback.** Thirteen tools called `swisseph.calc_ut` directly; eleven silently used the Moshier ephemeris, including for present-day transits, and one production step failed outright once checking was added (the 1792 NYSE chart lies before the pinned files). All now use a checked helper: Swiss files from 1800, an explicit audited Moshier route for the 1776/1792 reference charts only. Re-audit: 0 silent fallbacks.
3. **Unstable ICS identifiers.** The fast-trigger exporters used Python's randomised `hash()`; 29/29 gold and 23/23 silver UIDs change between processes. The candidate SHA-256 identifiers are stable (0 changes, 52/52 match).

**Financial and research impact (no refit, identical prices):** every recorded conclusion is unchanged. S&P 500 and Sensex stay at chance; the gold and silver label tables (and so the gold Moderate/High trading-test input) are identical; U1, A10, U3, B1, the Mercury/Revati/Pushya/Anuradha/Ardra subsets and the combined probability are unchanged. Three marginal threshold effects are reported as provisional sensitivity: one S&P rule status, the Sensex walk-forward selection (15 → 14 rules, still at chance) and one silver rule verdict (Mixed → Failed).

**Production:** baseline, candidate and the final code revision (f053e89) each refreshed end to end; the final run completed every production step unaided. 2027 monthly calls: 0 signal or strength changes. 2027 master calendar +3 events, moon layer +12. Three page-regression pins changed; you approved the update on 17 Dec and the refreshed outputs are committed with them. Nothing outside `build/pdfref/` and `reports/` changes.

## 2. Workstream results (details in the linked documents)

| WS | Document | Headline |
|---|---|---|
| A | [Boundary Integrity](Phase3B2_Boundary_Integrity.md) | 500/500 resolved; screen 7,016 probes (original 7,018: the 2 extra end on the hour boundary and flag nothing), 513 flagged, baseline omits the original 500, candidate 0; other 157 detectors: 13 baseline vedha omissions → 0, 1,026 instants and 126 eclipses on independent roots; D9 starts 11/11 ≤ 1 s, 6 ends late 3.7–27.6 s from the pre-existing 30 s policy; K-B2 2006 end on the full-Moon root |
| B | Boundary Integrity §B; ledgers `phase3b2_event_reconciliation.json`, `phase3b2_calendar_reconciliation_*.json` | Full one-to-one accounting of 161,252 → 161,502, 2,295 → 2,298, 4,566 → 4,578; the 8,299 and 354 "ambiguous" components were overlap-grouping artefacts |
| C | [Ephemeris Audit](Phase3B2_Ephemeris_Audit.md) | Pinned files, flags, coverage (from 1800-01-01 00:07:52 UT) measured; 1792 failure fixed; 11 silent-Moshier tools fixed; `shadbala.py` unchecked flags remain (low risk) |
| D | [Cache Determinism](Phase3B2_Cache_Determinism.md) | Cold builds byte-identical across seeds, TZ, cwd; 29 astronomy layers identical baseline vs candidate; market-event and label-history caches carry versioned sidecars |
| E | [ICS Migration](Phase3B2_ICS_Migration.md) | 29/23 instability reproduced on real inputs; candidate stable; 33 archived events continue, 10 retired by pre-phase text changes; 2027 master UIDs hash start/end so 1,337 events get new UIDs |
| F | [Financial Impact](Phase3B2_Financial_Impact.md), `phase3b2_financial_impact.json` | See §1; 0 p < 0.05 crossings anywhere |
| G | [Research Reassessment](Phase3B2_Research_Reassessment.md) | All prior conclusions unchanged; A10 aspect-only: Phase 3B independent-root windows byte-identical on replay, Phase 3A 122-segment generator not in repo; Phase 3A statistics unchanged by input identity (not re-executed) |
| H/I/J | [Integration](Phase3B2_Integration.md), `phase3b2_output_compare.json` | End-to-end refresh of both trees; protected outputs unchanged; timings 1.67× (uncontrolled) and 2.55× → 2.0× (controlled detector profile) |
| K | [CI Reliability](Phase3B2_CI_Reliability.md) | Proposal only; branch-protection API returns 403; nothing changed |
| L | [Phase 3C Protocol](Phase3C_Protocol.md) | Protocol written; no Phase 3C outcome inspected |

## 3. Requirements traceability and acceptance matrix (self-assessment)

PASS = supported by actual applicable evidence; FAIL = demonstrated defect or unmet requirement; BLOCKED = required evidence or access unavailable. "Local" = this container, not CI.

| ID | Requirement | Status | Revision | Method | Evidence | Actual result | Limitation / action |
|---|---|---|---|---|---|---|---|
| A1 | Original 500 discrepancies reconciled | PASS | 2261f1f detectors; f053e89 unchanged engine | midpoint audit + full screen | `phase3b2_original_probe_inventory.json`, `phase3b2_probe_screen.json` | baseline 0/500, candidate 500/500; baseline omissions = original 500 rows exactly | — |
| A2 | Original 7,018 probes accounted for | PASS | 78a23a3 and f053e89 engines | re-enumerated hourly screen; enumeration variants; extra probes evaluated on both engines | `phase3b2_probe_screen.json`, `phase3b2_probe_count_reconciliation.json` | 7,016 + 2 boundary-ending probes = 7,018 exactly; the 2 flag no predicate | original enumeration script not in repo; convention inferred from an exact count match |
| A3 | Independent boundary verification | PASS (scoped) | 85167ba/f053e89 | direct swisseph roots (sign, nakshatra, pada) | ledgers above | 211/215 fragments both ends ≤ 1 s; 179/180 late starts on a root; 106/106 sampled boundaries ≤ 1 s | roots cover Sun–Saturn and Rahu; Uranus/Neptune/Pluto, aspects, tithi not independently rooted |
| A4 | D9 full intervals | PASS (policy accepted) | same | independent navamsa roots | `phase3b2_d9_ends.json` | starts 11/11 ≤ 1 s; ends 5 ≤ 1 s, 6 late 3.7–27.6 s (identical at baseline), within the 30 s `RESOLUTION` | you chose on 17 Dec to keep 30 s for single-primitive transitions; boundaries may be up to 30 s late by design, no replay |
| A5 | K-B2 2006 case | PASS | 2261f1f | independent roots | Boundary Integrity | 04:31:03–04:48:08 ET; end = full-Moon root | source wording on eligible benefics not authenticated |
| A6 | Entry, station, eclipse and bespoke detectors (157) | PASS (scoped) | 78a23a3 and f053e89 engines | reversal probe screen (45 rules), independent instant and crossing roots (24), eclipse maxima (16), layer-only and no-detector classification (72) | `phase3b2_detector_screen.json` | baseline omits 13 hidden Moon vedha states, candidate 0; 2,717 instants and crossings matched one-to-one; eclipses ≤ 0.5 s | sunrise/sunset/tithi/karana/combustion layers not independently re-derived |
| B1 | Historical reconciliation, full accounting | PASS | 85167ba vs 78a23a3 | one-to-one ledger + split pass | `phase3b2_event_reconciliation.json` | 35,145 exact; 125,892 ≤ 60 s; 180 late starts; 35 splits; 215 fragments; 0 unmatched baseline; tones unchanged | built from local regenerated exports, content-equal to the committed main copy |
| B2 | Calendar reconciliation (354 components) | PASS | same | same | `phase3b2_calendar_reconciliation_*.json` | master +3 D9 fragments; moon 1 split + 11 fragments + 11 known late starts; all on roots | — |
| C1 | Pinned files, flags, Lahiri, mean node | PASS | f053e89 | hash checks, returned-flag checks, tests | Ephemeris Audit | hashes match; flags verified in `calc_ut_checked` | — |
| C2 | No silent Moshier fallback | PASS (tools) | f053e89 | process-level audit hook on 15 tools | `phase3b2_direct_caller_audit.json` | 0 silent fallbacks after fix (baseline 11 tools affected) | `finastro/pdfref/shadbala.py` unchecked flags (initialised path) |
| C3 | Historical coverage (1792 NYSE) | PASS | f053e89 | coverage bisection, explicit route, test | Ephemeris Audit | files start 1800-01-01 00:07:52 UT; explicit audited Moshier for 1776/1792 charts, bit-identical to prior values | — |
| C4 | Working-dir, seed, TZ independence | PASS | 85167ba | cold builds in fresh processes | Cache Determinism | byte-identical | — |
| D1 | Cache identity and atomic publication | PASS (market events, label history) | 85167ba | sidecar checks, tests | Cache Determinism; `test_phase3b2_cache.py` | stale/unversioned caches rejected | other caches not migrated |
| D2 | Cold/warm numerical reproducibility | PASS (astronomy layers, event exports) | both | rebuild comparison | Cache Determinism; reconcile self-test | 29 layers identical; baseline export content = committed copy | full cold/warm matrix for every cache not run |
| E1 | 29/23 instability reproduced and fixed | PASS | 85167ba | archives from git, two-seed regeneration | `phase3b2_ics_continuity.json` | legacy 29/29, 23/23 change; candidate 0; 52/52 formula match | — |
| E2 | 2027 master UID scheme and live client migration | PASS (scheme decided); live round trips not applicable | a4bf04b outputs | decision record; UID uniqueness test | ICS Migration, `test_audit_calendar_2027.py` | you chose on 17 Dec to keep content-hash UIDs (`sha1(rule ids + start + end)`); 2,298 unique UIDs; against a baseline rebuild 958 unchanged, 1,340 new, 1,337 retired; against the copy published on main (2,211) 955 carry over | no live feed exists, so there is nothing to migrate; anyone who imported the old .ics will see the 1,337 shifted events (plus 3 new) as new entries and should re-import rather than merge |
| F1 | Historical financial impact quantified | PASS | 85167ba vs 78a23a3 | unchanged scorers, identical prices | `phase3b2_financial_impact.json`, CI replay 49912063269 | see Financial Impact | risk-adjusted measures and intervals not added (pooled outcomes are not independent trades) |
| G1 | Prior research reassessed | PASS (A10 aspect-only partial) | 85167ba, f053e89 | event-level comparison, original pipeline replay, independent `sky.py` replay | Research Reassessment | all conclusions unchanged; `sky.py` windows and solar boundaries byte-identical to archive | Phase 3A A10 aspect-only generator not in repo; Phase 3A stats by input identity |
| H1 | Full production integration | PASS | f053e89 outputs, pins updated with your approval (17 Dec) | end-to-end refresh of baseline, candidate and final revision; refreshed outputs committed with the new pins | Integration, `phase3b2_final_refresh.json` | 80/80 production steps; post-test steps rc 0; pins now 2,298 events, table 799e8b67…, Sensex 586/360 | the 12 open 2027 call files are among the committed outputs (signals unchanged; tally text and freeze stamps) |
| I1 | Frozen archives and weights protected | PASS | both | before/after SHA-256 inventories | `int_*.sha256` in evidence ZIP | only `build/pdfref/`, `reports/` change; no frozen call file exists yet for 2027 months | open 2027 call files would be rewritten by a post-merge refresh |
| J1 | Performance assessed | PASS (measured), BLOCKED (controlled repeat) | 85167ba, ee446f5, f053e89 | refresh timings, detector profile | Integration, §4 | refresh 1.67× (candidate), 1.62× (final); detector 2.55× → 2.0× after ee446f5 | dedicated runner needed for repeated controlled runs |
| K1 | CI reliability | BLOCKED | — | workflow inspection | CI Reliability | proposal only; protection API 403 | owner to confirm required checks |
| L1 | Phase 3C protocol only | PASS | — | document | Phase 3C Protocol | written; no outcomes inspected | — |
| M1 | Final regression at final code | PASS | f053e89 code, branch head with refreshed outputs | `pytest tests/` locally on committed outputs and with `FINASTRO_TEST_BUILD=1`, and in CI | §4 | 331 passed, 1 skipped; build-copy page tests 37 passed | CI on the pushed head to be confirmed |
| M2 | Independent final review | BLOCKED | — | — | — | no separate reviewer in this session | reviewer to update ACCEPTANCE.md |

**Phase 3B.2 is not complete**: no row is FAIL; K1 and M2 are BLOCKED. K1 needs the repository owner to confirm required checks; M2 needs an independent reviewer.

**Closure update, 18 Dec 2026** ([Phase 3B.2 closure audit](Phase3B2_Closure.md) §9): C2, D1 and the open items of A6 are closed on the closure branch, and J1 is now measured under control (detector 2.09×, historical backtest 1.98×). A4 and E2 are recorded as ACCEPTED BY DECISION rather than verified. The I1 evidence "`int_*.sha256` in evidence ZIP" was never committed and is lost with its container; I1 now rests on the git-level comparison `phase3b2_closure_protected.json`. The H1 / §4 statement "0 signal or strength changes" holds against a baseline *rebuild*; against the 29 Nov committed call files there are 308, all from rules added before Phase 3B.2. K1: main has no branch protection and no required checks, so it is an owner decision. M2 is still BLOCKED.

## 4. Final-revision refresh (f053e89)

A disposable clone of f053e894474534748507e2a5aeb11a5e8fc47e09 with the pinned `ephe/` files ran `tools/refresh_all.py` end to end (no `--prices`), 17 Dec 2026 01:23–03:45 UTC, local container, 4 vCPU; the A2/A6 screens ran alongside for part of it, so timings are uncontrolled. Evidence: `phase3b2_final_refresh.json`; inventories, step timings and logs in the evidence ZIP.

| Check | Result |
|---|---|
| Steps | 80/80 production steps completed without intervention, including the 1792 NYSE chart step (`new_sources_test.py`) that failed before the C fix; only the test step failed |
| Test step | 326 passed, 3 failed: the same three page-regression pins as the candidate (2027 calendar 2,298 events and its table hash; Sensex December record 586/360) |
| Post-test steps (run by hand because pytest stops the script) | `publish_reports.py` rc 0; `check_phase2c_integration.py` rc 0, ICS events 2,298 |
| Market events and label history | byte-identical to the candidate refresh (161,502 events); so `ee446f5` (performance) and `f053e89` (direct callers) change neither |
| 2027 monthly calls (12 files) | 0 signal or strength changes and 0 changed days against the candidate; against the baseline 0 signal or strength changes, tally text on 107 days |
| Other outputs, candidate → final | 57 identical, 103 stamp-only, 19 content: the expected direct-caller ticks (Jupiter–Saturn, NYSE/USA charts, Solar return, Jupiter's Magha ingress 12:02 → 12:03 IST), live Yahoo quotes, Markdown/HTML stamps, cache sidecars, `finastro/ephem.py` |
| Protected areas | only `build/pdfref/` (171) and `reports/` (3) tracked files change; docs, `gold_trading/`, `nitya_yoga/`, prices, `ephe/` and the analysis log unchanged |
| Wall time | 8,495 s (baseline 5,253 s, 1.62×; candidate 8,763 s); `market_events` 3,875 s (baseline 2,274 s) |

At the branch head (this commit's tree, committed outputs) `pytest tests/` gives 330 passed, 1 skipped. CI on 21244a6 (the last pushed head before this batch): regression 326 passed, 1 skipped; astronomical verification, historical fixed-scoring replay, independent D9 roots, isolated integration and research integrity all succeeded.

## 5. Decisions needed from you
1. ~~D9/single-primitive resolution~~ — decided 17 Dec 2026: keep the 30 s `RESOLUTION`; no replay.
2. ~~Approve updating the three page-regression pins~~ — approved 17 Dec 2026 and done: refreshed f053e89 outputs committed with pins 2,298 events, table 799e8b67…, Sensex 586/360.
3. ~~ICS UID scheme~~ — decided 17 Dec 2026: keep content-hash UIDs for the 2027 master; a fresh import replaces an old one.
4. ~~Open 2027 call files~~ — decided 17 Dec 2026: after the merge, run `python tools/refresh_all.py` on main before 31 Dec so the open 2027 call files are rebuilt from the merged code before January freezes (signals unchanged on this evidence). Not run until the merge is approved.
5. CI gating proposal (`Phase3B2_CI_Reliability.md`).
6. Merge of PR #98 — only on your explicit approval.

## 6. Reproduction
Disposable clones of each revision with `ephe/` copied in; `python tools/refresh_all.py` (no `--prices`); then
`python tools/phase3b2_output_compare.py --base BASE --cand CAND --files LIST --out out.json`,
`python tools/phase3b2_event_reconcile.py --base BASE/build/pdfref/backtest/market_events_2000-2026.json.gz --cand CAND/... --out out.json --ingress ephe`,
`python tools/phase3b2_financial_impact.py --base BASE --cand CAND --out out.json`,
and the audit hook: `SWE_AUDIT_LOG=log.jsonl PYTHONPATH=<dir containing phase3b2_swe_audit_hook.py renamed sitecustomize.py> python tools/<tool>.py`.
