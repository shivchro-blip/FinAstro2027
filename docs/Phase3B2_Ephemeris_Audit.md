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

## Direct-caller backend audit and the 1792 coverage exception, 2026-12-17 (Workstream C)
**Coverage.** The pinned `sepl_18`/`semo_18` files start at 1800-01-01 00:07:52 UT (JD 2378496.5055, measured by bisection on the returned flag). The NYSE (1792) and USA (1776) reference charts fall before it. Explicit Moshier and the baseline's silent fallback give bit-identical planet longitudes at JD 2375712 (the mean node differs by 3×10⁻⁷°, so it stays on the checked path, which returns the analytic node with the Swiss flag).

**Defect found by the full refresh and fixed.** `tools/new_sources_test.py` was routed through `calc_ut_checked` in a287578 and then failed on the 1792 chart, stopping the production refresh at step 58. Fixed with `ephem.calc_ut_before_pinned_files` (explicit, audited, refuses covered dates); see `docs/Phase3B2_Integration.md`. The same tool at the baseline had never set an ephemeris path, so every date (2000–2027 included) was silently Moshier; with the checked path its event times move by 0.1–3 s (e.g. a 2002 Mars nakshatra entry 04:45:56.93 → 04:45:55.87 UT). Verified: Moshier at the baseline time and Swiss at the candidate time give the same Mars longitude to 10⁻⁷°.

**Direct callers.** A process-level hook (`tools/phase3b2_swe_audit_hook.py`, loaded as `sitecustomize`) wrapped `swisseph.calc_ut` in each of the 15 tools that call it directly and counted results whose returned flags lack `FLG_SWIEPH` without an explicit Moshier request. Ledger: `docs/phase3b2_direct_caller_audit.json`.

| Tool | Calls | Silent Moshier (baseline) | Silent Moshier (candidate) | First fallback |
|---|---|---|---|---|
| doc_dec2026_check | 3,585,879 | 3,585,879 | 3,585,879 | 2000-11 (all dates) |
| dasha_combinations | 1,730,466 | 1,520,364 | 1,520,364 | 1776 chart, then transits |
| author_forecasts | 275,030 | 250,193 | 250,193 | 2026 |
| global_predictions | 277,147 | 252,312 | 252,312 | 2026 |
| jupiter_saturn_gold | 163,948 | 163,948 | 163,948 | all dates |
| solar_return_engine | 125,308 / 125,313 | 116,991 | 91,308 | 1792 chart |
| nyse_charts | 39,763 | 37,353 | 37,353 | 1792 chart |
| combined_probability | 379,010 / 379,012 | 13,530 | 13,530 | 1776 chart |
| kartari_jan2027 | 2,488 | 2,488 | 2,488 | all dates |
| kartari_test | 616 | 616 | 616 | all dates |
| dasha_transits | 190 | 157 | 157 | 1776 chart |
| new_sources_test | 1,940,864 | (all, no path set) | 0 (14 explicit pre-1800) | — |
| build_bs41_model, yoga_claim, western_timing_rules | — | 0 | 0 | — |

**Status: FAIL (demonstrated, pre-existing).** 11 production tools still silently use Moshier for some or all dates in the candidate, including present-day transits. They never set the ephemeris path themselves, so they get the Swiss files only on calls made after some imported module has initialised `finastro.ephem`; counts are identical at baseline and candidate except solar_return_engine (116,991 → 91,308). Differences against the pinned files are arc-second level (event times of seconds), the same class as the new_sources_test change above. Corrective action: route each through `calc_ut_checked` / `calc_ut_before_pinned_files`, then compare their outputs before and after; scheduled as the next work unit.

**Fixed, 2026-12-17.** `finastro.ephem.calc_ut_auto` is a drop-in for `swisseph.calc_ut` in tools: checked pinned Swiss files from 1800, the explicit audited Moshier route before 1800 for planets, and the checked path for the analytic nodes at any date. All 13 production tools that called `swisseph.calc_ut` directly now use it (the 11 above plus `yoga_claim` and `western_timing_rules`, which already set the path). Re-audit in a disposable candidate tree: 0 silent fallbacks in all 13; explicit pre-1800 calls only for the 1776/1792 charts (e.g. nyse_charts 63, dasha_combinations 49,734, combined_probability 13,530). Output effect, same inputs, before vs after the fix: identical for 10 tools and the market label history; `jupiter_saturn_gold` future event times move 4–22 s; `nyse_usa_charts` 12 displayed arc-minutes tick over (return Sun 27°17′ → 27°18′, ascendant 28°38′ → 28°39′); `solar_return_engine` two 2027 monthly return times move by one minute (2027-01-20 16:02 → 16:03, 2027-03-21 06:21 → 06:20). Regression tests: `test_calc_ut_auto_routes_by_pinned_coverage` and `test_direct_tools_do_not_call_swisseph_unchecked` (independent checker tools with their own path, hash and flag checks are allow-listed). `finastro/pdfref/shadbala.py` calls `swisseph.calc_ut` after `ephem.init()` (Swiss path set) without checking returned flags; it was not in the audited tool set and is recorded as a remaining low risk. Status: direct-caller silent fallback FIXED for tools; full-refresh effect on downstream pages is measured in the final-revision refresh.


**Final-revision refresh, 17 Dec.** In the end-to-end refresh of f053e89 the direct-caller fix shows one effect the isolated before/after run did not: `doc_dec2026_compare_ET.json` now gives Jupiter's entry into Magha as 2026-10-31 12:03 IST instead of 12:02 (printed source: 12:02). An independent Swiss root puts the ingress at 12:02:43 IST (Moshier 12:02:10); the tool reports the first whole minute after the root, so 12:03 is the correct Swiss value at its stated resolution and the one-minute "difference" from the printed document is a rounding convention. All other effects match the list above. Evidence: `phase3b2_final_refresh.json`.

## Closure update — 18 Dec 2026
`finastro/pdfref/shadbala.py` and `bs41_model.py` now use `ephem.calc_ut_checked` (branch `phase3b2/closure-audit`, `8a0e001`). Over 2000–2027, 470,442 calls came from the pinned files. With the Swiss path changed in-process, the old code returned Moshier silently; the new code raises. Outputs are bit-identical (sha256 `d22efa88…`). A Raman chart no longer leaks its ayanamsa. The remaining calls that cannot report a backend (`rise_trans`, `houses_ex`, eclipses) are listed in [Phase 3B.2 closure audit](Phase3B2_Closure.md) §5 (R-4).
