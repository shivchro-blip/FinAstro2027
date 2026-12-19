# FinAstro 2027: project knowledge base (gold and silver work)

This is the single place to start. It records every source, decision, method and finding from the gold and silver work of 19–21 Nov 2026, and the commands that rebuild every output. It was last updated 22 Nov 2026.

The work is logged entry by entry in `build/pdfref/analysis_log.json`, which is shown in both trackers. The 2027 calendar build from before this work is described in `README.md` and `build/NEXT_SESSION.md`.

## 1. Conventions (fixed for all gold/silver work)

| Item | Convention |
|---|---|
| Time zone | US Eastern (America/New_York, EST/EDT) in every report; IST only alongside in the NY master calendar |
| Zodiac | Sidereal, Lahiri ayanamsa (Swiss Ephemeris, `ephe/`), geocentric |
| Nodes | Mean node; Rahu and Ketu always retrograde |
| Aspects | Whole-sign graha drishti: every planet 7th; Mars 4/8, Jupiter 5/9, Saturn 3/10; Rahu 7th only. Ketu by conjunction for A10 attribution and gold sky summaries. Shared detector and historical K-S2 retain Ketu 7th. See [Phase 3A](docs/Phase3A.md) |
| "With / together" | The same sidereal sign |
| Hindu day | New York sunrise (Mumbai for Indian festival and darshan cross-checks) |
| Darshan | First sunset with elongation ≥ 12° and Moon age ≥ 20 h |
| Event detection | Hourly grid, boundaries bisected to 30 s; each boundary checked against the astronomy layer within 3 min |
| Prices | COMEX continuous front month from Yahoo Finance: gold GC=F, silver SI=F |

## 2. User decisions (respect these in future work)

- **NYSE and USA foundation charts and the NYSE monthly solar-return technique are in scope** (24 Nov 2026). The user shared an astrologer's charts and forecast; reports call this material **Solar return**. The technique is reconstructed in `tools/nyse_charts.py` and is tested both the Solar return way (tropical) and ours (sidereal Lahiri). The user will keep sending updates; add them to the same tool and report.

- **Market prices and astrology only** (24 Nov 2026): news and fundamentals are not used or recorded. Explanations of market moves are astrological, and the market event log keeps prices, sky and conditions only.

1. **Implement rules only when a source states them.** The user declined extrapolations "without having the full picture", for example a Moon-based mirror of the gold Sun rules for silver.
2. **Bayer and the Western sources are excluded:** McWhirter, Williams, Weingarten, Timing Solutions, and the 'Moon and Silver' guide, which is built on the Timing Solutions / RBS lunar method. They are reviewed in `OTHERS_FINANCIAL_REVIEW.md` but not implemented.
3. **Vedic sources are implemented:** TA, KD, the 2026 document, the user's Sun notes U1–U4, the user's gold karaka rules K-B1–K-S5 (9 Dec 2026), and Brihat Samhita Ch.41–42 and 10.17.
4. **Brihat Samhita 41.9–13** is implemented through **Financial Astrology Model v1.0**, using the methodology the user supplied:
   - "costly and scarce" means scarcity price pressure (bullish);
   - "thrive, fetch good price" means the demand/value index;
   - "strong" means Shadbala at or above the BPHS requirement.
5. **Silver has no sign in Brihat Samhita Ch.41**, so the Model v1.0 reading for silver is "Insufficient data". Do not assume Cancer.
6. **Reports are tracked and kept up to date.** Every analysis gets an entry in `build/pdfref/analysis_log.json`. The user asks "Create PR and merge" when a round is done; work is developed on branch `claude/affectionate-goldberg-fhy3zb`.

## 3. Sources and where they live

