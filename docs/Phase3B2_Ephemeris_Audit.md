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
