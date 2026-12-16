# Phase 3B.2 — Astronomical integrity execution ledger

Status: **IN PROGRESS — DRAFT PR #98; do not merge**.

Foundation: main `78a23a361e2ccb4c1bce0ddf485d493115795a74`.
This document records implementation and actual verification, not an assurance that
Phase 3B.2 has been completed.

## Verified observations
- The pre-existing run 49790345553 passed 258 tests, skipped one conditional
  export test, and reported two ERFA warnings.
- On head `2f15fc54...`, run 49816052711 passed full regression.
  The initial Phase 3B.2 boundary workflow 49816053089 failed its
  `boundary-midpoints` job at startup: missing module import from the script path.
- A subsequent run 49817312626 succeeded: 500/500 original flagged midpoint
  observations matched their predicate direct evaluation and historical recorded
  values, across 73 rule IDs; the separate ephemeris/ICS subset passed 20 tests.
  The 500-case replay does NOT independently re-enumerate the original 7,018
  competing-transition probes or certify the 137 non-window/entry rules.
- Swiss Ephemeris `sepl_18.se1`, `semo_18.se1` and `seas_18.se1` have verified,
  pinned SHA-256 values; production initialization additionally checks the bytes
  against the downloader's shared manifest and rejects mismatches.
- Direct Swiss Ephemeris call inventory and catalogue traceability are generated
  into CI artifacts by `tools/phase3b2_static_audit.py`; no direct-call inventory
  should be mistaken for numerical cross-validation.

## Acceptance-gate record
| Gate | Classification | Reason |
|---|---|---|
| Repo branch and PR separation | VERIFIED PASS | PR #98 draft; main unchanged |
| Prior 500 flagged midpoints | VERIFIED PASS for recorded sample only | Run 49817312626 |
| All 7,018 original probes | NOT VERIFIED | Original generation needs independent replay |
| Full catalogue completeness | NOT VERIFIED | Additional root and non-catalogue checks outstanding |
| Ephemeris hash pinning | VERIFIED PASS for tested scope | Runs 49818347194 and 49818347198 |
| Historical 1792 natal backend | BLOCKED FOR SCIENTIFIC REVIEW | Before Swiss file range; preserve legacy positions |
| Cross-process deterministic cache compatibility | NOT VERIFIED | Requires cache-specific migration |
| Stable fast-trigger UID | IMPLEMENTED | Subscriber migration still needed |
| Historical multi-market financial replay | NOT STARTED | Do not substitute old results |
| Final 2027 frozen forecast equality | NOT VERIFIED | Must execute staging comparison |
| Phase 3C protocol | DRAFT | No Phase 3C financial test authorized |

## Safety
Do not refit Aurum or other production models, adjust predictive weights,
rewrite original forecasts, replace archived records, or merge the PR.
Record every new CI run and attach its precise head SHA.

## Additional implementation checkpoint

- Source and full 2000–2027 astronomy input digests are now verified
  before reusing the historical general-market event cache.
- An unversioned cache explicitly requires regeneration, rather than
  being silently reused. A staged regeneration has **not yet been executed**.
- Cache compatibility tests cover missing metadata, changed source inputs,
  corrupted cache bytes and unavailable astronomy inputs.
- The complete model/forecast cache lineage remains unverified.

## Checkpoint recovery — 2026-12-16

Implementation head: `376b5446db25ddc6bb994c55f8c951595fdb5ce2`.
Actual runner logs: 49818347194: 278 passed, 1 skipped, 2 warnings;
49818347198: 22 ephemeris/ICS tests passed, 500/500 recorded midpoint
probes resolved across 73 rule IDs. Static inventory: 745 catalogue entries,
678 mapped factories, 674 unregistered predicates, 71 direct Swiss calls.
Inventory is not independent validation. Both workflows succeeded.

Resume with independent primitive-boundary coverage and full original probe
reconciliation, remaining direct Swiss calls and historical natal backend,
then complete cache provenance/cold-warm replay, ICS migration verification,
isolated four-market historical impact, frozen forecast comparison, final
Phase 3C protocol and evidence package. No Phase 3C financial research or merge.
This checkpoint is documentation only; no calculations repeated.

