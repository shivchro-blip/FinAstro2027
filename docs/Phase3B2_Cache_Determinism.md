# Phase 3B.2 — Cache compatibility audit

**Gate not yet passed.** Existing persistent caches require provenance
verification before reuse after changes to astronomical boundaries or
ephemeris backend. A matching timestamp alone is not enough.

Key dependencies: Swiss backend and actual returned calculation flags;
checksums of `sepl_18.se1`, `semo_18.se1`, `seas_18.se1`;
Lahiri and mean-node policy; source-rule implementation revision; cache schema;
calendar version, data range and upstream file digests.

Known risk: `tools/combined_probability.py` checks modification times for
`market_label_history.json.gz`; this does not fully identify source and
backend dependencies. `market_events_2000-2026.json.gz` has historically
been reusable without an audited scientific fingerprint.

Required decision: introduce versioned metadata beside affected caches,
enforce compatibility before reuse and regenerate in staging. Do not
silently trust old cache contents, but do not overwrite production archives.
A complete warm/cold-process numerical comparison is still required.

## Implemented in draft PR #98

The generated `market_events_2000-2026.json.gz` cache now receives a
versioned sidecar, with SHA-256 of the cache itself and the exact source,
configuration and 2000–2027 astronomical inputs. `backtest_market.py`
rejects unversioned or stale caches; `refresh_all.py` regenerates them
rather than trusting their modification date. Cache writing is atomic and
gzip output has a fixed header timestamp.

This safeguard covers the general-market event cache only. The combined
probability's market label history and other caches still need separate
provenance migration and cold/warm replay. No old published archive was
replaced by the source-code commit.

## Cold-build determinism, 2026-12-16 (Workstreams C/D, local)
`tools/build_year.py 2006` was built cold twice per revision in fresh processes with different PYTHONHASHSEED (1 / 987), TZ (UTC / Asia/Kolkata), working directory and `LC_ALL=C`. All four outputs, plus the copies each full refresh built inside its own run, are byte-identical: JSON SHA-256 304c3955…, summary 55a88955…, 6,787 records. All 29 astronomy year layers 1999–2027 built by the two independent full refreshes are byte-identical between baseline 78a23a3 and candidate (e.g. 1999 1f13d75d…, 2027 dc62a71c…). The Phase 3B.2 changes therefore act only in the detector sampling and refinement layer (`finastro/pdfref/engine.py`), not in the astronomy cache. Still open: cache sidecar migration for previously published caches and numerical replay of the label-history caches across processes.

## Closure update — 18 Dec 2026
See [Phase 3B.2 closure audit](Phase3B2_Closure.md) §5. The gate is closed for the caches reused across refreshes, on the closure branch:
- the sidecar now includes the installed Swiss library version (schema v3);
- the calendar verdict cache gained a sidecar.

Evidence: three independent cold builds of the market-event cache are byte-identical (`570635ef…`), and so are two of the market label history (`6ec5d53d…`). Verdict caches have the same rows and identical bytes across seed, TZ, locale and cwd, and give a byte-identical `calendar_rules_backtest` output. Still without a sidecar: the git-ignored astronomy layers 1999–2024 and the per-refresh metal label histories and day caches (R-1, R-2).
