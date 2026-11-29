# Calculation and research methodology

## 1. Astronomy
- **Positions:** Swiss Ephemeris 2.10.03 (pyswisseph) with the JPL-based compressed files `sepl_18.se1` and `semo_18.se1` (SHA-256 recorded with every run). Positions are geocentric and apparent (light time, aberration and nutation: the Swiss Ephemeris default). A fallback to the Moshier theory raises an error instead of returning lower-accuracy positions.
- **Sidereal frame:** `SE_SIDM_LAHIRI`, set explicitly before every call, because the sidereal mode is process-global. Sidereal longitudes come directly from `SEFLG_SIDEREAL`, which Swiss Ephemeris forms as the apparent tropical longitude minus the *true* Lahiri ayanamsa (mean ayanamsa + nutation in longitude). The ayanamsa is therefore applied exactly once, and the identity sidereal = tropical − ayanamsa is checked on every interval (error < 0.001″).
- **Yoga:** Y = (Sun + Moon) mod 360; number = floor(Y / 13°20′) + 1, clamped to 1–27; 360° normalises to 0°.
- **Transitions:** the combined longitude is sampled every 2 hours and unwrapped, so it increases monotonically. It rises 12.8–15.4°/day, and the shortest yoga lasts about 19.5 h, so a 2-hour step contains at most one boundary (asserted). Each crossing of k·13°20′ is solved by bisection until the bracket is under 0.01 s; the measured maximum is 0.007 s. Every transition is verified (the yoga 1 s before ≠ the yoga 1 s after, advancing by one, with 27 → 1). Intervals are complete transition-to-transition spans. The search extends 3 days beyond the period, so the first and last intervals are complete.

## 2. Validation (validation.py)
- **Structural:** continuity, sequence, duplicates, overlaps, durations (19–27 h), count against the total advance, boundary longitude at each start, and the identity check.
- **Independent implementation:** astropy 8 built-in ephemeris (ERFA Earth for the Sun; a truncated ELP2000-82 series for the Moon), apparent longitudes in the true ecliptic of date. From these the independent check subtracts a Lahiri ayanamsa rebuilt from its definition: 23°15′00.658″ true ayanamsa at 1956-03-21 0h, minus that date's nutation, plus IAU 2006 general precession, plus IAU 2000A nutation from ERFA. Every transition is re-solved by bisection. No Swiss Ephemeris code is involved.
- **Published reference:** the yoga boundary times printed in the 2026 document (a Lahiri panchanga, IST, to the minute; rules B96 and B56).
- **Result for 2015-01-01 – 2026-11-28 (4,626 transitions):**
  - All 4,626 transitions independently verified: maximum difference 19.2 s, mean 0.05 s, 99th percentile 13.2 s.
  - Sun within 0.77″ and Moon within 13.2″ of the independent values; the ayanamsa differs by a constant 0.14″.
  - All 14 printed boundaries match within 64 s.
  - Structural failures: 0.

## 3. Market data and sessions
See DATA_SOURCES.md. Timestamps are stored in UTC (epoch seconds) and displayed in America/New_York with EST/EDT from the time-zone database. Sessions are `comex_globex_v1` (primary) and `nyse_v1` (secondary). Using COMEX hours for XAUUSD is a research convention: XAUUSD is an OTC instrument.

## 4. Alignment (alignment.py)
- **Timed prices:** an intraday bar gives its open at its start and its close at its end; a daily settlement gives one price at 13:30 ET. A price is executable for a session when its instant lies inside an open window.
- **Entry:** the first executable price at or after the yoga start. The observation is ineligible if that price arrives after the yoga has ended (market closed for the whole yoga).
- **Exits:**
  - Elapsed H: the first executable price at or after entry + H.
  - Trading H: the first price at or after H open-session hours after the entry.
  - Full yoga: the last executable price strictly before the yoga ends. This is a retrospective interval measure, not a signal.
  - Next session: the last executable price at or before the close of the session after the entry's session.
- **Delays:** entry and exit delays are recorded, and so is the reason for every ineligible observation.
- **No look-ahead:** the yoga's classification is known at its start, and nothing after the entry instant decides the entry. This is tested by perturbing future prices, comparing entries across horizons, and checking that entry ≥ start for all observations.
- **Bid/ask data:** long trades enter at the ask and exit at the bid; shorts do the reverse; accuracy uses mid prices. **Last-trade and settlement data:** returns are price-basis returns, labelled as not executable.