## Workstream B — independent review checkpoint
- Existing 500-case replay uses the production predicate and snapshot; it is a detector concordance check, not independent astronomical validation.
- Equal endpoint primitive states can conceal reversible crossings. No completeness certification is justified.
- Commits a735c4370ed5058721e9705eaa30dae5e1126bae and e5175e0df0635d21fd8f62888c58c6cf25dcb8db honor opt-in final boundary resolution and add seven subsecond/reversed-bracket cases. New CI pending.
- Full 7,018 probe reconciliation, independent roots, K-B2 specific verification, new discrepancy ledger and catalogue-wide coverage remain outstanding.

## Workstream C checkpoint
- Cache schema v2, 1999 input coverage, atomic sidecars, deterministic JSON/gzip and market label history content validation implemented (dba0dfd, eb55ee7).
- Interrupted publication and recovery regression added (6bf9df3); bounded cache CI with JUnit artifact (6e8f0ce).
- Migration: regenerate derived caches lacking v2 sidecars in isolated staging; do not replace frozen archives. Actual backend/runtime flags, full dependency closure, metal label histories, astronomy/report caches and cross-process numerical replay remain unverified. Workstream incomplete; CI pending.

## Workstream D checkpoint
Read-only ICS archive/exporter inventory, order/cwd fast UID regression and migration policy added. Master/moon order-dependent collision suffixes and boundary-derived IDs remain unchanged pending archive-backed continuity mapping. Original 29/23 counts and client migration remain unverified; new CI pending.

## Workstream F — integration checkpoint
Latest verified pre-integration CI: 49831159692 (289 passed, 1 skipped, 2 warnings), 49831159813 (32 targeted and 3 cache tests passed; inventories passed). Added isolated baseline/candidate calendar, fast-trigger, export and regression partitions with per-step logs, resource usage and tracked-output hash manifests. These are smoke partitions, not the complete refresh. Model-building and forecast-freezing steps are excluded deliberately; historical replay, dependent weekly/monthly generation, Nitya Yoga and full protected archive verification remain outstanding. No new integration results claimed until actual logs are inspected.

## Focused integration recovery
User inspected run 49835027244 and identified missing market_events cache as common failure. Source confirms market_events.py builds annual astronomy and general events; calendar_rules_backtest.py and test_signal_table.py generate additional ignored prerequisites. Restrict integration matrix to calendar/export, prepare separately per revision, record prerequisite hashes and reject missing/incompatible candidate market cache. Label generation uses existing historical selection protocol in disposable staging only; no production refit authorized. New runs pending. User-reported major 1694→1697 and Moon 4566→4578 counts require individual event reconciliation; not yet attributed.

## Calendar recovery — probability prerequisite
Both source revisions contain a tracked legacy combined_probability_60d_ET.json without method metadata. Existing combined_probability.py main generates phase2 with fixed 2026-11-23 end, 2007 fit start, 2010 selection and 2013 validation. Forward build independently fits retrospective models; this is not a frozen-weight replay. Only disposable CI runs this generator; no production weights or archives committed. Record original hash, validate generated metadata and preserve logs. Run 49858888255 generated 161252/161502 historical events and passed both exports; both calendar jobs failed. Event-level attribution remains outstanding. New calendar-only CI pending.

## Event reconciliation checkpoint
Run 49877571854: 294 passed, 1 skipped, 2 warnings (171.57s); 49877571845: 32 targeted, 4 cache tests passed, midpoint job skipped. 49877571768 both calendar jobs still running, no artifacts yet. Do not restart them. Added conservative multiset/overlap comparison and capture utility, not yet wired into running workflow. Historical export lacks structured geometry/contact facts; carried calendar rows lack UTC fields. Unmatched and ambiguous components remain unverified, not asserted corrections. Acceptance: regression PASS at dda672b; calendar, provenance, independent astronomy, all three ledgers, frozen compatibility BLOCKED; comparison tooling pending tests. Next: inspect completed artifacts, then dedicated capture jobs only if raw datasets absent; extend structured geometry and independent roots before classifying causes.

