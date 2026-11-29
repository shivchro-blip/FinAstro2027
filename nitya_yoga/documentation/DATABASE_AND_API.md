# Database schema and API

## Database (SQLite, `build/nitya_yoga/nitya_yoga.sqlite`)
Migrations live in `nitya_yoga/migrations/` (`0001_initial.up.sql` and `.down.sql`) and are tracked in `schema_migrations`.
- Apply: `python -m nitya_yoga migrate`.
- Roll back: `python -m nitya_yoga rollback --to 0` (drops only Nitya Yoga tables).
- Every connection enables foreign keys; every query is parameterised.

| Table | Key | Purpose |
|---|---|---|
| research_projects | project_id | Research project |
| yoga_classifications | classification_version | Frozen classifications with content hash |
| research_configurations | configuration_id, unique config_version | Configuration snapshots. A version whose hash changes is refused |
| market_data_sources | source_id, unique dataset | Provider, symbol, interval, price basis |
| market_data_imports | import_id | Each import: raw SHA-256, path, rows seen / inserted / conflicting / null-dropped |
| market_data | (source_id, ts_start), WITHOUT ROWID | Bars and points, UTC epoch seconds; bid/ask/volume nullable |
| market_sessions | (session_version, open_utc) | Session windows (schema provided for exporting schedules) |
| astronomical_positions | (calc_set, jd_ut) | Sun/Moon tropical and sidereal, ayanamsa, combined, at each transition |
| yoga_intervals | (calc_set, start_utc) | Every interval with all fields of the specification. CHECK on number 1–27, class and end > start |
| validation_results | validation_id | Astronomical validation reports per calculation set |
| data_quality_reports | report_id | Quality report per dataset snapshot (data SHA-256) |
| research_runs | run_id | Status, fingerprint, provenance JSON, results SHA-256, artifacts, error |
| aligned_observations | (run_id, obs_id) | Every observation, eligible or not, with its reason |
| backtest_results | (run_id, result_key) | Accuracy and performance rows |
| statistical_results | (run_id, test_key) | Primary tests with p, BH and Holm |
| audit_logs | audit_id | Append-only log of configurations, imports, calculations, runs |

**Triggers:**
- Final runs (completed, failed, cancelled) cannot be updated or deleted.
- Observations, results and statistics can only be added to a running run, and are never updated or deleted.
- The audit log is append-only.

## API (service.py; CLI `python -m nitya_yoga`)

| Logical endpoint | Function | CLI |
|---|---|---|
| GET /nitya-yoga/configuration | `get_configuration(name)`, `list_configurations()` | `config NAME`, `configs` |
| POST /nitya-yoga/configuration | `create_configuration(base, new_version, changes)`: new file only; classification immutable | — |
| POST /nitya-yoga/calculate | `calculate(name, with_independent=True)` | `calculate NAME` |
| GET /nitya-yoga/intervals | `get_intervals(name, start, end, page, page_size≤1000, classification)` | `intervals NAME START END` |
| GET /nitya-yoga/transitions | `get_transitions(...)` | — |
| POST /nitya-yoga/market-data/import | `import_market_data(source, dataset, ...)`: idempotent | `import yahoo|parent_daily|csv|dukascopy DATASET` |
| GET /nitya-yoga/data-quality | `get_data_quality(dataset, session)` | `quality DATASET` |
| POST /nitya-yoga/backtest/run | `run_backtest(name, force_new=False)` | `run NAME [--new]` |
| GET /nitya-yoga/backtest/results | `get_results(run_id)`, `list_runs()` | `runs` |
| GET /nitya-yoga/backtest/yoga-performance | `get_yoga_performance(run_id, session, horizon, split, threshold)` | — |
| GET /nitya-yoga/backtest/statistics | `get_statistics(run_id)` | — |
| GET /nitya-yoga/backtest/out-of-sample | `get_out_of_sample(run_id)` | — |
| GET /nitya-yoga/backtest/export | `export_run(run_id, kind, fmt, out_dir)` | `export RUN KIND FMT DIR` |

**Validation:**
- Names must match `^[a-z0-9_]{3,64}$`.
- Run IDs must match `^NY\d{8}T\d{6}Z-[0-9a-f]{8}$`.
- Dates are ISO; page ≥ 1 and page_size ≤ 1000.
- Export kinds and formats come from fixed lists, and output names are fixed per run.

Errors raise `ValidationError`; the CLI prints `invalid request: …` and exits with code 2.
