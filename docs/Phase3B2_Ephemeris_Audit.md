# Phase 3B.2 — Swiss Ephemeris audit

**Implemented:** production calculations now require the three reviewed
1800–2399 CE files, verify their SHA-256 against a shared manifest, and
inspect actual returned Swiss-backend flags rather than merely requesting
them. Direct entry points have been partially converted to checked calls;
the static inventory reports remaining usage.

**Known limitation:** the NYSE 1792 natal chart predates the supplied files.
The strict backend check may fail historical calculations that previously
used Moshier without attribution. This is a scientific compatibility decision,
not permission to synthesize or silently replace natal positions. Compare an
authentic historical file or explicitly isolated fallback research variant
before production changes.

**Not yet established:** complete cold/warm/process-order equivalence
across every standalone script and report. The source-code call inventory
is not proof of execution-order independence.

## Independent root offsets, 2026-12-16
Original Phase 3B sky.py (direct Swiss, no FinAstro imports) vs production solar windows, 1,261 windows: baseline |offset| max 28.94 s (median ≈9.8 s), candidate max 1.00 s (median ≈0.36 s, whole-second rounding), zero session changes. All 15 new or >60 s moved metal-capture boundaries within 1 s of an independent sign/nakshatra root; K-B2 2006 end equals the full-Moon root (04:48:07.568 ET). Scope: these windows and cases only, not catalogue-wide completeness.
Sampled candidate boundaries (gold capture, 106 with a sign or nakshatra root) are all within 1.0 s of an independent root, against 1–28 s late for 99 of them at baseline.
