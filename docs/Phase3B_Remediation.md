# Phase 3B remediation | independent review, 15 December 2026

Base 40433acfc3368dc3cda48f083992384e8994e453. Production correction a95abc04b3e8e810c4e95ef44f9c0d29e8aff386. The original study ran outside Git. Its archived inputs, protocol, source references, report, scripts and original outputs are in [FinAstro_Phase3B_Evidence.zip](FinAstro_Phase3B_Evidence.zip), SHA-256 695a55f1bdaa42caaae4ed9a024ac08cafd6fb3a0c4f90d507c4ced92653c925. Extract into a new folder and verify evidence.sha256. Run that version only against the specified base. Its negative audit assertion intentionally reproduces the old defect. The prospective registry SHA-256 remains 042d495dbc13654f747ae35f8a9eaa9822f1cf99460b29f352be92fd308eb72a. No change to the 12 research records or their timestamps.

## Section 34 B1

A qualifying Mercury/Jupiter/Venus tuple lost Mercury at 01:17:29.203 UTC on 3 December 2022. The Sun left Anuradha at 01:21:03.170. The hourly predicate changed from three planets to false. Single bisection only found the first change, ending the row at 20:17:48 New York on 2 December. The revised registered predicate declares Sun nakshatra plus the signs of the Sun and all three benefics. Only competing B1 edges opt into whole-second bisection. The default grid, other rules' precision and aspect logic are preserved. At whole-second resolution the final Jupiter/Venus tuple runs from 20:17:30 to 20:21:04 EST. Fractional roots in the research file precede the first qualifying or disqualifying whole second. This method does not certify intervals shorter than one second or a primitive changing twice between identical endpoints.

Both versions use the established gold close convention. The first segment's price dates are unchanged. The restored segment adds 2 to 9 December, 1809.599976 to 1810.699951, +0.060786%, flat. No active session open in the fragment. No new independent episode. All 41 reference tuples in 2000–27 now match. The historical [B1 ledger](phase3b_b1_boundary_ledger.csv) covers only the study range, 20 Nov 2000 through 20 Nov 2026.

| Historical view | Base | Corrected |
|---|---:|---:|
| Raw B1 segments / continuous episodes | 37 / 28 | 38 / 28 |
| Worked / failed / flat | 10 / 16 / 11 | 10 / 16 / 12 |
| B1 hit rate / rounded matched benchmark | 38.46% / 44% | 38.46% / 44% |
| Complete B1 sample / decisive | 36 / 25 | 37 / 25 |
| Complete mean gold move | +0.637482% | +0.621895% |
| Complete median | +0.271037% | +0.222389% |

The separately versioned research rerun retains 40% bearish against 43.45% annual and 35.37% seasonal. Both hit Holm p-values are 1.00. Only two of 252 statistical rows change. The extra flat changes B1 legacy return diagnostics. The shared family adjustment moves seasonal return BH for B1 and U3 from 0.936906 to 0.933407. No U3 financial observation changes. No speculative priority over U2.

## Sun-state component and U4

One whole-sign Rahu seventh is also the Sun occupying Ketu's sign. In user_rules.py both descriptions now travel on one string with one U4 vote. Saturn remains independent. The single-planet rule retains the alias in its explanation. No node engine, K-S2, A10, U3 or other rule change. build_metal_report.py explains the count. The [component ledger](phase3b_u4_deduplication_ledger.csv) matches rule plus start and day. Counts apply to the Sun timeline excluding Moon. Fall totals include U3 and U4. Outcome counts classify one entire component stretch, irrespective of how many labels it contains.

| Component | Base | Corrected |
|---|---:|---:|
| Stretches | 1,529 | 1,529 |
| Fall votes | 1,224 | 1,081 |
| Worked / failed | 509 / 430 | 508 / 417 |
| Flat / neutral (NOT SCORED) | 200 / 390 | 195 / 409 |
| Decisive / hit / rounded benchmark | 939 / 54.21% / 53% | 925 / 54.92% / 54% |

143 alias-bearing stretches lose one vote. 49 bearish become neutral, 30 neutral become bullish, 64 retain their direction. Verified using the raw scorer before return rounding. The comparison of 114 Saturn and 55 Rahu individual events shows 28 Rahu explanations changed and no standalone score changes. The component is continuously defined, so its one coalesced coverage span is not an independent observation count.