## Dedicated event evidence capture
At 54468ca regression 49883885093: 298 passed, 1 skipped, 2 warnings, 91.32s; astronomical 49883884824: 32 ephemeris/ICS and 4 cache tests passed, midpoint skipped. Older baseline calendar 49877571768 passed; downloaded artifact 17038429210 contains 16 log/manifest files, no raw datasets. Candidate and both 49883885032 jobs still running. Dedicated workflow regenerates only market events or PDF calendars, no model fitting. Runtime backend/flags explicitly unverified. Capture and comparison pending actual CI; no event counts certified. Next inspect artifacts and resolve geometry/attribution ambiguities. Existing calendar runs cannot be retroactively modified to retain raw datasets.

## B2-EVIDENCE-01 — calendar capture verified
Tested code 2261f1fb9662e7afb9bbb837cefa4a77b18a0afc. Regression 49886761068: 300 passed, 1 skipped, 2 warnings, 108.94s. Astronomy 49886761086: 32 targeted and 4 cache passed, midpoint skipped. Dedicated capture 49886761304 both calendar jobs PASS; historical jobs running. Downloaded and inspected artifacts 17041480637 (baseline 78a23a3) and 17041955776 (candidate 2261f1f). Verified compressed dataset SHA256 and actual JSON counts. Master 2295→2298 comprises reference 1694→1697 plus 601 carried records each; Moon 4566→4578. Exact full-record multiset unchanged master 958, Moon 850; residual master 1337/1340, Moon 3716/3728, not asserted astronomical changes.
Artifact SHA256: baseline major 5f5777350ac1e2b69e00b1114b550beb4b4ac70fba81a25f2236b08546a60c28; candidate major eb168c1c56c329ed727608a10e9dc69d0383ebe0316e85e1ebcd09b848f45a5b; baseline moon a694f1737a9cfe7852ac94168eb91a55e33307ca4420f87c06c3c0ce41806c49; candidate moon 465c7d2a3f4bbf1b37f668679a18a11c445a72c25cf597a323c6fa433784e0f6.
Evidence: https://github.com/shivchro-blip/FinAstro2027/actions/runs/49886761304/artifacts/17041480637 and https://github.com/shivchro-blip/FinAstro2027/actions/runs/49886761304/artifacts/17041955776 . PASS calendar raw capture and checksum scope; BLOCKED full provenance, historical capture, structural ledgers, independent roots and frozen compatibility. Older integration 49877571768 baseline PASS candidate running; 49883885032 both running. Next inspect historical and compare artifacts from existing run, no duplicate dispatch. No protected files changed. This update documentation only; reviewer owns ACCEPTANCE and REVIEW.

## B2-EVIDENCE-01 — local calendar structural comparison
2026-12-16 UTC. Tested dataset revisions baseline 78a23a361e2ccb4c1bce0ddf485d493115795a74 and candidate 2261f1fb9662e7afb9bbb837cefa4a77b18a0afc. Reopened artifacts 17041480637 and 17041955776; compressed SHA256 matches manifests. Executed local equivalent of current exact multiset + same-rule/market overlap component algorithm. Counts below are components / baseline records / candidate records, not independently validated astronomical corrections.
| Classification | Master | Moon |
|---|---|---|
| Unchanged | 958/958/958 | 850/850/850 |
| Boundary change candidate | 934/934/934 | 2563/2563/2563 |
| Unmatched baseline | 46/46/0 | 0/0/0 |
| Unmatched candidate | 49/0/49 | 11/0/11 |
| Split candidate | 0/0/0 | 1/1/2 |
| Unexplained many-to-many | 66/357/357 | 288/1152/1152 |
| Total records | 2295/2298 | 4566/4578 |
All records accounted for structurally; no scientific PASS. Local compressed ledgers generated; not yet uploaded to GitHub. Existing dedicated workflow 49886761304 historical jobs still running, calendar jobs PASS. Integration 49877571768 candidate running; 49883885032 both running. No new generation dispatched. Next: inspect existing historical and comparison artifacts; resolve overlap ambiguity and independently verify primitive transitions. No protected files changed. Reviewer acceptance unchanged.

