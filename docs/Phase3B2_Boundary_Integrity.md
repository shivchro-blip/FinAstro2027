# Phase 3B.2 — Boundary integrity (Workstream A)

**Status: implementation self-assessment, not independent acceptance.** Detailed checkpoints are in [Phase3B2.md](Phase3B2.md) and [coordination/STATUS.md](coordination/STATUS.md).

| Item | Evidence | Self-assessed status |
|---|---|---|
| Original 500 flagged probes | Midpoint audit: baseline 0/500 resolved, candidate 500/500 (73 rule IDs) | PASS (scoped) |
| Full 7,018-probe screen | Re-enumerated 7,016 probes; candidate omits 0/513 flagged states; baseline omissions equal the original 500 exactly | PASS for the screen's primitive set; 2-probe count gap unexplained |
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

All 500 baseline omissions equal the original `phase3b_boundary_screen.csv` rows exactly (rule, hour, sub-interval and midpoint value). The original reported 7,018 probes; the 2-probe difference is unexplained and leaves the flagged and omitted sets unchanged. Evidence: [phase3b2_probe_screen.json](phase3b2_probe_screen.json). Separately, `tools/phase3b2_midpoint_audit.py` on the 500 recorded probes gives baseline 0/500 resolved and candidate 500/500 resolved.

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

This 30-s policy predates Phase 3B.2 and is unchanged. Lowering it to 1 s would move many single-transition boundaries by up to 30 s, and could move some across a 17:00 ET session cutoff, as the 2021-01-27 Venus case shows. That needs a separately authorized, versioned replay. Recommendation: decide the policy explicitly. Evidence: [phase3b2_d9_ends.json](phase3b2_d9_ends.json).
