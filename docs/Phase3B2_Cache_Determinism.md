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
