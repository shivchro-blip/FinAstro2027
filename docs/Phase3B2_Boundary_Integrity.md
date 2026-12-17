# Phase 3B.2 — Boundary integrity (Workstream A)

**Status: implementation self-assessment, not independent acceptance.** Detailed checkpoints are in [Phase3B2.md](Phase3B2.md) and [coordination/STATUS.md](coordination/STATUS.md).

| Item | Evidence | Self-assessed status |
|---|---|---|
| Original 500 flagged probes | Midpoint audit: baseline 0/500 resolved, candidate 500/500 (73 rule IDs) | PASS (scoped) |
| Full 7,018-probe screen | Re-enumerated 7,016 probes; candidate omits 0/513 flagged states; baseline omissions equal the original 500 exactly | PASS for the screen's primitive set; 2-probe count gap explained (enumeration convention, no flagged state) |
| D9 11 large start shifts | B2-EVIDENCE-06: all 11 candidate starts equal the right endpoint of the 1-s independent entry bracket | PASS (starts) |
| D9 11 cases, full interval | Independent navamsa roots from the regenerated 2027 moon layer: 11/11 candidate starts within 1 s (two after a 3–4 minute exit and re-entry); ends: 5 within 1 s, 6 late by 3.7–27.6 s, identical to baseline | Starts PASS; ends OPEN (30 s resolution policy) |
| K-B2 2006-01-14 | Candidate detects 04:31:03–04:48:08 ET; start = Moon ingress root (+0.02 s), end = independent full-Moon root 04:48:07.568 ET | PASS |
| Silver A3/A7 2015-11-02, A17/B13 2001-11-03 (named in the Phase 3B audit) | New candidate fragments bounded by independent Venus/Mars and Mercury/Venus ingress roots (≤1 s) | PASS |
| Ordinary boundaries | 106/106 sampled candidate boundaries ≤1.0 s from independent roots; 1,261 Phase 3B solar windows ≤1.00 s | PASS (sampled) |
| Entry, station, eclipse and bespoke detectors (157 registry entries) | not screened | OPEN |

## Full re-enumeration of the Phase 3B screen, 2026-12-16 (Workstream A)
`tools/phase3b2_probe_screen.py` re-implements the documented hourly competing-transition screen: registered bodies' sign, nakshatra, navamsa and retrograde, plus paksha, tithi and yoga; edges bisected to the first whole second; interior midpoints probed against all 588 window predicates; each flagged probe re-checked with the rule's own detector on that hour. Run locally on 2000–2027 UTC (245,448 hours, 22,091 multi-change hours) against each checkout:

| | Baseline 78a23a3 | Candidate (detector code 2261f1f) |
|---|---:|---:|
| Probes | 7,016 | 7,016 |
| Flagged midpoint states (rules) | 513 (75) | 513 (75), identical SHA-256 7a21104c… |
| Omitted by the window engine (rules) | **500 (73)** | **0 (0)** |
| Run time | 84 s | 106 s |

All 500 baseline omissions equal the original `phase3b_boundary_screen.csv` rows exactly (rule, hour, sub-interval and midpoint value). The original reported 7,018 probes. The difference is explained (17 Dec, [phase3b2_probe_count_reconciliation.json](phase3b2_probe_count_reconciliation.json)): the original kept an edge that bisects to the closing hour boundary as a probe end. Five hours have such an edge, giving exactly 7,018. The two extra probes (2020-07-30 07:45:37–08:00:00 UTC, Moon navamsa; 2021-06-11 09:00:38–10:00:00 UTC, Venus navamsa) flag none of the 588 predicates on either engine, so the flagged and omitted sets are unchanged. Evidence: [phase3b2_probe_screen.json](phase3b2_probe_screen.json). Separately, `tools/phase3b2_midpoint_audit.py` on the 500 recorded probes gives baseline 0/500 resolved and candidate 500/500 resolved.

A random sample of 60 candidate gold events (120 boundaries; 106 have a sign or nakshatra root nearby) lies within 1.0 s of independent Swiss roots. At baseline, 99 of the 106 were 1–28 s late.

Limits of the screen:
- It does not catch a primitive that changes and reverts inside one hour.
- Exact-degree, speed, latitude, combustion and station tolerances are outside it.
- Entry and bespoke rules (157 registry entries) are outside it.
- Navamsa-only ends of the 11 D9 cases still need the independent navamsa check.

## D9 interval ends and the 30-second resolution (2026-12-16)
The 2027 moon layer was regenerated in disposable baseline and candidate checkouts. 1,368 candidate D9 windows; 11 have start shifts >30 s against baseline, the same 11 cases as B2-EVIDENCE-06. Direct Swiss navamsa roots, independent of FinAstro:
- Starts: all 11 candidate starts lie within 1 s of the entry root. Two of them (Moon–Venus 2027-03-04 and 03-24) follow a 3 m 18 s and 4 m 23 s exit from the shared navamsa and re-enter at exactly the candidate second.
- Ends: 5 of 11 are within 1 s. Six are late by 3.7, 7.1, 19.7, 15.8, 8.2 and 27.6 s, the same as at baseline. A navamsa-only change is a single-primitive transition, so it is bisected to `RESOLUTION = 30 s`. Only steps with competing transitions, or rules with `boundary_resolution`, are refined to 1 s.

This 30-s policy predates Phase 3B.2 and is unchanged. Lowering it to 1 s would move many single-transition boundaries by up to 30 s, and could move some across a 17:00 ET session cutoff, as the 2021-01-27 Venus case shows. That would need a separately authorized, versioned replay. **Decision (user, 17 Dec 2026): keep the 30 s `RESOLUTION`.** Single-primitive boundaries (including the six D9 ends and the station, conjunction and equinox instants of Workstream A6) may therefore be up to 30 s late by design; competing transitions keep 1 s refinement. Evidence: [phase3b2_d9_ends.json](phase3b2_d9_ends.json).

