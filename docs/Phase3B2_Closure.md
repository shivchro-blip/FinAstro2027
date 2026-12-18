# FinAstro2027 — Phase 3B.2 closure and production-readiness audit

**Status: implementation self-assessment by the same agent that built Phase 3B.2. It is not independent acceptance.** The reviewer-owned files (`coordination/ACCEPTANCE.md`, `REVIEW.md`, `TASKS.md`) keep their entries; this audit only appends labelled notes to them.

| | |
|---|---|
| Audit dates | 17–18 Dec 2026, two local containers (4 vCPU), not CI |
| Latest main | `d99018e47a6556d8458b9678a4b6a4eb1c2fa1f6` (PR #99 merge, 17 Dec 14:56 UTC); tree `b5c0ab42…`, identical to PR #99 head `7428d46` |
| Merge history | PR #98 → `4250967` (17 Dec 12:56 UTC, merge commit of `f1da86b`); PR #99 → `d99018e` |
| Corrections | branch `phase3b2/closure-audit` (from `d99018e`): `8a0e001`, `cdc57f8`, `15b3d28` and this documentation commit; **not merged** |
| Environment | Python 3.13.18, pyswisseph 2.10.03, astropy 8.0.3, pinned `sepl_18` / `semo_18` / `seas_18` (hashes verified) |

Machine-readable evidence from this audit:
- `phase3b2_closure_screens.json`: the shadbala backend screen and the independent-ephemeris primitives screen.
- `phase3b2_closure_protected.json`: protected outputs, prices, the analysis log and the 2027 call files, from git.
- `phase3b2_closure_benchmark.json`: the controlled benchmark and profile.
- The evidence ZIP `FinAstro_Phase3B2_Evidence.zip` holds these together with the pytest JUnit report, scripts and logs.

## 1. Completed requirements

| Task | Result |
|---|---|
| 1. Evidence review | Every Phase 3B.2 document and coordination file was re-read against its JSON evidence. Seven classifications are tightened in §9 (scoped or decision-based rather than verification), and two references pointed at evidence that was never committed (§2, D-4). |
| 2. Latest main | Main is `d99018e`. A fresh worktree on main gave **332 passed, 1 skipped**; the CI regression on the tree-identical PR #99 head gave the same. PR #99's integration (miss tracker feed, the kept `cache_identity` check in `refresh_all.py`, price updates) is covered by those runs. The full refresh was not repeated, because the 17 Dec post-merge refresh ran on these exact code and inputs. |
| 3. Ephemeris | `shadbala.py` and `bs41_model.py` now use checked calls (D-1, fixed). Every remaining direct Swiss call was inventoried (§5). |
| 4. Caches | All persistent caches were inventoried (§5). Two defects were fixed: the Swiss library version was missing from cache identity (D-2), and the calendar-verdict cache had no fingerprint (D-3). Cold, warm and fresh-process identity was shown for market events, label history and verdict caches. |
| 5. Remaining primitives | Independent-ephemeris screen over 1999–2027 (§5): sunrise and sunset within 1.2 s (42,616 instants), combustion kalamsha within 0.022° (577 record days), Sankranti 349/350 within 3 s, Moon-based primitives (58,992 instants) within 30 s at the accuracy limit of the independent model. Outer planets were checked only for event identity; Pluto was not checked. |
| 6. Phase 3A A10 | The aspect-only generator and the matched-control scripts are **not recoverable** (§5). Combined probability is compatible: identical weights across the pre-phase, PR #98 and main code. |
| 7. Protected outputs | Verified from git (§5). The 2027 call files show 0 signal or strength changes from PR #99 and 0 from the Phase 3B.2 engine; 308 changes against the 29 Nov committed versions come from rules added before Phase 3B.2. |
| 8. Benchmark | Controlled: detector 2.09×, historical backtest 1.98×, peak memory +29% / +56%. Attributed to competing-edge detection and 1-s refinement; no optimisation applied. |
| 9. CI | Main has **no branch protection, no rulesets and no required checks** (REST API, 18 Dec). Settings for the owner are listed in §8. |
| 10. Documents | Report matrix, coordination notes and the Phase 3C preconditions are updated, and the Word report, PDF and evidence ZIP are generated and committed in `docs/`. |

## 2. Remaining defects and limitations (not fixed)

| ID | Item | Effect | Why not fixed |
|---|---|---|---|
| R-1 | Git-ignored astronomy layers 1999–2024 carry no provenance sidecar; `market_events.py` and `backtest_gold.py` only build missing years | A future change to the layer generator would not regenerate them (no current effect: the layers are byte-identical between pre-phase and candidate code, and 2025 rebuilds byte-identically here) | New design work, not a demonstrated stale output; recovery: delete the untracked `build/astronomy_<1999–2024>.json` whenever `finastro/` astronomy code changes |
| R-2 | `gold/silver_label_history.json.gz` (written by `test_signal_table.py`) and the `days_*.json.gz` day caches (written by `week_deep_dive.py`) have no sidecar and are written non-atomically | They are rebuilt on every `refresh_all` before their readers, so the risk only applies to standalone tool runs; an interrupted write leaves a truncated gzip, which fails loudly rather than silently | Not demonstrated in the production path |
| R-3 | Tracked `build/astronomy_2026.json` and `2027.json` are stored with CRLF line endings (an earlier Windows build); a Linux rebuild writes LF | Rebuilt content is identical (all records, the same order), but the bytes differ, so byte-hash identity holds only after line-ending normalisation | Not a calculation difference; re-committing would change a tracked archive |
| R-4 | `rise_trans`, `houses_ex`, eclipse and `sidtime` calls report no backend | They are guarded by earlier checked calls and init order: 0 of 42,973 `rise_trans` calls ran before `ephem.init()` in `doc_dec2026_check` and `yoga_claim`; shadbala's checked planet calls now precede its houses and sunrise calls | Swiss offers no backend flag for them |
| R-5 | `ephem.init()` re-entry is called about twice per Swiss call | ~3.5% of profiled detector time | "No speculative optimisation" |
| R-6 | Phase 3A A10 aspect-only (122 segments, 55/106) and the matched-control statistics (seed 34010) cannot be re-executed | The conclusion rests on the Phase 3A record and input identity; the Phase 3B independent `sky.py` replay of the variant is byte-identical | The code is not in any ref, PR branch, CI artifact, evidence ZIP or this session's history |
| R-7 | Pluto events (144 records) are not independently checked; Jupiter–Neptune only for event identity, to the independent model's accuracy | No rule here depends on outer-planet timing to the minute; their Swiss positions come from the same checked files as every other body | No JPL kernel is reachable here |
| R-8 | `kartari_test.py` reads the market-event cache without verifying its sidecar | In `refresh_all` it runs after `backtest_market.py`, which verifies or rebuilds it | Standalone-only risk |

## 3. Corrected defects (branch `phase3b2/closure-audit`)

| ID | Defect, as demonstrated | Fix | Proof of no output change |
|---|---|---|---|
| D-1 | `shadbala.build_chart` and `bs41_model` called `swisseph.calc_ut` unchecked. With the Swiss path changed in-process after `ephem.init()`, the chart silently returned Moshier positions (returned flags 65860, Moshier bit set). A Raman chart left the process in Raman mode (ayanamsa 22.788° instead of Lahiri's 24.234°). In production, all 470,442 calls over 2000–2027 came from the pinned files. | All planet and nutation calls go through `ephem.calc_ut_checked`; the ayanamsa is restored on return (`8a0e001`) | sha256 of all 10,227 daily evaluations 2000–2027 plus the Raman chart: `d22efa88…` before and after |
| D-2 | The cache sidecar hashed `requirements.txt` (`pyswisseph>=2.10.3.2`, a floor), so a cache built by another Swiss library still verified | `backend_identity()` (installed `swisseph.version`) is part of the digest, schema `scientific-cache-v3` (`8a0e001`) | Values unchanged; existing caches rebuild once on the next `refresh_all` |
| D-3 | `calendar_verdicts/<year>.json.gz` was reused whenever it existed, with no fingerprint; the working checkout's copy dates from 27 Nov | Atomic write with a `cache_identity` sidecar over the generator, `finastro/*.py`, `finastro/rules/*.py`, conventions, requirements and that year's astronomy layer (`15b3d28`) | Same rows (2006: 3,280; 2026: 3,705); bytes identical across seed, TZ, locale and cwd; all 27 years rebuilt from scratch give a `calendar_rules_backtest` output byte-identical to main's |
| D-4 | Documentation: the Report cites "`int_*.sha256` in evidence ZIP" and earlier deliverables, but no Phase 3B.2 Word/PDF/ZIP was ever committed (they lived only in a container scratchpad, since lost) | Deliverables generated and committed; the reference now points to `phase3b2_closure_protected.json` (git-level comparison) | — |

Regression tests: four new tests and one extended test, each failing on the previous code. `test_direct_tools_do_not_call_swisseph_unchecked` now also covers `finastro/`; the new ones are `test_shadbala_chart_refuses_a_swiss_path_changed_after_init`, `test_shadbala_raman_chart_does_not_leak_its_ayanamsa`, `test_cache_identity_rejects_a_different_swiss_library` and `test_calendar_verdict_cache_is_reused_only_with_matching_provenance`.

**What merging changes for the user:** the next `tools/refresh_all.py` rebuilds three caches once: market events (38–69 min in the four refreshes measured on 16–17 Dec), the market label history (a few minutes) and the 27 verdict years (about 1 s each). No call, label, probability or calendar value changes, as shown by the identity proofs above.

## 4. Final test results

| Revision | Where | Result |
|---|---|---|
| `d99018e` main | fresh worktree, local, 17 Dec | 332 passed, 1 skipped, 2 warnings |
| `7428d46` (tree = main) | CI *Research integrity* regression on PR #99 | 332 passed, 1 skipped (success); *astronomical verification* success |
| `f1da86b` PR #98 head | CI, six workflows | 14 success, 1 skipped (boundary midpoints; path filter) |
| closure branch (after `15b3d28`) | isolated venv, 18 Dec | **336 passed, 1 skipped**, 2 warnings (JUnit report in the evidence ZIP) |

The single skip is `tests/test_gold_trading.py`: it needs `gold_trading/export_signals.py` output, which is git-ignored and absent from a fresh clone. The earlier "333 passed" came from the session checkout, which has that export. The two warnings are ERFA historical-date warnings.

## 5. Independent scientific evidence

**Swiss calls (Task 3).** 13 production tools use `calc_ut_auto` (Phase 3B.2). The inventory of the remaining direct calls follows.

- `finastro/ephem.py` holds the checked wrappers and the eclipse functions, which take `backend_flag()`.
- `panchang.py` and `combustion.py` call `rise_trans` after `init()`.
- `shadbala` and `bs41_model` are now checked (D-1).
- In the tools:
  - `houses`, `get_ayanamsa_ut` and `sidtime` are analytic, with no ephemeris file;
  - `rise_trans` in `doc_dec2026_check` (5,186 calls) and `yoga_claim` (37,787 calls) never ran before init, per a process hook on 17 Dec;
  - six independent checkers (five `phase3b2_*` evidence tools and `phase3b2_closure_screens.py`) set their own path and verify hashes and flags.

Conventions:
- **Lahiri:** `set_sid_mode(SIDM_LAHIRI)` in every tool matches `config/conventions.yaml`.
- **Mean node:** the two `TRUE_NODE` uses are deliberate side-by-side variants (Solar return's tropical chart and author_forecasts' mean-vs-true report).
- **Pre-1800:** only the explicit audited route is used before 1800.

**Primitives screen (Task 5).** The screen compares the astronomy layers, years 1999–2027 (de-duplicated by record id), against astropy's builtin ephemeris (ERFA epv00 Sun, moon98 Moon, plan94 planets), with Swiss used only for the Lahiri frame offset. The residual at each layer instant is converted to seconds.

Shadbala/bs41 backend: 470,442 Swiss calls for 10,227 days (2000–2027), 0 not from the pinned files; fault injection now raises (`RuntimeError: Swiss Ephemeris backend fallback at JD=2461410…`).

| Primitive | Layer instants | Max \|Δt\| | p95 | Median | Residual (max) | Reading |
|---|---:|---:|---:|---:|---:|---|
| Sunrise, Mumbai / New York | 10,654 | 1.17 s | 0.78 s | 0.3 s | 15.86″ alt | agrees to ≤1.2 s (layer stores whole seconds) |
| Sunset, Mumbai / New York | 10,654 | 1.2 s | 0.8 s | 0.29 s | 12.63″ alt | same |
| Sun sign ingress (Sankranti) | 350 | 35.95 s | 2.82 s | 0.37 s | 1.53″ | 349/350 ≤ 3 s; one outlier (2006-01-14, 1.53″): a direct Swiss root confirms the layer to 0.07 s, so the offset is on the independent side, cause not determined |
| Moon sign ingress | 4,679 | 23.1 s | 10.14 s | 3.36 s | 14.65″ | all ≤ 30 s; residuals at moon98's accuracy, so a bound, not a 1-s confirmation |
| Moon nakshatra ingress | 10,528 | 26.48 s | 10.21 s | 3.36 s | 16.87″ | all ≤ 30 s; residuals at moon98's accuracy, so a bound, not a 1-s confirmation |
| Tithi ingress | 10,823 | 28.93 s | 11.0 s | 3.64 s | 17.19″ | all ≤ 30 s; residuals at moon98's accuracy, so a bound, not a 1-s confirmation |
| Karana ingress | 21,646 | 29.29 s | 11.0 s | 3.63 s | 17.43″ | all ≤ 30 s; residuals at moon98's accuracy, so a bound, not a 1-s confirmation |
| Yoga ingress | 11,316 | 24.92 s | 9.56 s | 3.13 s | 16.91″ | all ≤ 30 s; residuals at moon98's accuracy, so a bound, not a 1-s confirmation |
| Jupiter sign / nakshatra ingress | 45 / 108 | — | — | — | 53.6″ | identity only: the residual is of the order of plan94's accuracy; at these speeds it maps to hours |
| Saturn sign / nakshatra ingress | 25 / 54 | — | — | — | 87.82″ | identity only: the residual is of the order of plan94's accuracy; at these speeds it maps to hours |
| Uranus sign / nakshatra ingress | 12 / 27 | — | — | — | 16.93″ | identity only: the residual is of the order of plan94's accuracy; at these speeds it maps to hours |
| Neptune sign / nakshatra ingress | 8 / 25 | — | — | — | 5.32″ | identity only: the residual is of the order of plan94's accuracy; at these speeds it maps to hours |
| Pluto | 144 | — | — | — | — | not checked (outside plan94, no JPL kernel) |
| Combustion kalamsha on each record day | 577 | — | — | — | 0.0221° | agrees within 5.3 s of horizon time; thresholds are calibrated to 1–2 days |

How to read this:
- Sunrise and sunset agree within 1.2 s, limited by whole-second layer times. Combustion kalamsha agrees within 0.022°, which is 5 s of horizon time against thresholds calibrated to 1–2 days.
- Moon-based primitives (sign, nakshatra, tithi, karana, yoga) agree within 30 s, median about 3.5 s. Their residuals (≤ 17.4″) are of the order of moon98's accuracy, so they bound but cannot confirm the 1-s figures; those rest on the Swiss-to-Swiss independent roots of Workstream A.
- Slow planets are confirmed only as the right event on the right side of the boundary.
- Aspects are whole-sign drishti on sign indices, so they inherit the sign results.
- **No result here affects production eligibility or historical scoring.** No residual approaches a day or a session boundary. The 30-s single-primitive policy is unchanged.

**Caches (Task 4).**

| Cache | Identity | Evidence |
|---|---|---|
| `market_events_2000-2026.json.gz` | sidecar v3, atomic, verified by `refresh_all` / `backtest_market` | three independent cold builds (candidate 00:16, final 03:05, post-merge main 14:17 on 17 Dec, fresh processes) byte-identical, `570635ef…`; final and main sidecar input digests identical |
| `market_label_history.json.gz` | sidecar v3 | final refresh and post-merge main byte-identical, `6ec5d53d…` |
| `calendar_verdicts/<year>.json.gz` | sidecar v3 (D-3) | see D-3 |
| `gold/silver_label_history.json.gz`, `days_*.json.gz` | none; rebuilt every refresh | R-2. The metal histories differ final vs main only because the prices differ (to 14 vs to 16 Dec) |
| `build/astronomy_<year>.json` | tracked 2025–2027; others untracked, no sidecar | 2025 rebuilt here byte-identical; 2026/2027 content-identical (R-3); 1999–2027 identical pre-phase vs candidate (Phase 3B.2 D2); R-1 |
| `nitya_yoga` SQLite, OCR cache, in-process `lru_cache` | own versioned store / text only / not persistent | out of scope |

Interrupted writes: covered by `test_deterministic_cache_and_interrupted_publication`. A missing or mismatched sidecar, legacy or damaged files, and a different Swiss library are each rejected by the tests in §3.

**Phase 3A (Task 6).** Searched:
- every ref, including `phase3a/a10-attribution-and-timing` and the PR heads, by pickaxe for "aspect only";
- the Phase 3B evidence ZIP (60 files; only `Phase3A_source_evidence.csv`, source quotes);
- all CI artifacts (only Phase 3B.2 and session-branch artifacts exist);
- this session's transcript, where the numbers first appear as the user's pasted summary on 16 Dec.

What survives: production `a10.py`, the 70-row `phase3a_a10.csv` (unchanged) and `tests/test_phase3a.py`. The 122-segment generator and the seed-34010 matched-control code are not recoverable (R-6).

Combined probability: `fit_from` 2007-01-01, `selection` 2010-01-01, `validation` 2013-01-01, `shrink` 200 and method `phase2` are identical. Kept layers and weights are identical for gold, silver, S&P 500 and Sensex across rebuilds of the pre-phase code (`int_base`), the PR #98 code (`int_final`) and main. The committed pre-phase file differs only because it was a stale legacy output without method metadata.

**Protected outputs (Task 7)**, `phase3b2_closure_protected.json`.

Pre-phase `78a23a3` → main:
- **Unchanged:** `ephe/`, `nitya_yoga/`, `data/`, `Reference_materials/`, `config/`.
- **`docs/`:** 30 files added, none modified.
- **Prices:** append-only plus one Yahoo revision of the 14 Dec row (gold, silver, Nasdaq, Sensex, the gold/silver short files); 0 rows removed. This is authorized (PR #99, `--prices`).
- **Analysis log:** 112 → 114 entries; the first 112 are identical; 2 appended (the user's 15 Dec miss analysis and full refresh). Authorized.
- **`gold_trading/`:** only `README.md` changed (PR #99, user-requested). Its labels are unchanged (§1 of the Report).
- **`reports/`:** 3 published files refreshed, which is the normal `refresh_all` publish. The 2027 ICS went 2,211 → 2,298 events; the 2,211-event version stays in history at `78a23a3`.

2027 call files (12 files, 1,460 market-days):
- PR #99 changed only the `frozen_at` stamp; every day is identical.
- Against the PR #98 merge: 0 signal or strength changes.
- Against the 29 Nov committed versions: **308** changes (gold 285, S&P 21, Sensex 2). 273 of them newly cite a karaka rule.
- On 17 Dec, rebuilds of the pre-phase code and of the PR #98 code with the same inputs differed on 0 market-days, and both differed from the 29 Nov files on the same 308. So all 308 come from rules added 1–15 Dec (karaka rules of 9 Dec) that had never been rebuilt into these open files, and **none comes from the Phase 3B.2 engine**.
- No 2027 month is frozen yet; January freezes on 31 Dec 2026.

The earlier statement "0 signal or strength changes" is correct against a baseline rebuild. It is not correct against the committed 29 Nov files.

## 6. Financial research limitations

- No result here creates, tests or changes a financial rule. Nothing was refit or optimised.
- The out-of-sample verdicts stand: the table labels and the combined model are at chance on every market (November review). Only the gold Moderate/High labels passed the trading test, and they are promising, not proven.
- The impact study (Financial Impact) counts overlapping event outcomes, which are not independent trades. It reports no risk-adjusted measures or intervals.
- The 308 call changes are not a Phase 3B.2 effect and are not scored here. Score each month only from its frozen file.

## 7. Production readiness

| Area | Assessment |
|---|---|
| Astronomy engine | Ready. Defects fixed and screened (bounded); 30-s / 1-s policy accepted by the user |
| Ephemeris backend | Ready after the closure PR (D-1); until then the unchecked shadbala path is latent only (0 production fallbacks) |
| Caches | Ready after the closure PR (D-2, D-3); R-1 and R-2 need the documented manual care |
| Outputs | Main's refreshed outputs are consistent; the January calls freeze on 31 Dec from whatever refresh runs last |
| CI gating | **Not enforced**: no required checks on main (§8) |
| Independent acceptance | Missing (M2) |
| Performance | About 2× slower than pre-phase, measured and attributed; a full refresh took 1.9 h (post-merge) to 2.4 h (final revision, with other load) on 4 vCPU |

## 8. Remaining user and owner decisions

1. **Merge the closure PR** (`phase3b2/closure-audit`). Effect: one cache rebuild on the next refresh; no value changes.
2. **Branch protection on `main`** (owner, in Settings → Branches or Rulesets). Currently `protected: false`, required checks none, rulesets none.
   - Suggested: require a pull request, and require the status checks `regression` (*Research integrity*), `cache-reproducibility` and `calendar-identity-inventory` (*Phase 3B.2 astronomical verification*), which run on every PR touching `finastro/`, `tools/` or `tests/`.
   - Do not require the long evidence jobs (`capture`, `staging`, `compare`, `replay`, `roots`). They trigger only when their own workflow file changes, or on manual dispatch, so they would block every other PR.
   - Main has no push-triggered CI, so a direct push to main is unchecked.
3. **Independent review (M2)**: a reviewer updates `coordination/ACCEPTANCE.md` and `REVIEW.md`.
4. Optional follow-ups (not authorized, not needed for correctness): provenance for the untracked astronomy layers and the per-refresh caches (R-1, R-2), and the `init()` re-entry cost (R-5).

## 9. Requirements traceability (final, self-assessed)

ACCEPTED BY DECISION = the requirement was settled by an explicit user decision rather than by verification.

| ID | Requirement | Previous | Closure status | Evidence | Note |
|---|---|---|---|---|---|
| A1 | 500 discrepancies | PASS | PASS | `phase3b2_original_probe_inventory.json` | — |
| A2 | 7,018 probes | PASS | PASS (scoped) | `phase3b2_probe_count_reconciliation.json` | original enumeration script absent; convention inferred from the exact count |
| A3 | Independent boundaries | PASS (scoped) | PASS (scoped) | Workstream A ledgers; `phase3b2_closure_screens.json` | Sun–Saturn/Rahu Swiss roots ≤1 s; independent-ephemeris screen added (§5); Pluto unchecked |
| A4 | D9 full intervals | PASS (policy accepted) | ACCEPTED BY DECISION | `phase3b2_d9_ends.json` | 6 ends 3.7–27.6 s late by the 30-s policy |
| A5 | K-B2 2006 | PASS | PASS | Boundary Integrity | — |
| A6 | 157 other detectors | PASS (scoped) | PASS (scoped) | `phase3b2_detector_screen.json`; closure screen | sunrise/sunset/tithi/karana/combustion layers now screened independently |
| B1 | Historical reconciliation | PASS | PASS | `phase3b2_event_reconciliation.json` | — |
| B2 | Calendar reconciliation | PASS | PASS | `phase3b2_calendar_reconciliation_*.json` | — |
| C1 | Files, flags, Lahiri, mean node | PASS | PASS | Ephemeris Audit; §5 | — |
| C2 | No silent fallback | PASS (tools) | PASS on the closure branch | `phase3b2_direct_caller_audit.json`; closure screen | D-1; R-4 (calls with no backend flag) |
| C3 | Historical coverage | PASS | PASS | Ephemeris Audit | — |
| C4 | Seed/TZ/cwd independence | PASS | PASS (scoped) | Cache Determinism; §5 | shown for astronomy 2006, the 1999–2027 layers, market events, label history and verdict caches; not every output |
| D1 | Cache identity | PASS (two caches) | PASS (scoped) on the closure branch | §5 table | D-2, D-3 fixed; R-1, R-2 open |
| D2 | Cold/warm reproducibility | PASS (scoped) | PASS (scoped) | §5 table | — |
| E1 | 29/23 UID instability | PASS | PASS | `phase3b2_ics_continuity.json` | — |
| E2 | 2027 UID scheme | PASS (scheme decided) | ACCEPTED BY DECISION | ICS Migration | no live feed |
| F1 | Financial impact | PASS | PASS (scoped) | `phase3b2_financial_impact.json` | no risk-adjusted measures |
| G1 | Research reassessed | PASS (partial) | PASS (scoped) | Research Reassessment; §5 | A10 aspect-only and Phase 3A controls unrecoverable (R-6) |
| H1 | Production integration | PASS | PASS | `phase3b2_final_refresh.json`; post-merge refresh (PR #99) | — |
| I1 | Protected outputs | PASS | PASS | `phase3b2_closure_protected.json` | analysis log +2 entries and prices are authorized changes; 308 call changes are pre-phase rules (§5) |
| J1 | Performance | PASS (measured), BLOCKED (controlled) | PASS | `phase3b2_closure_benchmark.json` | 2.09× / 1.98× controlled |
| K1 | CI reliability | BLOCKED | OPEN: owner decision | §8 | settings now known: nothing is required |
| L1 | Phase 3C protocol only | PASS | PASS | Phase 3C Protocol (preconditions updated) | no outcome inspected |
| M1 | Final regression | PASS | PASS | §4 | main 332 passed / 1 skipped; closure branch 336 / 1 |
| M2 | Independent review | BLOCKED | BLOCKED | — | no separate reviewer |

## 10. Recommendation

Accept Phase 3B.2's astronomical corrections as correct within the scoped evidence above, and merge the closure PR to close D-1 to D-3. There is no FAIL row. **Formal acceptance remains BLOCKED on M2** (independent review). K1 needs the owner's branch-protection decision. Nothing here supports a financial edge, and Phase 3C outcome research stays unauthorized.
