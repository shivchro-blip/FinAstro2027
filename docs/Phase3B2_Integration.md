# Phase 3B.2 — Full production integration, protected outputs and performance (Workstreams H, I, J)

Implementation self-assessment, not independent acceptance. All runs are local container runs on 16–17 Dec 2026 UTC, not CI.

## Method
Two disposable clones were refreshed end to end with each revision's own unchanged `tools/refresh_all.py` (82 steps: astronomy layers, market-event generation, all backtests, label tables, 2026 and 2027 calendars, 52 weekly deep dives, monthly outlooks and frozen-call files, trackers, Aurum signal export, the full pytest suite, report publication and the Phase 2C integration check):

| Tree | Revision | Ephemeris | Prices |
|---|---|---|---|
| `/home/user/int_base` | 78a23a3 (main baseline) | pinned `ephe/` copied in (sepl_18 ca1393ce…, semo_18 1ca07bd6…, seas_18 a2cd8fc3…) | committed CSVs, combined SHA256 147c3556… |
| `/home/user/int_cand` | 85167ba (PR head) + the three-file fix below | same | same, verified byte-identical before and after |

No `--prices` fetch was used, so both trees score identical market data. A SHA256 inventory of every tracked file was taken before and after each refresh (`int_{base,cand}.{before,after}.sha256`: 1,036 tracked files at the baseline, 1,080 at the candidate; included in the evidence package).

## Result: one demonstrated defect, fixed

The candidate refresh stopped at step 58, `tools/new_sources_test.py`:
`RuntimeError: Swiss Ephemeris backend fallback at JD=2375712.129…, body=0: requested=65794, actual=65860`.
JD 2375712 is the NYSE natal chart (17 May 1792). The pinned `sepl_18`/`semo_18` files start at 1800-01-01 00:07:52 UT (JD 2378496.5055, measured by bisection), so Swiss returns Moshier there. The baseline never checked and silently used Moshier; PR commit a287578 routed this tool through `calc_ut_checked`, which correctly refuses the fallback, and so broke the production refresh. CI never ran this step.

Fix (committed with this report): `finastro/ephem.py` gains `calc_ut_before_pinned_files()` and `PINNED_FILE_START_JD = 2378497.0`. It refuses any date the pinned files cover (so it cannot mask a missing or damaged file), requests Moshier explicitly, verifies the returned flag, and counts its calls (`MOSHIER_EXPLICIT_CALLS`). `tools/new_sources_test.py` and `tools/week_deep_dive.py` (outer planets of the natal chart) use it only for dates before that JD. For the seven planets at JD 2375712 the explicit result equals the baseline's silent-fallback result bit for bit. Regression test: `test_pre_1800_reference_charts_use_explicit_audited_moshier`. The candidate refresh was then resumed from step 58 with the fix (`resume_refresh.py`, skipping completed steps) and ran to the end.

## Test suite at the end of the candidate refresh
312 passed, 3 failed, 2 warnings (111.9 s). All three failures are pinned production values that change because of the corrected boundaries, not code faults:

| Test | Pinned (baseline) | Candidate | Cause |
|---|---|---|---|
| `test_audit_calendar_2027::test_ics_uids_are_unique_and_every_event_is_there` | 2,295 events | 2,298 | 3 new D9 fragments (below) |
| `test_audit_calendar_2027::test_main_table_rows_are_pinned` | table MD5 e5bd201c… | 799e8b67… | same 3 events and second-level time changes |
| `test_all_findings::test_december_postmortem` | Sensex record 585/359 | 586/360 (hit 61.4% both) | one window split by a short gap |

Updating these pins changes the published 2027 calendar and is a merge-time decision for the user; it has not been done. Baseline refresh: 82/82 steps, 246 tests passed (78a23a3 has fewer tests).

## Output comparison (`tools/phase3b2_output_compare.py`, ledger `docs/phase3b2_output_compare.json`)
Union of tracked files changed by either refresh: 177 (174 outputs after excluding the three code files). 20 byte-identical between the two refreshed trees, 3 differ only in generation stamps, 149 differ in content, 2 exist only in the candidate (`*.json.gz.meta.json` cache sidecars introduced by the PR).

Identical between baseline and candidate: gold and silver label-table tests, gold/silver signals, outlooks, fast triggers and big-move watch for 2026-11-22 → 2027-12-31, the BS 41 model and its backtest, gold karaka rules, calendar-rule backtest, combined probability (60 d), dasha transits, external-model check, source-rule and Venus-visibility tests, kartari January 2027, and the December 2026 document check and coverage.

**Monthly 2027 call files (all 12; none frozen yet — each freezes the day before its month):** 0 signal or strength changes on any day for Gold, Silver, S&P 500 or BSE Sensex; `prob` identical. 107 days change only the `tally` list: `Moon-Mercury 5/9 (Trine)` leaves the S&P tally because its rule status moved Consistent → At chance (Financial Impact report). `frozen_at` moves in all 12 because both trees refreshed them on 16 Dec.