## Full replay and dependencies

The full baseline JSON equals the previously staged replay. Total rows 7,800 to 7,801. Among existing rows, 7,620 are identical, 143 component rows change voting details, 28 Rahu facts change, one B1 end changes and eight other analysis fields change where the explanation includes the restored contact. No existing entry, exit, price return or horizon changed. Of 60 summaries only the component and B1 change. Excluding the component there are 2,563 worked, 2,300 failed, 614 unscored and 794 to 795 flats. Year-specific bases, daily net summary and big moves agree. active_between excludes component rows before daily_net counts distinct rule and tone pairs. The restored B1 tail crosses no observation close.

The timeline and tracker consume the component. Gold sky contacts remain descriptions. Market signal tables and frozen labels use separate features. Rebuilding combined_probability.build through 23 November with fit disabled yielded matching hashes for 6,527 gold, 6,528 silver, 6,763 S&P and 6,628 Sensex rows. Original model files and configured thresholds are untouched. The Aurum export uses the walk-forward table and v1, daily karaka and forward calls. No Aurum fitting or trading run.

One of 306 gold report rows changes detail, one of 2,295 master events changes planetary_condition. The master ICS updates the corresponding description. The 4,566 Moon events retain IDs. Across 11 ICS files use PYTHONHASHSEED=0 for comparison. The existing fast_trigger_analysis.py uses process-randomized hash(item) for UIDs. Different seeds changed 29 gold and 23 silver IDs. Same-seed reruns agree apart from generation timestamps. Consider stable digests with a migration plan separately. Do not regenerate previously issued feeds in place.

## Review boundaries

See [the catalogue audit](Phase3B_Boundary_Audit.md) for separate risks and [Phase3C_Draft.md](Phase3C_Draft.md) for an unexecuted protocol. Do not treat the draft or unsupported hypotheses as permission to trade, remove a rule or change parameters. No independent 65% result. Run python tools/fetch_ephe.py and python -m pytest -q tests. For replay, use separate disposable trees on the same Phase 2C inputs. Run python tools/backtest_gold.py --years 26 on both. Verify locked probability feature dictionaries before reusing their historical probability outputs. Default forward_daybyday fits models, and month_outlook may overwrite future calls. Use the isolated, guarded scripts in the accompanying review package for the no-refit comparison.

## Additional regression and display evidence

See [the 2027 sky changes](phase3b_sky_delta.csv). The feed shows directional components only. Three previously bearish stretches become neutral and one neutral becomes bullish. Six endpoints disappear and two appear. The total goes from 16,238 to 16,234. Three of 36 gold tracker best windows change only the accompanying list of other signals. Preserve all these display changes independently of the signal tables. No new B1 session or individual U4 activation.

The final precision guard handles a fractional right endpoint that leaves a bracket longer than one but shorter than two seconds. Flooring could repeat the lower bound. Advance to the next whole second in that case. The historical and calendar replay grids start on whole seconds, making this guard unreachable in those runs. The focused test uses a 1.5-second bracket. All regression tests also check the locked research archive against its internal manifest.

## Staged acceptance

The existing refresh-only HTML checksum detected the expected single U4 wording change. The updated regression requires the corrected checksum, exactly one new description and the original Phase 3A checksum after reversing only that substitution. The published snapshot pin is untouched. The final regression also covers the second-level progress guard in 5521325fe9d19449f9fd689d077bef56a1406984. The ledger commit is c040b06bddc5301df48d014ac161560a4feee247.

Both isolated stages rebuilt 365 daily rows and twelve month contexts, plus the two November vintages and December. The staging adapter recomputes feature dictionaries and refuses to reuse the prior staged probability vectors if a dictionary differs. Numerical comparison found no change to signals, tallies or probabilities across 821 context rows including repeats. No independent probability refit. All 37 checks passed on each late-2026 calendar. Weekly input classes and event timestamps match the prior staging evidence. The guarded weekly renderer reuses the historical class statistics and third recount check. The other three checks run afresh. 19,186 versus 19,182 ET/IST timestamp pairs checked. Three weekly days change the descriptive At chance count. All 3,285 priced and 12 forward Aurum call rows matched. Compare the original published vintages separately, never overwrite them with a later research scenario.