## B2-EVIDENCE-02 — boundary delta triage (2026-12-16 UTC)
Rechecked actual calendar ZIP datasets 17041480637/17041955776 hashes and revisions; unchanged from prior checkpoint. Analyzed existing local equivalent ledgers (not yet actual committed comparator reproduction). Master 934 window pairs: start min/max/median -28/0/-11 s, zero 140, nonzero <=1s 10, >1–30s 784; end -28/+6/-11s, zero147, <=1s20, >1–30s767. Moon 2563 window pairs: start -28/+2026/-12s, zero405, <=1s49, >1–30s2098, >30s11; end -28/0/-11s, zero525, <=1s48, >1–30s1990. All 11 large shifts are D9 same-sign rules: Moon-Mercury 2, Moon-Venus 4, Sun-Moon 5. Largest March 11 2027 17:20:37→17:54:23 UTC. Catalogue confirms same navamsa sign, 3deg20 parts; independent root verification pending pinned ephemeris files (not available locally). Added read-only delta audit and targeted test, CI not yet verified. Historical capture jobs still running; no duplicate dispatch. Next: independently solve D9 longitude boundaries with pinned Swiss files and verify K-B2, reproduce actual comparator and publish ledgers. No production changes. PASS scoped delta arithmetic; BLOCKED scientific causes and durable full reconciliation.

## B2-EVIDENCE-03 — independent D9 start-bracket implementation
Added direct Swiss sidereal longitude scan, pinned file hashes, returned flags, 1-second brackets, wrap and multiple-transition tests, dedicated 15-minute CI reusing calendar artifacts from 49886761304. No production detector used for longitude state; comparator selects cases only. Scope is start brackets, not full intervals or subsecond completeness. Actual execution pending; K-B2 and 500/7018 remain blocked. Historical capture still running. Trigger investigation: existing PR paths filters evaluate cumulative PR diff, not latest commit, so docs pushes still match changed workflow files. Recommend manual-only expensive workflows after reviewer confirms required-check policy; no trigger changes or cancellations made. Next inspect root and ledger artifacts, validate case count and errors, then K-B2. No protected changes.

## B2-EVIDENCE-04 — historical baseline and integration artifact review
2026-12-16 UTC. Actual baseline historical artifact 17044725436 downloaded: 161252 JSON rows, gzip SHA256 8c4492b6d30c673be0464fbcbf31985e6bea6d6ca1536010dd68db7d847a0cdd matches manifest, revision 78a23a361e2ccb4c1bce0ddf485d493115795a74, 163 input hashes including three pinned ephe hashes. Backend/flags unverified, baseline sidecar absent. Candidate still running. Integration 49877571768 artifacts 17038429210/17044427639 inspected: both commands exit 0; baseline 17.94/123.18s, candidate 47.84/298.26s; 299 tracked inventory entries each before/after, 12 changed, protected_changed empty. Candidate checkout merge SHA f8f3019f189e826b4154bf971f860e2e1ddfc217, not exact head. Both staged phase2 probability hashes 68ab25d0817982106d4219c9c3015d57e1598bf57cd5b523819ee831f31ffae3. Inventory after prerequisites, incomplete protected scope; no full frozen PASS. D9 run 49892956584 queued. Enhanced audit to require expected family counts, scan through reported ends, classify missing/multiple roots unresolved, bracket-distance errors; tests added but not executed. Exact case identities, clipping, K-B2, original probes remain outstanding. No duplicate dispatch or required-check change. Next inspect existing D9 output and candidate historical artifact, run enhanced audit only on captured data. No production changes.

## B2-EVIDENCE-05 — K-B2 independent contact check
Original ledger exact case user_k_b2_sun_aspected_by_benefic, 2006-01-14 09:31:03–09:48:08 UTC, missed waxing Moon seventh aspect. Added independent direct Swiss longitude scan of 09:00–10:00 UTC, separate waxing Moon and Jupiter contact states, pinned checksums and actual flags, synthetic tests and existing bounded D9 workflow output kb2.json. Not yet executed; no scientific PASS. D9 49892956584 queued, historical 49886761304 candidate running, integration 49883885032 candidate running. Branch protection API returned 403 Resource not accessible by integration; required checks unknown. Proposed fail-open-to-full-run gate: compare PR synchronize before/after SHA with full fetch; skip expensive generation only for verified coordination-only diff and previously successful identical scientific input fingerprint; manual dispatch always full, missing/failed prior evidence or unknown diff always full; preserve mandatory check names and explicit final full run. No gating changes authorized or made. Next inspect actual K-B2/D9 evidence and historical candidate, extend original probe coverage. No production changes.