## 5. Returns and accuracy (backtest.py)
- **Returns:** simple % = (exit/entry − 1)·100; log = ln(exit/entry); directional = raw × direction (bullish +1, bearish −1, neutral 0).
- **MFE/MAE:** taken from bars lying fully inside the holding window, as both % and USD. They are not computed for daily settlements, which have no timed intraday path.
- **Outcome at threshold t:**
  - correct when direction × return > t;
  - incorrect when it is < −t;
  - neutral otherwise (for t = 0, only an exactly unchanged price).
- **Accuracy** = correct / (correct + incorrect). Neutral outcomes, exclusions and coverage are always reported; neutral yogas are reported separately (up share, mean return).
- **Thresholds:** the primary threshold is 0.00%; sensitivity thresholds are 0.05%, 0.10% and 0.25%. They are fixed in the configuration, never changed between runs.
- **Chance:** as well as the specification's 50% baseline, every accuracy is compared with *chance for the same bullish/bearish mix*: what such calls would score given gold's up share in the same rows (session, horizon, period). Gold rose in most of 2015–2026, so a bullish-leaning list beats 50% for that reason alone. A Poisson-binomial p-value gives the significance against chance.

## 6. Statistics (stats.py)
- **Wilson** 95% intervals for proportions.
- **Exact binomial tests:** H0 accuracy = 50%, H1 > 50% (plus a two-sided version).
- **Cluster bootstrap** by New York trading day and by ISO week: 10,000 replications, seeded, percentile intervals.
- **Two permutation nulls:**
  1. 10,000 random choices of 3 bullish and 5 bearish yogas among the 27. This preserves the time structure, session structure, observation counts and class proportions exactly; only which yogas carry the labels changes.
  2. All circular shifts of the yoga sequence relative to the prices (exhaustive).
- **Newey–West HAC** t-test of the mean directional return. The lag is the larger of the Newey–West rule and the holding period divided by the spacing between calls, so overlapping observations are not treated as independent.
- **Other checks:** autocorrelation of directional returns at lags 1–5, and a non-overlapping subsample.
- **Multiple testing:** Benjamini–Hochberg and Holm across the whole family: every group (8 yogas, bullish, bearish, all eight) × horizon × session × threshold × period with at least 10 decided calls. That is 3,872 tests in the daily run and 2,072 in the hourly run. The primary family (all eight yogas, threshold 0, per session × horizon × period) is also corrected on its own.
- A nominal p < 0.05 that fails the correction is reported as exploratory, never as a finding.

## 7. Splits, regimes, performance, comparisons
- **Splits:** training 2015–2020, validation 2021–2023, final test 2024-01-01 – 2026-11-28, assigned by the yoga's New York start date. Nothing is fitted: the classification is frozen, so no period can tune anything. Changing test-period prices leaves earlier results unchanged (tested).
- **Regimes** at entry, from daily settlements strictly before the entry instant:
  - Trend: last settlement vs SMA50/SMA200 → bull, bear or sideways.
  - Volatility: 20-day realised volatility vs its trailing 252-day median → high or low.
  - Momentum: |20-day return| vs its trailing 252-day median → strong or weak.
- **Performance:**
  - Non-overlapping trades, compounded, shown gross and under three cost scenarios in USD/oz round trip: 0; 0.30 + 0.10; 0.60 + 0.30. The costs are labelled assumptions.
  - Metrics: profit factor, expectancy, maximum drawdown, Sharpe and Sortino (annualised by trades per year; risk-free 0%, configurable), and the same trades taken always long for comparison.
  - Price-basis results are marked not executable.
- **Comparison models**, on the same observations and scored with McNemar's exact test: random 50/50 (seeded), always up, bullish-only, bearish-only, previous-session momentum, SMA50 trend, trailing 60-day drift, and the up share in neutral-yoga periods.

## 8. Reproducibility
- **Fingerprint:** a run's fingerprint is the hash of the configuration (with classification), the calculation set (astronomy settings, period, ephemeris files, software version), the price rows used, the regime data and a hash of the engine's source files.
- **Provenance:** the run also records its git commit, library versions, seed, costs, thresholds and horizons.
- **Duplicates:** an identical completed run is returned instead of being recomputed.
- **Immutability:** completed and failed runs cannot be changed or deleted (SQLite triggers), and their artifacts are written once and made read-only. The same inputs produce byte-identical results apart from IDs and timings (tested).
