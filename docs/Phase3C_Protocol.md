# Phase 3C — confirmatory protocol for gold U2 and U4 (protocol only)

**Status: PROTOCOL DRAFT, NOT AUTHORIZED TO RUN.** Written 16 December 2026 under Phase 3B.2 Workstream L. No Phase 3C outcome has been computed or inspected. Starting Phase 3C needs both of these: Phase 3B.2 final acceptance by the independent reviewer, and explicit user approval. This document turns the reviewed design in [Phase3C_Draft.md](Phase3C_Draft.md) into a checklist that can be frozen. If the two documents ever disagree, the draft's scientific wording governs until a dated amendment resolves the difference.

## 1. Hypotheses (unchanged from the draft)

| ID | Direction | Exposure | Source |
|---|---|---|---|
| H-U2 | Gold rises | Union of Venus, Mercury, Jupiter and waxing-Moon contacts with the Sun (conjunction = same sidereal sign; aspects as listed in the draft) | User gold note line 7 |
| H-U4 | Gold falls | Union of Saturn and Rahu contacts with the Sun; Rahu's seventh and Ketu's conjunction count as one exposure | User gold note line 9 |

The primary endpoint is excess hit probability at the fifth observed session. Counting starts from the first complete exchange session that opens strictly after activation while the condition is still active; that opening session counts as session one. A move is decisive when its absolute simple return is at least 0.5%. Nothing is rounded before classification. There is one position per family episode.

## 2. Preconditions that Phase 3B.2 must deliver before freezing

| Precondition | Evidence so far (16 Dec 2026) | Status |
|---|---|---|
| Contact and phase boundaries match independent roots | Candidate production solar windows ≤1.00 s from independent Swiss roots (1,261 windows); all new metal-capture boundaries ≤1 s; K-B2 2006 full-Moon end matches the independent elongation root | Scoped PASS (self-assessed) |
| No reversible crossings hidden inside a grid step | All 500 original flagged probes are resolved by the candidate engine; the baseline missed all 500. The full re-enumeration of 7,018 probes is not done | BLOCKED |
| Ephemeris backend and files pinned and checked | Three SHA-256 values pinned; actual returned flags checked | Scoped PASS |
| Deterministic caches and outputs across processes | Partial | BLOCKED |
| Frozen 2027 outputs and prior research unchanged or explained | Phase 3B statistics byte-identical, baseline vs candidate; integration comparison in progress | BLOCKED |
| Independent reviewer acceptance of Phase 3B.2 | none | BLOCKED |

## 3. What gets frozen, in one immutable commit, before any outcome is seen

1. This protocol and the draft, with their SHA-256 values.
2. The code revision: detectors, the engine, `finastro/ephem.py` and the Phase 3C analysis script, written and tested on synthetic data only.
3. The Swiss files `sepl_18`, `semo_18`, `seas_18` (pinned hashes in `finastro/ephe_manifest.py`); Lahiri; mean node; America/New_York.
4. The price file and its SHA-256. GC=F daily, 20 Nov 2000 – 20 Nov 2026, is retrospective-only and treated as already inspected.
5. The session calendar, the entry and roll rule, the 0.5% flat threshold, and the horizons (5 sessions primary; 1, 3, 10, 20 and full duration secondary).
6. The control design: other-year month/day rolled to a session; within cohort, matched on the sign of the 20-session trend and on quarter; at least 3 eligible decisive controls per pair.
7. Inference: 10,000 joint circular 3-year block resamples, seed 34012, Holm at 5% across the four primary contrasts, BH at 5% across the secondary set.
8. Decision thresholds. No directional inference below 20 decisive non-overlapping episodes and 10 contributing years. A prospective decision needs 100 independent episodes over at least 10 years and a dependence-aware 95% lower accuracy bound of at least 65%, plus positive expectancy at observed and stressed costs.

## 4. Order of work once authorized

1. Freeze commit and tag; record hashes in the research log.
2. Generate the geometry ledgers only: contact tuples, episodes and overlaps, with no prices loaded. Check them against independent roots.
3. Reviewer sign-off on the geometry ledgers.
4. Load prices and run the frozen script once. Archive every output, including failures.
5. Report all primary and secondary results, losing trades, attrition and unidentifiable cells.
6. Prospective archive: timestamps written before activation, append-only.

## 5. Prohibited

- Any change to orbs, weights, thresholds, horizons, contact lists or years after outcomes are visible.
- Early stopping.
- Discretionary extensions.
- Using Phase 3C results to alter production labels, models or frozen forecasts without a separate approval.
- Claiming calibration or Brier scores without a separately preregistered probability forecast.

## 6. Amendment log

| Date | Change | Reason |
|---|---|---|
| 2026-12-16 | Protocol checklist created from the reviewed draft; preconditions table added from Phase 3B.2 evidence | Workstream L |