## B2-EVIDENCE-06 — actual D9 start verification and durable calendar ledgers
Downloaded and inspected artifact 17045847124 from successful run 49892956584, exact tested revision eb8f18439f11fe91971759425c33ae8fbd274e62. Actual committed comparator totals exactly reproduce earlier local counts (major 2295/2298, moon 4566/4578, 354 ambiguous components). Independently checked exact set of (rule, original start, corrected start) against all >30s moon ledger pairs: 11/11 identities match. All 11 candidate starts equal right endpoint of one-second entry bracket, all baseline starts premature by 191–2026s relative to right endpoint. Each scan shows same-sign exit then re-entry, baseline start between them. Swiss 2.10.03, requested flags 65794, actual 65858 (Swiss + sidereal), all three pinned hashes and both moon compressed hashes match prior manifests. Scoped start evidence only; full interval, clipping, subsecond completeness, K-B2 and original probes remain unresolved. Artifact https://github.com/shivchro-blip/FinAstro2027/actions/runs/49892956584/artifacts/17045847124 . Enhanced D9 run 49896972156 queued, historical candidate 49886761304 running, integration candidate 49883885032 running. No new full generation or gating changes. Next inspect enhanced roots and K-B2, candidate historical and original probe inventory. No production changes.

## B2-EVIDENCE-07 — original observation inventory
Parsed both original CSVs at 5279d9074d6b766f5e28f5c58b7c64d0807dada3, blobs 99681967d70a5df535d64cafc698877135b31fb6 and 6384d01c90de6bbcdccbf95e7baff30a5d103bd5. Actual 500 rows each; exact seven-field identity sets match, no duplicates; 73 rule IDs; counts {"missed state":241,"missed gap":259}. Published docs/phase3b2_original_probe_inventory.json with stable source-order IDs, original records, source blob provenance and explicitly unresolved independent status. Expected primitive condition field retains original detector observation, not independent geometry. Full 7018 probes not contained in either CSV. K-B2 production source explicitly uses Jupiter 5/7/9 and waxing Moon 7, whole sign no orb, elongation [0,180); source note broader benefic wording not independently authenticated, no source interpretation change. D9 enhanced queued; historical and integration candidates running. No new dispatch. Next actual primitive verification and full probe reconstruction; no scientific acceptance inferred from inventory.

## B2-EVIDENCE-08 — ephemeris/cache evidence audit and enhanced D9 results
Inspected actual ZIP artifacts 17038859595 (32 tests PASS 2.72s, XML confirms nine ephemeris tests including fresh-process order, cwd, checksums, returned backend and fallback rejection) and 17040487962 (4 cache tests PASS 0.05s, XML confirms missing/changed inputs, deterministic cache/interrupted publication and staging prerequisites), run 49886761086 at 2261f1f. Dependency list pyswisseph 2.10.3.2, all three pinned file hashes match. Scoped tests only. Reviewed current ephem.py and cache_identity.py: init checks files once and caches process state; subsequent external Swiss sidereal mode mutation not guarded; checked wrapper rejects Moshier request but not conflicting JPL request, checks Swiss bit only; cache fingerprint hashes selected source/annual astronomy bytes, not actual ephe bytes/runtime backend/dependency versions, two-file publication not transactional. These are audit risks, not yet reproduced defects; no production fix without demonstration. 1792 exception, direct callers, cold/warm numerical outputs and complete dependency closure remain BLOCKED. Enhanced D9 artifact 17046672664 run 49896972156 exact revision 63d7196a530894a4de9393735176eaf2b08b9ddc: 11 cases all automated assessment unresolved (one entry, two exits including preceding episode); manual diagnostic subsequent exit right endpoint candidate offsets in seconds [3,0,0,7,19,15,0,0,0,27,8], baseline [3,24,28,7,19,15,3,4,4,27,8]. Five candidate exact right-endpoint matches, six delayed 3–27s. Not absolute root accuracy or complete interval acceptance. Flags 65794 requested/65858 actual, pinned hashes match. No kb2.json in artifact (revision predates K-B2). Historical candidate and integration candidate still running. Next reproduce state mutation and cache dependency gaps with bounded tests; inspect K-B2 when available; investigate D9 exit refinement. No new dispatch or protected changes.

