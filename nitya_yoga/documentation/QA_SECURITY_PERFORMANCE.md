# Test results, security report and performance benchmarks (29 Nov 2026)

## Tests
`python -m pytest -q tests/` covers the whole repository: the parent project's suite plus the engine tests.

| | Before this work | After |
|---|---|---|
| Full suite | 106 passed | **170 passed** (106 existing, unchanged, plus 64 new), 101 s |
| Engine tests only (`tests/test_nitya_yoga_*.py`) | — | 64 passed, 36 s |

| File | What it proves |
|---|---|
| test_nitya_yoga_astronomy.py (20) | Lahiri applied once and its J2000 value; yoga numbers at every boundary and at the 0/360 rollover; all 27 names; frozen classification; transitions exact to < 0.01 s and verified; 27 → 1 rollover; continuity and counts over 2015–2026; two transitions in one New York day; leap days (2016, 2024), DST days (8 Mar and 1 Nov 2026), month-end and year-end coverage; EST/EDT offsets; independent astropy recomputation; 2026-document reference; configuration validation and versioning; refusal of the Moshier fallback; table constraints |
| test_nitya_yoga_market.py (11) | Yahoo parsing (nulls dropped, bar ends, no fabricated bid/ask); settlement timing across DST; Dukascopy bi5 decoding and bid/ask merge on synthetic files; CSV offsets, columns and size limit; idempotent storage and conflict counting; quality flags (duplicates, invalid OHLC, zero price, out-of-session, missing bars, discontinuities, missing bid/ask, spreads); NYSE holidays and early closes; COMEX windows across DST, holiday halts, trading-time arithmetic, maintenance break |
| test_nitya_yoga_stats.py (7) | Wilson, exact binomial, Poisson-binomial, BH, Holm, Newey–West, cluster bootstrap, ACF and McNemar against known values |
| test_nitya_yoga_backtest.py (12) | Entry exactly at the transition and between bars; yoga inside a closure; entry and exit during closures; elapsed vs trading horizons; full-yoga and next-session exits; end of data; return formulas; bearish direction and excursions; bid/ask execution; thresholds and neutral outcomes; counting of neutral and excluded observations; non-overlapping trades; costs |
| test_nitya_yoga_lookahead.py (6) | No entry before the transition and every exit after its entry; the same entry for every horizon (the full-yoga horizon cannot move it); future prices cannot change entries or classifications; regimes and baselines read only the past; test-period data cannot change training results; no fitted parameters |
| test_nitya_yoga_integration.py (9) | Migrations and rollback; a full run with provenance; immutability triggers and read-only artifacts; duplicate-run prevention; identical results for identical inputs; failed runs recorded and the lock released; all export kinds and formats; formula-injection protection and path validation; service input validation; dashboard class codes |

**Defects found and fixed while testing:**
1. The dashboard derived class codes from the first letter of the classification, and BULLISH and BEARISH share it. Bearish yogas were shown green. Fixed, with a regression test.
2. Uncommitted code changes could produce the same run fingerprint. A source-file hash was added.
3. The calculation-set key omitted the period.
4. `tests/test_shadbala.py` left Swiss Ephemeris in Raman mode for later tests (fixed in the previous change); the engine also sets Lahiri itself.
5. The dashboard's month view was quadratic in the number of intervals (the page did not load). Fixed.

## Security report
- **No network service.** The engine opens no ports; access goes through the local CLI, the same trust model as the parent project.
- **SQL:** every query is parameterised; identifiers come from fixed lists.
- **Inputs:**
  - Names, run IDs, dates, page sizes, export kinds and formats are validated (service.py).
  - Configuration files are loaded with `yaml.safe_load` and schema-validated.
  - Classification files must lie in the config directory.
- **File imports:** CSV files are limited to 512 MB, need explicit UTC offsets and are read as data only. Downloads are restricted to `https://` URLs; raw responses are stored by content hash.
- **Exports:** text cells beginning with `= + - @`, a tab or a carriage return are prefixed with `'` in CSV, XLSX and the dashboard's CSV download. Output names are fixed per run, and run IDs are pattern-checked and resolved inside the runs directory (no path traversal).
- **Dashboard:** all embedded text goes through `esc()`, and the JSON payload escapes `</`. There are no external scripts or network requests, and no trading controls.
- **Secrets:** none used or stored. Yahoo needs no key; Dukascopy is public.
- **Integrity:** an append-only audit log, immutable completed and failed runs (triggers), read-only artifacts, and a lock file against duplicate concurrent runs. Failures are recorded as `failed` with the error, never marked successful.
- **Static analysis:**
  - pyflakes: clean.
  - `ruff check --select B,S,E9,F`: clean, after fixes. The suppressions are S101 (asserts in tests), S311 (seeded non-cryptographic RNG for statistics), S603/S607 (the fixed `git` call) and S608 (SQL built only from fixed column lists).
- **Dependencies:** numpy 2.5.3, pandas 3.0.5, openpyxl 3.1.5, reportlab 5.0.1, PyYAML 6.0.3, pyswisseph 2.10.03 and astropy 8.0.3 (validation only). An online vulnerability scan (pip-audit / OSV) could not be run from this environment. Run `pip-audit -r nitya_yoga/requirements.txt` where the OSV API is reachable.
- **Not applicable here:** authentication, role-based access and rate limits, because there is no server. A future HTTP layer must add them before exposing `service.py`.

## Performance benchmarks (measured on this container: 4 vCPU, 15 GB)

| Task | Time |
|---|---|
| All yoga transitions and intervals 2015-01-01 – 2026-11-28 (4,626 transitions, solved to < 0.01 s) | 2.1 s |
| Independent validation of all 4,626 transitions (astropy) plus structural and published checks | 140–146 s, cached per calculation set |
| Yahoo 60-minute import (13,745 rows fetched, parsed and stored idempotently) | 1.0 s |
| Parent daily file re-import (6,587 rows, idempotent) | 0.04 s |
| Data-quality report, 60-minute dataset | 0.05 s |
| Daily run, full: alignment 1.0 s, accuracy tables 10.5 s, statistics (10,000 bootstrap replications ×2 clusterings, 10,000 permutations plus all circular shifts, per session × horizon × period) 18.0 s; 110,904 observations | 181 s (35 s with validation cached) |
| Hourly run (validation cached) | 23.5 s |
| Paginated interval query (200 rows) | 0.013 s |
| Dashboard (2 runs, 4.2 MB): load and render in headless Chromium | 0.9–1.0 s |

**Scaling to 1-minute data** (about 4.3M rows) has not been measured, because the data was unavailable. Alignment is O(n log n) via sorted arrays and binary search. The per-point session check is a Python loop and is expected to take tens of seconds at that size.
