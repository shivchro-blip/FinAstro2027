# Phase 2C independent review • PR 94

See the [final integration record](Phase2C_Integration.md) for the reconciled dependency order, updated catalogue and completed calendar checks. Earlier measurements below are historical.

## Research log • 14–15 December 2026

Continuation of FinAstro_Research_Log.md and [Phase 2A/B](Phase2.md). The reference commit is 8c25d43. Keep the original reports, historical model measurements and frozen calls as archival records. Use the regenerated evidence below for the changed calculations. No optimization or merge authorized.

### Forecast inputs

The published metals tables use rules selected from a different period. Their daily states differed from the pre-2007 selection on 162 Gold and 172 Silver dates out of 278 scheduled sessions from 23 November 2026 to 31 December 2027. Classify price-free future factors with the same frozen leads, triggers and source inputs as history. Reject legacy caches or uncovered dates. The model uses an explicit whitelist. Index labels and full-sample volatility factors are descriptive only. A baseline tie is neutral.

All 502 individual 2027 metals model table states matched frozen labels. Against archived 2027 calls, 147/251 Gold and 161/251 Silver inputs changed. Five-session probabilities changed on 246 and 248 dates respectively. These figures include refitting and event corrections. They measure forecast changes only.

| Five-session Brier skill vs fitted frequency | Validation before and after | Final replay before | Final replay after |
|---|---:|---:|---:|
| Gold | −0.35% (3448) | +2.25% (38) | +2.56% (39) |
| Silver | −1.02% (3447) | −0.33% (38) | −0.28% (39) |
| S&P 500 | −0.53% (3448) | +0.42% (39) | +0.42% (39) |
| Sensex | 0% (3369) | 0% (36) | 0% (36) |

Fit 2007–09, select 2010–12, refit through 2012. Validate from January 2013 to before 24 September 2026. Refit using only matured outcomes before the final replay ending 23 November 2026. The previous metals run stopped on 20 November. Full validation shows no positive five-session skill. Sensex has no eligible inputs. The short replay is retrospective and previously inspected. Overlapping outcomes, correlated states, multiplicity and fixed thresholds limit inference. No recalibration, trading-edge claim or prospective accuracy estimate. See [all targets](phase2c_model.csv).

### Index pricing

The day-rule path used the previous close despite the documented open convention. Use the first observed session open on or after the day through the fifth close inclusive. Match benchmark market, entry basis, duration, date bounds, Nov–Nov year and 0.5% flat exclusion. Timed events retain previous-close attribution with local session rollover. This attribution is not a claim of executable fills. The probability model's close-to-close targets are separate. Only ex-post scoring and comparisons use realized prices after entry.

| Same regenerated day events | Prior close wins / decided | Hit vs base | Open wins / decided | Hit vs base |
|---|---:|---:|---:|---:|
| S&P | 1672/3225 | 51.845 vs 52.461% | 1662/3225 | 51.535 vs 52.340% |
| Sensex | 1844/3537 | 52.135 vs 51.990% | 1769/3449 | 51.290 vs 51.451% |

Flat exclusions change the denominator. Across all general events the S&P moved from 41071/80205 to 41062/80205 and Sensex from 44013/86390 to 43926/86291. See [pooled and selected results](phase2c_indices.csv). Price dates matched XNYS for the comparison window. Used exchange_calendars 4.13.4 for the 2000–27 NYSE early-close list. For XBOM through 4 December 2026 there are [8 price-only and 27 schedule-only dates](phase2c_bse_dates.csv). Keep actual bars, never fill missing prices. Regular closes are 16:00 New York and 15:30 India. Special BSE intraday hours remain unverified and the 2027 holiday list is provisional.

### Astronomy and propagation

The 26-year Gold replay produced 5723 events versus 5711 archived. Silver had 2684 in both. Gold A5 went from 3/3 to 0/1, A6 from 2/2 to 2/4 and B8 from 3/11 to 9/17. U2 waxing remained 317/561. These comparisons include Phase 2A/B corrections against archived outputs. One Silver Moon–Venus mutual Vedha event on 18 November 2026 lacked a complete scoring window. Retain original ingress and apply delayed onset once. Preserve Lahiri, mean nodes, Vedic aspects and New York conventions.

Rebuilt 161252 general events in six chronological chunks. Two index JSON runs matched byte for byte, as did repeated combined-model runs. Verified all three pinned Swiss files. The first weekly independent recount used a fixed 16:00 close and different boundaries. Corrected it and the weekly cutoff. 59 weekly 2027 reports and five November reports passed their four checks in the observed replay. The December replay generated five weeks. Verified 2027 HTML contained neither the obsolete range nor missing percentages. A later refresh of historical display labels and 2026 reports was interrupted by workspace disconnection. Temporary cache and regenerated reports were not published. Final end-to-end calendar checks remain pending. Do not treat archived HTML as current.

### File inventory

All Python paths below are under tools/ except tests.

* test_signal_table.py, combined_probability.py and forward_daybyday.py share frozen classifications, enforce coverage, separate descriptive inputs and derive validation text.
* backtest_market.py, calendar_rules_backtest.py, new_sources_test.py and config/nyse_early_close.csv implement or document session pricing and matched benchmarks.
* backtest_gold.py, big_move_forward.py, day_report.py, gold_deep_analysis.py, gold_tracker.py, rule_tally.py and sky_changes.py propagate effective dates.
* market_signal_table.py and model_check_60d.py distinguish prospective display schedules from observed historical sessions.
* calendar_2026.py, december_postmortem.py, deep_dive_render.py, month_outlook.py and november_review.py correct session timing, no-call handling, historical claims and missing results.
* week_deep_dive.py and refresh_all.py align cutoffs, recounts and calendar dependency order. The 2027 batch shares a fit. November runs separately.
* verify_phase2c.py generates the comparisons. README.md marks snapshots. This log and the three linked CSVs record results.
* tests/test_phase2c.py covers classification, timing, benchmark, neutral ties, reporting, missing prices and weekly cutoffs. .github/workflows/research.yml fetches verified ephemerides and runs the suite on PRs.

### Reproduction and handoff

Use a disposable checkout with archived inputs intact in a separate original checkout. Install both requirements files and pytest. Run these in the disposable copy. No live price refresh is needed.

```bash
python tools/fetch_ephe.py
for y in $(seq 1999 2024); do python tools/build_year.py "$y"; done
python tools/market_events.py
python tools/calendar_rules_backtest.py --gen
python tools/refresh_all.py
python tools/model_check_60d.py 2026-11-23
python tools/combined_probability.py 2026-11-23
python -m pytest -q tests
```

For the dated replay pin the model_check_60d.py step to 2026-11-23 before calendar rendering. The full refresh also runs unrelated legacy reports. For comparisons run `python tools/verify_phase2c.py /absolute/replay /absolute/comparisons` in the untouched source checkout. This emits per-rule and forecast rows in addition to the two summary tables. Check every calendar verification flag and compare regenerated published reports before acceptance. The original 216-test local run passed with one external AnyIO pytest deprecation and two ERFA dubious-year warnings during the 1956 independent check. GitHub Actions run 49367777407 passed 216 tests with the two ERFA warnings after adding the missing Nitya Yoga requirements. An additional missing-percentage case passed in the 17-test local Phase 2C run. Check the latest PR run for the final suite.

Leave PR 94 open. No Phase 3 or U1–U4 optimization.