## B2-EVIDENCE-09 — ICS archive and legacy UID reproduction
Actual local subprocess reproduction of baseline 78a23a3 expression abs(hash(item)) % 10**6 for 'Saturn Moon window': PYTHONHASHSEED 1 -> 48407, 137 -> 396204. Current SHA256 expression gives a005ea3199e8f31e4edd in both processes. Expression-only test, not full exporter execution. Downloaded actual inventory artifact 17038644761 from 49886761086: master 2211 events/UIDs, moon 4566, reports master 2211; zero duplicate literal UID lines, identical master SHA b0ef6d5573e34a8489bd7fc073a744e162f19bbb00f0323416cdb405ab9a9430. Moon SHA 52e44f6444d30e0d6b6d284ce18e80a9db1e702437105115a6ec493de23e59cb. Current tree master/report blob 25aa5b57f828fb1c2782f909ba827c9d65d8cc36, moon eee2f07bbad169a7af22cd45c2195d4e7908f16e. Inventory identifies five exporters: big_move_forward, build_bs41_model, build_pdf_calendar, fast_trigger_analysis, gold_outlook. Date-based IDs, boundary-derived IDs and order-dependent suffixes require continuity audit. Migration policy: preserve exact archived UID for independently established one-to-one continuation; increment SEQUENCE, update DTSTAMP; for splits retain at most one verified continuation, assign new IDs to others; merges retain at most one verified predecessor, retire others; ambiguous mappings unresolved, no forced cancellation; removed verified events require client-specific cancellation handling. No live publication. Original 29/23 counts and actual old/new mapping blocked by missing archived fast ICS in tracked tree; archive ZIP contents not inspected. Historical candidate and integration candidate running. No production changes or new CI dispatch. Next recover archived fast calendars and test mapping/client behavior in isolation.

## B2-EVIDENCE-10 — historical artifact reconciliation and fixed-score replay setup
2026-12-16 UTC. Downloaded historical artifacts 17044725436 (baseline161252, revision78a23a361e2ccb4c1bce0ddf485d493115795a74, gzip SHA8c4492b6d30c673be0464fbcbf31985e6bea6d6ca1536010dd68db7d847a0cdd) and 17049551078 (candidate161502, revision2261f1fb9662e7afb9bbb837cefa4a77b18a0afc, gzip SHA173ff14923228a280c0319678919e5b10c4ebebacd5dcba93f4f631979d0b052); independently verified content counts and gzip hashes against manifests. Runtime flags still unverified in generator, matching three pinned file inputs. Independent local sweep overlapping intervals plus exact-multiset matching: 35144 exact rows; 88802 one-to-one boundary candidate components; 8299 unresolved many-to-many components (36395 baseline/36401 candidate rows); unmatched879 baseline/1091 candidate; split32 components (32/64 records). Structural totals reconcile 161252/161502. 169 of net250 additional records are D9 families; 237 additional directional rows, NOT 237 financial outcomes. One-to-one tones unchanged; no independent causal attribution. Local structural replay 7.54 seconds, peak RSS 549988KB; original committed quadratic comparator job in run49886761304 queued. Durable counts in docs/phase3b2_historical_structural_summary.json; full index generated locally and retained as conversation artifact, not committed.
Added read-only tools/phase3b2_financial_replay.py + targeted synthetic tests and GitHub Actions artifact-reuse workflow. Uses the SAME tracked price files and unchanged production gold/silver and S&P/Sensex scorers, 0.5% flat threshold, original outcomes, session calendars and entry/horizon rules, never rebuilds events or refits. Gold/silver restriction: only general-capture rules also eligible in metal production rules; full metal-only history is NOT covered. Reports worked/failed/flat/missing by rule/year/horizon, gross directional returns, duplicate exposures, raw price SHA, and per-side aggregate sensitivity. Aggregate differences do NOT independently pair causal corrections. Synthetic tests for classification, overlap and count deltas passed locally (3); submitted code not yet confirmed by CI, financial outcome values NOT yet obtained; no financial PASS. Both calendar integration jobs run49883885032 succeeded, candidate artifact17050352186 checkout058fc731ec20dacb86c9a59c6a1ee39113b431f8 (not branch HEAD). Next check exact targeted CI/replay artifact, quantify market changes, maintain BLOCKED causal and full metal gates. No new full data regeneration dispatched, no production/forecast/Phase3C changes. PR98 remains draft, unmerged.