| Source | Files | Status |
|---|---|---|
| TA: *Tech Astro Analysis* (2020, 265 pp.) | `Reference_materials/Tech Astro Analysis…pdf`; extraction in `Reference_materials/extracted/TA_*.html`, `TA_verified_transcriptions.md` | Every computable rule is in `finastro/pdfref/catalogue.py` |
| KD: *Parth Prophecies* deck 2026 (223 pp.) | `Reference_materials/KD Final PPT PDF 2026.pdf`; `extracted/KD_*.html` | In the catalogue |
| 2026 document (*Parth Prophecies 2026*) | `data/source_2026.html` | Configuration rules (`finastro/rules/`); gold/silver extras (`doc26_*`) in `tools/build_metal_report.py` |
| Kindle chapters (Ch.0–20) | `Reference_materials/Kindle_*.html` | Context. Ch.15: Sun → gold and Moon → silver are the only classical metal rulerships; Indian festival-demand dates (`kindle15_*`, not scored) |
| User's gold notes U1–U4 | `Reference_materials/user_notes_gold.md`, `finastro/pdfref/user_rules.py` | Implemented, with a conflict note on every row |
| User's gold karaka rules K-B1–K-S5 (9 Dec 2026) | `Reference_materials/user_notes_gold_karakas.md`, `finastro/pdfref/user_rules.py` | Implemented and tested (`tools/gold_karaka_rules.py`); all at chance |
| `Reference_materials/Others` (45 files) | `extracted/OTHERS_FINANCIAL_REVIEW.md`; OCR of the 3 scanned books in `extracted/ocr/` | Only Brihat Samhita implemented (Section 5); BPHS used for Shadbala |
| Brihat Samhita, tr. P.S. Sastri 1946 | `Others/jyotish_brihat-samhita…pdf` | 42.14a/b, 10.17, 42.6 in `finastro/pdfref/bs_rules.py`; 41.9–13 in `finastro/pdfref/bs41_model.py` |
| BPHS, tr. R. Santhanam | `Others/BPHS/BPHS - 1 RSanthanam.pdf` Ch.27 | Shadbala in `finastro/pdfref/shadbala.py` |
| Added 27 Nov 2026: Tajika Neelakanthi (Hindi/Sanskrit, Chowkhamba; legacy-font text, 300 pp.) | `Others/Tajikneelkanthi.pdf`; OCR in `extracted/ocr/tajika_neelakanthi.txt` | Read 27 Nov 2026: `extracted/NEW_SOURCES_REVIEW_2026-11.md` (N1–N9, T-rules). Not implemented yet |
| Added 27 Nov 2026: Balabhadra's Hayanaratna, "The Jewel of Annual Astrology", ed. and tr. M. Gansten (Brill 2020, Sanskrit–English, 1044 pp.) | `Others/9789004433717-57015.pdf` | Read 27 Nov 2026: `NEW_SOURCES_REVIEW_2026-11.md` (N4, N5, T1–T11). Not implemented yet |
| Added 27 Nov 2026: Brihat Samhita of Varahamihira (scanned edition, 496 pp.) | `Others/b29353130.pdf` (N. Chidambaram Iyer's English translation, 1884) | Read 27 Nov 2026: `NEW_SOURCES_REVIEW_2026-11.md` (B1–B15). Not implemented yet |
| Not added (over GitHub's 100 MB limit): Dreyer, *Vedic Astrology* (463 MB) and BPHS in Hindi (125 MB) | user's PC only | BPHS is already here in two English translations (Santhanam, G.C. Sharma) |

Known data problems:
- `bayer_all_48_rules.docx`: Rules 25–48 are not Bayer's 1940 rules.
- Duplicate PDFs: BPHS volume 2 appears twice; two Sharad Joshi PDFs appear twice.
- The exaltation-table image has wrong glyphs; its sign names are correct.
- The Moon's Shadbala requirement is 360 virupas (BPHS 27.32), not 370.

## 4. Code map

| Path | What |
|---|---|
| `finastro/pdfref/engine.py`, `detect.py` | Ephemeris snapshot, grid, window/crossing detection, Hit/Ctx |
| `finastro/pdfref/catalogue.py` | All TA/KD rules, about 734 entries; imports `user_rules` and `bs_rules` at the end |
| `finastro/pdfref/vedha.py` | TA vedha wheel, 2026 label mapping, Atichari levels |
| `finastro/pdfref/user_rules.py` | U1–U4 (gold, Sun); K-B1–K-S5 (gold karakas Sun, Jupiter, Mars; 9 Dec 2026) |
| `finastro/pdfref/bs_rules.py` | Brihat Samhita 42.14a, 42.14b, 10.17, 42.6 |
| `finastro/pdfref/shadbala.py` | Shadbala (BPHS Ch.27) and Ashtakavarga (BPHS Ch.66); `convention="bphs"` or `"raman"` |
| `finastro/pdfref/bs41_model.py` | Financial Astrology Model v1.0 (gold) |
| `tools/build_metal_report.py gold\|silver` | Reports, 20 Nov 2026 – 31 Dec 2027 (ET) |
| `tools/build_pdf_calendar.py [--html-only] [--ics-only]` | NY 2027 master calendar (json, csv, html, ics) and Moon layer. `--html-only` / `--ics-only` re-write the page / the .ics from the master JSON. The .ics gives every event a unique UID (a repeat gets `-2`, `-3`), keeps the times of the existing-calendar rows (their NY strings, `ny_to_utc`), writes categories as separate values and notes windows clipped by the scan; the page shows such windows as "before …" / "after …" |
| `tools/backtest_gold.py [--metal silver] [--years N]` | Rule backtests against COMEX closes |
| `tools/test_source_rules.py` | Tests of the 'Others' rules, 2000–2026 |
| `tools/build_bs41_model.py` | Model v1.0 calendar and 2000–2026 backtest |
| `tools/gold_deep_analysis.py [start] [end]` | Day-by-day gold analysis for a date range: rules with their 26-year records, transits, aspects, Model v1.0 and seasonality. A hand-written `..._notes.md` beside the output is rendered at the top |
| `tools/test_venus_visibility.py` | TA Section 18 Venus combust / rise rules on gold and silver 2000–2026, the January 2026 case and the next dates |
| `tools/big_move_analysis.py [threshold_pct]` | Gold's ±2% days 2000–2026: events within ±3 days, states and active gold rules vs a same-year expected count (Poisson, FDR) |
| `tools/big_move_forward.py [start] [end]` | Dates of the big-move leads from 22 Nov 2026 to 31 Dec 2027 with watch stretches (html, json, ics) |
| `tools/gold_outlook.py [start] [end]` | One timeline to end-2027: best-rule windows, volatility watch dates, Venus dates, month by month (html, json, ics) |
| `tools/fast_trigger_analysis.py [start] [end]` | Fast-planet triggers inside the watch windows (2000–2026 test with permutation check) and the narrowed forward days |
| `tools/gold_signal_table.py [start] [end]` | Simple gold table to end-2027: bullish / bearish / volatile, strength High / Moderate / Low, why |
| `tools/test_signal_table.py` | Backtest of the signal table's High / Moderate / Low (walk-forward 2013–2026, source rules only, in-sample) |
| `tools/metal_cfg.py` | `--metal silver` switch for big_move_analysis, big_move_forward, gold_outlook, fast_trigger_analysis, test_signal_table and gold_signal_table. Silver's big-move threshold is 3.5%, as rare as gold's 2%. Outputs are `silver_*` |
| `tools/market_events.py` | Detects every general-market rule event 2000–2026 (about 628 rules), takes about 30 min; writes the git-ignored cache `build/pdfref/backtest/market_events_2000-2026.json.gz` |
| `tools/backtest_market.py` | 26-year direction backtest of those rules on the S&P 500 and the Sensex, each in its own exchange time (16:00 ET; 15:30 IST); FDR; walk-forward; best rules' dates to end-2027 |
| `tools/market_summary.py` | Market findings page: robust big-move factors (q < 0.10, both halves, p < 0.01 without the 2008–09 and 2020 crashes) and their dates |
| `tools/calendar_rules_backtest.py` | Generates the original calendar's rule layer (`finastro/verdicts.py`; 2026 document catalogue B, configuration groups, sub-tables) for every year 2000–2026 and backtests it: SPX→S&P 500, NIFTY→Sensex, GC, SI; direction rules on direction, condition-only rules on big-day frequency. The cache in `build/pdfref/backtest/calendar_verdicts/` is git-ignored |
| `tools/market_signal_table.py` | Simple S&P 500 / Sensex bullish-bearish tables to end-2027. Rules qualify when p < 0.05 on one index and they beat the base in both halves on both indices. Strength High / Moderate / Low by p on the two indices; robust big-move factors are shown as Volatile |
| `tools/validate_external_model.py` | Check of an outside model's crash table and 2026–2029 roadmap: planet positions, its "signatures" on the S&P 500 1928–2026 (`spx_GSPC_daily_1928.csv`), and its windows against our tables and robust factors |
| `tools/day_report.py [YYYY-MM-DD]` | One day: positions, panchang, every active rule (gold, silver, general, calendar) with its 26-year record, our table signals, the watch windows and the actual moves. The latest report is published |
| `tools/sky_changes.py START END` | Every planetary change in a date range, in ET and IST: sign, nakshatra, pada and navamsa changes; tithi, karana (Bhadra) and yoga; aspects beginning and ending; exact degree aspects; rule starts and ends with their 26-year status; a daily position table |
| `tools/rule_tally.py [DATES]` | Net of active general-market rules with a good record per day, with a walk-forward test of the tally |
| `tools/trigger_study.py [--log DATE]` | Tests candidate fall and rise conditions day by day 2000–2026 on the S&P 500, Nasdaq, Sensex, gold and silver (same-day move, same-year base); checks Mars–Jupiter-with-a-node episodes on the S&P since 1928; keeps the market event log `build/pdfref/market_event_log.json` (big days with prices, sky and conditions) |
| `tools/nyse_charts.py` | NYSE (17 May 1792) and USA (4 Jul 1776, Sibly) natal charts, sidereal and tropical; transits to them; NYSE monthly solar returns (the Solar return tropical version and our sidereal one) with a 1928–2026 S&P backtest of the Solar return indications; the Solar return open forecasts |
| `tools/author_forecasts.py` | Scorecard of the Solar return forecasts (kept in its FORECASTS list), astronomy check of the transit statements, and 1928–2026 S&P tests of the degree-aspect rules (all days and each episode once) |
| `tools/dasha_transits.py [DATE]` | Vimshottari dashas of the USA and NYSE charts at all five levels (Maha, Antar, Pratyantar, Sookshma, Prana); the transit of each running lord; Pratyantar and Sookshma timelines with S&P moves; birth-time sensitivity; 1928–2026 S&P test of the lords |
| `tools/model_check_60d.py [END]` | Our tables' labels rebuilt for each of the last 60 days (gold, silver, S&P, Sensex), against the actual moves |
| `tools/combined_probability.py [END]` | Every layer joined into one probability per day (up today, up over 5 sessions, big day) by naive Bayes on log-odds; scored on the last 60 days and walk-forward 2013–2026. Caches `backtest/market_label_history.json.gz`; reads `backtest/{gold,silver}_label_history.json.gz` from `test_signal_table.py` |
| `tools/forward_daybyday.py [START] [END]` | Day-by-day forward page. For each day it shows:<br>• all transits and changes (from `sky_changes.py`)<br>• every active catalogue rule with its record, and the calendar-layer rows<br>• the four tables, watch windows, outlook, agreement and fast triggers, robust factors and Model v1.0<br>• USA/NYSE dashas (5 levels) and lord transits, gochara, Chandra and Tara bala<br>• the Solar return forecasts and rules, and the Mars–Jupiter–node lead<br>• combined probabilities |
| `tools/dasha_combinations.py [START] [END]` | Classical reading of the USA and NYSE dasha chains. Each Antar, Pratyantar, Sookshma and Prana lord is judged on:<br>• its relation to the parent lord (6/8, 2/12 vs kendra, trine, 3/11)<br>• natural friendship<br>• the houses it rules and its natal house<br>• its dignity<br>• its transit (house, malefics or Jupiter on its natal sign, transit dignity)<br>Tested on the S&P 1928–2026, and lists the coming combinations. `chain()` and `chain_score()` are used by `forward_daybyday.py` |
| `tools/solar_return_generate.py` | Generates the Solar return monthly NYSE charts (tropical 27°18' returns, New York) to Dec 2027.<br>• Readings use only the stated indications.<br>• Shows when the Solar return transit rules are active.<br>• Daily calls in the same style, calibrated on the 9 days Solar return called.<br>• Checked against Solar return's calls and against 1928–2026 |
| `tools/calendar_2026.py [START] [END]` | **The calendar** to 31 Dec 2026, one page. It shows:<br>• first, **All findings in one place** (`#all`): every method's verdict, our labels from today to the end, and every dated item from every layer with its record and weight<br>• the yoga follow-ups (`#yf`) and the five traditional timing rules (`#wt`), read from their JSON files<br>• key dates and a calendar grid<br>• signal spans and the Solar return section<br>• each day in full: sky, the four markets, Solar return, every rule and calendar row with records, other analyses<br>• the track record and why the Sensex scored higher<br>• automatic verification checks<br>It uses `forward_daybyday.build()` and `solar_return_generate.py`, and replaces the forward day-by-day page |
| `tools/kartari_test.py` | Paap Kartari (B116 Mercury, B117 Jupiter; hemming as in config `valence.kartari`) and Shubh Kartari (exploratory). Shows when each occurs and tests it on the S&P and Sensex, 2000–2026: §6 method, both halves, big days, and a permutation check for B117. Windows from the overlapping yearly astronomy files are joined by `merge_spans` (same pair overlapping or touching joined; a window starting where another pair's ends kept; fixed 29 Nov 2026, QA audit K-1) |
| `tools/kartari_jan2027.py` | B116 Mercury Paap Kartari in Jan 2027, S&P (ET) and Sensex (IST). Lists the windows and their sessions, describes every past window by B116's own conditions (Sun among the malefics, combustion, benefic aspect), and scores past windows matched to the January ones. Shown in the 2026 calendar's January 2027 section |
| `tools/doc_dec2026_check.py` | The 2026 document's December table checked: printed IST times against our ephemeris, presence in our calendar, and 2000–2026 S&P/Sensex records. It also tests the stated directions the calendar layer had not scored: Bhadra by the document's sec-142 tone rule, Moon–Mercury same D9, Rahu/Ketu nakshatra on Thursday, apogee/perigee, Mercury in Mula, Vargottam Mars, Mars ahead of Jupiter. Shown in the 2026 calendar |
| `tools/global_predictions.py` | Global Predictions, an outside forecast of the US market for 24 Nov – 5 Dec 2026. Keeps the calls (FORECASTS), checks the astronomy, scores the calls against the S&P (volatility windows against the trailing default rate), and tests the same configurations since 1928 (big days, sharp reversals, direction) through `author_forecasts.tests(conds)` |
| `tools/yoga_claim.py` | The FinAstrology11 yoga claim (an X post, 28 Nov 2026: Shiva, Saubhagya, Priti bullish; Shukla, Siddhi, Dhriti, Atiganda, Vyaghata bearish; "accuracy 65 to 74%"), an outside forecast. The day's yoga is the one at local sunrise (New York for the S&P, Mumbai for the Sensex), with the open, most of the session and (S&P) the Indian almanac's yoga as checks. Scores November 2026 day by day, the long records (2000–2026 both markets, halves, S&P 1928–2000, each yoga with BH, random 3+5 lists, months and rolling 12-month stretches, the last 12 months against the 25 years before, fit-one-year-trade-the-next, walk-forward) and the forward calls from 30 Nov 2026. Writes `yoga_claim_ET.json`; shown in the 2026 calendar (section and each day's card) |
| `tools/yoga_market_consistency.py` | Which yogas fail on the stock markets (S&P, Sensex) and whether any failure or success is consistent across both markets and both halves of 2000–2026; walk-forward check; Shukla in detail. Writes `yoga_market_consistency_ET.json` |
| `tools/yoga_sun_moon.py` | Sun sign and Moon phase (paksha, quarter, tithi) at sunrise on the successful vs failed FinAstrology11 yoga calls (S&P, Sensex 2000–2026): pooled and per-yoga tables with BH, walk-forward, consistency across markets and halves, and the general paksha effect on all sessions. Writes `yoga_sun_moon_ET.json` |
| `tools/yoga_november_positions.py` | November 2026: for each yoga called on both the S&P and the Sensex, the planetary positions at each market's sunrise (sign, degree, nakshatra-pada, retrograde, combust, tithi) and what changed between the success and the failure day. Writes `yoga_november_positions_ET.json` |
| `tools/yoga_60day.py` | Yoga ideas scored on the last 60 days (30 Sep – 27 Nov 2026) and in every 60-day window since Nov 2001, each candidate fixed from earlier data only (claimed list, recent-fit and history-fit lists, bearish in Shukla paksha, SMA50 trend, claimed + trend, always up). Writes `yoga_60day_ET.json` |
| `tools/yoga_fine_positions.py` | Success vs failure within the same yoga: 621 (yoga, detail, value) cells of small positional details at sunrise (yoga third, Moon nakshatra and sign, Sun and planet signs, retrogrades, combustion, paksha, weekday) found on 2000–2013, re-scored on 2013–2026, against 200 shuffled-outcome repeats. Writes `yoga_fine_positions_ET.json` |
| `tools/yoga_vedic_combos.py` | A classical Moon-strength rule fixed before testing (bullish yoga only with a supported Moon, bearish only with an afflicted Moon: exaltation/own/debility, paksha, Jupiter/Venus vs Saturn/Mars/nodes by whole-sign drishti), plus a held-out search of yoga × nakshatra, sign, weekday, Moon strength and aspects to the Moon for 60%+ cells. Writes `yoga_vedic_combos_ET.json` |
| `tools/gold_karaka_rules.py` | The user's gold karaka rules K-B1–K-S5: daily-factor test on COMEX gold 2000–2026 (halves, BH), episodes, retrograde count, net score. Read by the calendar (`#goldk`). Writes `gold_karaka_rules_ET.json` |
| `tools/miss_tracker.py` | Where the calls went wrong (user, 15 Dec 2026): for each scored gold/silver December day, the sky states at noon ET (signs and nakshatras of Sun, Mercury, Venus, Mars, Jupiter, Saturn, Rahu; retrograde, stationary, combust; every pair's sign relation), what changed since the call before, and a 2000–2026 record (§6 daily method, BH, halves, year-normalised volatility, episodes) for every state on during a miss, marked in our rules or not. Watch list = leans against the call, q < 0.10, both halves; never added as a rule without a source. Writes `build/pdfref/miss_tracker_ET.json`, shown in the calendar (`#misses`, inside Gold December); in `refresh_all.py` after the post-mortem |
| `gold_trading/` | Gold trading test (user, 13 Dec 2026): `export_signals.py` (FinAstro Python) writes the COMEX gold bars and our daily gold calls (walk-forward label, v1, karaka net) to `build/gold_trading/`; `run_test.py` (Aurum engine, github.com/zero-was-here/tradingbot, MIT, pinned in `AURUM_COMMIT`, own venv via `setup.sh`) trades them with costs, vol-target sizing and risk limits, plus a rotation luck test. Separate tool, outside `refresh_all.py`. Writes `build/pdfref/gold_trading_test_ET.json`, shown in the calendar (`#goldtrade`). `next_calls.py` (FinAstro Python) prints today's gold swing call, the size in oz for an account and the next Moderate/High windows; run guide in `HELP.md` |
| `tools/december_postmortem.py` | December 2026 so far: each S&P / Sensex session's label, model chance and move. Also the post-mortem of the Sensex's 2–3 Dec fall under a Bullish Moderate label: the Moon–Rahu 6/8 record as scored and day by day, two-down-day openings, conflicting Sensex rules, context, volatility and the other layers. Read by the calendar (`#decsofar`). Writes `december_postmortem_ET.json` |
| `tools/doc_dec2026_compare.py` | The 2026 document's December events table (pp.292–293) regenerated by us with its own conventions, and matched row by row (times, status). Our rows the table does not print are listed with the reason. Read by the calendar (`#doccmp`, day cards, Key dates). Writes `doc_dec2026_compare_ET.json` |
| `tools/doc_dec2026_coverage.py` | Every table of the 2026 document: rows dated in or running into December 2026, looked for in the 2026 calendar (rule with record / sky change / added from the document / not tracked). Added rows (Nakshatra Vedh and Speed-and-Vedh of eight planets, Chandra Rahu Vedh, Big Volatile days) are checked against our Sarvatobhadra computation; Chandra Rahu Vedh is backtested 2000–2026. Read by the calendar (`#doc26all`, day cards); `refresh_all.py` runs it after the calendar and rebuilds the calendar if it changed. Writes `doc_dec2026_coverage_ET.json` |
| `tools/tithi_study.py` | Every tithi (1–30, at New York / Mumbai sunrise), the classical groups (Nanda, Bhadra, Jaya, Rikta, Purna), special tithis and paksha on the S&P and Sensex 2000–2026, with BH, halves, consistency vs shuffles and a walk-forward; plus the tithi spans (ET) and each session's sunrise tithi from 1 Nov 2026 to 31 Jan 2027, read by the 2026 calendar (`#tithi`, day cards, dated items). Writes `tithi_study_ET.json` |
| `tools/western_timing_rules.py` | Five traditional (Western-style) short-term timing rules pasted by the user (lunar cycle and void-of-course Moon, Mercury retrograde/stations, Mars hard aspects to Saturn/Uranus, Mercury/Venus/Mars stations and ingresses as pivots), scored on the S&P and Sensex 2000–2026 and as filters on the yoga calls; also lists these events for late 2026. Writes `western_timing_rules_ET.json` |
| `nitya_yoga/` | Nitya Yoga Research Engine (independent subproject, `python -m nitya_yoga`): versioned configs and frozen classification, exact transitions with independent validation, market-data importers and quality checks, COMEX/NYSE sessions, look-ahead-free alignment, accuracy and statistics, regimes, costs, comparison models, immutable reproducible runs, exports and a static dashboard (`reports/nitya_yoga_dashboard.html`). Documentation in `nitya_yoga/documentation/` |
| `tools/solar_return_engine.py` | Solar return in four models: A tropical and B sidereal monthly degree returns, C/D annual return ÷ 12. Natal: NYSE 10:10 LMT, with alternative birth times as sensitivity. Placidus and whole-sign houses, mean and true node. Applies an orb-weighted aspect rubric (the user's 24 Nov spec), tests it on the S&P 1928–2026 against an always-bullish baseline, verifies the given 2027 timestamps and casts charts to Dec 2027 |
| `tools/gold_jupiter_crash.py` | The user's gold-crash note (Jupiter–Saturn trine/aspect/conjunction, Jupiter with a node or Pluto, Jupiter hemmed, malefic Vedha on Jupiter). Checks each claimed year from its peak to the low within 12 months, measures how common each condition is on monthly gold since 1972 (`backtest/gold_monthly_1833.csv`, datasets/gold-prices), and lists active spans to end-2027 |
| `tools/gold_turns.py` | Gold's major peaks and bottoms (15% zigzag; monthly 1972–1999, daily 2000–2026): sidereal degrees of every body at each turn, station proximity, Jupiter–Saturn angle, Jupiter afflictions and Vedha. Tests which features recur at bottoms and peaks against all weeks, and gives watch windows for the current fall |
| `tools/jupiter_saturn_gold.py` | Jupiter–Saturn aspects in a 10° orb (degree-based; exact passes to the minute) for Nov 2026 – Dec 2030, verified against the user's list. Shows every past window since 1972 with gold's turns, classified by the nearest anchor (orb entry / exact / exit). Gives a plain bottom-or-top table, which also includes Jupiter and Saturn direct stations |
| `tools/new_sources_test.py` | Backtest of the rules from the three new books (BS Iyer, Tajika Nilakanthi, Hayanaratna): BS 42.6 with eclipses, Moon north/south, Mercury reappearance, nakshatra and lord rules, Tajika monthly and annual charts → `new_sources_test_ET.html` |
| `tools/new_sources_leftover.py` | The leftover new-source rules (B5, B6, B7, B9, B10, B11, B13, T4, T6, T10), Tajika five-dignity strength and ruler of the year, and the calendar layer read by `calendar_2026.py` → `new_sources_leftover_ET.{html,json}` |
| `tools/week_deep_dive.py [nov] [dec] [jan] [feb] [mar] [apr] [may] [jun] [jul] [aug] [sep] [oct] [nov27] [dec27] [--reuse-days \| --context-only \| --notes-only]` | Every week of November and December 2026 and of all of 2027 (`nov27`, `dec27`; `nov` and `dec` are 2026). `--context-only` recomputes the year context (lord of the year, NYSE ruler of the year) and `--notes-only` the day notes (Paap Kartari, gold notes) of built months, without rerunning the tests (December from the 2026 calendar, the others built with `forward_daybyday.build`; `--reuse-days` reuses the cached day data): every sky event as an event class backtested on 4 markets (next session, 5 sessions, big days; BH per week) with 4 automatic checks, plus each day's rules, labels, model, Solar return, Kartari, gold notes and new-source items → `deep_dive_*_ET.json`. November uses history to 31 Oct 2026 only, so no November event scores itself |
| `tools/november_review.py` | November 2026 review: every call of every layer scored against what the markets did (pass / fail at 0.5%, against chance for the same up/down mix; recount checked against `forward_daybyday.score`), where it failed (rules behind each label, spans, wrong calls, big days, deep-dive leans), and the tuning tests on the long records (clean walk-forward labels and model, label strengths, each table rule as a day call, big-day flags, volatility factors, 24 Sep – 27 Nov) → `november_review_2026-11_ET.json` with the recommendations the two calendars apply |
| `tools/bigday_clean_test.py` | Clean walk-forward test of the big-day volatility factors: the published choice (q < 0.10, lift > 1 in both halves, p < 0.01 without the 2008–09 crash) made on 20 Nov 2000 – 19 Nov 2013 only for each market, over every factor of `big_move_analysis.py`, then scored 20 Nov 2013 – 31 Oct 2026 (year-stratified expected big days, without Feb–May 2020, leave one year out, each factor). Also: the S&P's picks on the Sensex, looser choices, and a check that the same choice on 2000–2026 reproduces the published robust sets → `bigday_clean_test_ET.json` (read by `november_review.py` and both calendars) |
| `tools/month_outlook.py [2027-MM ...]` | A coming month after the November review (default: every 2027 month whose day data is built; all twelve months of 2027). Lists every kind of call — labels and the rules behind them, combined model, Model v1.0, Solar return and its transit rules, Paap Kartari B116/B117, big-day factors — with its best out-of-sample evidence. A table rule that the 2000–2013 choice picks is judged by its span record after 2013, with BH over the 22 tests. For B116 it tests the case that applies (with or without a benefic aspect) on direction and big days. A rule Solar return states whose S&P record since 1928 supports its claim (p < 0.05; episode 5-session move against the same years' rate, or big days for a volatility claim) is listed on its own with some support, with the BH q over its 6 stated rules. Writes `<month>_<year>_outlook_ET.json`, and freezes the month's calls into `<month>_<year>_calls_ET.json`: rewritten until the day before the month starts (ET), never after. Replaced `january_2027_outlook.py` |
| `tools/deep_dive_render.py` | Renders every 2027 monthly deep dive into `calendar_2027_NY_master.html` with a month index (called by `build_pdf_calendar.py`; `--html-only` re-renders from the JSON). Applies the November review's changes (Low labels as leans, model percentages uncoloured, Volatile labels marked by the clean big-day test). Each month opens with its update (`month_outlook.py`); a month with a result checked further shows it (`deep_dive_bigday_check_ET.json`: big days, and classes nominal on three markets). The index opens with "The year at a glance": each month's tests, nominal results, results passing the week's correction, and the calls with some support |
| `tools/deep_dive_bigday_check.py` | Follow-up for every big-day result in the weekly deep dives that passes its week's BH correction (q < 0.10): the correction over every distinct class-and-market big-day test the deep dives ran (2,032 with December), an independent recount from raw prices, both halves (2000–2013, 2013–2026), and for the S&P the same test on 1928–2000 prices that the deep dives never used (BH over those tests). Also any class whose direction result is nominal on three or more markets in the same direction in one week: that horizon re-tested on the S&P 1928–2000 with the deep dive's own scoring (`dir_score`, which first reproduces the deep dive's 2000–2026 count; `score_class` itself scores only 2000–2026) → `deep_dive_bigday_check_ET.json` (shown in the 2027 calendar) |
| `tools/gold_tracker.py [--metal silver]` | Trackers: findings, rule status, best-rule dates, analysis log |
| `tools/build_year.py YEAR` | Astronomy layer for any year; 2000–2024 are git-ignored and rebuilt on demand |
| `tools/fetch_prices.py` | Downloads GC=F, SI=F, ^GSPC (from 1928 and 1999), ^BSESN and ^IXIC daily bars (Yahoo; the host must be allowed). Leaves out a bar dated today before the session's final time (16:30 ET, 16:00 IST, 18:00 ET for COMEX) and bars without a close (listed on stderr); refuses a download that would shorten a file's history (`FORCE=1` overrides); writes atomically |
| `tools/refresh_all.py [--prices]` | Rebuilds everything in order, runs the tests, re-publishes `reports/` |
| `tools/publish_reports.py` | Copies the two kept calendars by their exact names (`calendar_2026-11-24_to_2026-12-31_ET.html`, `calendar_2027_NY_master.html`) and the .ics into `reports/`, and removes any other HTML there; if either build is missing it stops without replacing or deleting anything |
| `tests/test_pdfref.py`, `tests/test_shadbala.py` | PDF-rule checks; Shadbala vs B.V. Raman's worked example |
| `tests/conftest.py`, `tests/test_script_harnesses.py` | `test_rule_layer.py` and `test_2027_astronomy.py` are script harnesses (`python tests/<file>.py`); pytest skips collecting them and runs them as scripts instead (299 and 151 checks) |
| `tests/test_audit_calendar_2026.py` | Regression tests from the QA audit of the 2026 calendar (`build/pdfref/QA_AUDIT_calendar_2026-11-24_to_2026-12-31.md`): one per fixed defect plus the page invariants (ET+10:30, ids and links, days and markets, holidays vs price files, published copy) |
| `tests/test_audit_calendar_2027.py` | Regression tests from the QA audit of the 2027 calendar (`build/pdfref/QA_AUDIT_calendar_2027_NY_master.md`): the Kartari merge and windows, the .ics (unique UIDs, times, categories, format), clipped windows, grid and civil-date marks, and recomputation guards (deep-dive q-values and big-day p, time zones and DST, frozen sessions vs the 2027 holidays, outlook gradings); the event table's checksum is pinned |

## 5. Outputs (`build/pdfref/`; since 27 Nov 2026 only the two calendars are kept as HTML, in `reports/`; the other pages below are rebuilt locally by their tools but git-ignored)

| File | Content |
|---|---|
| `gold_2026-11-20_to_2027-12-31_ET.html` / `silver_…` | Every gold or silver rule's dated windows, each checked against the astronomy layer |
| `calendar_2027_NY_master.*` | NY 2027 calendar: all PDF rules plus the existing calendar |
| `gold_backtest_2000-11-20_to_2026-11-20_ET.html` (26 years), `…2021-11-20…` (5 years), `…2025-11-20…` (1 year); `silver_…` | Rule backtests |
| `source_rules_test_2000-2026_ET.html` | 26-year test of the Brihat Samhita, Timing Solutions and Silver guide rules |
| `venus_visibility_test_2000-2026_ET.html` | Venus combust / rise test 2000–2026 and the January 2026 gold crash |
| `gold_big_moves_2000-2026_ET.html` | Every ±2% gold day 2000–2026 with the sky ±3 days; which factors were over-represented |
| `gold_big_move_watch_2026-11-22_to_2027-12-31_ET.*` | Forward dates of the big-move leads, watch stretches, calendar (ics) |
| `gold_bs41_model_2026-11-20_to_2027-12-31_ET.*` | Model v1.0 daily readings, calendar (ics) and backtest |
| `gold_outlook_2026-11-22_to_2027-12-31_ET.*` | Combined outlook to end-2027, with the evidence for each item |
| `gold_fast_triggers_2026-11-22_to_2027-12-31_ET.*` | Watch windows narrowed to days with fast-planet triggers (html, json, ics) |
| `gold_signals_2026-11-22_to_2027-12-31_ET.html` | Simple bullish / bearish table with strength (scoring in the script's docstring) |
| `signal_table_test_2000-2026_ET.html` | Test of the signal table's strengths |
| `silver_big_moves_2000-2026_ET.html`, `silver_big_move_watch_*`, `silver_outlook_*`, `silver_fast_triggers_*`, `silver_signal_table_test_2000-2026_ET.html`, `silver_signals_*` | The same chain for silver |
| `market_summary_2000-2026_ET.html`, `market_backtest_2000-2026_ET.html`, `{spx,sensex}_big_moves_2000-2026_ET.html`, `{spx,sensex}_big_move_watch_*` | Stock-market work (S&P 500, BSE Sensex) |
| `market_signals_2026-11-23_to_2027-12-31_ET.html` | S&P 500 and Sensex signal tables |
| `external_model_check_ET.html` | Outside-model check (23 Nov 2026) |
| `nyse_usa_charts_ET.html` | NYSE / USA charts and the solar-return test. The shared chart image is kept in `Reference_materials/extracted/nyse_solar_return_charts_2026-10_2026-11.png` |
| `author_forecasts_ET.html` | The Solar return forecast scorecard and rule tests |
| `kartari_test_ET.html` | Paap and Shubh Kartari tested |
| `kartari_jan2027_ET.html` | Mercury Paap Kartari in Jan 2027, S&P and Sensex (also inside the 2026 calendar) |
| `jupiter_saturn_gold_ET.html` | Jupiter–Saturn aspects and gold: bottom or top, 2026–2030 |
| `gold_turns_ET.html` | Gold turns since 1972 and the bottom-watch windows |
| `gold_jupiter_crash_ET.html` | Gold crashes and Jupiter's afflictions, checked |
| `solar_return_engine_ET.html` | Solar return engine: models, rubric, sensitivity, tests, charts to Dec 2027 |
| `global_predictions_ET.html` | Global Predictions calls, astronomy and tests |
| `yoga_claim_ET.json` | FinAstrology11 yoga claim: November 2026 scored, the long records, forward calls (read by the 2026 calendar; no HTML page of its own) |
| `solar_return_generated_ET.html` | Solar return generated by us: monthly charts, readings, transit rules, daily calls |
| `dasha_combinations_ET.html` | Dasha combinations: classical reading, S&P test, coming periods |
| `calendar_2026-11-24_to_2026-12-31_ET.html` | **The calendar to 31 Dec 2026**, the single current page |
| `daybyday_2026-11-01_to_2026-11-23_ET.html` | The same layers for 1–23 Nov, scored against the markets |
| `combined_probability_60d_ET.html` | All layers joined into daily probabilities, scored |
| `dasha_transits_ET.html`, `model_check_60d_ET.html` | Dashas with transits; the 60-day model check |
| `GOLD_TRACKER.html`, `SILVER_TRACKER.html` | Current status of every rule, best-rule dates, analysis log |
| `REFERENCE_PDF_RULES.md`, `COMPLETION_REPORT.md`, `COVERAGE_AUDIT_GOLD_SILVER.md` | Rule lists and audits |

## 6. Backtest method (for comparing any new rule)

- **Entry** is the last close before the event. An event at or after 17:00 ET counts from the next session; a day-rule counts from that day's open.
- **Windows of 3 days or more** are scored from entry to the last close inside the window. **Instants** are scored on the 5-trading-day move.
- A move under ±0.5% is FLAT.
- **Hit rate** is worked ÷ (worked + failed).
- **Base rate** is the share of same-length moves in the same Nov–Nov year that went the rule's way. A rule gets no credit for riding the year's drift.
- **Verdicts:**
  - Worked: hit rate at least 10 points above base and the average move in the stated direction.
  - Failed: at least 10 points below base and the average move the wrong way.
  - Otherwise Mixed.
- For each rule the report also shows a one-sided binomial p-value and its result year by year.
- **Daily-factor tests** (2000–2026) score each COMEX session (18:00 → 17:00 ET) by the condition holding in at least half of its hours.

## 7. Findings (as of 22 Nov 2026)

The primary evidence is now the **26-year backtest (20 Nov 2000 – 20 Nov 2026)**. The 5-year and 1-year runs are kept as comparisons. Both trackers take rule status and "best rules" from the 26-year data.

**Rule sets as a whole:**

| Metal | 26 years | Chance | 5 years | Chance |
|---|---|---|---|---|
| Gold | 1,598 worked / 1,400 failed (53%) | 54% | 308 / 279 (52%) | 54% |
| Silver | 1,083 / 1,050 (51%) | 51% | 201 / 219 (48%) | 50% |

- No rule beats chance at p < 0.05 over 26 years.
- Silver's "Mars rising after combustion" is significantly *wrong*: 2 / 10, p = 0.03 for failing.
- The daily bullish-minus-bearish count carries no information: correlation with the next 5 days is −0.004 for gold and −0.024 for silver.

**Gold: the most consistent rules over 26 years** (the best-rule test: ≥15 decided, hit rate above base, and p < 0.10 or right in ≥70% of active years):

| Rule | 26 years | Rate vs base | p | Years right |
|---|---|---|---|---|
| TA S34 A9, Mars aspected by Saturn while Jupiter is retrograde | 14 / 17 | 82% vs 62% | 0.07 | 12 of 15 |
| U2 – Mercury with the Sun | 176 / 291 | 60% vs 57% | 0.115 | 20 of 26 |

There are no TA S34 A9 windows between now and 31 Dec 2027.

**Gold: the 5-year "best" rules faded over 26 years:**
- Combined Sun model: 509 / 939 (54% vs 53%).
- U2 – Venus: 75 / 134 (56% vs 56%).
- U2 – Jupiter: 65 / 104 (62% vs 57%, p = 0.17).

**Gold: did not hold up over 26 years:**
- Rise of Jupiter: 6 / 18.
- Venus in Jyeshtha with a benefic: 5 / 16.
- Mars in Pushya: 8 / 16.
- Sun in Libra with another malefic: 4 / 10.
- Sun enters Aquarius on a Friday: 1 / 5.
- U4 – Saturn on the Sun: 39 / 105 (37% vs 43%).
- New Moon bullish: 142 / 261 (54% vs 57%).

**Gold: open gap.** Bearish rules outnumbered bullish ones before only 1 of the 15 biggest 5-day falls of 2021–26. The January 2026 crash came with 6 bullish rules active and none bearish. Sun, Mercury, Venus and Mars were in Capricorn and Venus was combusting; no rule covers that configuration.

**Silver: the most consistent rules over 26 years:**

| Rule | 26 years | Rate vs base | p |
|---|---|---|---|
| TA S35 A1, retrograde Mercury or Jupiter | 78 / 126 | 62% vs 54% | 0.052 |
| TA S35 A17b, only Moon and Mercury alone in a sign | 49 / 80 | 61% vs 53% | 0.081 |

**Silver: the 5-year results that faded:**
- Venus–Mars or Sun–Mars in one sign: 74 / 144 (51% vs 54%) over 26 years, after 19 / 30 in 5 years.
- "Venus *alone* in Leo/Libra": 16 / 38 (42%), the same as the plain version (22 / 54).

**Silver: did not hold up over 26 years:**
- Saturn turns direct: 8 / 23.
- Jupiter turns direct: 9 / 21.
- Venus combust in the West: 5 / 13.
- Moon eclipse on Sunday: 2 / 11.
- Mars in Gemini with two other planets: 1 / 7.
- Mars rising: 2 / 10.

**Silver follows gold (5 years):** when gold moved against a silver rule, the rule failed 155 of 180 times. When gold moved its way, it worked 147 of 176.

**Moon and silver:**
- The rulership is sourced: TA p.32, Kindle Ch.15.
- No source applies the Sun-style rules to the Moon.
- The Silver guide's Moon rules showed no effect over 2000–2026, and new→full Moon holding did *worse* than full→new for both metals.

**Brihat Samhita, 26 years of the full backtest:**
- 42.14b (Sun in Aries or Capricorn with a malefic) is the best of the four: 20 / 36 (56% vs 45%, p = 0.13).
- 42.14a: 38 / 67, at chance.
- 42.6: 18 / 27 against a 70% base, no edge.
- 10.17: 2 / 3, a single passage. The current window runs to 7 Feb 2027.

**"Slow planets set the trend, fast planets the sudden moves"** (Kindle Ch.3 / Ch.6; TA p.59–60; KD p.82 / p.129), tested 2000–2026 in `speed_principle_test_2000-2026_ET.html`:
- **Not supported at daily-to-weekly horizons.** Fast-planet events (lunations, quarters, Mercury/Venus stations and ingresses, Sankrantis) were not followed by bigger or more sudden moves in gold or silver: all ratios ×0.95–1.10, none significant.
- **Slow-planet-only rules did not get the trend right more often:**

| Metal | Slow-planet-only rules | Fast-planet-only rules |
|---|---|---|
| Gold | 57% vs a 52% base, only 35 cases | 55% vs 53% |
| Silver | 46% vs 52% | 50% vs 51% |

- **The only hint ran the other way.** A sudden (more than 2σ) gold day followed within 3 days of a Jupiter/Saturn/Rahu sign change in 23% of cases, against 15% for all days (p ≈ 0.03, 77 events; silver 21% vs 15%, p ≈ 0.1). Jupiter/Saturn stations were calmer than normal (9% vs 15%). With 22 classes tested, treat this as a lead, not a rule.

**Gold's big days (±2% close to close), 2000–2026**, in `gold_big_moves_2000-2026_ET.html`:
- 476 big days (226 up, 250 down) out of 6,526. 239 factors were tested: events within ±3 days, states on the day, and active gold rules. Each one's expected count comes from the same years.
- **No factor survives the correction for multiple testing.** The lowest q is 0.36. Every lift below is a lead, not a rule. Big days come in bursts, so the separate episodes behind each count are shown.

| Factor | Lift | Count | Episodes | p |
|---|---|---|---|---|
| Sun–Uranus opposition | ×2.13 | 18 | 8 | 0.003 |
| Venus–Saturn conjunction | ×1.80 | 19 | 9 | 0.012 |
| Jupiter changes nakshatra | ×1.41 | 48 | 35 | 0.014 |
| Saturn combustion begins | ×1.86 | 17 | 11 | 0.013 |
| Rahu with Mars | ×1.44 | 39 | 15 | 0.018 |
| Mars in Capricorn | ×1.39 | 40 | 12 | 0.027 |
| Jupiter changes sign | ×1.53 | 23 | 18 | 0.034 |

- **Up moves:**
  - Mars–Pluto conjunction ×3.5 (8 days, mostly March 2020 and January 2026).
  - Mars in Capricorn, where Mars is exalted, ×1.86 (25 days, 62.5% of its big days up against 47.5% overall, p = 0.003, q = 0.36).
  - Jupiter in Capricorn ×1.55.
- **Down moves:**
  - Pluto stations retrograde ×2.2.
  - Venus–Saturn conjunction ×2.0.
  - Saturn combustion begins ×2.3 (11 against 4.8). Saturn leaving combustion shows nothing (×0.8).
  - Full Moon ×1.24 (73 against 59, p = 0.04).
- **Two bullish rules coincided with big falls, not big rises:** TA Mars in Pushya (25 of 40 big days down) and doc26 Sun in Libra with malefics (15 of 22 down).
- **Slow-planet changes** (Jupiter's nakshatra and sign changes, Saturn's combustion) repeat the speed-test hint: big days cluster around them, in both directions.
- **Uranus, Neptune and Pluto are not Vedic grahas.** Their lifts cannot become rules under the scope decision.
- **Out of sample: no edge.** The 23 leads picked on 2000–2013 (lift > 1, p < 0.05, at least 5 episodes) were measured again on 2013–2026. 14 stayed above 1, but together they gave 388 big days against 380 expected (×1.02, p = 0.34).
  - **Held in both halves:** Venus–Saturn conjunction, Saturn combustion begins, Jupiter's sign and nakshatra changes, Rahu with Mars, Mars in Capricorn, Jupiter in Capricorn, Mars in Pushya (down), Sun in Libra with malefics, Venus stations direct, full Moon (down).
  - **Faded:** the Sun–Uranus opposition (×2.9 → ×0.7) and Saturn leaving combustion.
- **Forward watch, 22 Nov 2026 – 31 Dec 2027** (`gold_big_move_watch_2026-11-22_to_2027-12-31_ET.html` / `.ics`, from `tools/big_move_forward.py`): the 19 full-sample leads, their 34 dated windows, and the weekday stretches with 3 or more leads, or 2 or more leads that held in both halves on Vedic grahas only:

| Dates | Leads | Lean |
|---|---|---|
| 21–27 Jan 2027 | Jupiter retrogrades back into Cancer/Ashlesha (24 Jan); full Moon 22 Jan | either |
| 22–25 Mar 2027 | Saturn combustion begins (23 Mar); full Moon 22 Mar | down |
| 22–28 Jun 2027 | Jupiter re-enters Leo/Magha (25 Jun) | up |
| 18 Oct 2027 | Full Moon (15 Oct); Sun in Libra with malefics | down |
| 27–31 Dec 2027 | Mars in Capricorn and with Rahu; the Rahu & Mars rule | up |

  Other single-lead windows:
  - Venus–Saturn conjunction 7 May 2027 (down).
  - Jupiter enters Virgo 26 Nov 2027.
  - Jupiter nakshatra changes 30 Aug and 4 Nov 2027.
  - Every full Moon (down lean).
  - Outer-planet events, for reference only: Sun–Uranus opposition 25 Nov 2026 and 30 Nov 2027; Neptune stations direct 12 Dec 2026 and 15 Dec 2027; Pluto stations retrograde 8 May 2027.

  These are dates to watch for volatility, not calls.

**Venus combust and rising (TA p.71 Section 18; silver S35 A15/B16; KD p.122/124), 2000–2026, and the January 2026 crash**, in `venus_visibility_test_2000-2026_ET.html`:
- **January 2026.** Venus rose in the West on Sat 31 Jan 2026 (1 Feb IST), in Capricorn/Dhanishta with the Sun and Mars. That is the rule's qualified case: Venus in Aries, Leo, Libra, Capricorn or Aquarius with the Sun, Mars, Saturn or Rahu, which TA says gives a "sharp upturn after a small dip".
  - Gold fell 10.8% on Fri 30 Jan and 1.95% on Mon 2 Feb. Silver fell 31% on 30 Jan.
  - Gold then rose 6.1% on 3 Feb and was 11.9% above the 30 Jan close 20 sessions later.
  - The fall came the session **before** the layer's rising date. Dates for the date-only kalamsha method can be a day or two out.
  - Read loosely, it matches the qualified rule: a fall at the rising, then a sharp recovery. But the dip was not small.
- **26-year record on the standard scoring:**

| Rule (TA says) | Gold | Silver | Longer horizon |
|---|---|---|---|
| Rises in West (Bearish) | 6/12, 50% vs 45%, at chance | 6/14, 43% vs 47%, at chance | Qualified rises gave dip-then-upturn in 2 of 6, against 1.8 expected. Silver had big days within ±3 days 14 times against 10.1 expected, and fell 2.7% on average in the 3 sessions before the date. |
| Combust in East (Bullish) | 12/16, 75% vs 57%, p = 0.11, average +3.3% | 10/15, 67% vs 51% | Gold 20 sessions 82% vs 58%, p = 0.10. The 2026 document's "Bearish for 15 days" is not supported. |
| Rises in East (Bullish for 2–3 months) | 9/12, 75% vs 58% | 9/14 | Gold 40 sessions 13/15, 87% vs 63%, p = 0.045. |
| Combust in West (Extreme Bullish) | 7/16, 44% vs 56%, did not hold up | 5/13 | — |

  None passes p < 0.05 on its stated horizon, and each rule has only about 16 events.
- **Next dates:**
  - Venus combust in East, 20 Jul – 7 Sep 2027 (Bullish).
  - Venus rises in West, 7 Sep 2027, in Leo with the Sun. This is the qualified case again: watch for a dip then an upturn.

**Outlook, 22 Nov 2026 – 31 Dec 2027**, in `gold_outlook_2026-11-22_to_2027-12-31_ET.html` / `.ics`: every tested item in one timeline.
- **Gold:**
  - U2 Mercury with the Sun (small bullish edge) is active on 81% of days in Dec 2026, 74% in Jan, 90% in Aug and 97% in Dec 2027. It is active on only about 13–17% of days in Mar, Sep and Oct 2027.
  - TA S34 A9 does not occur before 2028.
- **Silver:** retrograde Mercury or Jupiter (bullish, p ≈ 0.05) is active from mid-Dec 2026 to mid-Apr 2027, again from 10 Jun to 4 Jul 2027, and from 7 to 28 Oct 2027.
- **Venus:** combust in the East 20 Jul – 7 Sep 2027 (bullish lead). It rises in the West on 7 Sep 2027, in the qualified configuration seen on 31 Jan 2026 (no edge).
- **Volatility watch:**
  - 21–27 Jan, 22–25 Mar (down), 22–28 Jun (up), 18 Oct (down) and 27–31 Dec 2027 (up).
  - Single leads: Venus–Saturn conjunction 7 May (down); Jupiter's nakshatra and sign changes 30 Aug, 4 Nov and 26 Nov 2027.

**Narrowing the watch windows with fast planets**, in `gold_fast_triggers_2026-11-22_to_2027-12-31_ET.html`. This tests the idea that slow planets set the window and fast planets fire the move, conditionally.
- **Windows:** 2,498 historical window days (same definition as the forward watch). Big days were 9.5% of window days against 5.9% outside. This is partly circular, because the leads were picked on the same data.
- **Factors tested:** 44 fast factors on the day itself:
  - Moon relations: with, opposite or aspected by a slow planet; 12th, 2nd and 6/8 from Saturn; the malefic waning Moon; Moon changing sign.
  - Lunation days.
  - Mercury, Venus, Sun and Mars ingresses, stations and combustion, ±1 day.
  - KD's Sun–Mercury conjunction and Mercury manifestation.
- **Result: fast planets do not reliably narrow the windows.** 3 factors passed (lift > 1, p < 0.10, above 1 in both halves). With returns shuffled within each year, 2.0 pass on average (90th percentile 4), so 3 is what chance gives. None survives FDR.

| Factor | Lift | Count | p | Outside windows |
|---|---|---|---|---|
| Moon opposite the Sun (around full Moon) | ×1.49 | 28 / 18.8 | 0.03 | ×0.74 |
| Moon 6/8 from Saturn | ×1.31 | 54 / 41 | 0.03 | ×1.18 |
| Moon opposite Rahu (= with Ketu) | ×1.34 | 25 / 18.7 | 0.09 | — |

  - Moon opposite the Sun is the only one that works inside windows but not outside, which is the pattern the idea predicts.
  - None picks a direction.
  - KD's Sun–Mercury conjunction (×1.07) and Mercury manifestation (×1.40, p = 0.11) did not pass.
- **Narrowed days (best guesses inside the windows):**
  - 22 Jan 2027
  - 22–23 Mar
  - 19–20 Jul (start of Venus combust in East)
  - 30 Aug
  - 6–7 Sep (around Venus rising in the West)
  - 25–26 Nov

  The windows of 4–10 May, 22–28 Jun, 18 Oct, 1–7 Nov and 27–31 Dec 2027 have no tested trigger.

**Test of the signal table's High / Moderate / Low**, in `signal_table_test_2000-2026_ET.html`. The table's scoring was applied to every day of 2000–2026. Runs of days with the same signal and strength were scored like rules, against a same-year base.
- **Walk-forward** (watch leads and fast triggers re-picked on 2000–2013, scored on 2013–2026):

| Label | Right | By chance | Cases | p |
|---|---|---|---|---|
| Bullish High | 64% | 53% | 33 | 0.16 |
| Bullish Moderate | 58% | 54% | 69 | — |
| Bullish Low | 54% | 55% | 149 | — |
| Bullish High and Moderate together | 60% | 54% | 102 | 0.13 |
| Bearish Moderate | 48% | 44% | — | — |
| Bearish Low | 44% | 44% | — | — |

  Volatile runs held a ±2% day 11 times, against 10.4 expected.
- **Source rules only** (U2, Venus combust in East, Sun in a Saturn nakshatra with Mars): bullish High and Moderate together 38/57, 67% vs 56% (p = 0.058). Venus combust in East carries most of this.
- **Verdict:**
  - **Bullish:** the strength order holds in every run (High > Moderate > Low) and on unseen data, but the edge is small and not significant.
  - **Bullish Low:** this is U2 alone and is at chance.
  - **Bearish and Volatile:** these labels have no edge.
  - The table now shows each label's walk-forward record in its last column.

**Silver: the same chain** (big moves, watch, outlook, fast triggers, signal table and its test), using ±3.5% days. That threshold is as rare for silver (8.4% of days) as 2% is for gold.
- **Big moves:** 546 big days over 2000–2026. The top in-sample factors are Venus with the Sun (×1.25), Jupiter retrograde (×1.20), Rahu's vedha of Pushya (×1.27) and Jupiter in Gemini (×1.31). None survives FDR.
  - **Out of sample they fail:** only 3 of the 17 leads picked on 2000–2013 held on 2013–2026, and together they gave ×0.91. Silver's big-move leads have no value, which is weaker than gold's ×1.02.
- **Fast triggers:** 4,993 of 6,527 days fall inside silver's watch windows, because the long states make the windows broad. 3 of 44 fast factors passed, against 2.5 expected by chance. The three were Mercury stationing retrograde (×1.47), a last-quarter Moon (×1.25) and Venus changing nakshatra (×1.13).
- **Signal table test:**

| Run | Bullish High | Bullish Moderate | Bullish Low | Notes |
|---|---|---|---|---|
| Walk-forward 2013–2026 | 55% vs 52% | 55% vs 52% | 55% vs 52% | No strength order. Volatile runs held a ±3.5% day 8 times, against 13.7 expected. |
| Source rules only (retrograde Mercury/Jupiter +2, Moon–Mercury alone +1, Venus combust in East +1) | 29/44, 66% vs 53%, p = 0.065 | — | — | High and Moderate together 60% vs 54%, p = 0.075. |

  - For silver, the data-picked parts add nothing.
  - The useful part is retrograde Mercury or Jupiter: mid-Dec 2026 – mid-Apr 2027, 10 Jun – 2 Jul and 7–28 Oct 2027.
  - The silver table (`silver_signals_*`) shows these as High or Moderate bullish. Its past-record column shows the flat walk-forward result.

**Stock market: S&P 500 (^GSPC) and BSE Sensex (^BSESN), 20 Nov 2000 – 20 Nov 2026.** The user chose both markets on 23 Nov 2026. Prices come from `tools/fetch_prices.py`, with dates in each exchange's own time zone. Details are in `market_summary_2000-2026_ET.html`.

*Direction rules.* All computable general-market rules from TA, KD and the 2026 document were scored like the gold rules, 464 per market.
- **The rules do not call direction on either index.** Pooled hit rates are 51.2% vs 51.1% (S&P) and 50.9% vs 50.9% (Sensex). Only 9 rules per market reach p < 0.05, where luck alone would give about 18, and none passes FDR.
- **Walk-forward:** rules picked on 2000–2013 gave 62% vs 61% on 2013–2026 (S&P, 11 rules) and 58% vs 57% (Sensex, 15 rules).

*Big days (±2%; 7.5% of S&P sessions and 9.4% of Sensex sessions).* Several factors pass FDR here, unlike for gold.
- **Out of sample:** leads picked on 2000–2013 gave ×1.03 on 2013–2026 for the S&P (p = 0.13) and **×1.09 for the Sensex (p = 0.0008)**.
- **Robust factors** pass FDR, are above 1 in both halves, and still have p < 0.01 without the 2008–09 and 2020 crashes:

| Index | Factor | Lift | Without the crashes | q |
|---|---|---|---|---|
| S&P 500 | **Venus retrograde** | ×1.75 | ×1.92 | — |
| S&P 500 | Jupiter–Pluto 5/9 | ×1.56 | — | 0.002 |
| S&P 500 | Jupiter–Neptune opposition | ×1.63 | — | — |
| S&P 500 | Jupiter–Uranus 6/8 | ×1.42 | — | — |
| S&P 500 | Mercury–Saturn 2/12 | ×1.38 | — | — |
| Sensex | **Venus retrograde** | ×1.61 | ×1.68 | — |
| Sensex | Mars–Saturn conjunction | ×1.56 | — | — |
| Sensex | Mars with Saturn | ×1.51 | — | — |
| Sensex | Venus in Pisces | ×1.44 | — | — |
| Sensex | Mars–Uranus 5/9 | ×1.31 | — | — |

  - **Venus retrograde** is the one factor robust in both markets.
  - Mars with Jupiter and the Mars–Jupiter conjunction (S&P) were driven by March 2020 and drop out without it.
  - All these factors mark **volatility in both directions**: up share is 40–56% against 45–50% overall. Several are TA "Bullish" rules that actually mark big moves.
- **Dates to end-2027:**
  - **Venus retrograde does not occur before 2028.**
  - S&P: Mercury–Saturn 2/12 on 27 Jan – 23 Feb, 11 Mar – 5 Apr and 21 Apr – 6 May 2027. Jupiter–Neptune opposition and Jupiter–Pluto trine from 26 Nov 2027 (Jupiter in Virgo).
  - Sensex: Venus in Pisces 15 Apr – 9 May 2027. Mars–Uranus trine 4 Jul – 24 Aug and from 27 Dec 2027.

**The 2027 calendar's own rule layer (162 rules from the 2026 document), backtested 2000–2026**, in `calendar_rules_backtest_2000-2026_ET.html`.
- **Why this test:** only 76 of the 162 calendar rules have an equivalent in the PDF catalogue. Generating the layer per year (about 1 s each) tests all of them on the instruments the calendar names.
- **Pooled direction:** no edge anywhere.

| Market | Right | By chance |
|---|---|---|
| S&P 500 | 47.0% | 46.5% |
| Sensex | 45.5% | 46.7% |
| Gold | 54.9% | 54.8% |
| Silver | 49.9% | 51.7% |

- **Two rules held in both indices and in both halves** (bearish 5-session moves):

| Rule | S&P 500 | Sensex |
|---|---|---|
| **Three Saturdays in Shukla Paksha** (B101) | 41/73, 56% vs 39%, p = 0.002, q = 0.046 | 33/66, 50% vs 39%, p = 0.04 |
| **Shukla Shashti on Friday** (B100) | 41/77, 53% vs 41%, p = 0.02 | 40/76, 53% vs 42%, p = 0.045 |

  - 2027 dates for B101: 6 Feb, 5 Jun (Sensex) / 3 Jul (S&P), 30 Oct and 27 Nov (S&P).
  - 2027 dates for B100: 12 Feb, 9 Jul, 6 Aug (S&P) and 3 Dec.
- **Rules printed as strong that did not hold:**
  - "Ekadashi on Friday – High Bearish, reliability 90%+": 37% vs 40% (S&P) and 42% vs 42% (Sensex).
  - Pradosh (negative day): 39% vs 41% and 43% vs 42%.
  - Shani–Chandra dwidwadash: at chance.
- **Volatility:** Bhadra, Panchak, Pradosh, Amavasya/Purnima and the other condition-only rows bring no extra big days. For example, Bhadra episodes held a big day 183 times against 191 expected (S&P) and 248 against 234 (Sensex).
- **Gold and silver:** no calendar rule passes p < 0.05.

**S&P 500 / Sensex signal tables to end-2027**, in `market_signals_2026-11-23_to_2027-12-31_ET.html`. A rule qualifies when it reached p < 0.05 on one index and beat the base in both halves on both indices.
- **10 rules qualify:**

| Strength | Rules |
|---|---|
| High | Mars–Mercury Vedha (bullish); Shukla Shashti on Friday and Three Saturdays in Shukla Paksha (bearish, calendar) |
| Moderate | Mars–Saturn 4/10 (bullish); Moon–Rahu 6/8 (bullish); Mars–Saturn 2/12 (bearish); Mercury–Rahu conjunction (bearish) |
| Low | Venus–Uranus 7th (bearish); Venus–Rahu 6/8 (bullish); Mrigashira on Monday (bullish) |

- **Walk-forward check of the selection:** picked the same way on 2000–2013, these rules gave 61.8% vs 59.2% (S&P, p = 0.12) and 57.3% vs 56.4% (Sensex, p = 0.34) on 2013–2026. That is a small edge, not proven.

**Outside model check (two infographics, 23 Nov 2026)**, in `external_model_check_ET.html`.

| Part | Result |
|---|---|
| Astronomy | **Right.** 44 of 45 historical placements hold on the crash date or in the crash window; the one miss is Jupiter, which reached Capricorn on 30 Mar 2020, after the COVID low. 22 of 23 placements for 2026–2029 hold; Rahu enters Capricorn 25 Nov 2026 by the true node (5 Dec by our mean node). The India Mars-dasha sub-periods match. |
| "Core signatures" | **Do not predict crashes.** Jupiter weakness, Mars trigger and eclipse/stellium appear in every 12-month window since 1928, and the S&P did no worse with them. Saturn–node / Saturn in Pisces–Aries is the only hint: 6-month falls of 15%+ 19.6% vs 14.2% of the time (z = 2.3, with overlapping windows). |
| Forecast | **Agrees on timing of turbulence:** our robust volatility factors cluster in Feb–May 2027 and Jan–Jun 2028. **Not on direction:** our tables are mixed on the S&P and bullish-leaning on the Sensex in Aug–Dec 2027. They agree on silver strength in Dec 2026 – Jun 2027 and on gold in Aug 2027. |
| Nov 2026 "Act I" | Matches the moves (Nasdaq −18.1%, gold $3,515, silver $41.03), but it was drawn after the fact. |

**Day report, Mon 23 Nov 2026**, in `day_report_2026-11-23_ET.html`.
- **Sky:** Sun in Scorpio/Anuradha; Moon in Aries/Bharani (Shukla Chaturdashi, full Moon on 24 Nov); Mars, Jupiter and Ketu in Leo/Magha; Saturn retrograde in Pisces/Uttara Bhadrapada; Rahu at 0°38' Aquarius (enters Capricorn on 5 Dec); Venus just into Libra.
- **What we said:**
  - Gold: bearish, low strength (Sun in Anuradha, Mars aspecting the Sun). That label has no edge, 44% vs 44%.
  - S&P 500, Sensex and silver: no signal.
  - Volatility watch: gold's Sun–Uranus opposition and full-Moon window, 22–28 Nov.
- **What happened:** S&P +4.7%, Nasdaq +6.5%, gold +3.2%, silver +4.4%, Sensex −1.8%.
  - The gold call was wrong.
  - The volatility watch was right (a ±2% day).
  - 165 catalogue rules were active. Of those with a supported record, 8 bullish vs 1 bearish for the S&P (right) and 6 vs 3 for the Sensex (wrong), but that tally is not a tested signal.

**Day report, Tue 24 Nov 2026**, in `day_report_2026-11-24_ET.html`.
- **Sky:**
  - Full Moon in Taurus/Krittika (exalted Moon) at 09:53 ET; Krishna Pratipada by noon.
  - Sun–Uranus opposition exact on 25 Nov.
  - Otherwise the same as 23 Nov: Mars, Jupiter and Ketu in Leo/Magha; Saturn retrograde in Pisces; Rahu at 0°34' Aquarius.
- **What we said:**
  - Gold: bearish, low strength (no-edge label), and its volatility watch is on (full Moon, Sun–Uranus opposition).
  - S&P 500, Sensex and silver: no signal.
  - 136 catalogue rules are active. Those with a supported record lean bullish: S&P 5:1, Sensex 6:2 (not a tested signal).
  - Calendar: full Moon "top or bottom" for silver, which has no edge (14 big days against 18 expected); Kshay Tithi bullish for the S&P, at chance.

**What triggered the 20 Nov fall and the 23 Nov rise? (astrology only)** Sources: `trigger_study_2000-2026_ET.html`, `rule_tally_ET.html` and `market_event_log.json`.

| Day | Moves |
|---|---|
| Fri 20 Nov | S&P −3.7%, Nasdaq −5.3%, gold −4.6%, silver −7.4%, Sensex +1.1% |
| Mon 23 Nov | S&P +4.7%, Nasdaq +6.5%, gold +3.4%, silver +5.3%, Sensex −1.8% |

- **No day-level condition leans the way the market moved.** Each of the 20 conditions present on those days was tested on the same-day move, 2000–2026, in five markets.
  - "Ekadashi on Friday" (printed as 90%+ bearish): the S&P closed up on 64% of such days against 53%.
  - Bhadra, Moon with Saturn, Moon in Pisces and Panchak: at chance.
  - Venus debilitated and Mercury alone in a sign: slightly more big S&P falls (p ≈ 0.04 each, out of 100 tests).
  - Monday's conditions (Moon in Aries, Moon trine Jupiter and Mars, Venus in own sign, the days before the full Moon): no bullish lean.
- **The net tally of active rules with a good record was the same on both days: +5 for the S&P.** On Friday, Mercury alone in a sign and Jupiter with Ketu and the Moon (bearish) were outweighed by Moon contacts and Venus–Rahu 6/8. On Monday, Mercury alone and Venus–Rahu had ended.
  - Walk-forward (rules chosen on 2000–2013, scored on 2013–2026): the tally does not call the same-day move. A bearish net was right on the next 5 sessions 45% of the time against 40% (p = 0.02), a bullish net 61% against 60%.
- **The stand-out is the background: Mars, Jupiter and Ketu together** (Leo, since 12 Nov 2026).
  - The same triple ran from 10 Feb to 20 Mar 2020.
  - Mars–Jupiter with a node, S&P 1928–2026: 3 of 13 episodes had falls of 15%+ (1933, 2009, 2020), against 3.5% of random 29-session windows; 5 of 13 fell 8%+, against 11.8%.
  - In 2009 and 2020 the bottom came within 3 sessions of the episode ending. Ketu leaves on 5 Dec 2026, and Mars–Jupiter lasts until 24 Jan 2027.
  - It was picked after the fact: a lead, not a rule.
- **Reading:** the sky marked a turbulent period, with big moves both ways, but did not say which day would fall or rise.

**NYSE monthly solar returns** (an astrologer's technique, shared 24 Nov 2026), in `nyse_usa_charts_ET.html`.
- **The technique, reconstructed from the charts:**
  - The NYSE natal Sun is 27°18' Taurus **tropical** (Buttonwood Agreement, 17 May 1792, morning).
  - Each solar month starts when the tropical Sun reaches 27°18' of the next sign. The charts are cast for New York: 20 Oct 2026 12:28 EDT and 19 Nov 2026 10:10 EST, both Capricorn rising.
  - Solar return reads **tropical signs**: "debilitated ascendant lord Saturn" is Saturn in tropical Aries. In our sidereal Lahiri convention Saturn is in Pisces (not debilitated), the rising sign is Sagittarius, and Mars–Ketu fall in the 9th.
- **The Solar return claims:**
  - 20 Oct – 18 Nov: two bearish indications (debilitated ascendant lord, Mars with Ketu in the 8th). The S&P went 7,690 → 7,320 (−4.8%).
  - 19 Nov – 18 Dec: both persist, but Venus in the 10th moderates. Forecast: further weakness, but a smaller net decline than −4.8%.
- **98-year backtest (1,186 solar months, S&P 1928–2026), the Solar return version:**

| Indication | Months | S&P up | Average month vs other months |
|---|---|---|---|
| Debilitated ascendant lord | — | 68% (all months 60.5%) | +1.21% vs +0.60% |
| Mars with Ketu in the 8th | 8 | — | −0.08% vs +0.66% (inconclusive) |
| A malefic in the 8th | — | — | slightly *better* (t = +1.9) |
| Both bearish indications together | 27 | 70% | **+3.67%** vs +0.58% (t = +2.1, the wrong way) |
| Venus or Jupiter in the 10th | — | — | no moderating effect |

  - Sidereal version: nothing significant. Mars with Ketu in the 8th fell 5%+ in 3 of 11 months (27% vs 9.5%), but the sample is far too small to judge.
  - **Verdict:** the Solar return monthly indications do not hold up over 98 years. Their bearish pair has, if anything, come before better months.
- **Natal charts (sidereal):**
  - NYSE, 10:00 LMT: Cancer rising, Sun Taurus 6°, Saturn debilitated in Aries in the 10th.
  - USA, Sibly 17:10 LMT: Scorpio rising, Sun Gemini 22°, Moon Aquarius 6°.
- **Transits now:** Mars, Jupiter and Ketu in Leo fall in the USA's 10th house, with Mars and Jupiter opposite the USA Moon. Transit Rahu is in the NYSE's 8th house. These are descriptive; no rule has been tested.
- **Forecast checked 19 Dec 2026:** S&P 7,324 (18 Nov close, the last before the 19 Nov 10:10 EST solar return) → 7,301 (18 Dec close), −0.3%. This is right by the forecast's own terms (a smaller decline than −4.8%), but inside the 0.5% flat band, so "further weakness" did not really come. The lowest close was 6,893 on 15 Dec (−5.9%). One month is not evidence; the 98-year test above is the evidence, and it fails.

**Solar return: transit method and forecasts** (shared 24 Nov 2026), in `author_forecasts_ET.html`. Its months start on the 18th or 19th (monthly NYSE solar returns), and it reads transits with degree aspects (square, sextile, conjunction).
- **Forecast scorecard, as of 19 Dec 2026** (week of 23 Nov scored on 28 Nov and the solar month to 18 Dec on 19 Dec, by the scheduled checks):

| Period | Solar return call | Result |
|---|---|---|
| 20 Oct – 18 Nov | Bearish | **Right** (−4.8%) |
| Week of 16 Nov | Lower Mon–Thu, Friday recovery | **4 of 5 days right by sign** (at 0.5%: 3 right, 1 wrong; Wednesday −0.23% too small; Friday fell 3.7%) |
| Week of 23 Nov | Pressure Mon–Wed, Friday recovery (Jupiter–Venus sextile) | **3 of 4 days by sign, but only 1 right and 1 wrong by the 0.5% rule.** Monday +4.73% went the wrong way. Tuesday −0.50% (−0.499) and Wednesday −0.25% were too small to count. Friday +1.60% was right. Mon–Wed together rose 3.9%, so the "pressure" did not come |
| 19 Nov – 18 Dec | Smaller decline than −4.8% | **Right by its own terms, but flat:** 7,324 (18 Nov close) → 7,301 (18 Dec close), −0.3%, inside the 0.5% flat band. On the way the S&P fell to 6,893 on 15 Dec (−5.9%, below the previous month's decline) before recovering |
| Oct 2026 – Oct 2027 | Weak to spring 2027, bottom Mar–May, strong second half | Open |

- **The Solar return transit statements, checked:**
  - Right:
    - Mars–Ketu conjunction (within 1° on 14–16 Nov 2026).
    - Sun square Mars–Ketu (exact about 19 Nov).
    - Jupiter–Venus sextile (within 1° 26–30 Nov).
    - Retrograde Mars square Uranus (exact 16–17 Feb 2027).
  - Wrong date: Mars turns retrograde on **10 Jan 2027**, not in February.
  - Tropical only: Mercury in Pisces in February. Sidereally, Mercury is in Pisces only 5–21 Apr 2027.
  - Close, not within 1°: Mars is 1.6° from Ketu (true node; 2.9° by the mean node) when it stations direct on 1 Apr 2027.
- **Solar return aspect rules on the S&P, 1928–2026:**
  - **Jupiter sextile Venus (Solar return bullish):** next 5 sessions up 63.6% of 198 episodes, against 55.8% (p = 0.03). It works, modestly; it is the best of the Solar return rules.
  - **Sun square Mars:** no direction, but more big days (67 vs 51, p = 0.016). That fits volatility, not a fall.
  - **At chance:** Mars–Ketu conjunction, Mars square Uranus, Mercury in Pisces (either zodiac).
  - **Mars retrograde:** *fewer* big days than usual.
- **The Solar return annual path against our S&P table:**

| Period | Solar return call | Our table (weekdays) |
|---|---|---|
| Nov 2026 – Feb 2027 | Weak | Bearish 34 vs bullish 10 |
| Mar – May 2027 | Bottom | Turns bullish 24 vs 6, plus 18 volatile days |
| Jun – Dec 2027 | Advance | Bullish 70 vs bearish 34 |

  - Independent agreement on the shape of the year, though our table's edge is small and unproven.
  - Also independent: **Mars, Jupiter and Ketu meet again in Cancer, 9 Mar – 26 Apr 2027.** That is our Mars–Jupiter-node lead, and in 2009 and 2020 the bottom came within 3 sessions of such an episode ending. This one ends on 26 Apr, inside the Solar return Mar–May bottom window.

**Our model over the last 60 days** (24 Sep – 23 Nov 2026), in `model_check_60d_ET.html`. Each table's label was rebuilt for every past day. A calendar-window fix was found and applied: "Three Saturdays in Shukla Paksha" is a whole-fortnight window, as it was backtested, not 5 sessions from its first day.

| Market | Window move | Bearish labels | Bullish labels |
|---|---|---|---|
| Gold | −15.3% | Next 5 sessions right 62% (low, 15 days) and 100% (moderate, 3 days) | Bullish low (U2) wrong: 14% over 5 sessions |
| Silver | −32.6% | Silver has no bearish rules | Bullish high (retrograde Mercury/Jupiter) wrong: 27% over 5 sessions, 15 days |
| S&P 500 | −6.1% | Bearish high (Three Saturdays) right 58% same day, 75% over 5 sessions (12 days) | Bullish low wrong: 20% / 14% |
| Sensex | +10.2% | Bearish high right 64% same day, 55% over 5 sessions | Bullish labels right 78–100% (17 days) |

- **Robust volatility factors:** no help here. Big days came on 2 of 30 factor days against 3 of 13 others (S&P), and 3 of 28 against 0 of 12 (Sensex).
- **Reading:** the bearish calls fitted the falls in gold and the S&P. The bullish metal calls failed in a falling market; that is the weak "low" label and silver's one-sided rules. Sixty days is a health check, not a test.

**USA and NYSE dashas** (Vimshottari, five levels; `dasha_transits_ET.html`)

- **USA** (Sibly 17:10 LMT; Moon Aquarius 6°26', end of Dhanishta). Running now:

| Level | Lord | Period | Transit of the lord |
|---|---|---|---|
| Mahadasha | Rahu | 2016–2034 | Aquarius 0°34' (4th house, on the natal Moon sign, aspected by Mars); enters Capricorn 5 Dec |
| Antardasha | Mercury | Jul 2024 – 17 Feb 2027 | Libra, 12th house |
| Pratyantar | Saturn | 23 Sep 2026 – 17 Feb 2027 | Retrograde in Pisces, 5th house; S&P −11% from its start to 20 Nov |
| Sookshma | Venus | 15 Nov – 9 Dec | Libra, own sign |

  Next: Rahu/Ketu from 17 Feb 2027; its Ketu Pratyantar runs to 12 Mar, then Venus.
- **NYSE** (10:00 LMT; Moon Pisces 28°48', Revati). Running now:

| Level | Lord | Period | Transit of the lord |
|---|---|---|---|
| Mahadasha | Mercury | 2016–2033 | — |
| Antardasha | Rahu | 22 May 2026 – 9 Dec 2028 | In the NYSE's 8th house, aspected by Mars |
| Pratyantar | Jupiter | 9 Oct 2026 – 10 Feb 2027 | With Mars and Ketu in Leo, the NYSE 2nd house, aspected by Rahu; S&P −11% since 9 Oct |
| Sookshma | Mercury | 15 Nov – 2 Dec | — |

  Next: Saturn Pratyantar from 10 Feb 2027.
- **Birth-time precision:** a birth-time error shifts the whole timeline, about 0.3–0.7 years per hour here.
  - The Mahadashas hold within ±3 hours.
  - The Antardashas need the hour.
  - Pratyantar, Sookshma and Prana need the minute, which neither chart has. Treat the smaller levels as illustrations.
- **S&P test, 1928–2026:** no dasha lord at any level (Antar, Pratyantar, Sookshma) shows an S&P effect in either chart (all |t| < 2). Benefic and malefic periods do not differ.

**All layers together as one probability** (`combined_probability_60d_ET.html`, user request 24 Nov 2026: "think like a pro Vedic astrologer").

- **Layers used:**
  - Our signal tables (all four markets).
  - Model v1.0 (gold).
  - Robust big-move factors (S&P, Sensex).
  - For the S&P, on both the USA and NYSE charts:
    - Dasha-lord condition (Antar + Pratyantar + Sookshma): dignity, house from the ascendant, combustion, Saturn/Mars/Jupiter influence, Shadbala.
    - Gochara of Jupiter, Saturn and Rahu from the natal Moon.
    - Chandra bala.
    - Tara bala.
  - The Solar return Jupiter sextile Venus (S&P).
- **Classical layers:** gochara, Chandra bala and Tara bala are classical practice that our sources do not state. They are included at the user's request and flagged.
- **Method:** naive Bayes on log-odds with 200-day shrinkage.

Results, as the share of calls right:

| Market | Last 60 days, all layers | 2013–2026, kept layers |
|---|---|---|
| S&P, 5 sessions | 64% of 25 calls (down calls 76% right in a market up only 31% of the time) | 55% |
| S&P, today | 48% | 55% |
| Sensex, today | 74% | 52% |
| Sensex, 5 sessions | 68% | 54% |
| Gold, 5 sessions | 55% of 11 calls (market up only 26% of the time) | 54% |
| Silver | No calls: the weights for its table's bullish labels are near zero | 51% |

- **What the 13-year walk-forward shows:**
  - All layers together score *worse* than the base rate on every market (skill −0.2% to −0.6%). That is noise adding up.
  - Layers kept because they helped on their own: +0.1% to +0.5% skill.
  - The probabilities stay within a few points of the base rate (about 47–62%).
- **Each Vedic layer on its own, 2013–2026:**
  - Only the NYSE dasha condition (+0.02%) and NYSE gochara (+0.18%) helped the 5-session forecast, and only by tiny margins.
  - USA dasha, USA gochara, Chandra bala and Tara bala did not help.
  - For big days, no Vedic layer helped, and the S&P model gave 19–20 Nov a big-day probability of only 2.7–3.2%.
- **Reading:** combined, our astrology gives probabilities that are honest but close to a coin with the market's natural upward lean. The good 60-day hit rates come mostly from bearish tables in falling markets.

**Day by day, 24 Nov – 31 Dec 2026** (`daybyday_2026-11-24_to_2026-12-31_ET.html`)

- **Active rules:** 131–171 catalogue rules are active each day, plus 4–22 calendar rows.
- **Key sky events (ET):**
  - Full Moon in Taurus, 24 Nov.
  - Sun–Uranus opposition, 25 Nov.
  - Mercury enters Scorpio, 2 Dec.
  - Rahu enters Capricorn and Ketu enters Cancer, 5 Dec. This ends Mars–Jupiter–Ketu in Leo, our crash lead, active 24 Nov – 5 Dec.
  - New Moon in Scorpio and Mercury–Uranus opposition, 8 Dec.
  - Saturn turns direct, 10 Dec.
  - Jupiter turns retrograde and Neptune turns direct, 12 Dec.
  - Mercury becomes combust, 13 Dec.
  - Sun enters Sagittarius, 15 Dec.
  - Mercury enters Sagittarius, 21 Dec.
  - Full Moon in Gemini, 23 Dec.
  - No eclipse.
- **Solar return rules:**
  - Jupiter sextile Venus (within 2°), 24 Nov – 1 Dec. Bullish over 5 sessions: 63.6% vs 55.8%, p 0.03.
  - Mars square Uranus, 27 Nov – 12 Dec. It showed no effect in its test.
- **Combined probabilities for the S&P (base: 57% up over 5 sessions):**
  - Over 5 sessions they range from 55% to 63%.
  - The highest, 62–63%, fall on 27 Nov and 2–4 Dec, when the table is Bullish Moderate.
  - Big-day probabilities are 2–6%. The model has no volatility-regime input.
- **Other markets:**
  - Gold's table is Bearish Low 24 Nov – 1 Dec, then Bullish Low (U2, Mercury with the Sun) from 2 Dec.
  - Silver is Bullish from 14 Dec.
  - Every probability stays within a few points of its base rate.

**The day-by-day set checked on 1–23 Nov 2026** (`daybyday_2026-11-01_to_2026-11-23_ET.html`; combined model fitted to 31 Oct only; 16 sessions)

**How the markets moved:**

| Market | Up days | Up over 5 sessions |
|---|---|---|
| S&P 500 | 6 of 16 | 3 of 12 |
| Sensex | 12 of 15 | 11 of 11 |
| Gold | 7 of 16 | 3 of 12 |
| Silver | 7 of 16 | 3 of 12 |

**All methods pooled, share of calls right:**

| Market | Same day | Next 5 sessions |
|---|---|---|
| All markets | 54% (171/319) | 49% (117/241) |
| S&P 500 | 51% | 48% |
| Sensex | 80% | 97% |
| Gold | 48% | 32% |
| Silver | 42% | 24% |

- **Why it splits this way:** our readings leaned bullish. Sensex rose, so they were right there; S&P, gold and silver fell, so they were wrong there.
- **Right on the S&P:** the bearish readings.
  - Mars–Jupiter–node lead: 88% same day, 100% over 5 sessions.
  - Solar return Sun square Mars: 83%.
  - Solar return day forecasts: 67% (4 of 6).
  - USA dasha condition: 70% / 71%.
  - NYSE gochara: 62% / 75%.
  - Solar return bearish month view: 62% / 75%.
- **Wrong on the S&P:**
  - Signal table: 29% / 18%.
  - Supported-rule tally: 40% / 25%.
  - Combined probability: 38% / 17%.
- **Gold and silver:**
  - Model v1.0 (gold): 46% / 18%.
  - Tara bala and Chandra bala: 33–55%.
- **Big days:** the model's average big-day probability was no higher on the 5 big S&P days (3.3% vs 3.9%).
- **Reading:** a few bearish signals hit in a falling month. Their success matches the market's down share, and some (the Solar return month view) were bearish on every day, so this is no evidence of skill. Over 16 sessions none of it is significant.

**Paap Kartari and Shubh Kartari** (`kartari_test_ET.html`, user question, 24 Nov 2026)

- **Gap found:** the 2026 document's B116 (Mercury in Paap Kartari, "negative event for financial markets") and B117 (Jupiter in Paap Kartari, no direction printed) were in the calendar layer as condition-only rows. So they were never scored, and the 2026 calendar did not show them. Both are now tested and shown.
- **Tested on the S&P and Sensex, 2000–2026:**

| Yoga | Tested as | S&P 500 | Sensex | Verdict |
|---|---|---|---|---|
| B116, Mercury in Paap Kartari (236 windows) | Bearish | 41% vs 39% (p 0.28) | 48% vs 41% (p 0.027); beat the base in both halves (50 vs 42, 45 vs 39) | Holds as bearish on the Sensex only |
| B117, Jupiter in Paap Kartari (42 windows) | Bearish (inferred from B116) | 48% vs 37% (p 0.12); only the first half (65 vs 46), not the second (30 vs 29) | 48% vs 42% (p 0.28) | Direction unproven |
| TA s31, Mercury in Paap Kartari (stricter definition, from the market backtest) | Bearish | 49% vs 39% (p 0.065) | At chance | Weak, S&P only |
| Shubh Kartari, Mercury and Jupiter (not in any source; exploratory) | Bullish | 33–50% vs 57–63% | 33–50% vs 57–63% | Fails; not used |

- **B116 details:** big days are normal. Its "more profound" case (Mercury combust, malefics other than the Sun) has only 12 windows, too few to judge.
- **B117 big days:**
  - Pooled, they run higher: 11.6% vs 7.5% (S&P) and 14.4% vs 9.4% (Sensex).
  - Only 14 and 18 of the 42 windows beat their year's rate.
  - Permutation p is 0.075 (S&P) and 0.052 (Sensex).
  - A lead at most.
- **Active now:** Jupiter in Paap Kartari (Ketu | Mars), 16 Nov 2026 – 31 Jan 2027.
- **Next:** Mercury in Paap Kartari (B116) 1–15 Jan 2027 (Sun | Pluto), 25 Jan and 18 Feb – 16 Mar 2027.
- **In the calendar:** shown in the 2026 calendar's key dates, read-first notes and each day's notes.

**Jupiter–Saturn aspects and gold, 2026–2030** (user list, 25 Nov 2026; `jupiter_saturn_gold_ET.html`; table also in the 2026 calendar's gold section)

- **Verification:** every date the user gave matches our ephemeris to the minute: the trine window 14 Feb – 30 Aug 2027 (exact 3 Apr 08:59 and 11 Jul 19:15) and the three opposition windows of 2028–2030 (exact 22 Dec 2029, 23 Apr 2030, 19 Nov 2030).
  - The degree-based trine differs from the earlier sign-based spans (25 Jan – 2 Jun and 26 Jun – 19 Oct 2027).
- **Past windows since 1972: gold's turns by the nearest point of the window:**

| Point of the window | Tops | Bottoms |
|---|---|---|
| Trine: orb exit | 4 (1973, 1974, Mar 2008, Jan 2026) | 1 |
| Trine: orb entry | 3 | 2 |
| Trine: exact passes | 4 | 4 |
| Opposition | 0 | 2 |

- **Stations within ±30 days:**
  - Jupiter direct: 8 bottoms vs 5 tops.
  - Saturn direct: 7 bottoms vs 1 top.
- **The plain table:**

| Date | Event | Reading |
|---|---|---|
| 11 Dec 2026 | Saturn direct | Bottom-leaning (weak) |
| 14 Feb 2027 | Trine enters orb | Either way |
| 3 Apr 2027 | Exact trine | Either way |
| 13 Apr 2027 | Jupiter direct | Bottom-leaning (weak) |
| 11 Jul 2027 | Exact trine | Either way |
| 30 Aug 2027 | Trine leaves orb | Top-leaning |
| Late 2027 – 2030 | Saturn and Jupiter direct stations | Bottom-leaning (weak) |
| 2028–2030 | Oppositions | Either way (1 bottom, 0 tops in history) |

- Small samples: leads, not rules.

**Gold's peaks and bottoms since 1972, and the current fall** (user request 25 Nov 2026; `gold_turns_ET.html`)

- **Turns:** a 15% zigzag gives 24 bottoms and 25 peaks since 1972. The current fall from the 24 Aug 2026 peak (4,698) is −25% to 20 Nov and not yet a confirmed bottom.
- **At bottoms, against all weeks:**

| Feature | Bottoms | All weeks | p |
|---|---|---|---|
| Jupiter–Saturn within 10° of trine, opposition or conjunction | 42% | 20% | 0.014 |
| Jupiter direct station within ±30 days | 33% | 15% | 0.02 |
| Saturn direct station within ±30 days | 29% | 16% | 0.08 |

- **At peaks:** the Jupiter–Saturn trine was at 36% vs 16% (p 0.012). The trine marks turns either way, not direction.
- **Multiple testing:** about 40 features were tested, so these are leads.
- **Watch windows for the current fall:**
  - **11 Nov 2026 – 10 Jan 2027.** Saturn stations direct on 11 Dec at Pisces 13.7°. Jupiter stations retrograde on 13 Dec at Leo 2.8°.
  - **14 Mar – 13 May 2027.** Jupiter stations direct on 13 Apr at Cancer 22.75° (Ashlesha), within 0.5° of Ketu, with Mars at Cancer 27.5° and Saturn trine within 1.4°.
  - The second window coincides with:
    - Solar return's Mar–May 2027 bottom.
    - The Mars–Jupiter–Ketu-in-Cancer lead (9 Mar – 26 Apr).
    - The end of malefic Vedha on Jupiter (9 Apr).

**Gold crashes and Jupiter's afflictions** (user note, 25 Nov 2026; `gold_jupiter_crash_ET.html`; sidereal Lahiri; monthly gold since 1972 and daily COMEX since 2000)

- **Crashes, from each year's high to the low within 12 months:**

| Year | Fall | Dates |
|---|---|---|
| 1974 | −24.5% | Dec 1974 → Dec 1975 |
| 1980 | −23.9% | Jan → May 1980 |
| 2008 | −29.7% | 18 Mar → 13 Nov |
| 2011 | −18.7% | 22 Aug 2011 → May 2012 |
| 2020 | −18.9% | 6 Aug 2020 → 8 Mar 2021 |
| 2022 | −20.2% | 8 Mar → 3 Nov |
| 2026 | −33.9% | 29 Jan → 20 Nov |

- **Positions:** mostly right, with sidereal corrections:
  - 1974: Jupiter in Aquarius trine Saturn in Gemini. ✓
  - 1980: Jupiter with Rahu in Leo. ✓ Saturn was in Virgo at the January peak and joined them in Leo from about March. Pluto was in Virgo.
  - 2008: Jupiter and Pluto in Sagittarius, trine Saturn in Leo, for the whole fall. ✓
  - 2011: at the August peak Saturn was in Virgo. The Aries–Libra opposition came only from 15 Nov 2011 (68% of the fall); Jupiter was hemmed throughout.
  - 2020: Jupiter with Ketu and Pluto. ✓
  - 2022: Jupiter entered Pisces on 13 Apr. Saturn aspected Jupiter for 54% of the fall and hemmed it for 49%. ✓
  - 2026: Jupiter was retrograde in Gemini at the January peak. The Cancer–Pisces trine held for 51% of the fall (from June); Jupiter–Ketu in Leo from 12 Nov.
- **Vedha:** malefic Vedha on Jupiter occurred in every fall (11–82% of the time). But it holds in 28% of all months because of the fast Sun and Mars.
- **How common, 1972–2026:**
  - "Jupiter afflicted" (any of the conditions) holds in 69% of months and at 6 of 8 crash peaks, so it does not single out crashes.
  - Jupiter–Saturn trine was at 3 of 8 peaks against 16% of months. Gold's next 6 months: +1.9% vs +5.9%, but 10%+ falls were *less* common (6.9% vs 10.9%).
  - Jupiter–Saturn conjunction and Jupiter with Pluto were followed by 10%+ falls more often: 21% and 20%, against 9%.
  - Small, overlapping samples: leads only.
- **When the current one ends:** Jupiter with Ketu in Leo ends on 5 Dec 2026. The pattern returns while Jupiter is back in Cancer:

| Condition | Dates |
|---|---|
| Jupiter with Ketu | 25 Jan – 25 Jun 2027 |
| Jupiter–Saturn trine | 25 Jan – 2 Jun and 26 Jun – 19 Oct 2027 |
| Malefic Vedha on Jupiter | 6 Dec 2026 – 9 Apr 2027 |
| All together | 25 Jan – 9 Apr 2027 |

  - Jupiter in Paap Kartari (B117) runs to 31 Jan 2027.

**Why the Solar return reading missed, month by month** (`solar_return_engine_ET.html` §6; 20 Nov 2025 – 24 Nov 2026; astrology and prices only)

- **Scoreboard:** 4 right (Nov 2025 Supported; Feb, Aug and Oct 2026 Bearish), 6 wrong (Mar, Apr, May, Jun, Jul and Sep 2026), 2 with no stated indication, 1 still open.
- **1. No edge to begin with.** Since 1928, months read "Bearish" rose 69.6% of the time and "Pressure" months 62.8%, against 60.5% for all months. The indications are not bearish in the data, so a run of misses in a rising year is what the record predicts.
- **2. Fragile readings.**
  - 12 of the 13 readings change under at least one plausible alternative: the exact natal degree (27°17′39″ vs 27°18′), the birth time (07:52 or 11:15), Placidus houses, or the sidereal zodiac.
  - Even the Oct 2026 success flips to "no indication" with the 10:10-LMT natal degree, a shift of 9 minutes. Only Jan 2026 is stable.
- **3. One snapshot for the whole month.** The reading comes from the start-of-month chart only, while the market path inside the month did the work:
  - Mar 2026: −2.8% in the first half, then +7.9%.
  - May 2026: +2.7%, then −2.5%.
  - The misses that count: Mar (+4.8%), Apr (+5.2%) and Jul (+3.4%).
  - May (+0.2%), Jun (+0.5%) and Sep (+0.5%) were near-flat. May is FLAT by the project's 0.5% rule.
- **4. The transit layer and our tables did not rescue it.**
  - Jupiter sextile Venus ran inside the missed Mar and Jul months.
  - Our S&P table leaned bullish in Jun and Jul but bearish in Mar and May, and was wrong there too.
- **What this means:** the problem is the method's foundation (indications with no record, house readings that depend on an unknown birth time), not a calculation error. Solar return's own published calls appear to add judgement that the stated indications do not capture.

**Solar return over the past year** (20 Nov 2025 – 24 Nov 2026, S&P closes; `solar_return_engine_ET.html` §5)

| Method | Right | Always-bullish baseline |
|---|---|---|
| Monthly stated-indication reading, the Solar return way (27°18′, which reproduces the shared charts) | 4 of 10 monthly calls | 8 of 12 months up |
| Rubric, model A | 3 of 6 | — |
| Rubric, model B | 1 of 5 | — |
| Rubric, model C | 3 of 6 | — |
| Rubric, model D | 2 of 6 | — |
| Daily calls, bearish (184 days): same day / next 5 sessions | 50% / 49% | 49% / 48% down |
| Daily calls, bullish (25 days): same day / next 5 sessions | 56% / 64% | 51% / 52% up |

- **Months the readings got wrong:** the "Bearish" Mar and Apr 2026 months rose 4.8% and 5.2%. The Oct 2026 bearish month was right (−4.8%).
- **Solar return's own published calls** cover only Oct–Nov 2026: the month right, the week of 16 Nov 4 of 5, the week of 23 Nov 1 of 2 so far.

**Solar return engine** (`solar_return_engine_ET.html`; built from the analysis the user pasted on 24 Nov 2026)

- **Natal check:** at 10:10 LMT the NYSE Sun is 27°17′39″ Taurus tropical and 6°20′11″ Lahiri, which confirms the pasted figures.
  - The pasted "Ascendant 19°51′ Aries" is impossible for 10:10 AM. It is Leo 11.6° (tropical, Placidus).
  - Over the disputed times (07:52–11:15) the ascendant runs from Cancer 13.9° to Leo 24.3°, while the boundaries move only −6 to +3 minutes.
- **The given 2027 timestamps:** all reproduced within 1 minute, for both the tropical and sidereal models.
- **Sensitivity:**
  - The house-based indications change in 32.6% of months between Placidus and whole sign, against 1.6% between the true and mean node.
  - Model A's natal degree (27°17′39″ vs the 27°18′ that reproduced the shared charts) moves each boundary by about 9 minutes. That flips the 19 Dec 2026 rising sign between Virgo and Libra.
- **Rubric test, 1186 months, S&P 1928–2026** (orb weights 4/3/2/1; Solar return's Sun□Mars, Mars☌Ketu, Mars□Uranus, Mercury in Pisces, plus the analysis's Saturn–Sun, Jupiter–Sun and Venus–Jupiter):

| Model | Calls right | Always bullish |
|---|---|---|
| A, tropical monthly | 44.6% | 60.9% |
| B, sidereal monthly | 46.7% | 59.1% |
| C, tropical annual ÷ 12 | 45.0% | 60.1% |
| D, sidereal annual ÷ 12 | 47.8% | 58.9% |

  - Every model is worse than calling every month up, in each half and since 2010.
  - D's bearish months averaged 0.14% against 0.84% for the others (t -1.85). Not significant.
  - Volatility scores do not mark more big days.
  - **Items on their own (model A):**
    - Saturn square Sun: fell 48.5% vs 39.5% (66 months), consistent across models but not significant after about 40 item tests.
    - Jupiter sextile Venus: 63.5% vs 60.5%.
    - The rest are at chance.
- **Charts now:** all four models call the 19 Nov chart bearish (net −2 to −5: Sun□Mars, Mars☌Ketu) and the December chart bullish (+1 to +3: Jupiter△Sun).
- **2027, model A:**

| Month | Rubric reading |
|---|---|
| Jan | Neutral |
| Feb | Bearish: Mars□Uranus and Mercury in Pisces |
| Mar | Bearish: Mars☌Ketu |
| Apr | Neutral |
| May | Bearish |
| Jun | Neutral |
| Jul | Bearish: Saturn□Sun |
| Aug, Sep | Neutral |
| Oct | Bullish |
| Nov | Neutral |
| Dec | Bullish |

  - This partly matches Solar return's own path (weak into spring, bottom Mar–May), but the rubric itself has no track record.
- **In the calendar:** shown in the 2026 calendar's Solar return section.

**Where the calls went wrong (15 Dec 2026)** (`tools/miss_tracker.py`; calendar "Where the calls went wrong")

- **Misses:** gold wrong on 10 Dec (-1.47%), 11 Dec (-0.06%, flat) and 14 Dec (-1.45%), and on 1 Dec after the rebuild; silver Bullish High wrong on 14 Dec (-3.61%). Gold right on 2-9 Dec (6 of 10). Published at the time: Bullish Low (U2, Mercury with the Sun); after the 15 Dec rebuild: Bullish Moderate (K-B1 + U2).
- **What changed in the sky before the fall:** Saturn stationary from 8 Dec (direct 11 Dec), Jupiter stationary from 9 Dec (retrograde 12 Dec); on 10 Dec nothing but the Moon changed; on 14 Dec Jupiter retrograde and Mercury into Jyeshtha.
- **Every state on during a miss tested** (42 for gold, 38 for silver, 2000-2026): none beats chance after counting the states tried (lowest q 0.99 gold, 1.00 silver); swings normal (0.97-1.09 of the year's average). Strongest: Mars in Leo 278/575 up (48.3% vs 52.4%, p 0.0538, q 0.9925, halves 48.5/48.1); it was also on during the right days. Stations: Jupiter stationary 122/248 up (49.2% vs 53.1%, p 0.2402, q 0.9925, halves 47.2/51.2); Saturn stationary 108/198 up (54.5% vs 53.0%, p 0.7192, q 0.9925, halves 55.0/54.1); two slow planets stationary 60.0% up vs 52.6%.
- **Verdict:** no planetary position, in our rules or not, explains the misses (58 gold states after the rebuild, every q 1.0). The cause is the label: the same at-chance rules (U2, Mercury with the Sun; K-B1 after the rebuild) held gold bullish all month, so it was right while gold drifted up and wrong when it fell. The tracker reruns with every scored day so a state that keeps appearing in misses shows first.

**Gold trading test with the Aurum engine (13 Dec 2026)** (`gold_trading/`; calendar section "Gold trading test")

- **Repos compared:** zero-was-here/tradingbot (Aurum: MIT, 44k lines, 1,869 tests, honest results) chosen; andywarui/xaubot rejected (its README's 66% win rate / 3,780% is contradicted by its own reports: -76% on synthetic data, zero trades on real data; no licence file; 5% risk per trade).
- **Method:** $100,000 in COMEX gold (GC=F daily), 20 Nov 2013 - 11 Dec 2026. Each call is known before its session and filled at the session open. Aurum's 10% volatility target (2x max, de-risk after 10% / 15% falls), research risk manager, spread 0.30 $/oz, slippage 0.02 $/oz + 2% of the day's range, no financing (futures include carry). Luck test: each call sequence slid along the calendar by a random offset (300 times), which keeps the mix, run lengths and costs. (A day-by-day shuffle was tried first and rejected: it breaks runs into daily flips that pay far more costs and flatters every strategy.)
- **Results:**
  - Calendar gold label, Moderate and High only: $100k -> $143,187 (+2.79%/yr, worst fall -8.9%, Sharpe 0.61; 2013-19 0.93, 2020-26 0.36; better than 100.0% of look-alikes: promising: paper-trade it)
  - Your gold karaka rules (net): $100k -> $167,234 (+4.02%/yr, worst fall -18.1%, Sharpe 0.59; 2013-19 1.29, 2020-26 -0.37; better than 97.0% of look-alikes: not stable: the gain came in one period only)
  - Calendar gold label (every strength): $100k -> $90,296 (-0.78%/yr, worst fall -22.3%, Sharpe -0.14; 2013-19 0.0, 2020-26 -0.48; better than 55.7% of look-alikes: no better than luck)
  - Gold model v1 (Brihat Samhita + Shadbala): $100k -> $106,379 (+0.47%/yr, worst fall -17.8%, Sharpe 0.11; 2013-19 0.41, 2020-26 -0.36; better than 34.7% of look-alikes: no better than luck)
  - Just hold gold (always long): $100k -> $171,575 (+4.22%/yr, worst fall -15.6%, Sharpe 0.54; 2013-19 -0.0, 2020-26 0.86)
  - Price trend only (Aurum's tsmom, no astrology): $100k -> $95,437 (-0.36%/yr, worst fall -17.3%, Sharpe -0.06; 2013-19 -0.36, 2020-26 0.18)
- **Raw check without the engine** (sign x close-to-close move, 1,000 rotations): Moderate/High labels Sharpe 0.57 vs 0.05 (p 0.029; open-to-open 0.64, p 0.009), positive in both halves; karaka 0.52 vs 0.13 (p 0.05) but 1.33 in 2013-19 and 0.04 in 2020-26.
- **Verdict:** the gold Moderate/High labels are the first direction lead that holds up in a trading test with costs and in both halves. Promising, not proven: 4 astrology strategies were tried here and many more over the project (Aurum's DSR with 6 trials 0.82, below its 0.95 bar). Paper-trade them through 2027. The karaka net call is unstable (gain before 2020 only); everyday labels and v1 are no better than luck. The test used the walk-forward labels; the calendar shows the full version.
- **Rerun 15 Dec 2026** after the full refresh (needed by PR #94's frozen history) brought the user's K-B1 (Sun, Mars or Jupiter in own, exalted or friendly sign) into the gold signal table: Moderate/High labels $137,650 (worst fall -9.5%, Sharpe 0.49; 2013-19 0.48, 2020-26 0.49), better than 96.0% of look-alikes: still promising. Every-strength labels $118,135 (64.0%, no better than luck). The live calendar now reads Bullish Moderate on many more days (2-15 Dec, 21 Dec - 8 Jan, ...), so `next_calls.py` lists many more windows than on 13 Dec.
- **Next gold Moderate/High calls (13 Dec list, before the rebuild):** 22-23 Mar 2027 (bearish), 22-28 Jun 2027, 20 Jul - 7 Sep 2027 (Venus combust in East), 5 Nov 2027, 27-31 Dec 2027.

**The user's gold karaka rules (9 Dec 2026)** (`Reference_materials/user_notes_gold_karakas.md`; `finastro/pdfref/user_rules.py` K-B1–K-S5; `tools/gold_karaka_rules.py`; calendar section "Gold karakas")

- **Karakas of gold:** Sun, Jupiter, Mars.
- **The rules:**
  - Bullish: own / exaltation / friendly sign; the Sun aspected by a benefic; the Sun with Jupiter or Venus in a friendly sign; Mars, Saturn or Jupiter retrograde; Rahu or Saturn in a watery sign; a karaka in trine with or conjunct Rahu.
  - Bearish: debilitation / inimical sign; a karaka aspected by Saturn (or Ketu); a karaka conjunct Saturn or Ketu; Ketu in a watery sign; a karaka in trine with or conjunct Ketu.
- **Already in the project?** Not in this form. The nearest existing rules: Mars retrograde (TA S34 A1), Rahu and Mars together (A4), Rahu in Cancer (A12), U2 and U4.
- **How they were made computable:**
  - Friendship: BPHS Ch.3 natural friendships; debilitation overrides friendship.
  - Aspects: the project's whole-sign drishti. Original note treated Ketu as conjunction only. The tested K-S2 implementation includes Ketu 7th. K-S3 tests conjunction separately. See [Phase 3A](docs/Phase3A.md). Venus cannot aspect the Sun.
  - Trine: the 5th or 9th sign.
- **Results on COMEX gold, 2000–2026:**
  - Every rule is at chance, both day by day (lowest BH q 0.97) and in the 26-year episode backtest.
    - Range: 39–60% against 42–61% chance.
    - Best: K-S1 at 46% vs 42% (p 0.15).
  - K-B1 is on 87.8% of sessions and K-S1 on 74.0%. With three karakas, one is nearly always well placed and another badly, so these two rules cannot tell rising days from falling ones.
  - More retrograde planets did not add anything.
  - All eleven combined as one net score: 50.5% vs 50.2%.
- **Conflicts recorded on each rule:**
  - with U4: the Sun with Rahu is bullish here, bearish there;
  - with TA S34 A3 and the 2026 document's gold-bullish #2: the Sun in Libra with malefics is bullish there;
  - with TA S34 B6 and B8: Jupiter in Aries and in Sagittarius are bearish there.
- **How they are used:** shown on every day card with their records. None enters the gold signals.

**Post-mortem: the Sensex fell on 2–3 Dec 2026 under "Bullish Moderate" (4 Dec 2026)** (`tools/december_postmortem.py`; calendar section "December so far")

- **The moves:** Sensex −0.63% on 1 Dec (no label), −1.01% on 2 Dec, −0.31% on 3 Dec. The S&P, under the same label, moved −0.04% and +0.06%.
- **Where the label came from:** a single rule, Moon–Rahu 6/8 (TA p.96).
  - Scored over 5 sessions: 61.4% vs 57.6%; 2013–26 59.5% vs 57.8%.
  - Day by day: 55.7% vs 53.4%.
  - The model agreed: 55.5% vs 53.3%. That is a 2-point lean, so a down day had a 44.5% chance.
- **Conflicting evidence was left out:** the Sensex's own strongest bearish rules were active on 2 Dec (Moon–Saturn 6/8; Sun–Saturn D9 conjunction, p 0.035). They did not enter the label because the table requires a rule to hold on both indices.
- **The label is a 5-session lean:** it is scored from the 1 Dec close (84,483), and stood at −1.32% after two sessions. Past episodes that opened with two down sessions finished up 17 times and down 99 times.
- **Volatility was the louder signal:** Mars square Uranus, and Solar return's daily call of "Volatile". Day ranges were 1.07% and 1.41% against a 0.94% median.
- **Verdict:** nothing broke. Labels are at chance out of sample.
- **Display lessons, not rule changes:**
  - show a window rule's label once, as a 5-session lean with its scoring date;
  - flag days where a market's own strongest rules disagree;
  - score each episode when it ends.
- **Price fetch fix:** Yahoo's live second futures bar is now dropped. A missing last close is taken from the quote's last trade after the session.

**2026 document: every December entry, all tables (2 Dec 2026)** (`tools/doc_dec2026_coverage.py`; user: "lot of combinations are missing")

- **Why the gap:** until now only the monthly December table (pp.292–293) was checked row by row. The document's other tables reach the calendar only through the rule layer, which keeps out sections it cannot recompute or calibrate.
- **Count:** 202 rows across all tables fall in December or run into it.
  - 127 were already in the day cards with records.
  - 32 appear only as sky changes or in the daily sky table. D9 positions have been added to that table.
  - 36 are now added from the document.
  - 7 are not tracked (sugar, errata).
  - 0 are missing.
- **What the added rows are:**
  - Nakshatra Vedh, and Speed and Vedh, for Mars, Mercury, Venus, Jupiter, Saturn, Herschel, Neptune and Pluto. These are blocked in the rule layer because their speed levels cannot be calibrated (see `finastro/rules/vedha.py`).
  - Chandra Rahu Vedh (blocked: the Moon's speed class).
  - Big Volatile turning days, 9 and 23 Dec. The method is unstated, so they cannot be tested.
- **Checked against our Sarvatobhadra computation:** 32 of 34 added rows match. The two that do not:
  - Venus enters Vishakha on 22 Dec 03:50 IST in the document but 10.2 h later by ours.
  - "Mercury and Venus both retrograde to 11 Dec" (November table) contradicts the document's own station tables.
- **Chandra Rahu Vedh, "Bullish":** the Moon in one of the three nakshatras Rahu vedhas.
  - December windows match the document's within 1–17 min.
  - 2000–2026 record: S&P 60% vs 59% (p 0.3402); Sensex 59% vs 58% (p 0.3033). At chance.

**Tithi on the S&P and Sensex (2 Dec 2026)** (`tools/tithi_study.py`; user: "we are missing Tithi")

- **Method:** the tithi at local sunrise (New York for the S&P, Mumbai for the Sensex). The session's close is compared with the previous close, and chance is the same year's up share. 20 Nov 2000 – 31 Oct 2026; Benjamini–Hochberg across all 60 tests.
- **Every tithi:** lowest q 0.8836. The strongest nominal results are all on the S&P:
  - Shukla Shashthi 46.8% up vs 54.2% (p 0.03);
  - Shukla Dashami 46.8% vs 53.9% (p 0.03);
  - Shukla Ashtami 59.6% vs 54.0% (p 0.10).
- **Consistency:** 6 tithis lean the same way on both markets in both halves, against 3.71 on shuffled outcomes (17% of shuffles find as many). They follow the general paksha pattern: three Shukla tithis down, three Krishna up.
- **Walk-forward:** only Krishna Trayodashi qualified on 2000–2013 (up). On 2013–2026: S&P 56.1% vs 53.3%, Sensex 44.9% vs 52.7%.
- **Groups and special tithis:** Nanda, Bhadra, Jaya, Rikta, Purna, Ekadashi, Purnima, Amavasya, Ashtami and Chaturdashi all score within about 3 points of chance.
- **Verdict:** no tithi predicts direction or move size. The calendar shows each session's sunrise tithi with its record, for information only.

**Five traditional short-term timing rules (29 Nov 2026)** (`tools/western_timing_rules.py`)

An outside, Western-style rule set the user pasted (tropical signs, Ptolemaic aspects). Scored, not added to the rules. S&P 500 and Sensex, 20 Nov 2000 – 31 Oct 2026; halves split 20 Nov 2013; Benjamini–Hochberg across 42 tests.

| Rule | S&P | Sensex | Verdict |
|---|---|---|---|
| New Moon → up over the next 5 sessions | 57.3% of 253 vs 58.9% chance | 59.1% of 279 vs 57.8% | At chance (markets rise most weeks anyway) |
| Full Moon → down over the next 5 sessions | 43.5% of 271 vs 41.0% | 40.4% of 282 vs 42.5% | At chance |
| Full Moon ±2 days more volatile | 1.00× normal | 1.00× | No |
| Void-of-course Moon → drifting | 0.96× (p 0.16) | 0.95× (p 0.04; first half only) | Slightly quieter, not significant after correction |
| Mercury retrograde → volatile | 1.06× (p 0.12) | 0.99× | No; S&P lean only |
| Mercury station ±3 days | 1.06× (p 0.23) | 1.01× | No |
| Mars square/conjunct/opposite Saturn or Uranus (2°) → swings | 0.91× (p 0.07) | 0.92× (p 0.06) | Opposite of the claim: quieter |
| Mars station → pivot within ±2 sessions | 75% of 24 vs 54% (p 0.04) | 33% vs 53% (p 0.07) | Opposite results on the two markets |
| Mercury/Venus stations, Mercury/Venus/Mars ingresses → pivot | 47–64% vs 54% | 50–61% vs 53% | At chance |
| Yoga calls kept only on "calm" days (no Mercury Rx, Mars hard aspect or void Moon) | 48.5% of 466 vs 49.0% | 49.9% of 525 vs 48.7% | No improvement |

- **Verdict:** lowest BH q 0.59. None of the five rules beats chance, and none raises the yoga calls' success.
- **Coming events (ET):**
  - Mars hard aspect to Uranus from 29 Nov;
  - New Moon Tue 8 Dec 20:00;
  - Full Moon Wed 23 Dec 21:00;
  - Mars turns retrograde Sun 10 Jan 2027.

**A classical yoga + Moon-strength rule, and a search for 60%+ combinations (29 Nov 2026)** (`tools/yoga_vedic_combos.py`)

- **A. Classical rule (fixed before testing):** a bullish yoga is taken only with a supported Moon (strength ≥ +1), a bearish one only with an afflicted Moon (≤ −1).
  - Result: 47.3% of 843 calls vs 48.0% chance. 2000–2013: 50.4%; 2013–2026: 43.2%.
  - The stricter ±2 version: 46.1% vs 47.7%. Not supported.
- **B. Held-out search:** 147 cells with 20+ calls on 2000–2013 (yoga × Moon nakshatra, Moon sign, weekday, Moon strength, Jupiter/Venus/Saturn/Mars/nodes touching the Moon).
  - 2 reached 60%+ (p < 0.05); shuffled outcomes give 1.8 on average.
  - Saubhagya on Fridays: 82.8%, then 66.7% of 24 on 2013–2026 (chance 57.4%, p 0.41).
  - Atiganda with Mars touching the Moon: 62.0%, then 33.3%.
  - Pooled on 2013–2026: 46.0% vs 49.5%.
- **Verdict:** no combination reliably crosses 60%. Saubhagya on Fridays is the only one still above 60%, and it is consistent with luck. Its next instance is the S&P on Fri 4 Dec 2026.

**Small positional differences between successes and failures of the same yoga (29 Nov 2026)** (`tools/yoga_fine_positions.py`)

- **The search:** 2,107 calls on the S&P and Sensex. On 2000–2013, 621 cells (yoga × detail × value, 12+ calls each) were checked. A "difference" means 10+ points from chance with p < 0.10; 42 were found.
- **The same search on shuffled outcomes** (200 repeats) finds 40.9 on average; 48% of shuffles find at least as many. The differences are what chance produces.
- **On 2013–2026:** 20 of 41 kept their direction, which is a coin toss. Applied as rules (failing cells inverted) they scored 50.7% against 51.0% chance (p 0.8771).
- **Notable cases:**
  - Siddhi with the Moon in Pisces went from 2/14 to 7/9.
  - Atiganda with Venus in Virgo went from 10/12 to 3/12.
  - Saubhagya kept all 5 of its cells. The strongest was Saubhagya on Fridays: 24/29, then 16/24 (p 0.4123). With 41 cells tested, one yoga keeping every cell is expected by luck. Worth watching, not using.

**The past 60 days as a test, and the same test every 60 days since 2001 (29 Nov 2026)** (`tools/yoga_60day.py`)

- **Method:** each candidate is fixed from data before the window it is scored on. Moves of 0.5% or more; chance is the window's own up share.
- **Last 60 days (30 Sep – 27 Nov 2026):** too few calls to decide anything.
  - S&P: claimed list 2/5; trend 12/23 (52%).
  - Sensex: claimed list 7/10 (70% vs 47% chance, p 0.18); claimed + trend 4/4 (p 0.02).
  - The Sensex rose on 67% of these sessions.
- **152 rolling windows (2001–2026):**
  - Claimed list: S&P 48.9% vs 48.8%, Sensex 49.2% vs 48.8%.
  - Recent-fit list (best yogas of the previous 365 days, the way 65–74% figures arise): 47.3% vs 48.8% and 48.6% vs 48.3%.
  - History-fit list: 50.1% vs 48.7% and 48.8% vs 48.9%.
  - Claimed + trend: below chance (48.2% vs 53.1%; 50.7% vs 54.2%).
  - SMA50 trend alone: below chance (daily moves mean-revert).
  - Bearish in Shukla paksha: 51.2% vs 45.2% (S&P, p 0.04) and 48.3% vs 45.4% (Sensex, p 0.30). Not a clean test: this rule was found on the same 2000–2026 data, and the general paksha effect accounts for part of it.
- **Verdict:** refitting on recent data every 60 days does not raise the percentage. A strong 60-day score, like the Sensex's 70%, is what luck plus a rising market produce.

**November 2026: the same yoga right on one market and wrong on the other - the sky on both days (29 Nov 2026)** (`tools/yoga_november_positions.py`)

- **Split pairs:** three yogas split between the markets.
  - Shukla (bearish): S&P 2 Nov right, Sensex 3 Nov wrong.
  - Vyaghata (bearish): S&P 18 Nov right, Sensex 19 Nov wrong.
  - Shiva (bullish): S&P 24 Nov wrong, Sensex 25 Nov right.
- **Same result on both:** Saubhagya right, Atiganda wrong, Dhriti right (under 0.5%).
- **The sky on the two days:** the S&P and Sensex readings of one yoga are 10–24 hours apart, so every planet except the Moon is within 0.7°. The Moon moved 7–8°, changing nakshatra in all three split pairs (Ashlesha→Magha, Shatabhisha→Purva Bhadrapada, Krittika→Rohini). Mercury (retrograde, combust early in the month) and Venus (retrograde to mid-month) were the same on both days.
- **What explains the splits:** the markets went opposite ways. The Sensex rose on 14 of 18 November sessions; the S&P fell on 12 of 19. Bearish calls succeeded on the S&P and failed on the Sensex.
- **Verdict:** three pairs cannot support a Moon-nakshatra rule, and the long-run tests found no Sun or Moon condition that separates successes from failures.

**Sun sign and Moon phase on successful vs failed yoga calls (29 Nov 2026)** (`tools/yoga_sun_moon.py`, `yoga_sun_moon_ET.json`)

- **The data:** 2,107 calls by the eight yogas on the S&P and Sensex (moves of 0.5% or more), 48.9% right against 48.9% chance.
- **For one yoga, the Sun's sign fixes the Moon's phase** within a narrow band, because yoga ≈ (2 × Sun + elongation) / 13°20′. The two conditions are therefore not independent.
- **Sun sign:** two of 12 signs are nominal: Aquarius 59% vs 50% (p 0.01), Cancer 41% vs 48% (p 0.04). The lowest q is 0.15.
  - Per yoga × sign (96 cells): six nominal (about five expected by chance); lowest q 0.31.
  - Walk-forward: 53.4% vs 45.7% (p 0.19, n 73).
- **Moon quarter:** nothing; waxing 90–180° gives 53.3% (p 0.05), q 0.21.
- **Paksha:**
  - Bearish yogas were right more often in Shukla paksha than in Krishna paksha, in all four cells (two markets × two halves): 7.4 points, p 0.007 nominal.
  - The markets themselves fall more often in Shukla paksha on all days (about 3 points, all four cells).
  - Against ordinary days of the same paksha, bearish yogas are +3.1 points in Shukla (p 0.12) and −1.9 in Krishna (p 0.32); the difference has p 0.065.
  - Walk-forward (yoga × paksha chosen on 2000–2013): 54.3% vs 52.0% (p 0.54).
- **Verdict:** no Sun or Moon condition separates successes from failures reliably. The one consistent pattern is mostly a general lunar effect (markets weaker in Shukla paksha). It is not a yoga effect and too small to use.

**Yogas on the stock markets only: which fail, and is anything consistent? (29 Nov 2026)** (`tools/yoga_market_consistency.py`, `yoga_market_consistency_ET.json`)

- **The question:** the user suggested the yogas might work on stock markets but not on precious metals. This was tested on the S&P and Sensex, 2000–2026, with the yoga at sunrise.
- **Gold first:** no yoga always failed. Siddhi came closest: below chance in every period and on all three markets, but p 0.28 on gold.
- **Claimed yogas that fail everywhere:** none. No claimed yoga is below chance in both halves (2000–2013 and 2013–2026) on both markets.
  - Siddhi and Atiganda (bearish) fail in three of four cells; Priti, Saubhagya and Shiva (bullish) flip between halves.
- **Consistent yogas (same sign in all four cells):** 7 of 27, where chance expects 3.4 (p 0.044, borderline).
  - Market up: Dhruva, Harshana, Vaidhriti.
  - Market down: Ayushman, Shubha, Brahma and **Shukla**, the only claimed yoga that never flipped.
- **Shukla in detail:**
  - Both markets pooled: 51.1% vs 45.6% chance on moves of 0.5% or more (p 0.08).
  - Right in more than half its years only 10 of 26 (S&P) and 11 of 26 (Sensex).
  - The best reading, the yoga for most of the session on the S&P, gives p 0.04 nominal.
  - Not significant after correction.
- **Walk-forward (directions fixed on 2000–2013 where both markets agree, scored on 2013–2026):**
  - Sensex: 53.2% vs 50.0% (p 0.04).
  - S&P: 50.2% vs 49.4% (p 0.60).
  - A weak, one-market lead, not a rule.
- **Status:** outside forecast; nothing added to the rules. Inverting the "failed" yogas has no basis, because none fails consistently.

**Nitya Yoga Research Engine and its first runs (29 Nov 2026)** (`nitya_yoga/`; `nitya_yoga/documentation/RESEARCH_REPORT.md`; `reports/nitya_yoga_dashboard.html`; `tests/test_nitya_yoga_*.py`)

- **What:** the user asked for an institutional-grade research engine testing the FinAstrology11 classification on gold (XAUUSD). It was built as an isolated subproject.
- **Architecture:** no web server or database exists in the parent, so the engine uses a SQLite store, a validated service layer, a CLI and a static dashboard; see `ARCHITECTURE.md`.
- **Astronomy:**
  - 4,626 transitions 2015–2026, solved to < 0.01 s.
  - All independently re-solved with astropy/ERFA and a Lahiri rebuilt from its definition: maximum difference 19 s.
  - The 2026 document's 14 printed boundaries match within 64 s.
- **Data:**
  - Spot XAUUSD (Dukascopy, stooq, histdata) was unreachable from this environment, and Yahoo has no spot gold.
  - The runs use GC=F futures as a labelled proxy: daily COMEX settlements (timed at 13:30 ET, by comparison with hourly prices) for 2015–2026, and Yahoo hourly bars for Jul 2024 – Nov 2026.
- **Results (all eight yogas, COMEX session):**
  - Daily, next settlement: 48.8% of 850 calls (chance 49.3%). Training 48.7%, validation 51.2%, test 46.6%.
  - Hourly, test period: 46–48% at every horizon (chance about 49%).
  - Permutation p 0.6–0.8; no test of 3,872 (daily) or 2,072 (hourly) survives BH (lowest q 0.86).
  - No regime is significant, and the yogas beat none of the comparison models.
  - After assumed costs there is no profit on the full record.
  - **The 65–74% claim is not reproduced on gold.**
- **Tests:** 64 engine tests; the full suite is 170 passed.

**FinAstrology11 yoga claim, checked (29 Nov 2026)** (`tools/yoga_claim.py`, `yoga_claim_ET.json`; 2026 calendar → "Yoga claim" and each day's card; `tests/test_yoga_claim.py`)

- **The claim** (an X post by @FinAstrology11, "Financial Astrology", 28 Nov 2026, "for learning and backtesting purpose", #Nifty50): bullish yogas Shiva, Saubhagya and Priti; bearish yogas Shukla, Siddhi, Dhriti, Atiganda and Vyaghata; "accuracy 65 to 74%". No source or test period is given, so it is an **outside forecast**: scored, not added to the rules. The Sensex stands in for the Nifty, and the S&P 500 for the NYSE.
- **Method, fixed before scoring:**
  - The day's yoga is the one in force at local sunrise, the panchang convention and the one our TA/KD yoga rules use: Mumbai for the Sensex, New York for the S&P.
  - Checks with other readings: the yoga at the open, the yoga for most of the session, and for the S&P the Indian almanac's yoga (Mumbai sunrise).
  - A call is the session's close against the previous close. It is scored two ways: every call (as the post's "accuracy" reads), and the §6 rule (moves under 0.5% too small to count).
  - Chance is the share of sessions that went the call's way in the same Nov–Nov year (for November: that month).
  - Shukla is the 24th yoga, not Shula (9th).
- **Yoga times verified:** all 32,194 sunrise yogas (both markets since 2000, S&P since 1928) recomputed directly with Swiss Ephemeris. Two differ, both with a yoga change within one second of sunrise. The almanac sunrise (upper limb, refraction) changes 0.36% of days. The yoga boundaries also reproduce the yoga times printed in the 2026 document (B96, B56) within 64 seconds under Lahiri (`tests/test_2026_regression.py`). drikpanchang.com could not be reached from this environment for a further comparison.
- **November 2026 (sessions 2–27 Nov):**
  - S&P: right on 4 of 6 calls (chance 54%). Counting only moves of 0.5% or more: 2 of 3.
  - Sensex: 3 of 6 (chance 41%, as the Sensex rose on 78% of November sessions); 1 of 4 with the 0.5% rule.
  - Six calls a market cannot separate skill from luck (p 0.68 and 0.63). About a quarter of months reach 65% by chance alone.
- **Long run, 20 Nov 2000 – 31 Oct 2026, at chance:**

| Market | Every call | Chance | Moves of 0.5%+ | Chance |
|---|---|---|---|---|
| S&P (1,928 calls) | 48.5% | 49.0% | 48.7% | 49.0% |
| Sensex (1,883 calls) | 48.9% | 49.2% | 49.0% | 48.8% |
| S&P 1928–2000 (5,247 calls) | 49.7% | 49.3% | 49.1% | 49.3% |

  - The same holds in both halves, at the open, for most of the session, and with the Indian almanac's yoga on the S&P. Bullish and bearish yogas alone are also at chance, and so is the Sensex session alone (open to close).
  - No single yoga passes Benjamini–Hochberg over the 16 yoga–market tests (lowest q 0.99).
  - The claimed list does no better than random lists of 3 bullish and 5 bearish yogas: 57% (S&P) and 44% (Sensex) of 20,000 random lists do as well.
- **Where "65 to 74%" comes from:**
  - On the Sensex, the list was right 70.7% over the last 12 months (Nov 2025 – Oct 2026; 80.5% with the 0.5% rule, p 0.0001). With the yoga at the open it was 73.2%.
  - That is the best 12-month stretch in 26 years: 5 of 1,807 stretches reached 65%, all ending in Oct 2026. It is higher than 99.96% of random 3+5 lists on the same days.
  - In the 25 years before, the same list was right 48.0% (chance 49.1%).
  - The S&P showed nothing even in those 12 months: 53.4%, chance 49.5%, p 0.56.
  - **This is what a list fitted to the last year looks like.** Picking the best 3+5 yogas on any one year gave 67–83% that year on the Sensex, then 48.6% the next year (pooled over 25 tries, never 65% in a following year). On the S&P the figures were 67–79%, then 49.3%.
  - The best list picked on 2000–2013 fell from 56–60% to 48–50% on 2013–2026.
  - In usual panchang practice Dhriti, Siddhi and Shukla count as auspicious yogas, so the post's bearish list is not the traditional good/bad split. This is general usage, not a project source.
- **Forward record:** the calls from 30 Nov 2026, the first session after the post, are listed in the 2026 calendar and scored as prices arrive. This is the claim's only clean test.
- **With all our methods, November 2026 (what-if, user request, 29 Nov 2026).** The 17 day-call methods the calendar scores (forward_daybyday's layers less the every-day lean, as the November review pools them; same-day close against the previous close) were scored with the claim added three ways. The claim stays outside the rules.

| November 2026, same day | S&P | Sensex | Both | Chance (both) |
|---|---|---|---|---|
| All our methods pooled | 110/224 = 49.1% | 37/51 = 72.5% | 147/275 = 53.5% | 53.4% |
| Plus the yoga claim as one more method | 114/230 = 49.6% | 40/57 = 70.2% | 154/287 = 53.7% | 53.2% |
| One call a day (all methods vote) | 8/18 = 44.4% | 13/17 = 76.5% | 21/35 = 60.0% | 61.2% |
| With the yoga vote | 8/16 = 50.0% | 12/16 = 75.0% | 20/32 = 62.5% | 61.4% |
| Combined model, all layers | 6/15 = 40.0% | 7/9 = 77.8% | 13/24 = 54.2% | 52.2% |
| With a yoga layer fitted like the others | 5/14 = 35.7% | 6/8 = 75.0% | 11/22 = 50.0% | 51.7% |

  - **The vote:** the claim turned three calls into no call: S&P 2 Nov (Bullish; fell 0.51%), S&P 9 Nov (Bearish; rose 2.35%) and Sensex 3 Nov (Bullish; rose 1.62%).
  - **The model layer:** fitted on 2000 – Oct 2026, the claim's "bullish" yoga days rose less often than usual (S&P 50.7% vs 53.7%, Sensex 52.4% vs 53.3%). The model therefore lowers the chance of a rise on them, by 2.4 and 0.7 points. On the S&P the layer passes the walk-forward "kept" test by a hair (Brier 0.24829 → 0.24823); on the Sensex it fails.
  - **Verdict:** none of these differs from chance (all p > 0.4). The claim adds nothing measurable to our methods.

**QA audit of the 2027 calendar (29 Nov 2026)** (`build/pdfref/QA_AUDIT_calendar_2027_NY_master.md`; `tests/test_audit_calendar_2027.py`)

- **Verdict:** ready for production, with conditions. One High defect was found and fixed, and no Critical or High issue remains open.
- **Recomputed without discrepancy:**
  - all 59 weeks' statistics: 24,260 direction q-values and lists, 12,148 big-day p- and q-values;
  - all 2,211 events' NY, IST and UTC times and EST/EDT labels;
  - 868 planet-pair window boundaries, which fall on sign changes;
  - 1,677 sampled printed positions, within 0.014°;
  - 3,083 deep-dive event times and days;
  - 272 outlook gradings;
  - 12 months of frozen sessions against the 2027 holidays.
- **K-1 (High): Paap Kartari windows were dropped by the merge across the overlapping yearly astronomy files.**
  - **Cause:** a window crossing a file's edge lost its continuation, and a window starting where another pair's ended was dropped.
  - **Missing windows:** B117 1 Feb – 1 Mar and 3–11 Aug 2027; B116 15–25 Jan, 28 Apr – 11 May and 27 May – 23 Jun 2027. The history behind the records lost 72 of 308 Mercury windows and 10 of 52 Jupiter windows.
  - **Corrected records:**
    - B116 Sensex: 50% vs 41%, p 0.0019 (was p 0.027); its no-benefic case: 53% vs 40%, p 0.003 (was p 0.032).
    - B116 S&P: still not supported.
    - B117 S&P: 51% vs 37%, p 0.034 (was p 0.12). Not graded, because B117 prints no direction.
  - **Gradings:** January, April and June gain "Mercury in Paap Kartari (Sensex)" support. No frozen call changed.
  - **Fix:** `kartari_test.merge_spans`. The tools were re-run and the deep-dive notes refreshed (`week_deep_dive.py --notes-only`).
- **Other fixes:**
  - **`.ics`:** 11 duplicate UIDs (events lost on import); the 601 existing-calendar rows written as all-day (times lost); merged categories.
  - **Clipped windows:** 12 windows clipped by the scan were shown as real boundaries (now "before"/"after").
  - **Deep-dive day tables:** 1,347 grid-based times are now marked "≈"; 4 of them were listed on the wrong day, which R-1 would fix at the source. 19 civil-date combustion events were shown as 13:30 EST; they now show their IST civil date.
  - **Smaller items:** repeated market names in headlines; an unexplained B117 wording; unlabelled filter controls; dead code.
- **The event table's checksum is now `a329c1c2df9204486ad904358c202b13`.** Only 12 rows changed, each by "before"/"after".

**QA audit of the 2026 calendar (28 Nov 2026)** (`build/pdfref/QA_AUDIT_calendar_2026-11-24_to_2026-12-31.md`; `tests/test_audit_calendar_2026.py`)

- **Verdict:** ready for production, with conditions. No Critical or High issue is open after the fixes. The page reproduces exactly from its inputs, its astronomy matches an independent ephemeris, its holidays match the price data, it has no browser errors, and `pytest -q tests/` passes 70 tests (including 450 harness checks).
- **Fixed (each with a regression test):**
  - **Price downloads:** a truncated download could overwrite a long history (High). An intraday bar could be stored as a close. Bars without a close were dropped silently; the Sensex has no 27 Nov 2026 bar, a trading day.
  - **Publishing:** the "last file by name" selection could publish another range's page and delete the full one.
  - **Freezing:** a month's calls could be frozen first after the month began.
  - **Change times:** 387 of 1,629 times come from a 10-minute grid and run 0.1–10 minutes late (mean 4.9) without any mark. They are now marked "≈" with a note.
  - **Page checks:** the rule-record check was hard-coded to pass. The holiday check's detail was a fixed string.
  - **Tests:** `pytest tests/` reported 50 errors from the two script harnesses, and the refresh ran only 2 of 7 test files.
  - **Page text and edge cases:** the header misstated the price date. An unusual URL fragment broke the page script. A reversed or out-of-window date range crashed. The document check hard-coded the year. The naming scan matched substrings.
- **Not applied (they change outputs other parts depend on):**
  - interpolating the grid times (R-1);
  - narrowing the catalogue grid (R-2: 88% of the 54 s build);
  - checking fetched bars against exchange calendars (R-3);
  - widening the page's date window (R-4).

**Deep dive and update, December 2027, and the year 2027 at a glance (28 Nov 2026)** (`tools/week_deep_dive.py dec27`, `deep_dive_2027-12-*_ET.json`; `tools/deep_dive_bigday_check.py`; `tools/month_outlook.py 2027-12`, `december_2027_outlook_ET.json`, `december_2027_calls_ET.json`; 2027 calendar → "The year at a glance" and "Deep dive: December 2027")

- **Holiday:** Christmas falls on a Saturday and is observed on Friday 24 Dec (S&P, gold, silver closed).
  - Checked on 2004, 2010 and 2021, which had the same calendar: no ^GSPC, GC=F or SI=F bar on Fri 24 Dec; Thu 23 Dec and Fri 31 Dec traded.
  - New Year's Day 2028 (a Saturday) is not observed on 31 Dec. The BSE's 25 Dec holiday falls on the Saturday.
  - Sessions: S&P 22, Sensex 23, gold 22, silver 22.
- **Deep dive.** Every week passes its 4 checks (20/20). The 8 independent recounts match, and so do separate recounts of the 9 new nominal results. Nothing passes the Benjamini–Hochberg correction, and no class changes the chance of a big day.

| Week | Classes | Tests | Nominal |
|---|---|---|---|
| 1–7 Dec | 56 | 448 | 15 |
| 8–14 Dec | 55 | 440 | 11 |
| 15–21 Dec | 63 | 502 | 7 |
| 22–28 Dec | 61 | 486 | 12 |
| 29–31 Dec | 25 | 200 | 9 |
| Month | | 2,076 | 54 (about 104 by chance) |

- **The Mars–Saturn square of 22 Dec, checked further.** It was nominal on three markets: up over 5 sessions on the S&P 20 of 23 (87% vs 61%), Sensex 21 of 26, silver 22 of 29.
  - It does not pass the week's correction (q 1.0), and the markets move together. Across all deep dives, it is the only class nominal on three markets in the same direction in one week.
  - Re-tested on the S&P for 1928–2000 with the deep dive's own scoring: 30 up, 33 down (48% vs 56%, p 0.20). It does not hold out of sample.
  - `deep_dive_bigday_check.py` now runs this check for any such class. It first reproduces the deep dive's 2000–2026 count; the shared `score_class` silently limits scoring to 2000–2026, which a first attempt ran into.
- **Big-day follow-up:** 2,032 distinct tests. August's three results keep their verdicts.
- **Update after the November review: three calls with some support, none proven.**
  - **Three Saturdays in Shukla Paksha, Bearish High 3–9 Dec (S&P):** held after 2013, p 0.014, q 0.30. The Sensex's label that week is Bearish Low, from Shukla Shashthi on a Friday.
  - **Jupiter–Pluto 5/9 all month (S&P), the clean big-day factor.** It marks the S&P's Volatile label of 28–31 Dec, which the calendar shows as passing a clean test. The Sensex's Volatile 28–31 Dec comes from Mars–Uranus 5/9 and is in sample only.
  - **Mercury in Paap Kartari (B116), 11 Dec – 7 Jan (Sensex).** Mercury is hemmed by the Sun and Mars, combust, with no benefic aspect. Past windows of this case were bearish 50% vs 40% (p 0.03). On the S&P the rule is not supported.
- **Everything else is a leaning.**
  - S&P labels: bearish 29 Nov – 10 Dec, bullish 13–27 Dec, Volatile 28–31 Dec. The Sensex is mostly bullish.
  - Gold: Bullish Low/Moderate. Silver: Bullish 16–24 Dec. The combined model leans down on 12 S&P sessions and up on 14 Sensex sessions; both at chance.
  - Solar return: bearish 13, bullish 9. The solar month from 19 Dec (Sagittarius rising) reads Supported.
- **Main sky events:** Mercury opposite Uranus 4 Dec; Full Moon (Taurus) 13 Dec; Venus into Capricorn 14 Dec; Neptune direct 15 Dec; Sun into Sagittarius 16 Dec; Mars square Saturn and Venus conjunct Rahu 22 Dec; Saturn direct 23 Dec; Venus conjunct Pluto 24 Dec; Mars into Capricorn and New Moon 27 Dec; Mercury rises 29 Dec; Mars trine Jupiter 30 Dec.
- **Frozen calls and checks:** December's calls are frozen (`december_2027_calls_ET.json`; rewritten until 30 Nov 2027 ET, never after). The 2026 calendar passes 31 of 31 checks. The 2027 calendar's 2,211 rows are byte-identical.

**The year 2027 at a glance** (also at the top of the 2027 calendar's deep dives):

| Month | Tests | Nominal (5% of tests) | Pass the week's correction: direction / big days | Calls with some support |
|---|---|---|---|---|
| Jan | 2,087 | 44 (104) | 0 / 0 | none |
| Feb | 1,827 | 43 (91) | 0 / 0 | Three Saturdays (S&P, Sensex); B116 (Sensex) |
| Mar | 1,950 | 40 (98) | 0 / 0 | B116 (Sensex) |
| Apr | 2,035 | 41 (102) | 0 / 0 | none |
| May | 2,064 | 44 (103) | 0 / 0 | B116 (Sensex) |
| Jun | 1,948 | 34 (97) | 0 / 0 | Solar return Jupiter sextile Venus (S&P); Three Saturdays (Sensex) |
| Jul | 1,992 | 33 (100) | 0 / 0 | Three Saturdays (S&P) |
| Aug | 2,240 | 40 (112) | 0 / 3 | none |
| Sep | 1,982 | 34 (99) | 0 / 0 | none |
| Oct | 2,074 | 36 (104) | 0 / 0 | Solar return Jupiter sextile Venus (S&P) |
| Nov | 1,985 | 36 (99) | 0 / 0 | Three Saturdays (S&P, Sensex); big-day factor Jupiter–Pluto 5/9 (S&P) |
| Dec | 2,076 | 54 (104) | 0 / 0 | Three Saturdays (S&P); Jupiter–Pluto 5/9 (S&P); B116 (Sensex) |
| Year | 24,260 | 479 (1,213) | 0 / 3 | |

- **The sky events of 2027 carry no measurable signal.** Not one of 24,260 direction and horizon tests passes its week's correction.
  - Nominal results are fewer than 5% because the tests are two-sided on small samples, and most of them recur every month.
  - The three big-day classes (August) and the one three-market direction class (December) fail the further checks.
- **Every call with some support comes from four sources, and none passes every correction:**
  - Three Saturdays in Shukla Paksha (the one table rule that held after 2013 on both indices).
  - Mercury Paap Kartari B116 without a benefic aspect (Sensex).
  - Solar return's Jupiter sextile Venus (S&P).
  - The clean big-day factor Jupiter–Pluto 5/9 (S&P).
- Everything else the calendars show is a leaning.

**Deep dive and update, November 2027 (28 Nov 2026)** (`tools/week_deep_dive.py nov27`, `deep_dive_2027-11-*_ET.json`; `tools/month_outlook.py 2027-11`, `november_2027_outlook_ET.json`, `november_2027_calls_ET.json`; 2027 calendar → "Deep dive: November 2027")

- **Year context fixed for every 2027 month.** `new_sources_leftover.calendar_layer` used the 2026–27 year for any period: lord of the year from the Chaitra new moon of 19 Mar 2026, NYSE ruler of the year from the annual chart of 21 May 2026. Every 2027 month's "The year" line therefore carried them.
  - The layer now takes the year in force at the start of the period and lists any new year that starts inside it.
  - Lord of the year 2027–28: Mars by both US and Indian time, from the Chaitra new moon of 6 Apr 2027.
  - NYSE ruler of the year: Mercury (strength 9.21, house 9), from the annual chart of 21 May 2027.
  - `week_deep_dive.py --context-only` wrote the corrected context into the day caches and deep-dive files of January to October without rerunning the tests. April and May show the change date.
  - The 2026 calendar's values are unchanged. Both year items test at chance and are shown as a watch list only.
- **Holidays:** Thanksgiving, Thursday 25 Nov (S&P, gold, silver closed), and a 13:00 ET close on Friday 26 Nov. Checked against past files:
  - Thanksgiving: no ^GSPC or SI=F bar in 2000–2025; GC=F has one only in 2023.
  - The Friday after: ^GSPC trades every year; GC=F and SI=F every year since 2007.
  - Veterans Day (11 Nov) is a trading day. Lunar-calendar BSE holidays are not assumed.
  - Sessions: S&P 21, Sensex 22, gold 21, silver 21. The month runs as `nov27`, because `nov` and `dec` are 2026.
- **Deep dive.** Every week passes its 4 checks (20/20) and the 8 independent recounts match. Nothing passes the Benjamini–Hochberg correction, and no class changes the chance of a big day.

| Week | Classes | Tests | Nominal |
|---|---|---|---|
| 1–7 Nov | 55 | 438 | 9 |
| 8–14 Nov | 55 | 440 | 14 |
| 15–21 Nov | 61 | 488 | 6 |
| 22–28 Nov | 63 | 503 | 5 |
| 29–30 Nov | 15 | 116 | 2 |
| Month | | 1,985 | 36 (about 99 by chance) |

  - 31 of the 34 distinct nominal results were already nominal in an earlier 2027 month.
  - The three new ones were recounted separately (the recount script's `NEW_ONLY=1` keeps only results new to the month), and all three match:
    - Sun entering Vishakha (S&P next session, 11 of 13 up).
    - Sun entering Anuradha (Sensex next session, 5 of 18 up).
    - Sun opposite Uranus (Sensex 5 sessions, 17 of 19 up).
- **Big-day follow-up rerun:** 1,996 distinct tests. August's three results keep their verdicts (q 0.47, 0.72, 0.72).
- **Update after the November review: three calls with some support, none proven.**
  - **Three Saturdays in Shukla Paksha, Bearish High 1–12 Nov (S&P and Sensex).** It is the one table rule that held after 2013 on both indices: S&P 58% vs 37% (p 0.014, q 0.30), Sensex 55% vs 39% (p 0.049, q 0.54).
  - **Jupiter–Pluto 5/9 from 26 Nov (S&P), the first month with a clean big-day factor active.** Jupiter enters Virgo, trine Pluto in Capricorn. After 2013 this factor had 33 big days (moves of 2% or more) against 18.7 expected (×1.77, p 0.002). It marks volatility, not direction.
    - The outlook now names the factor and its dates, quotes that record, and its summary includes it.
- **Everything else is a leaning:**
  - S&P/Sensex labels: bullish 16–26 Nov (Moon–Rahu 6/8, Mars–Saturn 4/10, neither significant after 2013). S&P Bearish Low 29 Nov – 2 Dec; Sensex Bullish Moderate 23 Nov – 2 Dec.
  - Gold: Bullish Low most of the month, Volatile Low 23–24 Nov (Jupiter changes sign). Silver: Bullish Low 24–25 Nov only.
  - The combined model leans down on the S&P (13 sessions); at chance out of sample.
  - Solar return: bearish all 21 sessions, with both solar months reading Pressure. Day calls at chance since 1928.
  - No Paap Kartari window: B116's next one starts 11 Dec.
- **Main sky events:**
  - Venus–Neptune trine and Mercury opposite Saturn 4 Nov; Venus opposite Uranus 8 Nov.
  - Full Moon (Aries) 13 Nov; Mars square Jupiter and trine Saturn 15 Nov.
  - Sun into Scorpio 16 Nov; Mars into Sagittarius 17 Nov; Venus into Sagittarius 20 Nov.
  - Mercury combust 23 Nov; Venus–Mars conjunction 24 Nov.
  - Jupiter into Virgo 26 Nov; New Moon (Scorpio) 27 Nov.
  - Sun opposite Uranus and Rahu conjunct Pluto 30 Nov.
- **Wording:** "scored exactly as November was" now reads "November 2026" in every month's update.
- **Frozen calls and checks:** November's calls are frozen (`november_2027_calls_ET.json`; rewritten until 31 Oct 2027 ET, never after). The 2026 calendar passes 30 of 30 checks. The 2027 calendar's 2,211 rows are byte-identical.

**Deep dive and update, October 2027 (28 Nov 2026)** (`tools/week_deep_dive.py oct`, `deep_dive_2027-10-*_ET.json`; `tools/month_outlook.py`, `october_2027_outlook_ET.json`, `october_2027_calls_ET.json`; 2027 calendar → "Deep dive: October 2027")

- **Holidays:** none, so every market has 21 sessions.
  - Gandhi Jayanti (2 Oct; the BSE was shut on every weekday 2 Oct since 2000) falls on a Saturday.
  - US Columbus Day (11 Oct) is not a market holiday: ^GSPC has a bar on every one since 2000; GC=F and SI=F miss only 2016.
  - Dussehra and Diwali are lunar-calendar holidays and are still not assumed.
- **Deep dive.** Every week passes its 4 checks (20/20) and the 8 independent recounts match. Nothing passes the Benjamini–Hochberg correction, and no class changes the chance of a big day.

| Week | Classes | Tests | Nominal |
|---|---|---|---|
| 1–7 Oct | 54 | 432 | 7 |
| 8–14 Oct | 55 | 440 | 12 |
| 15–21 Oct | 59 | 466 | 7 |
| 22–28 Oct | 66 | 528 | 7 |
| 29–31 Oct | 26 | 208 | 3 |
| Month | | 2,074 | 36 (about 104 by chance) |

  - **The same nominal results come back every month.** Of October's 32 distinct nominal results, 30 were already nominal in an earlier 2027 month. They are monthly Moon, tithi and yoga classes, re-tested on the same history each time; for example, the Moon entering Anuradha on the S&P (42% up vs 54%, p 0.0014) appears in August, September and October. They are one result each, not fresh evidence each month.
  - The two new ones: Venus entering Libra (S&P next session, 12 of 13 up, p 0.005) and the Mars–Pluto sextile (Sensex next session, 12 of 14 up, p 0.04). Both are small samples among about 2,000 tests.
- **Big-day follow-up rerun:** 1,956 distinct tests with October. August's three results keep their verdicts (q 0.46, 0.70, 0.70).
- **Grading change in `month_outlook.py`:** a rule Solar return states is now graded on its own S&P record since 1928, as B116's stated case already was.
  - Before, the Solar return item was always graded "no edge", because its generated day calls are at chance.
  - Only Jupiter sextile Venus (within 2°, bullish) qualifies: episodes up over 5 sessions 63.6% vs 55.8% (198 episodes, p 0.027).
  - It does not survive the correction over Solar return's 6 stated rules (q 0.16). Shown as some support, not proven.
  - Months affected: June (28–29 Jun, S&P) and October (21–22 Oct, S&P). June's other call with some support (Three Saturdays, Sensex) is unchanged, and no frozen call changed.
- **Update after the November review:** one call with some support, Solar return's Jupiter sextile Venus on 21–22 Oct (S&P, bullish). Everything else is a leaning.
  - S&P and Sensex labels:
    - Bullish Moderate 20–26 Oct (Moon–Rahu 6/8; not significant after 2013).
    - Bearish Low 27–29 Oct (Venus–Uranus opposition; not picked on 2000–2013).
    - No labels 1–19 Oct.
  - Gold: Volatile Low 18 Oct (Full Moon, Mercury with the Sun, Sun in Libra with malefics) and Bullish Low 19–20 Oct. Model v1.0 is mostly mild bullish.
  - Silver: Bullish Moderate 7–15 Oct and Bullish High 18–28 Oct (Mercury retrograde, Venus with the Sun, Mercury in Virgo, Saturn aspecting the Sun); out of sample the silver labels are at chance.
  - Jupiter Paap Kartari (B117) ends 17 Oct.
  - Solar return: bearish 7 sessions, bullish 1, no call 13. The solar month from 20 Oct (Taurus rising) reads Pressure.
  - No factor that passed the clean big-day test is active.
- **Main sky events:**
  - Venus into Libra 3 Oct; Venus opposite Saturn 4 Oct.
  - Mercury retrograde and Mars into Scorpio 7 Oct; Mercury combust 9 Oct.
  - Full Moon (Pisces) 15 Oct; Neptune–Pluto sextile 16 Oct.
  - Sun into Libra, Sun opposite Saturn and Pluto direct 17 Oct; Saturn back into Pisces 19 Oct.
  - Venus–Jupiter sextile 23 Oct; Mercury rises 24 Oct; Venus into Scorpio 27 Oct.
  - Mercury direct and Mars opposite Uranus 28 Oct; New Moon (Libra) 29 Oct.
- **Frozen calls and checks:**
  - October's calls are frozen (`october_2027_calls_ET.json`). They are rewritten until 30 Sep 2027 ET and never after.
  - Every month's outlook was regenerated. Only June's verdicts changed, and every frozen file is unchanged apart from its timestamp.
  - The 2026 calendar passes 29 of 29 checks. The 2027 calendar's 2,211 rows are byte-identical.

**Deep dive and update, September 2027 (28 Nov 2026)** (`tools/week_deep_dive.py sep`, `deep_dive_2027-09-*_ET.json`; `tools/month_outlook.py 2027-09`, `september_2027_outlook_ET.json`, `september_2027_calls_ET.json`; 2027 calendar → "Deep dive: September 2027")

- **Holiday:** Labor Day, Monday 6 Sep (S&P, gold, silver closed; added to `forward_daybyday.py`). There is no ^GSPC bar on any Labor Day 2000–2026; GC=F and SI=F have one only in 2006. The Sensex trades. Lunar-calendar BSE holidays (Ganesh Chaturthi) are still not assumed. Sessions: S&P 21, Sensex 22, gold 21, silver 21.
- **Deep dive.** Every week passes its 4 checks (20/20), and the 8 independent recounts match. Nothing passes the Benjamini–Hochberg correction, and no class changes the chance of a big day.

| Week | Classes | Tests | Nominal |
|---|---|---|---|
| 1–7 Sep | 59 | 470 | 9 |
| 8–14 Sep | 53 | 424 | 6 |
| 15–21 Sep | 62 | 496 | 13 |
| 22–28 Sep | 58 | 464 | 6 |
| 29–30 Sep | 16 | 128 | 0 |
| Month | | 1,982 | 34 (about 99 by chance) |

  - Several nominal silver results in the third week are one Moon passage counted three times (the Moon entering Purva Bhadrapada, Pisces and Uttara Bhadrapada, all 63% up vs 54%).
  - The recount script skipped fast-motion and overtake classes without saying so. It now covers them and reports any class it cannot recount. The first September pass therefore showed 7 of 8; the eighth, Mars entering fast motion on the Sensex (1 up, 7 down), matches as well. Earlier months showed 8 of 8 printed matches, so none of their picks was skipped.
- **Big-day follow-up rerun.** September adds 104 class-and-market tests, so the follow-up now counts 1,896. August's three results keep their verdicts: q 0.44 (S&P Sun–Jupiter), 0.68 (Sensex Sun–Jupiter and silver Moon–Jupiter).
- **Update after the November review:** no September call has a tested edge on any market (none at the "some support" level).
  - S&P and Sensex labels: Bullish High to 1 Sep; Bullish Low 2–9 Sep (Venus–Rahu 6/8, not picked on 2000–2013); Bullish Moderate 22–29 Sep (Moon–Rahu 6/8; after 2013 63% vs 62% on the S&P, 60% vs 58% on the Sensex, not significant). No label 10–21 Sep. Out of sample the labels were right 52.4% vs 52.5% (S&P) and 50.5% vs 52.2% (Sensex).
  - Gold Bullish High to 2 Sep, Moderate 3–7 Sep, Low 17–21 Sep. Silver Bullish to 7 Sep, then Volatile Low 8–21 Sep from "Mercury in Aries or Virgo", which has no clean big-day test result. Model v1.0: Bullish 16, Mild bullish 3, Neutral 2 sessions (at chance).
  - Jupiter Paap Kartari (B117) all month (31 Aug – 17 Oct): its bearish record faded after 2013.
  - Solar return: bearish 12 sessions, no call 9. The solar month to 20 Sep reads Pressure, the one from 20 Sep has no stated indication. Day calls at chance since 1928.
  - The combined model is near normal on most sessions (S&P 8 up, 1 down; Sensex 7 up). No factor that passed the clean big-day test is active.
- **Main sky events:** Sun square Uranus 2 Sep; Mars into fast motion 5 Sep; Venus rises 7 Sep; Venus into Virgo and Mars square Pluto 9 Sep; Jupiter square Uranus 10 Sep; Jupiter rises 11 Sep; Uranus retrograde and Full Moon (Aquarius) 15 Sep; Sun into Virgo 17 Sep; Venus opposite Neptune 18 Sep; Mars sextile Jupiter 19 Sep; Mercury into Libra 21 Sep; Mercury opposite Saturn 23 Sep; Sun opposite Neptune 28 Sep; New Moon (Virgo) 29 Sep.
- **Frozen calls and checks:** September's calls are frozen (`september_2027_calls_ET.json`; rewritten until 31 Aug 2027 ET, never after). The 2026 calendar passes 28 of 28 checks. The 2027 calendar's 2,211 rows are byte-identical.

**Deep dive and update, August 2027 (28 Nov 2026)** (`tools/week_deep_dive.py aug`, `deep_dive_2027-08-*_ET.json`; `tools/deep_dive_bigday_check.py`, `deep_dive_bigday_check_ET.json`; `tools/month_outlook.py 2027-08`, `august_2027_outlook_ET.json`, `august_2027_calls_ET.json`; 2027 calendar → "Deep dive: August 2027")

- **Holidays:** none. Independence Day in India (15 Aug) falls on a Sunday; Labor Day is 6 Sep. Lunar-calendar BSE holidays are still not assumed.
- **Deep dive.** Every week passes its 4 checks (20/20) and the 8 independent recounts match. Nothing passes the Benjamini–Hochberg correction for direction: 2,240 tests, 40 nominal against about 112 by chance.

| Week | Classes | Tests | Nominal | Big-day classes passing the week's BH |
|---|---|---|---|---|
| 1–7 Aug | 79 | 632 | 11 | 0 |
| 8–14 Aug | 55 | 440 | 7 | 0 |
| 15–21 Aug | 53 | 424 | 12 | 0 |
| 22–28 Aug | 63 | 504 | 7 | 0 |
| 29–31 Aug | 30 | 240 | 3 | 3 |

- **The first big-day results to pass a week's correction** (week of 29–31 Aug). Checked further with `deep_dive_bigday_check.py`; the recounts from raw prices match all three.

| Class and market | Deep dive 2000–2026 | 2000–2013 | 2013–2026 | Out of sample | Correction over all 1,792 deep-dive big-day tests | Verdict |
|---|---|---|---|---|---|---|
| Sun–Jupiter conjunction, S&P | 9 of 24 (38% vs 10%; p 0.0003, week q 0.036) | 4 of 12 (p 0.026) | 5 of 12 (p 0.004) | S&P 1928–2000: 10 of 66 (15%, p 0.12) | q 0.42 | does not hold out of sample |
| Sun–Jupiter conjunction, Sensex | 8 of 24 (33%; p 0.0017, week q 0.076) | 6 of 12 (p 0.0005) | 2 of 12 (p 0.34) | no prices before 2000 | q 0.65 | carried by the first half only |
| Moon–Jupiter conjunction, silver | 52 of 345 (15%; p 0.0019, week q 0.076) | 27 of 172 (p 0.013) | 25 of 173 (p 0.039) | no prices before 2000 | q 0.65 | a lead, not a finding |

  - Many of the S&P and Sensex big days fall on the same dates (22 Jul 2002, 24 Oct 2005, 19–20 Jun 2013, 27 Aug 2015, 7 Mar 2022). Gold had 0 of 24 and silver 2 of 24 after the Sun–Jupiter conjunction.
  - Nothing is added to the rules or the labels. The Sun–Jupiter conjunction of 31 Aug 2027 is shown as a checked and failed big-day result, not as a Volatile day.
- **Update after the November review:** no August call has a tested edge on any market (no call at the "some support" level).
  - S&P labels: Bullish Moderate 3–5 Aug (Moon–Rahu 6/8, picked on 2000–2013; after 2013 63% vs 62%, p 0.41); Bearish High 6–12 Aug (Shukla Shashthi on a Friday, not picked on 2000–2013); Bullish Low 16–25 Aug and Bullish High 26 Aug – 1 Sep (Venus–Rahu 6/8, plus Moon–Rahu). Out of sample the S&P labels were right 52.4% vs 52.5% by chance.
  - Sensex: the same bullish spans, plus Volatile 2 Aug and 6–13 Aug from Mars–Uranus 5/9, a factor that is in sample only.
  - Jupiter Paap Kartari (B117) to 3 Aug and again from 31 Aug: its bearish record faded after 2013.
  - Gold labels Bullish High most of the month (Venus combust in the East, Mercury with the Sun); silver Bullish Low all month. The combined model leans down on gold (13 sessions) and up on the Sensex (13); both at chance out of sample.
  - Solar return: bearish 8 sessions, no call 14; the 20 Aug solar month reads Pressure. Day calls at chance since 1928.
  - No factor that passed the clean big-day test (Venus retrograde; Jupiter–Pluto 5/9) is active.
- **Main sky events:** Mercury combust 1 Aug; total solar eclipse 2 Aug (Cancer); Saturn retrograde 9 Aug; Sun, Mercury and Venus conjunct 11 Aug; Mercury into Leo 14 Aug; Venus into Leo and Jupiter combust 16 Aug; lunar eclipse and Sun into Leo 17 Aug; Mars into Libra and Mercury rises 24 Aug; Mercury leaves fast motion and Venus–Jupiter conjunction 25 Aug; Mars opposite Saturn 29 Aug; Mercury into Virgo 30 Aug; Sun–Jupiter conjunction 31 Aug.
- **Frozen calls and checks:** August's calls are frozen (`august_2027_calls_ET.json`; rewritten until 31 Jul 2027 ET, never after). The 2026 calendar checks every frozen month: 27 of 27 checks pass. The 2027 calendar's 2,211 rows are byte-identical.
- **Phone layout fix (2027 calendar).** A page-wide rule hid the 3rd and 4th cells of every table row below 700 px. It was meant for the main event table only, but it also hid the first row's "What they are worth" cell in every month's update table and two columns of every week table. It now applies to the main table only (`#t`); no other table overflows at 390 px.

**Deep dives and updates, April to July 2027 (28 Nov 2026)** (`tools/week_deep_dive.py apr may jun jul`, `deep_dive_2027-0[4-7]-*_ET.json`; `tools/month_outlook.py`, `<month>_2027_outlook_ET.json`, `<month>_2027_calls_ET.json`; 2027 calendar → "Deep dive: April … July 2027")

- **Holidays.** Each was checked against the price files: no bar on any recent occurrence.
  - Ambedkar Jayanti, 14 Apr (BSE): fixed date.
  - Memorial Day, 31 May; Juneteenth, observed Friday 18 Jun; Independence Day, observed Monday 5 Jul (S&P, gold, silver). COMEX had a bar on 4 Jul 2025 only.
  - Lunar-calendar BSE holidays are still not assumed.
- **New event class.** Planets entering and leaving fast motion: the speed crossing its calibrated level, as `build_2027.py` emits `speed_crossing` records. The levels come from `config/conventions.yaml` `speed_classes`: Mercury 1.744909, Venus 1.223981, Mars 0.658287°/day.
  - Occurrences 2000–2026, each way: Mercury 67, Venus 16, Mars 13. At most once per synodic cycle; Mercury's peak speed misses its level in some cycles.
  - The time check reads the sidereal speed, which is the frame the levels are defined in. The tropical speed differs by about 7×10⁻⁵°/day, which near Venus's peak moves the crossing by hours. A first pass with the tropical speed failed July's Venus check; with the sidereal speed, all three such events in the months pass.
  - April, May, June and July were rerun with the class from the cached day data.
- **Paap Kartari windows to the end of 2027.** `kartari_test.py` previously listed windows only to 28 Feb 2027, so the later months' notes and updates were missing:
  - Mercury (B116): 19–28 Apr, 23–27 May, 11 Dec 2027 – 7 Jan 2028.
  - Jupiter (B117): 19 Apr – 3 Aug and 31 Aug – 17 Oct.
  - The day notes in every 2027 deep-dive file were refreshed. The rerun also took in the newest prices, so the B116/B117 p-values moved slightly (Sensex B116 0.0268 → 0.0265).
- **Deep dives.** Every week passes its 4 checks (20/20 per month) and every month's 8 independent recounts match. Nothing passes the Benjamini–Hochberg correction in any month, and no class changes the chance of a big day.

| Month | Tests | Nominal (by chance) | Calls with some support |
|---|---|---|---|
| April | 2,035 | 41 (about 102) | none |
| May | 2,064 | 44 (about 103) | Mercury Paap Kartari 23–27 May, no benefic aspect (Sensex: past windows of this case bearish 50% vs 40%, p 0.03) |
| June | 1,948 | 34 (about 97) | Three Saturdays in Shukla Paksha, Bearish 14–18 Jun, Sensex only (held after 2013 on the Sensex: 55% vs 39%, p 0.049) |
| July | 1,992 | 33 (about 100) | Three Saturdays in Shukla Paksha, Bearish High 9–15 Jul, S&P (held after 2013: 58% vs 37%, p 0.014) |

- **Everything else is a leaning:**
  - S&P/Sensex labels: April Bullish Moderate 12–16 Apr and Bullish High from 28 Apr (Mars–Mercury Vedha, Moon–Rahu 6/8), plus Volatile spans from in-sample factors (S&P Mercury–Saturn 2/12, Sensex Venus in Pisces). May bullish to 14 May. June S&P Bullish Moderate 7–11 Jun. July mixed.
  - Mercury Paap Kartari 19–28 Apr: Jupiter and Venus aspect Mercury, B116's "volatile" case, which was neither bearish nor more volatile in the past.
  - Jupiter Paap Kartari 19 Apr – 3 Aug: its bearish record faded after 2013.
  - Gold and silver mostly bullish labels; the combined model; Model v1.0.
  - Solar return: bearish 11 / bullish 11 sessions in April; bullish 11 / bearish 7 in May. Its Sun square Mars rule has had more big days since 1928 (67 vs 50.6, p 0.016), but the rule claims bearish, not volatile. Volatile 4 sessions in June; no call in July. All day calls are at chance.
  - No factor that passed the clean big-day test is active in any of the four months.
- **Main sky events:**
  - April: Mars direct 1 Apr; Jupiter–Saturn trine 3 Apr; Mercury combust and into fast motion 11 Apr; Jupiter direct 12 Apr; Sun into Aries 14 Apr; Jupiter opposite Rahu 19 Apr; Mars into Leo 26 Apr; Saturn rises 27 Apr.
  - May: Mercury rises 6 May; Pluto retrograde 8 May; Mercury leaves fast motion and Sun into Taurus 15 May.
  - June: Saturn into Aries 2 Jun; Mercury retrograde 10 Jun; Sun into Gemini 15 Jun; Jupiter into Leo 25 Jun.
  - July: Venus into fast motion and Mercury rises 1 Jul; Mercury direct and Mars into Virgo 4 Jul; Neptune retrograde 9 Jul; Jupiter–Saturn trine 11 Jul; Sun into Cancer 16 Jul; Venus combust 20 Jul.
- **Frozen calls and checks:**
  - Each month's calls are frozen (rewritten until the day before the month starts, never after).
  - The 2026 calendar now finds every frozen month and deep-dive month on its own and checks each frozen file: 26 of 26 checks pass.
  - The 2027 calendar's 2,211 rows are byte-identical.

**Deep dive and update, March 2027 (28 Nov 2026)** (`tools/week_deep_dive.py mar`, `deep_dive_2027-03-*_ET.json`; `tools/month_outlook.py 2027-03`, `march_2027_outlook_ET.json`, `march_2027_calls_ET.json`; 2027 calendar → "Deep dive: March 2027")

- **Setup:**
  - Good Friday, 26 Mar 2027, is closed on all four markets. None of the last six Good Fridays has a ^GSPC, ^BSESN, GC=F or SI=F bar. It is assumed for the BSE as well because its date is certain.
  - Holi is not assumed: its BSE date shifts by a day between calendars (2023 and 2026 show bars on the dates tried).
  - The Solar return months now cover each run's range.
- **Deep dive:** 1,950 tests over 5 weeks, **0 pass** the Benjamini–Hochberg correction. 40 are nominal (about 98 expected by chance) and no class changes the chance of a big day. Double checks: 20 of 20 pass; 8 of 8 independent recounts match.
  - Nominal examples, all at chance after correction: Venus–Rahu exact conjunction (S&P next session 5 up / 14 down); Mercury entering Aquarius (gold 10 up / 0 down); the Moon entering Purva Bhadrapada (silver 162 up / 95 down).
- **March's main sky events:**
  - Jupiter opposite Rahu 1 Mar.
  - Mercury direct 3 Mar.
  - Venus with Pluto 6 Mar.
  - New Moon 8 Mar.
  - Mars into Cancer 9 Mar.
  - Mercury opposite Mars 11 Mar.
  - Sun into Pisces 14 Mar.
  - Venus opposite Jupiter and with Rahu 16 Mar.
  - Venus opposite Mars 19 Mar.
  - Full Moon 22 Mar.
  - Saturn combust 23 Mar.
  - Sun with Neptune 24 Mar.
- **Update (calls and their evidence):**

| Call | March | What it is worth |
|---|---|---|
| S&P / Sensex labels | Bearish Moderate to 8 Mar (Mercury–Rahu); Bullish Low 9–11 Mar; Bullish High 12–19 Mar (Mars–Mercury Vedha, Moon–Rahu 6/8, Mrigashira on Monday) | Labels at chance out of sample. All four rules were picked on 2000–2013 and leaned the right way after 2013, but none significantly (best: Mars–Mercury Vedha on the Sensex, 75% vs 57%, p 0.08) |
| S&P Volatile | 22 Mar – 5 Apr | From Mercury–Saturn 2/12, which has only an in-sample record |
| Mercury in Paap Kartari (B116) | To 16 Mar ET (17 Mar IST); no benefic aspect | Sensex: some support (past windows of this case bearish 50% vs 40%, p 0.03). S&P: not bearish |
| Gold / silver labels | Gold Bullish Low 11–12, Bearish Moderate 22–23, Bearish Low 24–25 Mar; silver Bullish High 8–31 Mar | At chance |
| Combined model | S&P 9 down-lean sessions; Sensex 6 down, 6 up | No edge |
| Solar return | Bearish 16 sessions (Mars conjunct Ketu, "disruption"), Bullish 6; both solar months "Supported" | Day calls at chance since 1928. Mars conjunct Ketu: up over 5 sessions 50.0% vs 56.2% (p 0.33), big days 72 vs 70.8 |
| Big days | No factor that passed the clean test is active | – |

- **Frozen calls:** March's calls are in `march_2027_calls_ET.json`, rewritten until 28 Feb 2027 and never after. The 2026 calendar checks the frozen labels against the tables (31 days). The 2027 calendar's 2,211 rows are byte-identical.

**February 2027 after the November review (28 Nov 2026)** (`tools/month_outlook.py 2027-02`, `february_2027_outlook_ET.json`, `february_2027_calls_ET.json`; 2027 calendar → "Deep dive: February 2027" → Update)

- **New check of single table rules** (`november_review.py` → `picked_rules`):
  - Each of the 11 rules that the 2000–2013 choice picks is scored on its own span record after 2013, on both indices.
  - Only Three Saturdays in Shukla Paksha passes on both: S&P 58% vs 37% (p 0.014), Sensex 55% vs 39% (p 0.049). That is 2 passes in 22 tests where about 1.1 are expected by chance, so after correction it is not significant (q 0.30 and 0.54).
  - 16 of the 22 tests leaned the right way. Pooled, the picked rules did only slightly better than chance after 2013: S&P 347 right vs 326.6 expected (p 0.07), Sensex 344 vs 333.6 (p 0.39).
- **February's calls with some support:**
  - **Bearish 8–19 Feb (S&P and Sensex):** the label rests on Three Saturdays in Shukla Paksha, the best-supported table rule, though not proven. Shukla Shashthi on a Friday (12–18 Feb) was not picked on 2000–2013, so it has no clean test.
  - **Mercury in Paap Kartari (B116), 18 Feb – 16 Mar ET (Sensex 18 Feb – 17 Mar IST):** no benefic aspects Mercury, which B116 reads as a negative event. Past windows of this case were bearish on the Sensex (50% vs 40%, p 0.03) and had more big days (×1.24, p 0.02). That is a 2000–2026 record of a source rule, not a walk-forward test. On the S&P they were not bearish (41% vs 38%), though big days were ×1.25 (p 0.02).
- **Everything else is a leaning:**
  - S&P Volatile 1–5 Feb (Mercury–Saturn 2/12, in sample only).
  - Bullish Moderate 22 Feb (Moon–Rahu 6/8; at chance after 2013).
  - Bearish Moderate from 23 Feb (Mercury–Rahu; leaned the right way after 2013, not significant).
  - Gold Bullish Low 12–23 Feb; silver bullish all month.
  - The model: 14 down-lean sessions on each index.
  - Solar return: volatile 10 sessions (Mars square Uranus; since 1928 no extra big days, 52 vs 52.9) and bullish 3. Its transit rules (Mars retrograde, Mercury in Pisces) are at chance.
  - No clean big-day factor is active.
- **Tool and calendars:** `month_outlook.py` now builds January and February in the same way; the January outlook gained the per-rule clean test. The 2027 calendar shows an update block at the top of each month's deep dive. The 2026 calendar has a check for each frozen month (31 and 28 days). The 2027 rows are byte-identical.

**January 2027 after the November review (28 Nov 2026)** (`tools/january_2027_outlook.py`, since renamed `tools/month_outlook.py`, `january_2027_outlook_ET.json`, `january_2027_calls_ET.json`; 2027 calendar → "Deep dive: January 2027" → Update; 2026 calendar → "January 2027")

- **Result: no January call has a tested edge on any market.**

| Call | January | What it is worth |
|---|---|---|
| S&P / Sensex labels | Bearish all month: Low 1–8 Jan (Venus–Herschel 7th); High 11–18, 22, 26–27 Jan (plus Mercury–Rahu conjunction); Low 19–21, 25, 28–29 Jan | Clean label record: S&P 52.4% vs 52.5% chance, Sensex 50.5% vs 52.2%. Venus–Herschel 7th day by day: S&P 50.0% vs 45.4% (in sample); not picked when rules are chosen on 2000–2013. Mercury–Rahu: 41.4% vs 42.1% after 2013 |
| Gold labels | Bullish Low (Mercury with the Sun), 21 Dec – 8 Jan, 14–22 and 25–27 Jan | Gold labels out of sample 50.0% vs 50.1% |
| Silver labels | Bullish High 1–13 Jan and 25 Jan – 5 Feb, Moderate 14–22 Jan | 53.3% vs 51.9% |
| Combined model | Leans down on 13 S&P and 8 Sensex sessions; no gold or silver leans | No edge out of sample on any market |
| Model v1.0 (gold) | Bullish to strong bullish on most sessions | 53.8% vs 53.6% (2000–2026) |
| Solar return | No stated indication in either solar month (19 Dec – 17 Jan, 17 Jan – 16 Feb) | Day calls at chance since 1928 |
| Big days | No factor that passed the clean test is active; Mercury–Saturn 2/12 on 4 S&P days is in sample only | – |

- **Mercury in Paap Kartari (B116):** windows 1–15 Jan and 25 Jan (ET); in IST 1–16 Jan and 25–26 Jan.
  - As a bearish rule it holds on the Sensex in general (48% vs 41%, p 0.027; both halves above chance) but not on the S&P (41% vs 39%).
  - In January, Jupiter aspects Mercury in every window. B116 says a benefic aspect makes it "very volatile and both side movement".
  - Past windows with a benefic aspect were not bearish (Sensex 46% vs 41%, p 0.21).
  - Nor did they have more big days. Days of ±2% against each year's own rate: S&P 45 vs 60.7 (×0.74); Sensex 88 vs 78.3 (×1.12, p 0.15).
  - Oddly, the windows *without* a benefic aspect had more big days: S&P ×1.25 (p 0.02), Sensex ×1.24 (p 0.02). That split is post hoc; it was found by looking and has not been tested.
- **Jupiter in Paap Kartari (B117)**, to 31 Jan: its bearish record faded after 2013 (S&P 30% vs 29%). More big days in past windows (S&P 11.6% vs 7.5%) was not significant.
- **Frozen calls:** January's calls are saved in `january_2027_calls_ET.json`: labels, model, rules tally, calendar verdicts, Model v1.0, Solar return, the Mars–Jupiter–node lead, big-day factors and watch windows. `refresh_all` rewrites the file until 31 Dec 2026 and never from 1 Jan 2027. January can then be scored afterwards with the November scorer, on the calls as published.
- **Display:** the 2027 calendar's January section opens with the update (a call-by-call table). The 2026 calendar's January section opens with the summary and the B116 big-day table. A new verification check confirms the frozen labels equal the published tables (31 days). The 2027 calendar's 2,211 rows are byte-identical.

**Clean test of the big-day volatility factors (28 Nov 2026)** (`tools/bigday_clean_test.py`, `bigday_clean_test_ET.json`; 2026 calendar → November review → "Clean test of the big-day volatility factors")

- **Why:** the robust big-move factors (`market_summary.py`) behind the "volatility factor" notes, the tables' Volatile label and the model's big-move layer were chosen on all of 2000–2026, so their record after 2013 was partly in sample.
- **Method:**
  - Universe: every factor of `big_move_analysis.py` for the market (730 for the S&P and Sensex, 258 gold, 263 silver).
  - Choice made on 20 Nov 2000 – 19 Nov 2013 only, with the published criteria moved inside that period: q < 0.10 over all factors, lift > 1 in both halves (split 20 May 2007), and p < 0.01 without Sep 2008 – Jun 2009.
  - Score on 20 Nov 2013 – 31 Oct 2026: big days (±2%; silver 3.5%) on days with any picked factor, against the count expected from each year's own big-day rate (one-sided Poisson).
  - Check: the same choice on all of 2000–2026 reproduces the published robust sets exactly (6 factors each for the S&P and Sensex).

| Market | Chosen on 2000–2013 | Big days 2013–2026 | Without Feb–May 2020 | Verdict |
|---|---|---|---|---|
| S&P | Venus retrograde; Jupiter–Pluto 5/9 | 44 vs 31.0 (×1.42, p 0.016) | ×1.60 (p 0.002) | holds |
| Sensex | nothing | – | – | no clean test of its own factors |
| Sensex, with the S&P's two picks | Venus retrograde; Jupiter–Pluto 5/9 | 38 vs 25.4 (×1.50, p 0.011) | ×1.54 (p 0.013) | holds |
| Gold | Sun–Uranus opposition | 2 vs 2.9 (×0.68) | ×0.73 | does not hold |
| Silver | Sun in Aries | 22 vs 25.1 (×0.88) | ×0.85 | does not hold |

- **Each factor after 2013:**
  - S&P: Venus retrograde ×1.52 (p 0.04); Jupiter–Pluto 5/9 ×1.77 (p 0.002).
  - Sensex: Venus retrograde ×1.87 (p 0.007); Jupiter–Pluto 5/9 ×1.39 (p 0.08).
- **Caveats:**
  - The S&P result leans on 2025: April's sell-off came during Venus retrograde. Without 2025 it is ×1.25 (p 0.12); without any other single year it stays significant.
  - The Sensex cross-check survives dropping any one year (worst: without 2016, ×1.45, p 0.03).
  - Looser choices dilute the result to chance: q < 0.20 gives the S&P 3 factors at ×1.11; every lead with p < 0.05 gives 43 factors at ×0.99. The finding rests on these two factors.
  - The plain big-day rate on S&P factor days is 6.3% vs 5.1% on other days (p 0.22). The year-stratified count is the published method; the plain rate ignores which years were volatile.
- **Not clean (in sample only):**
  - S&P: Jupiter–Neptune 7th, Mercury–Saturn 2/12, Jupiter–Herschel 6/8.
  - Sensex: Mars–Saturn conjunction, Mars with Saturn, Venus in Pisces, Mars–Herschel 5/9.
  - The model's big-day chance, whose Sensex lift came through those factors.
- **Applied:**
  - The model's big-day chance is shown as untested for every market. This replaces "Sensex only" from the November review.
  - "Volatility factor" notes and Volatile labels say "passes a clean test" or "in sample only"; a Volatile label is grey unless its factor passed.
  - The 2027 deep-dive sections mark the S&P's Volatile days on 1–5 Feb 2027 (Mercury–Saturn 2/12) "in sample only".
  - No clean factor is active in December 2026. Next: Jupiter–Pluto 5/9 for the S&P on 28–31 Dec 2027; Venus retrograde in 2028.
  - The 2027 calendar's 2,211 rows are byte-identical.

**November 2026 review: pass / fail against the markets, and what changes (28 Nov 2026)** (`tools/november_review.py`, `november_review_2026-11_ET.json`, `tools/week_deep_dive.py nov`; 2026 calendar → "November review")

- **Method:**
  - Every call the calendar's layers made for 1–27 Nov (combined model fitted before 1 Nov) scored against the price files. A call **passes** when the market moved its way by 0.5% or more and **fails** when it moved the other way by 0.5% or more; smaller moves are too small to count.
  - "By chance" = what calls with the same up/down mix would score, from the up share of the same period (November; each Nov–Nov year on the long records). p-values are exact (Poisson-binomial); 5-session results on consecutive days use a 5× variance because they overlap.
  - Recount check: 33 of 33 layer counts equal `forward_daybyday.score`. Sensex 27 Nov uses the Yahoo quote close (83,339.26) because the daily bar had none.
- **November itself:** S&P −3.7% (7 up / 12 down sessions, 5 big days), Sensex +11.9% (14 / 4), gold −5.9%, silver −11.0% (8 big days each).

| Layer (that day) | S&P | Sensex | Gold | Silver |
|---|---|---|---|---|
| Table label | 4 ✓ 6 ✗ (40% vs 46% chance) | 8 ✓ 2 ✗ (80% vs 77%) | 5 ✓ 5 ✗ (50% vs 38%) | 4 ✓ 5 ✗ (44% vs 39%) |
| … Low labels | 2 ✓ 4 ✗ | 5 ✓ 1 ✗ | 4 ✓ 4 ✗ | – |
| Combined model, all layers | 4 ✓ 4 ✗ (only up calls) | 4 ✓ 1 ✗ | 1 ✓ 0 ✗ | no calls |
| Model v1.0 | – | – | 4 ✓ 9 ✗ (31% vs 35%) | – |
| Solar return generated day call | 7 ✓ 4 ✗ (64% vs 52%, p 0.55) | – | – | – |
| USA Tara bala | 2 ✓ 8 ✗ (20% vs 52%, p 0.06) | – | – | – |

  - All main layers together: **120 passed, 118 failed (50%), 118 too small; chance 50%.** By market: S&P 65/65 (50% vs 50%), Sensex 25/9 (74% vs 74%), gold 18/25 (42% vs 36%), silver 12/19 (39% vs 40%). Nothing passes p < 0.05.
  - The Sensex "worked" only because the calls were bullish and the Sensex rose; the same bullish calls failed on the falling S&P and metals.
- **Where it failed:**
  - **S&P labels came from one span rule.** Venus–Rahu 6/8 (Bullish, Low) labelled every day 5–22 Nov; over the span the S&P fell 10.1% and the Sensex rose 8.6%. Moon–Rahu 6/8 (4–7 Nov): S&P −2.5%, Sensex +5.3%. The table's records count each span once; as day-by-day calls these rules were never better than chance (Venus–Rahu S&P 56.0% vs 53.8%, p 0.27; Moon–Rahu 54.8% vs 54.6%, p 0.88; 2000–2026).
  - The model made only up calls on the S&P in a falling month, and almost no calls on gold and silver.
  - **Big days:** 23 across the four markets; the model flagged 3 (Sensex 2 of 2, gold 1 of 8, S&P 0 of 5, silver 0 of 8). Volatility-factor days held 2 of the S&P's 5 and both Sensex big days. Gold's watch windows caught 3 of 4 watch days (no long-run lift).
  - **Deep-dive leans** (nominal p < 0.05 on history to 31 Oct): 9 of 30 right (30% vs 39% by chance); silver 2 of 13.
- **November deep dive** (`deep_dive_2026-11-*_ET.json`, history to 31 Oct): 2,010 tests over 5 weeks, 0 pass BH, 41 nominal (about 100 expected). Checks 20/20; 10 of 10 independent recounts match (the recount takes the history end as an argument).
- **Long records (the tuning evidence):**
  - **Clean walk-forward labels, every day 2013–2026.** S&P/Sensex: rules picked on their 2000–2013 records only (both indices beat the base, p < 0.05 on one; 11 rules, 6 of them in today's table). Gold/silver: data-picked parts re-picked on 2000–2013.

| Market | Low | Moderate or High | All labels | Combined model (clean) |
|---|---|---|---|---|
| S&P | 46.8% vs 50.1% | 55.5% vs 53.9% (p 0.39) | 52.4% vs 52.5% | 50.7% vs 49.8% (p 0.58) |
| Sensex | 45.4% vs 50.2% (p 0.06) | 53.2% vs 53.3% | 50.5% vs 52.2% | 51.3% vs 51.6% (p 0.85) |
| Gold | 47.9% vs 49.6% | 54.9% vs 51.1% (p 0.17) | 50.0% vs 50.1% | 47.1% vs 49.8% |
| Silver | 53.9% vs 51.7% | 52.6% vs 52.2% | 53.3% vs 51.9% | 52.8% vs 50.6% |

  - With the table's own rules (chosen on all of 2000–2026) the S&P labels look good (53.5% vs 50.0%, p 0.0005; Moderate or High 53.9% vs 49.8%): that is the selection, not an edge.
  - The model's "kept layers" walk-forward (S&P 56.6% vs 52.1%, p 0.02) was a selection effect: those layers were chosen by how they scored on 2013–2026 itself. Chosen on 2000–2012 only, the S&P model scores 50.1% vs 51.6%.
  - Up calls look right more often only because markets rise more often (S&P up calls 57.3% vs 57.0% up share; down calls 43.5% vs 42.7%). Gold's down calls were worse than chance (38.0% vs 46.5%, p 0.01).
  - Model v1.0 (gold, 2000–2026): 53.8% vs 53.6% (p 0.87).
  - Each of the 10 S&P/Sensex table rules as a day call (2000–2026, in sample): 1 of 20 rule-and-market tests passes BH: Three Saturdays in Shukla Paksha on the Sensex (52.6% vs 44.7%, q 0.02).
  - **Big days**, walk-forward: the model's big-day flag works only for the Sensex (7.3% big on flagged days vs 3.1%, p < 0.0001); S&P 4.7% vs 5.3%, gold 3.9% vs 6.5%, silver never flags. The volatility factors alone: S&P 6.4% vs 4.2% (2013–2026, p 0.004) and 12.0% vs 8.9% (2000–2012); Sensex 7.3% vs 2.6% and 22.8% vs 13.2%. The factors were chosen on 2000–2026, so this is not a clean out-of-sample result.
  - Solar return day calls since 1928: Bullish 53.4% right vs 52.4% up days; Bearish 47.0% vs 47.6% down days: November's 7 of 11 was luck.
  - 24 Sep – 27 Nov: nothing passes p < 0.05 (S&P Moderate or High labels 9 of 13, Low 2 of 6).
- **Changes applied (both calendars unless noted):**
  - Low labels are shown grey, as a lean, not a day call.
  - The combined model's probabilities are no longer coloured as calls.
  - The big-day chance counts only for the Sensex; for the other markets it is shown as untested (2026 calendar). Superseded the same day by the clean big-day test (entry above): untested for every market.
  - Gold and silver big-move watch windows are marked "no proven lift" (2026 calendar).
  - "Read this first" and the track record now quote the clean walk-forward figures. The 2027 calendar's 2,211 rows are byte-identical.
- **Not changed:** no rule was added, removed or reversed; the published tables are unchanged.

**Deep dive, February 2027, week by week (27 Nov 2026)** (`tools/week_deep_dive.py feb`, `deep_dive_2027-02-*_ET.json`, `calendar_2027_NY_master.html` → "Deep dive: February 2027"; the page now has a month index)

- **Setup:**
  - Holiday added: 15 Feb (Presidents' Day) for US stocks and COMEX. Past Presidents' Days have no ^GSPC/GC=F/SI=F bar.
  - The BSE has no February holiday: Maha Shivaratri 2027 falls about 6–7 Mar, and Shivaji Jayanti (19 Feb) is a trading day in the past data.
- **New event kinds:**
  - Eclipses. The calendar marks a solar eclipse at its global first contact and a lunar eclipse at its penumbral first contact (`build_2027.py`), so the classes use the same instants. The first-pass check caught this: the maximum is 2–3 h later.
  - Venus overtaking Mercury in speed (signed speeds, as in `ephem.relative_speed_crossings`). 82 times in 26 years, once per Mercury synodic cycle; my first expected range was wrong.
- **Result:** 1,827 tests over 4 weeks, **0 pass** the Benjamini–Hochberg correction. 43 are nominal (about 91 expected by chance), and no class changes the chance of a big day. Nominal examples:
  - The solar eclipse start: S&P next session 22 up / 7 down.
  - Uranus stationing direct: Sensex 14 up / 2 down.
- **Double checks:** 16 of 16 pass, 8 of 8 independent recounts match, and Presidents' Day is verified in the day data.
- **What is left for February:**

| Market | Label | Basis and record |
|---|---|---|
| S&P | Volatile on 1–5 Feb | Mercury–Saturn 2/12 big-move factor |
| S&P and Sensex | **Bearish High on 8–19 Feb** | 2026 document: "Three Saturdays in Shukla Paksha" (S&P 56% vs 39%, p 0.002; Sensex 50% vs 39%) and "Shukla Shashthi on a Friday" (S&P 53% vs 41%, p 0.02; Sensex 53% vs 42%) |
| S&P and Sensex | Bullish Moderate on 22 Feb | Moon–Rahu 6/8 |
| S&P and Sensex | Bearish Moderate from 23 Feb | Mercury with Rahu again |
| Silver | Bullish (High to Low) | – |
| Gold | Bullish Low from 12 Feb | – |

- **Model and Solar return:**
  - The combined model has the S&P at 44–51% that day vs 54% normal for most of February (lowest 16 Feb).
  - Solar return: volatile (Mars square Uranus, exact 17 Feb) on 9–23 Feb, then Bullish (month reading "Supported") from 24 Feb.
- **February's main sky events:**
  - Solar eclipse 6 Feb.
  - Uranus direct 8 Feb.
  - Mercury retrograde 9 Feb.
  - Sun with Rahu 9 Feb.
  - Sun opposite Jupiter 10 Feb.
  - Sun into Aquarius 12 Feb.
  - Mars square Uranus 17 Feb.
  - Sun opposite Mars 19 Feb.
  - Penumbral lunar eclipse 20 Feb.
  - Mercury rises 23 Feb.

**Deep dive, January 2027, week by week (27 Nov 2026)** (`tools/week_deep_dive.py jan`, `deep_dive_2027-01-*_ET.json`, shown in `calendar_2027_NY_master.html` → "Deep dive: January 2027")

- **How it was built:**
  - The January day data comes from `forward_daybyday.build`, the same layers as the December days: the rules active with their records, the published table labels, the combined model, Solar return calls and the month reading.
  - Added on top: Paap Kartari spans (B116, B117), the gold–Jupiter note, gold turn-watch markers, and the new-source items (`new_sources_leftover.calendar_layer` now takes a date range).
  - January 2027 holidays were added to `forward_daybyday.CLOSED`. US stocks and COMEX are closed on 1 Jan (New Year's Day) and 18 Jan (MLK Day); past MLK and New Year days have no GC=F/SI=F bar. The BSE is closed on 26 Jan (Republic Day); its 2027 list is not out yet.
  - The 2027 page is re-rendered from its JSON by `build_pdf_calendar.py --html-only`, using `tools/deep_dive_render.py`. Its 2,211 existing rows are byte-identical.
- **New event kinds handled:**
  - The Sun at perihelion (2 Jan).
  - Mercury rising from combustion (17 Jan, kalamsha method).
  - The "neighbour change" kind: these are the starts and ends of Mercury's Paap Kartari windows, already covered by the B116 record.
- **Result:** 2,087 tests over 5 weeks, **0 pass** the Benjamini–Hochberg correction. 44 are nominal (about 104 expected by chance), and no class changes the chance of a big day.
- **Double checks:** 20 of 20 pass, 8 of 8 independent recounts match, and the holidays are verified in the day data.
- **What is left for January:**

| Market | Label | Basis and record |
|---|---|---|
| S&P and Sensex | **Bearish all month** (High on 11–18, 22 and 26–27 Jan) | Venus opposite Uranus (S&P 58% vs 37%, p 0.03; Sensex 46% vs 38%), plus from 9 Jan Mercury with Rahu in Capricorn (S&P 47% vs 35%; Sensex 57% vs 40%, p 0.03) |
| Silver | Bullish High or Moderate | Jupiter retrograde |
| Gold | Bullish Low | U2, at chance |

- **Model, Solar return and notes:**
  - The combined model is below normal for the S&P on most January sessions (47–52% vs 54%).
  - Solar return: "no stated indication" months, so no day calls.
  - B116 Mercury Paap Kartari runs 1–15 Jan and on 25 Jan (Sensex 48% vs 41%, p 0.027).
  - Jupiter enters Cancer on 24 Jan. The gold–Jupiter pattern (Jupiter–Saturn trine, Jupiter with Ketu) returns on 25 Jan.
  - Mars stations retrograde on 10 Jan.

**Cleanup of unused files (27 Nov 2026)**

- **Removed 19 files nobody reads any more:**
  - the 13 `.ics` calendar files of the removed reports (gold, silver, S&P and Sensex big-move watch; gold BS41 model; fast triggers; outlooks);
  - the past day-report JSONs for 23–26 Nov;
  - two partial planetary-change files duplicated by `sky_changes_2026-11-01_to_2026-11-23_ET.json` and `sky_changes_2026-11-24_to_2026-12-31_ET.json`. The 2026 document check gives the same result without them.
- **Kept:** every JSON the tables, model or calendar read, the 2027 calendar's `.ics` files, and all project records (`.md`).
- **Going forward:** `.gitignore` keeps these kinds of files out, and `reports/` now holds only the two calendars, the 2027 `.ics` and the README.

**Deep dive, week by week to 31 Dec 2026 (27 Nov 2026)** (`tools/week_deep_dive.py`, `deep_dive_2026-12-*_ET.json`, calendar "Deep dive")

- **Scope:** five weeks, 1–7, 8–14, 15–21, 22–28 and 29–31 Dec. Every sky event was tested; new event kinds were added:
  - planet-planet exact aspects, which the calendar stores under a different kind;
  - stations: Saturn direct 10 Dec; Neptune direct and Jupiter retrograde 12 Dec;
  - combustion by the project's kalamsha method: Mercury, IST day 14 Dec;
  - the Moon's perigee and apogee;
  - the yoga spelt "Variyana".
- **Result:** **2,083 tests, 0 pass** the Benjamini–Hochberg correction within their week. 36 are nominal (about 104 expected by chance), and no class changes the chance of a big day. The sky events of December carry no measurable direction.
- **Double checks:** 20 of 20 pass.
  - Every event time was re-derived from the ephemeris.
  - Occurrence counts were checked against the expected frequencies. My first ranges were wrong for yogas (374 in 26 years: one every 25.4 days) and Bhadra (2,579: 8 per lunar month); the counts were right.
  - One result per week was recounted from raw prices with separate code.
  - Every sky event was confirmed as classified.
  - Five sample nominal results were recomputed independently, and all match.
- **What is left for December (labels and model):**

| Market | Label | Basis and record |
|---|---|---|
| S&P and Sensex | Bullish Moderate on 2–4 Dec and 23–29 Dec | Moon–Rahu 6/8 (61% vs 59% and 58%) |
| Silver | Bullish High from 14 Dec | Jupiter retrograde from 12 Dec, retrograde Mercury or Jupiter. Walk-forward 55% vs 52%, p 0.40 |
| Gold | Bullish Low from 2 Dec | At chance |

- **Model and Solar return:** the combined model leans up for the S&P on most December sessions (56–60% vs 54%). Solar return points to volatility (Mars square Uranus) until about 12 Dec.

**Deep dive, 1–7 Dec 2026 (27 Nov 2026)** (`tools/week_deep_dive.py`, `deep_dive_2026-12-01_to_2026-12-07_ET.json`, shown in the 2026 calendar under "Deep dive" and in each day)

- **Events tested:** every sky event of the week, 59 event classes:
  - 26 exact aspects, including the Moon's;
  - Mercury–Rahu square, Mercury–Jupiter square, Mars–Uranus square (4 Dec 14:30 ET) and Mercury–Neptune trine;
  - sign and nakshatra entries: Mercury into Scorpio (2 Dec), the Sun into Jyeshtha (2 Dec), Rahu into Capricorn and Ketu into Cancer (5 Dec), Venus into Swati (5 Dec);
  - tithis, yogas, Bhadra and the last quarter (1 Dec).
- **Method:** each class was scored on every occurrence since 2000 on the S&P, Sensex, gold and silver, over the next session and 5 sessions, two-sided, with big days, Benjamini–Hochberg across 460 tests.
- **Result:** **0 pass**. 3 are nominal (about 23 expected by chance):
  - Moon enters Anuradha: S&P next session 42% up vs 54% (p 0.001, q 0.64). It falls on Mon 7 Dec 05:18 ET.
  - Moon enters Scorpio: S&P next session 46% vs 55%.
  - Yoga Shobhana: gold next session 46% vs 54%.
  - No event class changes the chance of a big day.
- **Labels and model for the week:**
  - S&P and Sensex Bullish Moderate on 2–4 Dec, from one rule (Moon–Rahu 6/8: S&P 61% vs 59%, Sensex 61% vs 58%).
  - Gold Bullish Low from 2 Dec (Mercury with the Sun, at chance in the walk-forward test).
  - The combined model has the S&P up 56–60% that day on 1–4 Dec (normal 54%).
  - Solar return: Mars square Uranus, so volatility all week.
- **How to read it:** a mild bullish lean for stocks early in the week, with nothing in the sky events themselves that has a measurable edge.

**Gold Bearish Low on Fri 27 Nov 2026: why it was wrong (27 Nov 2026)**

- **What happened:** gold settled at 3,668.5 on 27 Nov against 3,535.8 on 25 Nov, +3.75% (there was no settlement on Thanksgiving). Silver rose +9.0%.
- **Since the label began:**

| Day | Gold move | Bearish label |
|---|---|---|
| 23 Nov | +3.9% | wrong |
| 24 Nov | −2.5% | right |
| 25 Nov | −0.7% | right |
| 27 Nov | +3.75% | wrong |
| 20 → 27 Nov | +4.4% | wrong |

- **Cause:** the "Bearish Low" label for 23 Nov – 1 Dec had a single input: a hand-added phase (Sun in Anuradha, a Saturn nakshatra, with Mars aspecting the Sun) from the 22 Nov deep analysis.
  - That rests on the user note U3 (Sun in a Saturn or Rahu nakshatra = fall), which is at chance: 60 of 134 = 45% vs 43% since 2000, right in 10 of 26 years.
  - The "Bearish Low" label itself has no edge in the walk-forward test (44% right vs 44% base), and gold rose on average after it (+0.31%).
  - It had stayed in the table despite our own notes that its rules were at chance.
- **What the other layers said:**
  - The combined model put gold at 54.2% up for 27 Nov (base 52.7%), so it already leaned the other way.
  - Model v1.0 was neutral.
  - The big-move watch (Sun opposite Uranus, exact 25 Nov; full Moon, 24 Nov) was right that big days would come: +3.9%, −2.5% and +3.75%.
- **Fix:** the phase is removed from `tools/gold_signal_table.py`. Gold now shows "No signal" for 23 Nov – 1 Dec. The combined model and the 2026 calendar were rebuilt, and the calendar checks pass.
- **Next label:** from 2 Dec, Bullish Low (Mercury with the Sun, user note U2). That label is also at chance in the walk-forward test (54% vs 55%), so treat it as weak.
- **Lesson:** a daily label with no tested edge should not be shown as a direction. The model's probability and the big-move watch carry the information.

**HTML cleanup (27 Nov 2026)**

- **What was asked:** the user asked to keep only the now-to-year-end calendar and the 2027 calendar.
- **Removed:** 140 generated HTML pages from git:
  - the reports and their `build/pdfref/` sources, including the trackers, day reports, tests and reviews;
  - `PROJECT_KNOWLEDGE.html`;
  - the `Reference_materials/extracted/` pages;
  - `build/reference_*.html`.
- **Kept:**
  - `calendar_2026-11-24_to_2026-12-31_ET.html` and `calendar_2027_NY_master.html` (in `build/pdfref/` and `reports/`);
  - `build/calendar_2027.html` (tests read it);
  - the user's own HTML sources (Kindle chapters, `data/source_2026.html`, `slv-trade-plan.html`);
  - every MD, JSON and data file.
- **Going forward:**
  - `.gitignore` keeps any other generated page out of git.
  - `publish_reports.py` publishes only the two calendars and the .ics files.
  - `refresh_all.py` no longer renders the Markdown documents to HTML.
  - Any removed page can be rebuilt by running its tool, or restored from git history.

**Leftover new-source rules and calendar layer (27 Nov 2026)** (`new_sources_leftover_ET.html`, `tools/new_sources_leftover.py`)

- **Tested:**
  - B5 (Venus phases).
  - B7 (planetary war).
  - B9 (Kosha and Sammoha meetings).
  - B10 (BS 47 combinations).
  - B11 (eclipses).
  - B13 (the Sun with benefics or malefics).
  - B6 over 1928–2026.
  - T4 and T6 (ruler of the year, using the Tajika five-dignity strength implemented from Hayanaratna 2.5).
  - T10 (substance strength at the Aries ingress).
- **Result:** none holds after correction. Nominal only:
  - Eclipse in Libra or Sagittarius: gold down 11 of 15, p 0.02, q 0.22.
  - Eclipse in the lunar month Chaitra: gold down 6 of 7 and silver 8 of 8, from 9 eclipses, too few to correct. None falls before 2028.
- **Not testable:**
  - The Sun's strength at the Aries ingress, which is constant.
  - Saturn's nakshatras (5–9 windows each).
  - Horary rules N7 and N8.
- **Calendar:** the master calendar has a "New sources" section and a per-day line with every new-source item active (13 in 24 Nov – 31 Dec), each with its test result; none feeds the signals. It also shows:
  - Lord of the year 2026–27: Mercury (US) or Jupiter (India), watch list only.
  - NYSE ruler of the year: the Moon, strength 12.4, in house 1.
  - The NYSE monthly-chart readings.

**New sources backtest (27 Nov 2026)** (`new_sources_test_ET.html`, `tools/new_sources_test.py`)

- **Scope:** the user approved the suggested order. 73 daily and monthly results and 40 annual results were scored with the §6 method and Benjamini–Hochberg correction. **None passes, so nothing is added to the rule set or the calendar.**
- **BS 42.6 with an eclipse (B12):** worse, not better. Gold rose by mid-December in 6 of 14 eclipse years vs 22 of 39 other years (1972–2025). The 2026 eclipse is not a reason to expect a gain in mid-December to mid-January.
- **At chance:**
  - The Moon passing north or south of Mercury, Jupiter or Venus (B1).
  - Mercury's reappearance as volatility (B2).
  - The Mercury and Mars nakshatra rules (B3, B4).
  - The lord of the day and of the month (B8).
  - The Tajika monthly-chart rules on the NYSE (T7–T9; best: trade saham 57% vs 53%, q 0.24).
- **Watch list (annual, not significant after correction):**
  - Lord of the year: years ruled by the Moon, Mercury, Jupiter or Venus were up 76% vs 64% on the S&P 1929–2026 (p 0.047, right in both halves). With the weekday taken at Indian sunrise it is p 0.10.
  - Ascendant of the world in the 8th or 12th from the NYSE ascendant (N5): 41% of those years were down vs 22% (p 0.01), but they still averaged +6.7%.
- **Not testable or not tested:**
  - Mars never passed south of Rohini in 2000–2026.
  - The Saturn nakshatra rules have only 2–3 windows each since 2000.
  - T4 needs the Tajika fivefold strength.

**New sources review (27 Nov 2026)** (`Reference_materials/extracted/NEW_SOURCES_REVIEW_2026-11.md`)

- **Files:** Tajika Nilakanthi (300 pages, OCR'd in Sanskrit+Hindi), Hayanaratna (1,044 pages, Gansten's English) and Brihat Samhita (Iyer 1884, 496 pages). All pages were scanned and the matching passages read. Nothing is implemented yet; the user picks the rules to move.
- **World-level rules (new):**
  - Nilakanthi, Prashna Tantra, Prakirna 36–43 (pp.298–299): the Aries-ingress chart and the lunation-chart lords give the year's tone and dear or cheap grain (N1–N3).
  - The Aries-ingress ascendant counted from the natal ascendant (N4, also in Hayanaratna p.135).
  - The "ascendant of the world" in the 8th or 12th from a chart or town is a bad year (N5, Hayanaratna p.137).
- **Tajika annual and monthly chart rules (T1–T11):**
  - The return is sidereal (supports Model B).
  - Muntha, ruler of the year, sahams (wealth, trade, business), and the 2nd and 11th houses.
  - Monthly-chart navamsha rules for wealth and business (Hayanaratna 8.4).
  - These would apply to the NYSE annual and monthly charts.
- **Brihat Samhita chapters not covered before (B1–B11):**
  - The Moon passing north or south of Mercury, Jupiter and Venus: treasuries full or suffering (Ch.18).
  - Mercury's reappearance as price disruption (7.1).
  - Mars and Saturn in stated nakshatras.
  - The lord of the year, month or day (Ch.19).
  - Planetary war (Ch.17) and planetary meetings (Ch.20).
  - Ch.47 combinations (Saturn–Rahu: commodities scarce; Mars and Saturn retrograde in Cancer, Leo or Pisces).
  - Eclipse rules (eclipse in Chaitra: gold dealers suffer).
- **Correction found (B12):** both translations make 42.6 (store gold and silver with the Sun in Leo, sell in the 5th month) conditional on portents such as an eclipse; BS4 was tested without that condition. 2026 qualifies (lunar eclipse 28 Aug, Sun in sidereal Leo), so the sell window is 16 Dec 2026 – 14 Jan 2027. This is the first suggested retest.
- **Conflicts recorded:**
  - Gold's planet: the Sun (BS 16.4) or Mercury (Hayanaratna, Nilakanthi 72).
  - Silver's planet: Venus (BS 16.27, Hayanaratna) or the Moon.
  - Grain price with the Sun in Sagittarius, Capricorn or Aquarius: Nilakanthi and BS 40.14 disagree.

**26 Nov 2026: what we said and what happened** (Thanksgiving; only the Sensex traded)

| Market | What we said | What happened |
|---|---|---|
| Sensex | No signal (model 53.2% up vs 53.3% normal); calendar row "Mrigsira on Thursday: Bearish" | +0.46% (83,938 → 84,329). Up, but FLAT by the 0.5% rule. The bearish row was wrong in sign. |
| Gold | Bearish Low | No COMEX settlement. Electronic trading was +1.66% at 07:00 ET. Not scored; the 27 Nov settlement covers both days. |
| Silver | No signal | No settlement. Electronic trading was +4.29% at 07:00 ET. Not scored. |
| S&P 500 | (closed) | — |

- **Gold Bearish Low:** wrong again on the electronic price, as on 25 Nov (+1.57%).
- **Solar return and Global Predictions:** nothing to score, because the US was closed. Fri 27 Nov (early close) is Solar return's Bullish day and the last day of the Global Predictions window.

**Day report for Thu 26 Nov 2026** (`day_report_2026-11-26_ET.html`; made the evening before, ET)

- **Markets:** Thanksgiving. The S&P, gold and silver (COMEX) are closed. Only the BSE Sensex trades (09:15–15:30 IST = 22:45 Wed – 05:00 Thu ET).
- **Signals:**
  - Gold: Bearish Low (Sun in Anuradha, Mars aspects the Sun). No session to score.
  - Sensex, S&P and silver: no signal.
- **Combined model, Sensex:**

| Measure | Model | Normal |
|---|---|---|
| Up that day | 53.2% | 53.3% |
| Up over 5 sessions | 57.9% | 56.6% |
| Big day | 9.2% | 10.4% |

  - Supported rules for the Sensex: 6 bullish, 3 bearish. No call (under 2 points from the normal rate).
- **Active rules:** 140 catalogue rules, 14 of them with a supported record.
- **Calendar rows:**
  - Sensex: "Mrigsira on Thursday: Bearish" (the Moon is in Mrigashira for the whole Sensex session). Record 37% down vs 42% normal (p 0.84): at chance, leans the wrong way.
  - S&P (closed): "Chaturthi, Krishna paksha: Bearish" (43% vs 41%, p 0.32) and "Mrigsira on Thursday: Bearish" (47% vs 42%, p 0.19). Both are at chance.
- **Changes during the day (ET):**
  - 02:45: Tritiya begins.
  - 07:17: the Moon enters Ardra. Ardra is a Rahu nakshatra, and the 2026 document's "Rahu/Ketu nakshatra on Thursday: Positive" tests at chance.
  - 13:00–23:19: Bhadra. It starts after the Sensex close.
  - 23:19: Chaturthi begins.
  - Moon aspects: Jupiter sextile 00:30, Mars sextile 06:10, Neptune square 08:40, Saturn square 18:50.
  - 17:14: yoga Sadhya → Shubha.
- **Also on the day:**
  - Jupiter in Paap Kartari continues (Ketu | Mars).
  - Mars–Jupiter–Ketu lead active.
  - Model v1.0 gold: Neutral / mixed.
- **Solar return:** no day call, because the US is closed. Jupiter–Venus is at 59.3° (0.7° from exact), so the sextile is already within 1°. It is exact on about 28 Nov at 09:00 ET. The generated call for Fri 27 Nov is Bullish (Jupiter sextile Venus), which matches Solar return's Friday recovery call. From 30 Nov the call turns Volatile (Mars square Uranus).
- **Follow-up:** the Sensex actual move is scheduled for 26 Nov at 07:00 ET.

**25 Nov 2026: what we said and what happened** (closes)

| Market | What we said | What happened |
|---|---|---|
| Gold | Bearish Low; big-move watch on the Sun–Uranus opposition | +1.57%. Bearish call wrong; not a big day |
| Silver | No signal | +2.23% |
| S&P 500 | No signal (model 56% up) | −0.25% (Nasdaq −0.62%). FLAT by the 0.5% rule |
| Sensex | No signal | +1.82% |

- **Solar return:** its day call ("down") was right in sign but within the flat band. Its week of 23–27 Nov now stands at 2 of 3.
- **Global Predictions:** 24–25 Nov were −0.50% and −0.25%. Still no big day or sharp reversal; the window ends 27 Nov.

**Day report for Wed 25 Nov 2026** (`day_report_2026-11-25_ET.html`; made the evening before, ET)

- **Signals:**
  - Gold: Bearish Low (Sun in Anuradha, Mars aspects the Sun). Gold big-move watch on the Sun–Uranus opposition (exact 17:41 ET, after the close).
  - S&P, Sensex and silver: no signal.
- **Combined model, chance of a rise that day:**

| Market | Model | Normal |
|---|---|---|
| S&P | 56% | 54% |
| Sensex | 53% | 53% |
| Gold | 53% | 53% |
| Silver | 52% | 53% |

  - Big-day chance: S&P 3%, gold 11%.
- **Active rules:** 146 catalogue rules, 21 of them with a supported record.
- **S&P calendar row:** "Kshay Tithi, Krishna paksha: Bullish". Record 62% vs 59% (p 0.25), so at chance.
- **Also on the day:**
  - Moon perigee (16:01 ET).
  - Mercury enters Vishakha.
  - Jupiter in Paap Kartari continues (Ketu | Mars).
  - Mars–Jupiter–Ketu lead active.
- **Solar return:** its day call is "down". Jupiter sextile Venus is within 2° but not yet within 1°, so the generated call follows the month reading, bearish.
- **Global Predictions:** 24–27 Nov volatility window. History for Sun opposite Uranus: 23 sharp reversals vs 17 expected (p 0.10).
- **Follow-up:** actual moves scheduled for 25 Nov after the close.

**24 Nov 2026: what we said and what happened** (`day_report_2026-11-24_ET.html`, closes; the BSE was shut for Guru Nanak Jayanti)

| Market | What we said | What happened |
|---|---|---|
| Gold | Bearish Low; big-move watch on (full Moon exact) | −2.64%, a big day. Both right |
| Silver | No signal | −5.65%, a big day by silver's 3.5% threshold. Not called |
| S&P 500 | No signal (combined model 58% up) | −0.50% (Nasdaq −1.48%). Model leaning wrong, by a hair |
| Sensex | — | Closed |

- **Solar return:** its day call ("down") was right, and so was our generated Solar return call ("bearish"). Its week of 23–27 Nov now stands at 1 of 2.
- **Global Predictions:** −0.50% after +4.73% is not a sharp reversal by our 1% definition. Its 24–27 Nov window is open; 11% of the 23 Nov rally has been given back.

**Global Predictions** (outside forecast, a WhatsApp forecaster, shared 24 Nov 2026; `global_predictions_ET.html` and the 2026 calendar). Western-style aspects, so the calls are tracked and scored but not added as rules. News in the messages is ignored.

- **The calls:**
  - 24–27 Nov: volatility and sharp reversals. Full Moon conjunct Uranus, challenged by Mars; Sun opposite Uranus.
  - 30 Nov – 5 Dec: Venus–Mercury optimism, then instability from the approaching Mars–Uranus square.
  - Overall: a rally followed by equally sharp selling.
- **Astronomy check:**

| Claim | Check |
|---|---|
| Full Moon conjunct Uranus | Right: Full Moon 24 Nov 09:54 ET, Moon–Uranus 1.4° |
| Challenged by Mars | Right: Mars 2.9° from a square to the Moon |
| Sun opposite Uranus | Right: exact 25 Nov 17:41 ET |
| Mars–Uranus square | Right: exact 4 Dec 14:28 ET |
| Venus–Mercury, 30 Nov – 5 Dec | Wrong: no aspect, the two are 24–28° apart |

- **The same configurations, 1928–2026:**
  - **Full Moon near Uranus:**
    - Sharp reversals (a 1%+ session after a 1%+ session the other way) ran at 14 against 6.5 expected (p 0.007).
    - All of the excess is in 1977–2026 (11 vs 3.5). 1928–1976 had 3 vs 3.1.
    - Big days were normal.
    - A lead, not a rule.
  - **Sun opposite Uranus:** reversals 23 vs 17 (p 0.10); big days normal.
  - **Mars square Uranus:** no effect.
  - **Venus conjunct Mercury:** more big days (109 vs 86, p 0.01) and no bullish tilt, though it does not occur in the window.
- **Scoring:**
  - A volatility window is right if it has a big day or a sharp reversal.
  - In the last 250 sessions, 15% of 3-session windows had one, so such calls are often right by default.
  - **24–27 Nov: wrong** (scored 28 Nov by the scheduled check). Tue 24 −0.50%, Wed 25 −0.25%, Fri 27 +1.60%: no big day and no 1%+ reversal. Such a call is right by default about 15% of the time, so the miss is not unusual either way.
    - The big move came the session before the window: Mon 23 Nov, +4.73%.
    - Even with Monday included, Monday–Tuesday is not a sharp reversal by our definition: the −0.50% fall is under 1%.
  - Scheduled: score 30 Nov – 5 Dec and the overall scenario on 5 Dec. The rally of 23 Nov has been 18% given back so far.

**The 2026 document's December table, checked** (user request 24 Nov 2026; in the 2026 calendar's "Check against the 2026 document" section and on each December day)

- **Rows:** 30 printed rows (pp.292–293, IST). 26 carry computable times, and 24 agree with our ephemeris within 2 minutes.
- **Misprints, according to the document's own tables:**
  - The Saturn vedha change is printed at 11 Dec 20:54, but the document's Saturn table gives 05:02, Saturn's station (we compute 05:01, by the tropical speed, as the document does).
  - The November table's "Mercury and Venus both retrograde 24 Oct – 11 Dec" contradicts its own station tables (Mercury direct 13 Nov, Venus 14 Nov).
- **Printed only within Indian market hours:** Bhadra on 13, 20 and 26 Dec and the Moon–Mercury D9 windows outside 09:15–15:30 IST are omitted.
- **Mercury "alone" in Mula:** the Sun is also in Mula from 15 Dec. Tested without the "alone" condition.
- **Bhadra tone:** our implementation of the document's sec-142 rule matches its 2026 Bhadra table on 99 of 99 rows.
- **Day-level coverage (monthly fixture):** 26 of 30 rows are reproduced. The rule layer still blocks the two Saturn vedha rows, the Rahu vedh row and Vargottam Mars.
- **Stated directions, 2000–2026** (newly tested here, or quoted from the calendar backtest):
  - Only negative Bhadra holds, on the Sensex: 47% vs 42%, p 0.039, both halves. That is 1 of about 18 tests, so a chance pass is expected.
  - Everything else is at chance or the wrong way:
    - Ekadashi on Friday: 37% vs 40% (S&P).
    - Shukla Pratipada vriddhi.
    - Shani–Chandra dwidwadash.
    - Shatabhisha on Tuesday.
    - Vyatipata in Panchak.
    - Shukla Trayodashi on Tuesday.
    - Kshay Purnima.
    - Positive Bhadra.
    - Moon–Mercury D9.
    - Rahu/Ketu nakshatra on Thursday.
    - Apogee and perigee.
    - Mercury in Mula: 23% vs 39% (S&P), the wrong way.
    - Vargottam Mars.
    - Mars ahead of Jupiter.
- **This December:** the only nominal pass is the negative Bhadra on 29 Dec (13:25 IST – 00:55), a bearish lean for the Sensex.
- **Row by row against our regeneration (3 Dec 2026; `tools/doc_dec2026_compare.py`):** 30 printed rows.
  - 28 are the same: within 2 minutes, or the same date.
  - 2 differ: the Saturn vedha misprint.
  - 0 are missing.
  - Our rows the table does not print: 3 Bhadras outside Indian market hours, and 9 Moon–Mercury D9 windows outside market hours.
  - The calendar now lists every document row on every December day it runs, including rows starting before December (Rahu's vedha, Saturn vedha of Purva Shada, Jupiter in Magha, Mars ahead of Jupiter). Our unprinted rows appear in the day cards, and every document row appears in Key dates.
- **In the 2026 calendar (2 Dec 2026):** all eight December Bhadras are listed in the Panchang section (`#bhadra`), with ET and IST times, both parts of the tone rule, the market hours each touches, the session its record is scored from, and the record. This includes the three the document omits (13, 20, 26 Dec). Each also appears in its day card and in the dated items.
  - 3 positive: 3, 7 and 20 Dec.
  - 4 neutral: 13, 16, 23 and 26 Dec.
  - 1 negative: 29 Dec, 02:55–14:25 ET.

**Mercury Paap Kartari in January 2027, S&P and Sensex** (`kartari_jan2027_ET.html`; merged into the 2026 calendar as its "January 2027" section; user request 24 Nov 2026)

- **S&P 500** (ET; New Year's Day 1 Jan and MLK Day 18 Jan are closed):

| Window | Hemmed by | Mercury | Sessions |
|---|---|---|---|
| 1 Jan 12:07 – 15 Jan 21:48 | Sun / Pluto | Sagittarius, combust, aspected by Jupiter | 10 sessions, 4–15 Jan, from the 31 Dec close |
| 25 Jan 03:01 – 22:51 | Sun / Rahu | Aspected by Jupiter | The 25 Jan session |

| Past windows (a bearish call is right when the S&P fell) | Windows | Right | Normal |
|---|---|---|---|
| All | 236 | 41% | 39% (p 0.28) |
| Like 1–15 Jan | 70 | 36% | 40% |
| Like 1–15 Jan, 7+ days | 28 | 43% | 38% (p 0.40) |
| Like 25 Jan | 32 | 42% | 41% |

  - **Verdict:** no edge on the S&P.
  - Our S&P table is bearish all January for its own reasons: Venus–Uranus opposition; Mercury–Rahu conjunction; the Mercury–Saturn 2/12 big-move factor from 27 Jan.
- **Sensex:** see below.

**Mercury Paap Kartari and the Sensex, January 2027**

- **Windows (IST):**
  - 1 Jan 22:37 – 16 Jan 08:18: Sun | Pluto. Mercury is in Sagittarius, combust, and aspected by Jupiter. It covers 10 Sensex sessions, 4–15 Jan, from the 1 Jan close.
  - 25 Jan 13:31 – 26 Jan 09:21: Sun | Rahu. Mercury is in Capricorn, not combust, and aspected by Jupiter. The 25 Jan session is the only one; 26 Jan is Republic Day and the BSE is closed.
- **What the record says** (236 Sensex windows since 2000; a bearish call is right when the Sensex fell more than 0.5% over the scored horizon):

| Group | Windows | Right | Normal | p |
|---|---|---|---|---|
| All | 236 | 48% | 41% | 0.027 |
| Sun is one of the malefics | 197 | 50% | 41% | 0.008 |
| No benefic aspect | 115 | 50% | 40% | 0.03 |
| A benefic aspects Mercury | 121 | 46% | 41% | 0.21 |
| Past windows like 1–15 Jan (Sun in the pair, combust, benefic aspect) | 70 | 42% | 41% | — |
| The same, 7+ days long | 28 | 43% | 38% | 0.37 |
| Past windows like 25 Jan | 32 | 63% | 43% | 0.019 |

  - **Benefic aspect:** it removes most of the edge, as B116 itself says ("very volatile and both side movement"). The data does not show extra volatility: big days per window are no higher.
  - **The 1–15 Jan window:** no reliable bearish tilt.
  - **The 25 Jan match:** picked after the fact from about 13 groups. Its average and median moves point in opposite directions. Not reliable.
  - **Separately:** our Sensex table is bearish all January (Venus–Uranus opposition; Mercury–Rahu conjunction, High on 11–18 and 26–27 Jan).

**The calendar, 24 Nov – 31 Dec 2026** (`calendar_2026-11-24_to_2026-12-31_ET.html`, user request 24 Nov 2026: one complete, verified page that replaces the earlier forward pages)

- **Holidays:**
  - BSE closed 24 Nov for Guru Nanak Jayanti (confirmed: no trades on 24 Nov IST; exchange holiday lists).
  - NYSE closed 26 Nov and 25 Dec, with early closes 27 Nov and 24 Dec.
  - COMEX has no settlement on 26 Nov or 25 Dec.
- **Verification:** 11 automatic checks, all passed:
  - days and holidays;
  - probability ranges;
  - labels equal the published tables;
  - no duplicate sky events;
  - positions recomputed within 1 arc-minute;
  - Solar return month starts at tropical 27°18';
  - a daily call for every session;
  - every rule shown with its record;
  - naming;
  - no dashas.
- **Why the Sensex scored higher than the S&P:**
  - The market table uses only rules that held on both indices, so its labels were identical on both: 16 of 16 sessions on 1–23 Nov, and 40 of 40 labelled days in the last 60 days.
  - The labels leaned bullish, and the two markets moved opposite ways: Sensex +10.2% and S&P −6.1% over 60 days; up 12 of 15 days and 6 of 16 days on 1–23 Nov.
  - Over 2013–2026 the S&P is no worse: 55% against 54% over 5 sessions.
  - The Sensex session ends before New York opens, and labels use astrology only, so there is no look-ahead.

**Solar return, generated by us** (`solar_return_generated_ET.html`, user request 24 Nov 2026)

- **Monthly charts:** our reconstruction reproduces both monthly charts Solar return shared.
  - 20 Oct gives "Bearish": debilitated Saturn and Mars–Ketu in the 8th.
  - 19 Nov gives "Weak, moderated": Venus in the 10th.
- **Daily calls:**
  - **The rule:** bearish aspects first (Sun square Mars, Mars–Ketu). Jupiter sextile Venus within 1° is bullish. Mars square Uranus alone is volatile. Any other day takes the month's reading.
  - **Fit:** it matches 8 of the 9 days Solar return called (16–27 Nov). Only Fri 20 Nov differs: Solar return said up.
  - **Caveat:** the ordering and the 1° orb were chosen to fit those 9 days.
- **Upcoming generated months:**
  - 19 Dec 2026 – 17 Jan 2027 (Libra rising) and 17 Jan – 16 Feb 2027: no stated indication.
  - 16 Feb – 18 May 2027: "Supported", with Jupiter or Venus in the 10th. This differs from Solar return's own view of a bottom in Mar–May, so Solar return reads more than it has shared with us (for example the Mars–Ketu transits and retrograde Mars).
  - Aug, Oct and Nov 2027: "Pressure", with malefics in the 8th.
- **Upcoming daily calls:**
  - Bearish 24–25 Nov.
  - Bullish 27 Nov (Jupiter–Venus exact).
  - Volatile 30 Nov – 11 Dec (Mars square Uranus).
  - Bearish 14–18 Dec (month reading).
  - No call from 21 Dec.
- **What the method is worth, 1928–2026:**
  - **Generated monthly readings, 1,186 months:** bearish-leaning months rose 63.3% of the time and supportive ones 57.0%, against 60.5% for all months. They do not call the month.
  - **The calibrated daily rule:**

| Call | Days | Right, same day | Right, next 5 sessions | Market base rate |
|---|---|---|---|---|
| Bearish | 9,485 | 47.0% | 42.9% | down 47.6% / 43.8% |
| Bullish | 2,429 | 53.4% | 56.8% | up 52.4% / 56.2% |

  - **Verdict:** at chance. We can reproduce what Solar return says, but the reproduced method has had no edge over 98 years.

**Decision, 24 Nov 2026: dashas parked.** The user ended the dasha work after these results; work continues with the Solar return method.
- The dasha reports (`dasha_transits_ET.html`, `dasha_combinations_ET.html`) stay as reference.
- The combined model no longer uses the USA/NYSE dasha layers. Gochara, Chandra bala, Tara bala and the Solar return Jupiter sextile Venus remain.
- The day-by-day pages no longer show or score dashas (`USE_DASHA = False`).
- On 1–23 Nov, all methods pooled without dashas: 53% right the same day (163/307), 48% over 5 sessions (112/235).

**Dasha combinations read classically** (user request, 24 Nov 2026: "Antardasha → Pratyantar → Sookshma → Prana compared with the charts"; `dasha_combinations_ET.html`)

- **Natal charts (sidereal, whole sign):**
  - **USA:** Scorpio rising. Sun, Venus, Mars and Jupiter are in the 8th (Gemini); Mercury and Rahu in the 9th; Saturn in the 11th; Moon in the 4th.
  - **NYSE:** Cancer rising. Sun and Mercury are in the 11th; Venus and Saturn in the 10th; Mars in the 2nd; Jupiter in the 4th; Moon and Ketu in the 9th.
- **Method:** BPHS dasha principles. Each lord scores +1 or −1 on nine factors, and the factors and thresholds were fixed in advance.
- **S&P test, 1928–2026:** 132 tests (2 charts × 4 levels × each factor, plus the combination and the daily chain).
  - **None holds:** none points the classical way, passes q < 0.10 and agrees in both halves.
  - **Direction is a coin toss:** 66 of 132 point the classical way.
  - **The strongest results (|t| ≈ 2.5) point against the classical reading.** For example, USA Prana lords ruling dusthanas ran −3.9% a year against +7.8%, but in neither half was it significant.
- **On 1–23 Nov:** the classical chain called "helps" through most of the fall.
  - USA chain right 50% of days the same day, 30% over 5 sessions.
  - NYSE chain right 43% / 17%.
- **Coming:**
  - USA: Saturn Pratyantar scores +3, "helps", which is the opposite of the −11% so far. Venus Sookshma −1 (to 9 Dec); Sun 0; Moon +2 (17–29 Dec).
  - NYSE: Mercury Sookshma −2, "hurts" (14 Nov – 2 Dec; S&P −8.6% so far); Ketu −1; Venus +6, "helps" (9–30 Dec).
  - Shown as illustrations: the test gives them no weight.

**Model v1.0 (Ch.41 + Shadbala + Ashtakavarga), 6,572 trading days:**
- The correlation of the scarcity index with the next 5 days is −0.002.
- The model leans bullish on 67% of days by construction.
- Use it as classical context, not as a timing tool.

**Nakshatra and pada study (18 Dec 2026)** (`tools/nakshatra_pada_study.py`, `nakshatra_pada_study_ET.json`, `tests/test_nakshatra_pada_study.py`; hourly bars kept in `build/pdfref/backtest/*_hourly.csv`)
- **Why:** the user asked, after a zig-zag week, for a deep look at nakshatra and pada changes ("we should fail and correct again"). Hypotheses were fixed in the tool's docstring before results were seen.
- **Iteration 1 (106 tests, one BH family):** no test passes (lowest p 0.027, lowest q 0.9997).
  - States per COMEX session, 2000–2026: Moon nakshatra, Moon pada, Moon navamsa sign, pada number, Sun nakshatra and Sun pada (season). No category split repeats: in-sample winners (for example Moon in Hasta 1, 67% up) do not carry from 2000–2013 to 2013–2026 (split-half rho −0.51 to +0.60, every permutation p ≥ 0.14).
  - Change moments: Moon nakshatra changes (568 in hourly bars) and Moon pada changes (2,255), against the same hour of the week, show no reversal, direction, volatility or swing-point effect. The same holds on daily data for Sun nakshatra changes (702), Sun pada changes (2,771), and Mercury, Venus and Mars nakshatra changes (865, 734, 399).
  - A majority pada of a 23-hour session is a weak measure (a pada lasts about 6 hours). The hourly event tests are the fair test for padas.
- **Iteration 2 (refinements chosen on the first half, scored once on the second):** every pick failed out of sample.
  - Gandanta crossings, the lord of the nakshatra entered, changes inside pit hours, nakshatra nature classes, and vargottama padas.
  - Example: silver "entering a soft nakshatra" reversed 26.5% vs 49.5% in training (p 0.007), then 42.9% vs 48.9% on test (p 0.47).
- **Iteration 3:**
  - **Tara bala of the Moon from each gold karaka.** Taras from the Sun's nakshatra held in 2000–2013 on both metals: gold good 55.0% vs bad 51.3% up (p 0.024). They faded in 2013–2026: gold 52.9% vs 51.7% (p 0.27, q 0.40). Mars and Jupiter taras were at chance throughout.
  - **5-minute bars (last 60 days):** at chance, except one uncorrected lead: silver fell in the 60 minutes after Moon pada changes (up 35.9% of 153 vs 45.3%, p 0.017).
- **This week's zig-zag:** the tara from the Sun gives 3 of 5 sessions. Nothing studied explains it.
- **A bug was found and fixed during the study:** a 46-sample session majority could tie and pick the earlier value. Sampling now uses 69 samples, so ties cannot occur; the verdicts did not change.
- **Forward checks** were written down before later data existed (in the output's `forward_checks`): the silver 5-minute lead, around mid-February 2027, and the tara-from-Sun lead, on 2027 sessions. Neither is a rule.
- **Silver on its own (user, 18 Dec 2026: "check the same nakshatra pattern for silver separately"; `silver_focus` in the output).** Silver-specific checks V1–V5 were taken from the TA rulership tables (silver: Moon, Jupiter, Cancer) for research only, not as rules, and were fixed before the run. All are at chance; the lowest test-half q is 0.29.
  - V1 Moon in its own nakshatras (Rohini, Hasta, Shravana): silver up 49.7% vs 54.3% in 2000–2013, then 54.3% vs 51.6% in 2013–2026. The sign flips.
  - V2 Moon in Cancer: 53.5% vs 54.4%, then 48.4% vs 51.6%. Below base, the opposite of the idea.
  - V3 Moon in Jupiter's nakshatras: 55.6% vs 54.3%, then 51.1% vs 51.6%.
  - V4 Moon's tara from Jupiter's nakshatra: good 52.6% vs bad 50.4% in 2013–2026 (p 0.13).
  - V5 hourly, Moon entering its own or Jupiter's nakshatras (about 60 entries): silver at chance at 1–6 hours. Gold showed two uncorrected blips (p 0.03 and 0.045) among 16 hourly tests.
  - **Silver's 27-nakshatra table by half:** 14 of 27 stay on the same side, which is chance. Six are at least 3 points from base, on the same side, in both halves: Uttara Bhadrapada (+9.1, +4.9) and Chitra (+4.5, +4.7) above; Pushya, Jyeshtha, Mrigashira and Hasta below.
    - A binomial null expects 3.5 such nakshatras (p 0.13), so this is not significant. Gold has 2 (p 0.89).
    - Hasta (a Moon nakshatra) and Pushya (Cancer) fall on the down side, against the rulership idea.
    - The six are registered as a third forward check, to judge in Dec 2028 (about 55 such sessions a year).

**One-week aspect scan and its 26-year test (18 Dec 2026)** (`tools/week_aspect_scan.py`, `tools/aspect_shortlist_26y.py`, `week_aspects_2026-12-14_to_18_ET.json`, `aspect_shortlist_26y_ET.json`)
- **Why:** the user asked for every aspect checked on the week of 14–18 Dec 2026 (gold and silver both down, up, down, up, down), to narrow candidates before a long run.
- **The week:** none of 92 features (every aspect angle from 0 to 180° in 30°/45° steps, graha drishti, yuti) matches the week; other up/down patterns of the week are matched by 5.6 on average. Six grouped counts of exact aspects separate the days, against 4.6 for the other patterns (chance).
- **26 years (6,500 sessions per metal, Nov 2000 – 11 Dec 2026; the selection week excluded):** the six counts and tithi parity were tested with thresholds fixed from the week. Nothing passes; every BH q is 0.97.
  - The week's best splitters point the wrong way over 26 years. Three or more Moon minor aspects (30°/150°) in a session: gold up 51.3% vs base 53.2%, silver 50.7% vs 53.2%. Three or more minor aspects of any planet: gold 51.7% vs 53.2%, silver 51.8% vs 53.1%.
  - Moon aspects to Uranus, Neptune or Pluto: at base. Soft aspects: gold +0.9 points (p 0.15). Tithi parity: −0.3 and +0.6 points.
- **Post hoc, not a finding:** sessions with exactly two Moon minor aspects rose 55.6% (gold) and 56.7% (silver) against about 53%, above base in both halves on both metals (p 0.005–0.23). It was noticed among 78 count-level cells, and 1 and 3 both sit below base, so there is no dose-response. It is registered as a forward check only.

**Deep rule review, all rules with exact times (19 Dec 2026)** (`tools/deep_rule_review.py`, `deep_rule_review_ET.json`; week files from `tools/deep_rule_week.py`, `week_events_<monday>_ET.json`; `tests/test_deep_rule_review.py`)
- **Why and choices (user, 19 Dec 2026):** "a fresh deep analysis of all our rules and the one we recently did for Nakshatras and zodiac signs … combine all the rules and exact time of those", and the same check on next week's calendar.
  - Choices: main pool = sourced rules plus research features, with outside ideas in their own table; outcome = 5-session move only; combining = single-rule screen, then a walk-forward vote; venue = COMEX, times in ET.
- **Method (fixed in the tool's docstring before the run):**
  - Every event is timed to the second (hourly grid with interpolation; matches earlier checked times to within 2 s).
  - Entry is the last close before the event; outcome is the 5-session move (FLAT under 0.5%), against the same Nov–Nov year's base. Events of one type must be 5 sessions apart. Events entering 20 Nov 2000 – 20 Nov 2026.
  - Sourced rules come from the 26-year backtests, split by tone. Research features have no stated direction: two-sided test, direction taken from 2000–2013 and checked on 2013–2026.
  - Pools per metal: sourced 59 (gold) / 53 (silver) types; research 656; outside 323.
- **Result: nothing passes on either metal.**
  - Gold: 37 sourced and 525 research types tested (lowest q 0.69); 25 have p < 0.05 where 28 are expected by chance.
  - Silver: 28 sourced and 549 research types tested (lowest q 0.41); 30 have p < 0.05 where 29 are expected.
  - Outside ideas: no pass. Gold has 10 below p 0.05 of 222 (11 expected); silver 15 (11 expected).
  - No rule replicates on 2013–2026 after correction.
- **Walk-forward vote** (rules picked only from earlier years, test years Nov 2013 – Nov 2026): at chance on both metals.
  - Gold right 53.5% of 389 calls vs 52.2% chance (p 0.30); z-weighted 54.5% vs 52.0% (p 0.16).
  - Silver right 53.4% of 470 vs 51.4% (p 0.19).
  - Year to year it swings from 37% to 69%.
- **Strongest records, none significant after correction** (most are once-a-year events with about 20–30 cases):
  - Saturn's 10th-house drishti on the Sun beginning: gold 85.7% vs 56.7%, silver 81.5% vs 53.1%.
  - Saturn's 3rd-house drishti on Mercury beginning: gold 82.8% vs 58.7%, silver 80.0% vs 55.2%.
  - Mercury entering Mula/Sagittarius: silver 83.3% vs 54.1% (p 0.001, q 0.41).
  - Sun entering Mula pada 4: gold 85.7% vs 55.9%.
  - Moon in Shravana: silver up over 5 sessions 61–63% vs 54% (about 300 cases, both halves positive, q 0.41–0.52). Shravana is a Moon nakshatra, but the daily test of Moon nakshatras (V1) flipped sign.
- **Next week (21–24 Dec 2026, Christmas closed, 24 Dec early close 13:45 ET per pandas_market_calendars):** 112 research and outside events plus 8 sourced events beginning, frozen in `week_events_2026-12-21_ET.json`.
  - None has a passing record.
  - Shown in the 2026 calendar (19 Dec 2026, user request): a *Deep review* section (`#deep`) with the summary and every timed event, a *Timed events* line in each day card, a row in *Every method and claim tested*, and the notable events in *Every dated item*. `tools/refresh_all.py` reruns the review before the calendar; week files stay frozen.
  - Second-pass times (astropy builtin): Moon events within 50 s. Slow pairs differ by minutes up to 86 min (Saturn–Rahu), which comes from the builtin ephemeris's accuracy; Swiss bisection repeats pass 1 to 2 s.

## 8. Open items

- **External forecasts are tracked in `tools/author_forecasts.py`**: the Oct 2026 – Oct 2027 path is still open (the weeks of 16 and 23 Nov and the solar months to 18 Nov and 18 Dec are scored).

- Brihat Samhita 41.12 has a translation ambiguity: Sastri reads "fetch good price and have great demand", another translation reads moderate prices and easy availability. Kept visible; V is not a stand-alone signal.
- A rule for a stellium on the Sun (the January 2026 gap) has no source yet.
- **Outside repos to implement next** (user, 13 Dec 2026: "keep the recommendations, will implement next"). Found by a GitHub search on 13 Dec; none has shown an astrology edge.
  - Accuracy cross-check: **northtara/jyotishganit** (MIT; panchang, Shadbala, dashas, D1–D60, NASA JPL DE421) as an independent reference for our tithi, Bhadra, yoga and Shadbala numbers. Alternatives: **chethandvg/vedic-astrology-toolkit** (AGPL: run as a separate checker, do not copy code; P.V.R. Narasimha Rao's book, Shadbala, Ashtakavarga, 170 yogas, Tajika, JPL-checked) and **jyotisham/jyotisha** (MIT, panchang and festivals).
  - New rules to test (as outside forecasts): **sonimaharshi1999/JyotishTrader** (Hora, Rahu Kaal, Muhurta rules; hora and Rahu Kaal tested on 18 Dec 2026 on 13,745 GC=F hourly bars, Jul 2024 – Dec 2026, New York and Mumbai: at chance, BUY horas up 50.9–51.3% vs 51.3%, Rahu Kaal volatility 0.98–1.06× the same clock hour; `build/pdfref/gold_daytrade_check_2026-12-18_ET.json`; Muhurta scores not tested) and **rajmohan-mfos/Astro-app** (KP rules, Gann aspect calendar, Vikas and Saptarsh rules on Nifty and COMEX gold/silver; its own result: no edge, 0 of 31 rules survive Bonferroni).
  - Trading: Astro-app's price-only volatility model (recent high-low ranges, no astrology; about 60% right on wider/narrower sessions out of sample) is the one component anyone found to work.
  - Not used: financial-astrology-research/* (Western, out of scope), VedAstro.Python (needs their online API), ludmila-abd/astrology-vs-alpha (a teaching notebook). quant-trading-math was added on 12 Dec and removed on 13 Dec at the user's request.
- **Score the frozen week file `week_events_2026-12-21_ET.json`** after the close of Mon 4 Jan 2027 (its last exit): each event's 5-session move, recorded only, since no event had a passing record.
- **Forward checks from the nakshatra and pada study** (`tools/nakshatra_pada_study.py`, `forward_checks`): silver after Moon pada changes on 5-minute bars (about mid-February 2027, once 150 new changes have accumulated), the Moon's tara from the Sun on 2027 sessions, silver's six same-side nakshatras (judge in Dec 2028), and sessions with exactly two Moon minor aspects (`tools/aspect_shortlist_26y.py`, about 23% of sessions; judge on sessions from 14 Dec 2026, in Dec 2028). Score each only on data after 18 Dec 2026.
- 26-year backtests are done (`*_backtest_2000-11-20_to_2026-11-20_ET.*`). The astronomy layers for 2000–2024 are git-ignored and rebuilt on demand, which takes about 10 s per year.

## 9. Rebuild

    python tools/refresh_all.py --prices      # fresh prices, then every report, backtest, model, tracker and test
    python tools/refresh_all.py               # same, using the prices already in the repo

Then add an entry to `build/pdfref/analysis_log.json` for any new analysis, and re-run `python tools/gold_tracker.py` and `python tools/gold_tracker.py --metal silver`.