## Workstream B — full historical event reconciliation (2026-12-17)
`tools/phase3b2_event_reconcile.py` replaces the overlap-graph components of the 16 Dec structural comparison with a deterministic one-to-one assignment per rule (exact (start, end) first, then nearest |Δstart|+|Δend| among overlapping or ≤ 60 s candidates within 3 days), followed by a split pass (one baseline window covered end to end, within 60 s, by ≥ 2 candidate windows of the same rule). Inputs: the full refresh exports of baseline 78a23a3 (161,252 rows, content SHA 47d75444…) and candidate 85167ba (161,502 rows, content SHA cfe6e459…), both built locally from the same pinned Swiss files. The baseline export's content equals the committed main copy built 23 Nov (self-test: 161,252 exact pairs). Ledger: `docs/phase3b2_event_reconciliation.json`.

| Class | Baseline rows | Candidate rows |
|---|---|---|
| Exact (same start and end) | 35,145 | 35,145 |
| One-to-one boundary shift, both ends ≤ 60 s (all ends ≤ 30 s except 3 starts at 30–60 s) | 125,892 | 125,892 |
| One-to-one, start later by 76–3,399 s (premature baseline start) | 180 | 180 |
| Split: one baseline window → two candidate windows, gap ≤ 1 h | 35 | 70 |
| New candidate fragment ≤ 1 h, no baseline counterpart | 0 | 215 |
| Unmatched baseline | 0 | 0 |
| **Total** | **161,252** | **161,502** |

No paired row changes tone. Independent check (direct swisseph, pinned hashes and returned flags verified, Sun–Rahu only; Uranus, Neptune and Pluto not modelled): 211 of the 215 new fragments have both ends within 1 s of a single-body sign, nakshatra or pada (navamsa) root and the other 4 have one end on such a root (the other end involves Herschel or a Moon aspect); 179 of the 180 late-start pairs have the candidate start within 1 s of a root with exactly one or two roots between the baseline and candidate starts, as expected for an exit and re-entry hidden inside a 30-minute grid step; the remaining one (`ta_d9_moon_pluto`, 2004-11-02) depends on Pluto. 169 of the 215 fragments and 177 of the 180 late starts are D9 (navamsa) rules.

This resolves the 8,299 "unexplained" many-to-many components of the 16 Dec comparison: they were artefacts of grouping by interval overlap (adjacent windows of dense Moon and D9 rules chained into one component), not unexplained events. Every one of the 250 extra candidate rows is accounted for (35 split halves + 215 fragments), and none of the 161,252 baseline rows is lost.

## Workstream A6 — the 157 detectors outside the window factories (17 Dec 2026)

Local container, not CI. Tool `tools/phase3b2_detector_screen.py`, tests `tests/test_phase3b2_detector_screen.py`, evidence [phase3b2_detector_screen.json](phase3b2_detector_screen.json). Baseline engine 78a23a3, candidate engine f053e89; 2000–2027.

| Group | Rules | Method | Baseline | Candidate |
|---|---:|---|---|---|
| Entries factories | 20 | hidden-reversal probe screen (the 7,016 probes of A1) | 0 flagged | 0 flagged |
| Sarvatobhadra vedha windows | 25 | same screen; predicate captured per context | **13 hidden Moon vedha states omitted** in 5 rules | 0 omitted (16 flagged, all detected) |
| Stations, conjunctions, overtaking, Sankranti | 19 | engine instants vs independent bisection roots on Swiss of-date speed, wrapped longitude difference, Sun sidereal longitude | 1,026/1,026 matched one-to-one, 0 missed, all ≤ 30 s (engine late, mean 9–16 s) | same counts; Sankrantis ≤ 1 s, more stations ≤ 1 s |
| Eclipses | 16 | layer maxima vs `swe.lun_eclipse_when` / `swe.sol_eclipse_when_glob` | 64/64 lunar, 62/62 solar ≤ 0.5 s | identical layers |
| Sankranti-derived bespoke | 3 | consume the verified Sankranti instants | — | — |
| Single-instant evaluation | 38 | daily factories at NY sunrise and other sunrise/sunset/lunation lookups; no boundary refinement; layers identical across revisions | by construction unchanged | by construction unchanged |
| Astronomy-layer spans | 22 | combustion (date-only records by design), Moon darshan at layer sunsets, Purnima under 5 ghadi and Bhadra from layer tithi/karana spans | unchanged | unchanged |
| Window-engine bespoke | 5 | engine crossings vs independent roots: Panchak (749), Mars sign (193), equinox (56), lunation (693); Leo ingress via Sankranti; Mars stations vs sign cusps | all matched one-to-one, ≤ 30 s | all matched, ≤ 1 s except equinoxes (≤ 30 s policy); nearest Mars station to a cusp 0.105° |
| No detector | 9 | not computable | — | — |

The vedha finding extends the original defect: the same hidden-reversal omission affected Moon vedha rules that the Phase 3B screen could not see (their predicate is built per context), and the Phase 3B.2 engine change removes it. The omitted rows (Venus–Moon ×3, Mercury–Moon ×3, Jupiter–Moon ×1, plus the mutual forms) are in the evidence file. Instants stay subject to the 30 s `RESOLUTION` policy (decision A4). Every one of the 157 rules is now either screened against independent geometry, shown to read only astronomy layers that are identical across revisions, or has no detector. Remaining limit: sunrise, sunset, tithi, karana and combustion layer values are not independently re-derived in this phase.