## B2-EVIDENCE-11 — prior research dependency reassessment
Inspected actual successful replay 49912063269 artifact 17053048503, scorer fd03b2d6f623b3045a66305ab7ea8037908ef526, captures 78a23a3/2261f1f, matching historical hashes and counts. Gold shared subset W/F/flat 36/36/12 both; silver 91/83/15 both (16 non-directional). SPX W/F/flat 41066/39146/22177 -> 41139/39243/22244, accuracy 51.196828% -> 51.179369%; Sensex 43930/42368/16088 -> 44027/42468/16128, 50.905004% -> 50.901208%. Both equity markets +13 non-directional, missing unchanged (102/105). Zero scoring errors all markets. Rule outcome deltas 55 SPX,57 Sensex. Duplicate session/tone exposures SPX 78174->78429, Sensex 78501->78751; pooled observations not independent trades. Gross signed mean percent SPX .027939->.026920, Sensex .051825->.051297; no portfolio interpretation. Gold/silver shared subsets unchanged in aggregate only, not full histories. No matched benchmark or uncertainty in artifact; no causal attribution. Original compare 49886761304 still queued.
Dependency mapping: direct inspection of both historical JSON arrays confirms zero rows for user_u1_sun_in_venus_mercury_jupiter_nakshatra, user_u3_sun_in_saturn_rahu_nakshatra, ta_s34a10_sun_bharani_krittika_punarvasu_pushya, ta_s34b01_sun_anuradha_benefic. U1 Mercury/Revati subsets and U3 Pushya/Anuradha/Ardra subsets inherit these missing metal histories; A10 Pushya inclusive/aspect-only variants need original research segment ledger and fixed matched controls, B1 needs full contact tuple replay including restored Dec 2022 flat. Prior conclusions retained, NOT revalidated: U1 114/205 vs annual56.53%, A10 inclusive30/61 vs55.38%, aspect-only55/106 vs54.98%; Mercury43/66 vs seasonal62.31%, Revati18/21 vs76.40% (all650 controls exposed); U3 complete59/132 vs seasonal42.44%, Pushya8/23 vs38.07%, Anuradha8/21 vs29.69%, Ardra15/20 vs64.69%, B1 complete10/25 vs35.37%. Sources docs/Phase3A.md, Phase3B.md, Phase3B_Remediation.md. No revised significance or exact affected metal events inferred. Combined_probability.py: market_history depends on market/calendar_rules backtest reports; equity table/bigmove excluded from RESEARCH; metal predictive_state uses frozen-v2 walk_forward table and gold v1 bias. Other equity predictive layers require separate feature replay. FIT_FROM2007, SELECT2010, validation2013; select/fit must not run for this reassessment. Need exact baseline/candidate feature rows and frozen model parameters, original matched-control ledgers and metal-specific event captures; general replay cannot supply these. Historical financial and prior research gates remain BLOCKED. No new generation, refit, optimization, production or frozen changes. Stop per active task pending missing evidence; PR98 draft/unmerged.

## B2-EVIDENCE-11 (continued) — metal captures and original-pipeline replay
2026-12-16 UTC, local disposable container (not GitHub Actions). Revisions: original Phase 3B 40433ac, baseline 78a23a3, candidate checkout ba7de7e (production code identical to captured candidate 2261f1f). Identical tracked prices (gold SHA-256 cd7c20a1…, the Phase 3B protocol hash) and pinned Swiss files. Full record: [phase3b2_prior_research_reassessment.json](phase3b2_prior_research_reassessment.json).

**Original pipeline.** The evidence ZIP's own scripts (production, sky, study, stats, audit, extra) were rerun in a Python 3.12 venv pinned to its requirements. Control at 40433ac reproduced 29 of 29 checksummed outputs byte-for-byte (run.log is a wrapper log not produced by this harness). At baseline and candidate one diagnostic print in study.py needed `.reindex` because the "B1 missed" group is now empty; audit.py and extra.py fail by design (they assert the old B1 defect and the original 7,800-event count). Baseline vs candidate: Statistical_Results, Benchmark_Comparison, Decisions, Replication, Robustness, Chronology and Nakshatra_Comparison are **byte-identical**. Event ledgers differ only in timestamps (shifts 0 to −28 s) and descriptive overlap hours; every financial field is identical. Against the independent sky.py roots, the 1,261 surveyed windows were off by up to 28.94 s at baseline and at most 1.00 s at the candidate, with zero session changes either way.

