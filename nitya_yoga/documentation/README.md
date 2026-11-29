# Financial Astrology – Nitya Yoga Research Engine

An independent research subproject of FinAstro2027. It tests whether predefined Nitya Yoga classifications predict gold direction. It is for research and historical backtesting only: there are no broker connections and no order execution.

| Document | Contents |
|---|---|
| ARCHITECTURE.md | Repository assessment, integration plan, structure, design decisions |
| METHODOLOGY.md | Astronomy, validation, alignment, accuracy, statistics, splits, regimes, performance, reproducibility |
| DATA_SOURCES.md | What data could be obtained, coverage, normalisation, licensing |
| DATABASE_AND_API.md | Schema, migrations and rollback, the logical API and CLI |
| QA_SECURITY_PERFORMANCE.md | Test results, regression before/after, security report, benchmarks |
| RESEARCH_REPORT.md | The sample validated runs and their results |
| sample_runs/ | PDF reports and CSV exports of the published runs |

## Setup
```
pip install -r requirements.txt -r nitya_yoga/requirements.txt
python tools/fetch_ephe.py            # if ephe/ lacks sepl_18.se1 / semo_18.se1
python -m nitya_yoga migrate
```

## User guide
```
python -m nitya_yoga configs                                   # versions available
python -m nitya_yoga calculate research_v1                     # all intervals + validation (about 2.5 min the first time)
python -m nitya_yoga intervals research_v1 2026-11-01 2026-11-30 --class BULLISH
python -m nitya_yoga import parent_daily gcf_daily_settlement  # the parent's daily GC=F settlements
python -m nitya_yoga import yahoo gcf_yahoo_60m --symbol GC=F --interval 60m
python -m nitya_yoga quality gcf_yahoo_60m
python -m nitya_yoga run research_v1_gcf_1d                    # a research run (never overwrites earlier runs)
python -m nitya_yoga run research_v1_gcf_1h
python -m nitya_yoga runs
python -m nitya_yoga export RUN_ID full pdf out/               # also csv/xlsx/json for accuracy, statistics, observations, ...
python -m nitya_yoga dashboard RUN_ID [RUN_ID ...] --out reports/nitya_yoga_dashboard.html
```

- **New configuration:** to change a setting (thresholds, costs, horizons, data), create a new version with `service.create_configuration("research_v1_gcf_1h", "my_version_v2", {...})` or a new YAML file. Existing versions and the frozen classification cannot be edited.
- **Minute-level XAUUSD:** to run the specification as written, import it with `import dukascopy` or `import csv` where reachable, then `run research_v1`.
- **Reading results:** read accuracy against "chance (same mix)" and the corrected q-values, not against 50%.

## Definition of done: status (honest)

| Item | Status |
|---|---|
| Independent module; all 27 yogas; Lahiri explicit; full 2015–2026 coverage; exact, validated transitions; EST/EDT verified | Done and tested |
| Historical XAUUSD from a documented source | **Not met.** XAUUSD sources were unreachable from this environment. GC=F futures (Yahoo hourly; parent daily settlements) are used as a documented proxy; Dukascopy/CSV importers are ready but unverified live |
| Data quality checks; COMEX and NYSE sessions; alignment; horizons; raw and directional returns; bullish/bearish/individual accuracy | Done and tested (on the proxy data) |
| Significance tests; bootstrap; permutation; HAC; BH/Holm; regimes; train/validation/test separation; look-ahead tests | Done and tested |
| Dashboard; calendar; price overlay; exports (CSV/XLSX/JSON/PDF); reproducible runs; security tests; regression suite | Done: a static dashboard and a CLI service layer instead of a web app (the parent has no server or authentication; see ARCHITECTURE.md §4) |
| 1-minute / 5-minute / 15-minute research runs | 15- and 5-minute data (60 days) are imported and selectable in the price overlay; no research run was made on them (too short). 1-minute: data unavailable |
| No fabricated or placeholder results | Met: every number shown comes from a stored run; with no run the dashboard shows a pending state |
