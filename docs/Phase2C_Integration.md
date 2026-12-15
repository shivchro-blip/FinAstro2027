# PR 94 integration record • 14 December 2026 ET

This record supersedes the incomplete calendar status in [the earlier audit](Phase2C.md). Review the generated replay separately from the published archive. No rule, weight or threshold optimization was performed.

## Source reconciliation

The merge be75906 joined e478054 to d6edaae (19 incoming commits). README retains both notices. The calendar and December postmortem retain the updated main functionality and research corrections. The user rule catalogue keeps the eleven karaka rules alongside lunar-phase boundary detection. No tracked report, price file or previous forecast was replaced in the PR relative to main.

The integration follow-up adds the [session review](Phase2C_BSE.md), its [35-date ledger](phase2c_bse_evidence.csv), tests/test_phase2c_integration.py and tools/check_phase2c_integration.py. In tools/refresh_all.py the karaka report and signal export are explicit dependencies. The two calendar audit modules and tests/test_all_findings.py, test_gold_trading.py and test_yoga_claim.py use staged pages during refresh. Normal CI reads the published archive. The first full generation reached testing with three stale 2027 assertions. Testing resumed at export, suite, publication and post-publication checks. No recalibration was needed.

## Reproduction

Keep an untouched reference checkout and use a separate disposable copy with the tracked inputs on this PR. Use Python 3.12 with both requirements files and pytest. The run used the repository price snapshot through 14 December, without fetching new prices. Do not run generation over the reference copy. The existing month builder rewrites future-month files until each month begins.

```bash
python tools/fetch_ephe.py
for y in $(seq 1999 2027); do python tools/build_year.py "$y"; done
python tools/market_events.py
for y in $(seq 2000 2026); do python tools/calendar_rules_backtest.py --gen "$y"; done
python tools/refresh_all.py
```

The astronomy replay was checked separately against the 29 annual inputs, allowing line endings. All three Swiss file hashes passed. The general cache was generated in six ordered year groups using the same event logic. The serial command above produces the combined series. Compare the uncompressed bytes with SHA-256 acb384ecfc45a6c1fd0251cdf6faaf3ff9498e27147ac4f48716d53ae7d6a8f4 (161,252 events). Repeated index and combined model JSON matched byte for byte. From the reference checkout run `python tools/verify_phase2c.py /absolute/replay /absolute/comparisons`.

The combined model ends 23 November. The rolling descriptive model_check_60d report ended 14 December. For a later rerun supply 2026-12-14 to that script in the disposable refresh list. Generated timestamps and status relative to market dates will vary. Once a month starts its archived forecast stays locked. Comparing that archive with a later refit can legitimately fail the dated replay check. Do not overwrite a locked forecast to force agreement.

## Calendar verification

- November uses history through 31 October. All 30 daily recounts matched. The later calendar covers 24 November through 31 December. Its 37 checks passed. The common November dates were evaluated with both cutoffs. December was regenerated after its probability inputs and again after coverage and postmortem feeds.
- The 69 weekly files cover 426 distinct dates with 276 successful checks. The audit converted 19,186 timestamp pairs from UTC to New York and Kolkata, including repeated dates across fits. It checked 183 market-date records across the two 2026 fits and 1,011 in 2027. It recomputed feature states, bases, full and selected probabilities and checked five-session maturity. The 2027 counts were 251 each for Gold, Silver and S&P and a provisional 258 for Sensex.
- The archive has 2,211 events. The rebuild has 2,295 unique ICS events. Of 86 karaka rows, 84 were added and two shared unchanged windows with existing Jupiter and Saturn–Rahu events (archived IDs b9d9db363748dffb and 57ae06259f9d2a27). The other 2,209 HTML rows were unchanged. Windows already active at scan start rose from 11 to 12. Seven still extend beyond the end. Tests pin both complete table hashes and require the expanded catalogue on refresh.
- All 365 regenerated monthly entries agree with their corresponding daily signals and probabilities. All 12 original 28 November call files were checked against their Git objects. Session counts match. Across 365 dates, 260 probability records and 337 signal records differ between versions. These counts compare entire objects. For the 502 metals sessions, 147 Gold and 161 Silver input labels changed and 246 Gold and 248 Silver five-session probabilities changed. The regenerated calls are research scenarios. Score the original forecasts separately.
- Gold event count grew from 5,723 in the prior corrected replay to 7,800 with main's additional rules. Silver stayed at 2,684. The day-only S&P result changed from 1,672/3,225 to 1,662/3,225 (51.535% against 52.340%). Sensex changed from 1,844/3,537 to 1,769/3,449 (51.290% against 51.451%). Both comparisons use the corrected open convention for the second reading. These retrospective results do not establish an edge.
- The export covers 3,285 priced sessions and 12 forward sessions. The separate Aurum result remains historical. No trading engine refit was performed. See the session review for incomplete BSE bars and special hours. The schedule for future sessions remains provisional.

The complete staged suite passed 227 tests with no skips. The local warnings were an AnyIO pytest deprecation and two ERFA warnings for a 1956 date before modern UTC. Publication copied five outputs. The integration check then passed. See the PR for the separate clean-checkout Actions run.
