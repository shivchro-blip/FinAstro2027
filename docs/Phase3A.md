# Phase 3A research log · Gold U1 and TA §34 A10

15 December 2026 ET · accepted retrospective study and independent review follow-up. Baseline main 7833909516e326d463de9cdc9c11f561ce6b6bc2. Neither rule has an established independent predictive edge. Preserve production eligibility pending source adjudication. No signal optimization, model changes, revised historical calls or prospective claim.

## Source evidence and interpretations

[User gold note](../Reference_materials/user_notes_gold.md), line 6, 20 November 2026, reads “Sun sitting in the nakshatra of Venus Mercury Jupiter can trigger Gold price Rise...” U1 implements the nine stars of those lords. This permits a rise without asserting equal predictive power. The contact rule on line 7 is separate. No added filters. Only Bharani and Punarvasu overlap A10.

Devendra Chaturvedi, Tech-Astro Analysis (2020), repository PDF in Reference_materials, §34 A, PDF 155, printed 125, gives the English original.

> 10. When Sun on Bharni, kritika, Punarvasu & Pushya but not Aspected by Benefic - More Bullish if Aspected by Malefic

[2026 reference](../data/source_2026.html#L3454-L3465), Gold bullish 7, uses “or” between stars. Its Mercury example does not settle whether same-sign presence blocks the signal. §34 B1, PDF 156, printed 126, says “either with or Aspected by Benefic”, supporting a possible distinction. The cover attribution to Argh Martand does not establish a verified classical passage. The text establishes neither a numerical strength increment nor a trading horizon or a Ketu-specific aspect.

| Reading | Conditions and status | Events | Up / decisive | Annual matched | Seasonal matched |
|---|---|---:|---:|---:|---:|
| U1 | User rule, unchanged | 234 | 114/205 (55.61%) | 56.53% | 55.94% |
| A10 inclusive | Production. Veto Mercury, Venus or Jupiter in the same sign or casting whole-sign aspect. Malefic contact descriptive only. | 70 | 30/61 (49.18%) | 55.38% | 52.68% |
| A10 aspect only | Research variant. Exclude conjunctions in both predicates, retain study planet lists and drishti. No production switch. | 122 | 55/106 (51.89%) | 54.98% | 52.86% |
| Mercury group | Secondary U1 subset | 78 | 43/66 (65.15%) | 56.24% | 62.31% |
| Revati | Secondary U1 subset | 26 | 18/21 (85.71%) | 55.30% | 76.40% |

The variants count contact segments, not independent trials. Coalescing adjacent eligible production segments yielded 27/54 decisive in 63 episodes. Seasonality and small samples matter. All 650 Revati matched starts were exposed. Revati's annual Holm p of 0.0144 became 1.00 against seasonal matches. U1 and A10 seasonal adjusted p values were also 1.00. These controls cannot separate annual solar timing from ordinary calendar effects.

The accepted protocol of 14 December (SHA-256 0d81d4aa9a1d8d9367986b9d5b23f32ead6498b172cbdff7e6d75de8fd1f3e94) used GC=F daily bars from 20 November 2000 through 20 November 2026. Compare decisive outcomes with same-length moves in the same November year, then with other years using the first holding month/day rolled forward to an observed session. Resample November years in circular blocks of three, 10,000 draws, seed 34010, with fixed reference panels. Holm families separate the two primary hypotheses and 12 secondary comparisons. Rates above are accepted historical research. The correction replay checks production, without rerunning the hypothesis search or promoting a subset.

## Node audit and scope

| Path | Convention and review decision |
|---|---|
| finastro/pdfref/detect.py and config/conventions.yaml | Shared whole-sign aspects include seventh for both mean nodes. Preserve this behavior. Opposite mean nodes put Rahu's seventh in Ketu's sign and vice versa. |
| finastro/pdfref/catalogue.py, A10 | Formerly the general helper listed both nodes on either side of the axis. Keep Mars, Saturn and Rahu contacts. List Ketu only in the Sun's sign, consistent with gold sky summaries in tools/backtest_gold.py and tools/sky_changes.py. This corrects attribution without asserting a universal convention. |
| finastro/pdfref/user_rules.py, U4 | The Sun with Ketu and Rahu's seventh describe the same geometry. The contact detector emits one interval. Legacy sun_state may list both fall labels in its component tally (143 of 1,529 segments contain Ketu). Preserve that historical tally and disclose the alias in tools/build_metal_report.py. Components are excluded from the net. |
| [Karaka note](../Reference_materials/user_notes_gold_karakas.md#L22-L25), K-S2 | The note mentions Ketu but does not settle its drishti. The historical detector tests Saturn 3/7/10 or Ketu 7. The Saturn-only title understated coverage. Correct the title, bodies, qualifications and downstream summaries. Of 259 segments, 88 include Ketu and 28 have no Saturn. Removing that aspect would require separate approval and a new study. K-S3 tests conjunction, K-S5 trine or conjunction. |
| tools/build_metal_report.py, doc26_gold_bull_02 | Explicitly uses both nodes' sevenths for the Libra condition. Preserve all 26 historical events. |

### Four corrected contacts

[Complete 70-event ledger](phase3a_a10.csv) records both labels, market dates and outcomes. Nine Ketu mentions become five genuine same-sign contacts. In these four rows the Sun was with Rahu, opposite Ketu. The remaining malefic indication always survives. No boundary, eligibility, strength category or financial result changes.

| Start ET | Before | After | Return | Outcome |
|---|---|---|---:|---|
| 2003-05-14 | Rahu, Ketu | Rahu | +4.68% | Worked |
| 2022-04-27 | Rahu, Ketu | Rahu | −1.76% | Failed |
| 2022-04-28 | Saturn, Rahu, Ketu | Saturn, Rahu | −2.66% | Failed |
| 2022-05-11 | Saturn, Rahu, Ketu | Saturn, Rahu | −1.78% | Failed |

### Activity, market dates and maturity

1. Astronomical activity is the half-open interval from entry up to exit in America/New_York. Each overlapping civil day may show the event, including weekends. Preserve distinct same-day segments. An expired interval no longer remains active for a nominal six-day display.
2. Market entry uses the last observed daily close at or before onset under the project's 17:00 ET proxy. This retrospective convention can precede onset. It is not an executable fill. Use actual bar dates, skipping absent dates without imputing holiday prices.
3. For at least 72 elapsed hours and at least two observed trading steps, score to the last close at or before exit. Otherwise score to the fifth observed close after entry. The label “instant” is the historical fallback name. Absolute moves under 0.5% are flat.
4. The outcome matures at the terminal session. The daily view uses only observed dates through the day or data cutoff. Pending means evidence is incomplete, including cases where the mode itself is undecided. A clipped historical window is distinct from a completed observation. No forecast obtains a future price.

The old display classified 64 windows and six instants by a 24-hour test. Scoring has always used 50 windows and 20 five-session observations. Filter the ledger on legacy_display differing from score_mode. Twelve lasted 24 to under 72 hours. Two longer intervals beginning 2001-05-11 and 2015-07-16 had fewer than two steps. All 14 were scored on five sessions. Separately, 15 scores ended after the old display's last date. For example the 2022-04-27 segment ended on April 28, with entry April 26 and maturity May 3. The two clocks now have separate fields.

## Correction replay and reproduction

Use separate disposable copies of the baseline and correction with identical tracked prices, astronomy inputs and pinned Swiss files. Follow [Phase 2C integration](Phase2C_Integration.md) for the cache prerequisites and refreshed outputs. Keep an untouched archive outside the refresh. The focused replay on staged inputs uses the following commands.

```bash
python tools/fetch_ephe.py
python -m pytest -q tests/test_phase3a.py
python tools/build_pdf_calendar.py
python tools/build_metal_report.py gold
python tools/backtest_gold.py --years 26
python tools/gold_karaka_rules.py
python tools/calendar_2026.py
python tools/forward_daybyday.py 2027-01-01 2027-12-31
FINASTRO_TEST_BUILD=1 python -m pytest -q tests
```

For the archived checkout use plain python -m pytest -q tests. The six new cases use the actual registered detector, Swiss snapshots and observed gold prices, allowing 30 seconds for a different grid origin. The ledger is fixed to baseline results with expected corrected labels. Check start/end, star, contact set, mode, dates, step count, return and classification. It also tests the production conjunction veto, K-S2 isolation, missing dates, midnight, pending outcomes and both daily render paths.

| Same-input comparison | Main | Correction | Change |
|---|---:|---:|---|
| Gold history | 7,800 | 7,800 | Identical boundaries, directions, returns, outcomes, net and all 60 rule summaries. 70 timing records, four fact edits and 259 K-S2 rule/body descriptions. |
| A10 worked / failed / flat | 30 / 31 / 9 | 30 / 31 / 9 | No horizon changes |
| K-S2 worked / failed / flat | 91 / 145 / 23 | 91 / 145 / 23 | One title change in the 11-rule karaka summary |
| Forward gold rows | 306 | 306 | 58 qualification changes including ten K-S2 detail and rule edits. Both give 199 bullish, 71 bearish, 33 mixed and three neutral. |
| 24 Nov to 31 Dec 2026 | 38 days | 38 days | Same day records and 37 checks |
| Rebuilt 2027 master | 2,295 | 2,295 | Same identifiers, times and rule membership. 52 qualification edits including ten K-S2 descriptions and four A10 calculation texts. Only the refreshed HTML snapshot pin changes. The 2,211-event archive stays intact. |
| Daily 2027 | 365 | 365 | Identical probabilities, signals and tallies. A10 timing on 14 dates, all pending. Both segments meeting at 08:11 ET on July 20 are now visible. No additional forecast vote. |

Local staged regression passed 233 tests with three warnings (AnyIO deprecation and two ERFA historical-date warnings). The three Swiss file hashes passed. Archived monthly calls and the two reference exports passed 14 SHA-256 comparisons. No generated outputs are proposed for publication. See the correction PR for the clean CI run. Remaining decisions are the A10 conjunction reading and any future cross-rule policy for Ketu or duplicate U4 labels. No approval for those changes is implied.
