# Phase 3B.2 — Historical financial impact register

**UNVERIFIED / NOT COMPLETE.** The 500/500 repaired sample is astronomical
predicate concordance, not a 500-event financial performance study.

Before financial conclusions are revised, rebuild with identical frozen price
files and compare event IDs, boundaries, horizon, execution session, returns,
decisive/flat counts and matched benchmarks across gold, silver, S&P 500 and
Sensex. Separate ephemeris/backend from boundary/detector effects. Record
all changes in machine-readable before/after ledgers.

Archived Phase 3A/B research and 2027 forecasts are immutable.
No claim of improved or degraded predictive accuracy is justified yet.

## Metal captures, 2026-12-16 (B2-EVIDENCE-11 continued)
Full 26-year gold and silver backtests at baseline 78a23a3 and candidate (code = 2261f1f), identical prices and Swiss files, local container. Gold 7,801 → 7,808 events, W/F 2,563/2,300 unchanged, flat 795 → 797; three paired rows change entry session and return (one 2021-01-27 Venus ingress 11 s before the 17:00 ET close proxy), outcomes unchanged, no verdict change. Silver 2,684 → 2,691, W/F 1,075/1,053 → 1,078/1,057; one verdict change (ta_s35a07 Mixed → Failed). All new boundaries checked against independent Swiss roots (≤1 s). Phase 3B statistical outputs byte-identical. Details: Phase3B2.md and phase3b2_prior_research_reassessment.json. Still open: label histories, combined probability, frozen 2027 equality, matched benchmarks for S&P/Sensex rule deltas. No claim of improved accuracy.

## Full-refresh financial impact, 2026-12-17 (Workstream F)
Both trees ran their own unchanged `tools/refresh_all.py` in this container: baseline 78a23a3 (`/home/user/int_base`) and candidate 85167ba (`/home/user/int_cand`; ee446f5 adds only a sampling optimisation verified to give identical rows). The committed price CSVs (`build/pdfref/backtest/*.csv`) are byte-identical in both trees (combined SHA256 147c3556…) and unmodified by either refresh. Nothing was refitted; `tools/phase3b2_financial_impact.py` only lines up the outputs the scoring code produced. Machine-readable ledger: `docs/phase3b2_financial_impact.json`.

| Output | Baseline → candidate | Verdict/status changes | p < 0.05 crossings |
|---|---|---|---|
| S&P 500 rule backtest (464 rules) | pooled 41,062/80,205 → 41,135/80,375 decided, hit 51.2% vs base 51.1% both | 1: `ta_s25_moon_mercury_5` Consistent → At chance (n 757 → 764, p 0.364 → 0.431) | 0 |
| BSE Sensex rule backtest (464 rules) | pooled 43,926/86,291 → 44,023/86,488, hit 50.9% vs 50.9% both | 0 | 0 |
| S&P walk-forward (2000–13 choose, 2013–26 score) | 11 rules, 8 held, 62% vs 61%, p 0.201 — identical | — | — |
| Sensex walk-forward | 15 → 14 rules, held 8 → 7, 58% vs 57% p 0.318 → 57% vs 57% p 0.409 | `ta_d9_mercury_herschel` leaves the selection: one extra D9 fragment (a fail) moves its 2000–13 p from 0.091 to 0.107, past the frozen 0.10 selection threshold | — |
| Calendar-rule backtest (S&P, Sensex, gold, silver) | identical rule statistics | 0 | 0 |
| Gold 26-year backtest | 7,801 → 7,808 events; 4 rule rows change n/flat/p in the third decimal | 0 | 0 |
| Silver 26-year backtest | 2,684 → 2,691 events; 5 rule rows change | 1: `ta_s35a07_venus_virgo_malefic` Mixed → Failed (n 28 → 29, from the 37-minute 2015-11-02 fragment) | 0 |
| Gold label table (in-sample, 2013, walk-forward, source-only, day shares, recent labels) | identical | 0 | — |
| Silver label table | identical | 0 | — |

Of the 928 rule×market rows in the S&P/Sensex backtest, 716 differ, but 577 of those differ only in the Benjamini–Hochberg q-value (which moves whenever any p-value in the family moves); 139 change counts by one or two events. Every S&P/Sensex/metal conclusion recorded in CLAUDE.md is unchanged: the pooled hit rates stay at chance, both walk-forwards stay at chance, and the gold Moderate/High label statistics feeding the gold trading test are identical (so `gold_trading/run_test.py` does not need rerunning for this change). The two verdict changes and the one walk-forward membership change are marginal threshold effects, reported here as provisional sensitivity, not as evidence for or against any rule.
