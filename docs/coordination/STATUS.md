# Work status — shared handoff
Owner: Work. Update after each bounded unit, including when blocked.
Initial checkpoint (reviewer observed): implementation 2261f1fb9662e7afb9bbb837cefa4a77b18a0afc introduced dedicated event capture workflow. Prior 54468ca regression and astronomical workflows passed; midpoint job skipped. Research log reports 298 passed, 1 skipped, 2 warnings. Older baseline calendar passed; raw datasets absent from its artifact. Latest candidate calendar and dedicated capture results need fresh inspection.
Active task: B2-EVIDENCE-01.
## Work update template
- UTC timestamp / task ID:
- Implementation SHA / tested SHA:
- Completed changes:
- Actual CI run IDs, conclusions and artifact URLs:
- Dataset hashes, counts and reconciliation:
- PASS / FAIL / BLOCKED gates:
- Remaining uncertainty and exact next action:
- Protected files / production changes:
Do not claim completion from queued runs or aggregate counts. Preserve previous checkpoints in docs/Phase3B2.md.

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
