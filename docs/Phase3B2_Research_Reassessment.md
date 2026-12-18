# Phase 3B.2 — Reassessment of earlier research (Workstream G, B2-EVIDENCE-11)

Implementation self-assessment, not independent acceptance. No refit, no parameter search, no new hypotheses, no Phase 3C outcomes. Original reports (`docs/Phase3A.md`, `docs/Phase3B*.md`, the Phase 3B evidence ZIP and `docs/phase3a_a10.csv`) are preserved unchanged.

## Evidence used
1. **Original Phase 3B pipeline replay** (16 Dec): the evidence-ZIP pipeline re-run at 40433ac reproduced 29/29 checksummed outputs; at baseline 78a23a3 and candidate code 2261f1f all Phase 3B statistics files are byte-identical (Statistical_Results, Benchmark_Comparison, Decisions, Replication, Robustness, Chronology, Nakshatra_Comparison).
2. **Full production refresh** (17 Dec, `docs/Phase3B2_Integration.md`): the 26-year gold backtest from each tree's own `refresh_all.py`, same prices and Swiss files. For each research rule below, the event count, entry/exit dates, entry/exit closes, return, outcome and the nakshatra × outcome table are compared.
3. **Financial impact ledger** (`docs/phase3b2_financial_impact.json`) and the output-tree comparison (`docs/phase3b2_output_compare.json`).

## Results

| Research item | Original finding (preserved) | Events base → cand | Financial fields | Subset table | Classification |
|---|---|---|---|---|---|
| U1 (user note, Sun in Venus/Mercury/Jupiter nakshatras) | 114/205 vs annual 56.53%, seasonal 55.94%; no established edge | 234 → 234 | identical | star × outcome identical | **Unchanged** |
| U1 Mercury group | 43/66 vs seasonal 62.31% | subset of U1 | identical | identical | **Unchanged** |
| U1 Revati | 18/21 vs seasonal 76.40% (all 650 controls exposed; seasonal Holm p 1.00) | subset of U1 | identical | identical | **Unchanged** |
| §34 A10 inclusive (production) | 30/61 vs 55.38%; ledger 70/70 | 70 → 70 | identical | identical | **Unchanged** |
| §34 A10 aspect-only (research variant) | Phase 3A 55/106 vs 54.98% | not produced by production code | — | Phase 3B independent-root windows (`P A10 aspect only`, Pushya) byte-identical on replay at f053e89 | **Partly resolved**: the Phase 3B replication of this variant (independent `sky.py`, no application imports) is unchanged; the Phase 3A 122-segment generator is not in the repository, so that table row cannot be replayed directly |
| U3 (Sun in Saturn/Rahu nakshatras) | complete 59/132 vs seasonal 42.44% | 157 → 157 | identical | identical | **Unchanged** |
| U3 Pushya / Anuradha / Ardra | 8/23 vs 38.07% / 8/21 vs 29.69% / 15/20 vs 64.69% | subsets of U3 | identical | identical | **Unchanged** |
| B1 (§34 B1, Sun in Anuradha with benefic) | complete 10/25 vs 35.37% | 38 → 38 | identical | identical | **Unchanged** |
| K-B1 (karaka rule, feeds gold labels) | at chance (CLAUDE.md) | 362 → 362 | identical | — | **Unchanged** |
| Gold Moderate/High labels (gold trading test input) | passed both halves; promising, not proven | label tables identical | — | — | **Unchanged**; `gold_trading/run_test.py` need not be rerun for this change |
| Combined probability (60-day model) | out of sample at chance (November review) | `combined_probability_60d_ET.json` byte-identical after stripping stamps, in both refreshes and after the direct-caller fix | — | — | **Unchanged** (previously blocked) |
| S&P / Sensex rule research | pooled at chance | see Financial Impact | 139 rule rows change by 1–2 events | — | **Conclusions unchanged**; one S&P status (Moon–Mercury 5/9) and the Sensex walk-forward membership change at frozen thresholds — provisional sensitivity |
| Silver `ta_s35a07` | Mixed | 28 → 29 | one new 37-min fragment | — | **Changed** verdict Mixed → Failed (no silver label effect) |

Onset timestamps of the gold research events move by 0 to −28 s (the 30 s grid bias removed); because every entry, exit and outcome is identical, the Phase 3A matched-control statistics (annual and seasonal panels built from entry dates, circular-block bootstrap, seed 34010) take identical inputs. They were **not re-executed**; the statement that they are unchanged is an inference from input identity, not a rerun.

## What remains open
- A10 aspect-only variant: the Phase 3B evidence ZIP's independent root script `sky.py` (Swiss longitude roots with `brentq`, asserts `FLG_SWIEPH`, imports nothing from the application) was replayed on 17 Dec with `FINASTRO_ROOT` set to the PR tree (f053e89, same pinned files). `windows.csv` (SHA-256 399fc3bd…) and `solar_boundaries.csv` (2d3880f9…) are byte-identical to the archived evidence, so every Phase 3B statistic for `P A10 aspect only` stands. The variant cannot be affected by this phase's code changes, because it never uses the window engine or the direct callers. The Phase 3A generator for its 122 segments is still not in the repository; that row is preserved as reported and is not re-derived.
- Phase 3A statistics: inference only (inputs identical); a rerun of the accepted protocol would turn this into direct evidence.
- K-B2 (`user_k_b2_sun_aspected_by_benefic`): n 488 → 489, one flat added; verdict unchanged. Broader source wording on eligible benefics is not authenticated.

No earlier conclusion that failed to show an edge is changed by this phase, and no new edge is claimed.

## Closure update — 18 Dec 2026
The Phase 3A A10 aspect-only generator (122 segments, 55/106) and the matched-control code (seed 34010) were searched for in every ref, PR branch, CI artifact and the Phase 3B evidence ZIP, and in this session's history. **They are not recoverable.** The limitation stands (R-6 in [Phase 3B.2 closure audit](Phase3B2_Closure.md)). Combined-probability parameters, kept layers and weights are identical across the pre-phase, PR #98 and main code.