**2027 master calendar:** 2,295 → 2,298 events; every baseline event pairs one to one (958 exact, 1,337 shifted ≤ 30 s), plus 3 new D9 fragments of 13–35 min, each with both ends within 1 s of an independent pada/sign root. **Moon layer:** 4,566 → 4,578; 4,565 one-to-one (850 exact, 3,704 ≤ 30 s, 11 late starts of 191–2,026 s — exactly the 11 D9 premature starts verified on 16 Dec), 1 split (Moon–Venus 2/12, 27.6 min gap) and 11 new D9 fragments, all ends within 1 s of an independent root. This resolves the 354 ambiguous calendar components of the earlier comparator (they were overlap-grouping artefacts). Ledgers: `docs/phase3b2_calendar_reconciliation_{master,moon}.json`.

**Weekly deep dives and outlooks (130 JSON files):** the changed leaves are rule-record annotations (counts and p-values in the third or fourth decimal, e.g. Sun–Moon D9 S&P 1528/2562 → 1541/2587, p 0.272 → 0.301, status unchanged) and second-level event times. No day's call changes.

**ICS identity:** 2027 master UIDs are `sha1(rule ids + start + end)[:16]`, so the 1,337 events whose seconds moved receive new UIDs (958 keep theirs; 0 duplicates either side). A subscribed feed sees replace-in-place; a user who imported the old file would see duplicates. This is a migration decision for the user (see ICS Migration doc), not changed here.

**External input, not a boundary effect:** `author_forecasts_ET.json` differs in `last_price` (2026-12-16 vs 2026-12-15) because that tool reads a live quote; it is a non-deterministic input and is excluded from attribution.

## Protected outputs (Workstream I)
Before/after inventories show both refreshes changed only `build/pdfref/` and `reports/` (plus, in the candidate, the three fixed code files copied in). Unchanged in both: `docs/` (including the Phase 3A/3B evidence ZIP and ledgers), `gold_trading/` results and `AURUM_COMMIT`, `nitya_yoga/` sample runs and configs, `build/pdfref/analysis_log.json`, all price CSVs and `ephe/`. The refresh rewrites all twelve `*_2027_calls_ET.json` by design (`month_outlook.py` keeps rewriting each until the day before its month). **Decision for the user:** merging PR #98 and then refreshing before 31 Dec would rewrite the open January–December 2027 call files with the corrected boundaries (signals identical on this evidence, tallies differ on 107 days). No production model weights are refitted by the refresh beyond the existing scoring code's in-sample statistics, which both trees recompute identically from the same code path.

## Performance (Workstream J)
Uncontrolled: both refreshes started together on the same 4-vCPU container and competed for CPU until the baseline finished; the candidate's last 25 steps ran alone. Totals: baseline 5,253 s; candidate 8,763 s (ratio 1.67), at 85167ba without the ee446f5 sampling optimisation.

| Step | Baseline s | Candidate s | Ratio |
|---|---|---|---|
| `market_events.py` (161k events) | 2,274 | 4,131 | 1.82 |
| `backtest_gold.py --years 26` | 599 | 948 | 1.58 |
| `backtest_gold.py --metal silver --years 26` | 272 | 565 | 2.08 |
| `test_source_rules.py` | 117 | 371 | 3.17 |
| `calendar_2026.py` (4 runs) | 298 | 490 | 1.64 |
| `week_deep_dive.py` year batch | 393 | 486 | 1.24 |
| `build_pdf_calendar.py` | 24 | 50 | 2.11 |

The controlled measurement remains the single-process detector profile of 16 Dec (one year of every detector: baseline 8.5 s, 85167ba 21.7 s, ee446f5 17.0 s, 208,077 rows identical). The cost comes from bisecting competing edges to 1 s and the extra key evaluations; it is the price of the accuracy fix. A controlled repeated benchmark on a fixed runner class is still outstanding (BLOCKED: needs a dedicated runner; this container is shared).


## Final code revision (f053e89), 17 Dec 2026

Full refresh of a disposable clone at f053e894474534748507e2a5aeb11a5e8fc47e09: 80/80 production steps completed unaided in 8,495 s wall (baseline 5,253 s); the test step failed only on the three known pins (326 passed, 3 failed); `publish_reports.py` and `check_phase2c_integration.py` then ran with rc 0 (ICS events 2,298). Against the candidate refresh: market events (161,502) and label history byte-identical, 2027 call files unchanged, 19 other files differ only through the direct-caller fix, live quotes, stamps, cache sidecars and code. Only `build/pdfref/` and `reports/` tracked files change. Details: `phase3b2_final_refresh.json` and Report §4.

## Closure update — 18 Dec 2026
Controlled benchmark, `phase3b2_closure_benchmark.json`: identical inputs, alternating fresh processes, 3 runs.
- One detector year: median 58.6 s → 122.5 s (2.09×), peak memory 406 → 525 MB.
- `backtest_gold.py --years 5`: 36.4 s → 71.9 s (1.98×), peak memory 434 → 676 MB.

The profile attributes the difference to competing-edge detection and 1-s refinement; no optimisation applied. Post-merge refresh (PR #99): 84 steps, 6,731 s, rc 0. Protected outputs after PR #99 are covered in [Phase 3B.2 closure audit](Phase3B2_Closure.md) §5.