| Prior result | Reproduced at baseline and candidate | Classification |
|---|---|---|
| U1 114/205 (234 events) | yes, identical events and outcomes | Unchanged inputs; Phase 3A matched statistics not re-executed (script not in repository) |
| U1 Mercury 43/66, Revati 18/21 | subsets of identical U1 events | Unchanged inputs; statistics not re-executed |
| A10 inclusive 30/61 (70 events) | yes; phase3a_a10.csv 70/70 rows match | Unchanged |
| A10 aspect-only 55/106 | not produced by production code | **Unresolved** |
| U3 59/132 and its eight star/lord subsets incl. Pushya, Anuradha, Ardra | yes; all statistics files byte-identical | Unchanged |
| B1 10/25 | yes (38 events after earlier remediation) | Unchanged by Phase 3B.2 |
| Combined probability | not run | **Blocked**: needs label-history replay with frozen parameters, no refit |

**Metal captures** (`tools/backtest_gold.py --metal M --years 26`, compared with the new read-only `tools/phase3b2_metal_capture_compare.py`):

| | Gold | Silver |
|---|---|---|
| Events baseline → candidate | 7,801 → 7,808 | 2,684 → 2,691 |
| Paired exact / shifted | 744 / 7,057 | 986 / 1,697 |
| Only baseline / only candidate | 0 / 7 | 1 / 8 |
| Paired rows with financial change | 3 | 0 |
| Rule verdict changes | none | ta_s35a07 Venus in Virgo with malefic: Mixed → Failed (n 28 → 29) |
| Wall time baseline / candidate (4 parallel jobs) | 774 s / 1,123 s | 647 s / 994 s |

New candidate rows are short genuine intervals that baseline sampling collapsed when both grid endpoints had the same state. Every new or >60 s moved boundary lies within 1 s of an independent direct-Swiss sign or nakshatra root. Examples: silver 2015-11-02 21:01:05–21:38:05 ET (Venus entered Virgo with Rahu 37 minutes before Mars followed, splitting the Venus–Mars window); gold B1-area 2022-12-02 20:17:30–20:21:04 ET. The K-B2 2006-01-14 case is now detected: start at the Moon's ingress root (+0.02 s), end at the independent full-Moon root 04:48:07.568 ET. The three gold financial changes share one cause: Venus entered Capricorn at 16:59:48.96 ET on 2021-01-27, 11 s before the 17:00 ET close proxy. The entry therefore moves to the prior session, with returns −0.53 → −0.85, −6.67 → −6.97 and −0.98 → −1.30 and outcomes unchanged. Gold user_sun_state_net years wrong 6 → 7; other p-value moves ≤ 0.03.

Self-assessment, not independent acceptance: prior U1/A10/U3/B1 conclusions **unchanged**; A10 aspect-only **unresolved**; Phase 3A statistics not re-executed; one silver production verdict changes and three gold returns change for astronomically verified reasons. No refit, no frozen forecast or archive changed, no tracked build output committed. Silver label/probability impact and frozen 2027 comparison remain for Workstreams F/H/I.

## Workstreams A and J — screen re-enumeration and output-identical speed-up (2026-12-16, local)
A: the full re-enumerated screen reproduces the original 500 omissions exactly at baseline, and the candidate omits 0 of 513 flagged midpoint states (see Phase3B2_Boundary_Integrity.md). J, profile of one year of all detectors: baseline 8.5 s, candidate 21.7 s. The cost comes from three places: competing-edge key evaluation in `_samples`, about 1.46M re-entries of `ephem.init()` per year doing path and environment work, and 45% more Swiss calls from refinement. Two behaviour-preserving changes: reuse key values between steps and skip the edge set when a step has no competing edges; and return early from `init()` when the raw path variable is unchanged and absolute or unset (relative values still take the full cwd-dependent check; new test). The one-year run drops to 17.0 s. Over 2000–2027, all registered detectors produce 208,077 rows with identical SHA-256 c75c1a28… before and after. The remaining ~2× over baseline is inherent to the refinement.
