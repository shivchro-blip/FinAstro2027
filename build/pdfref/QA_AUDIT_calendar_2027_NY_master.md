# QA audit: `calendar_2027_NY_master.html` and `.ics`, and their pipeline

Audit date: 29 Nov 2026.

**Subject:**

- The published 2027 page and its calendar export: `reports/calendar_2027_NY_master.html` and `reports/calendar_2027_NY_master.ics`.
- Their data:
  - the 2,211 events in `build/pdfref/calendar_2027_NY_master.json`;
  - 59 weekly deep dives `deep_dive_2027-*_ET.json`;
  - 12 outlooks and 12 frozen-call files;
  - `deep_dive_bigday_check_ET.json`, `kartari_test_ET.json` and `kartari_jan2027_ET.json`.
- The code: `build_pdf_calendar.py`, `deep_dive_render.py`, `week_deep_dive.py`, `month_outlook.py`, `deep_dive_bigday_check.py`, `kartari_test.py`, `kartari_jan2027.py` and `forward_daybyday.py`, plus `finastro/` (pdfref engine, ephemeris) and the yearly astronomy files.

Regression tests: `tests/test_audit_calendar_2027.py` (22 tests). Run everything with `python -m pytest -q tests/` (92 tests).

## Verdict

**Ready for production, with conditions.**

- **Defects:** one High defect was found and fixed: Paap Kartari windows were being dropped, which changed records and gradings.
- **Open issues:** no Critical or High issue remains open.
- **Fully recomputed:**
  - every statistic stored in the 59 deep dives;
  - every time-zone conversion in the event data and the deep dives, across both 2027 clock changes;
  - every window boundary of the planet-pair rules;
  - a 600-row sample of the printed positions;
  - every grading in the 12 outlooks;
  - every frozen month's session count.
- **Recomputation results:** the event times, conversions, statistics, gradings and frozen session counts reproduce exactly or within ephemeris precision. The only problems are listed below.
- **Conditions:** R-1 to R-5, not applied because they change outputs other parts depend on, or wait on outside data.
- **Scope:** as for the 2026 audit, this covers software and data quality, not whether the calls predict markets. The project's own out-of-sample reviews say they do not beat chance.

## Method (beyond the 2026 audit)

1. **Inventory and baseline:**
   - Mapped the build: the event table and `.ics` come from the master JSON (`build_pdf_calendar.main`); the deep-dive sections from `deep_dive_render.all_months`.
   - Ran the test suite and static analysis (pyflakes, plus ruff bug and security rules incl. B023).
2. **Event data, all 2,211 events:**
   - Checked that NY, IST and UTC strings agree with each other.
   - Checked that each EST/EDT label is right for its date, across 14 Mar and 7 Nov 2027.
   - Matched `date_ET` against the NY date.
   - Classified every date-time format.
3. **Independent astronomy** (Swiss Ephemeris, sidereal Lahiri, mean node):
   - Every boundary of the 868 planet-pair window boundaries must fall on a sign change of one of the two planets (±1 min).
   - 1,677 printed "At start / At end" positions from 600 random rows, compared with the ephemeris.
   - 1,205 grid-based exact aspects in the deep dives.
   - The 17 Paap Kartari boundaries from Dec 2026 to Jan 2028, against planets passing and sign changes.
4. **Statistics recomputation, all 59 weeks:**
   - Test counts, up shares, BH q-values, and the nominal and significant lists for 24,260 direction tests.
   - Binomial p, BH q and the passing list for 12,148 big-day tests.
   - The big-day follow-up's 2,032 distinct tests and global q.
5. **Gradings:** all 272 outlook items re-derived from their evidence rules, and each month's headline checked.
6. **Frozen calls:**
   - Session counts against the official NYSE 2027 holidays and the fixed-date BSE holidays.
   - How the scorer treats a frozen session that has no price bar.
7. **`.ics`, RFC 5545 basics:**
   - CRLF line endings, 75-octet folding, required properties, UID uniqueness, DTEND after DTSTART.
   - Value escaping, timed versus all-day events, and categories.
8. **Browser** (Chromium, 1280/390 px, light and dark): errors, overflow, hidden cells, DOM size, and all three filters exercised (source, market, text) with their row counts.
9. **Security:** traced every HTML and `.ics` interpolation of PDF-derived text to its escaping. No external resources.
10. **Fix verification:**
    - Each fix has a regression test.
    - Rebuilt pages are compared with the previous builds, and every difference is explained (see "Change footprint").

## Findings

| ID | Sev. | Area | Finding | Evidence (reproducible) | Root cause | Fix | Status / test |
|---|---|---|---|---|---|---|---|
| K-1 | **High** | Data integrity: Paap Kartari windows (`kartari_test.spans_all`) | The windows of B116 (Mercury) and B117 (Jupiter) were incomplete. **Missing: B117 1 Feb – 1 Mar 2027 and 3–11 Aug 2027; B116 15–25 Jan, 28 Apr – 11 May and 27 May – 23 Jun 2027, plus pieces in January 2028.** The 2000–2026 history behind the records lost 72 of 308 Mercury windows (835 days) and 10 of 52 Jupiter windows. | The B117 window "16 Nov 2026 → 31 Jan 2027 13:30" ends exactly where `astronomy_2026.json` ends (18:30 UTC). Computed from `astronomy_2027.json` alone, it runs to 1 Mar 2027 06:04. Of 17 boundaries, 16 coincide with planets passing or a sign change; the 17th is this file edge. | Windows were computed one yearly file at a time and merged with `abs(gap) < 120 s` or `a > previous end`. The files overlap by two months, so the next file's copy of a window (starting earlier) was neither merged nor appended. A window starting exactly where a different pair's ended failed `a > previous end`. | `merge_spans()`: all files sorted together; same-pair windows that overlap or touch are joined; a window inside another is dropped; touching windows with different pairs are kept. No overlapping windows remain (four definitions checked). Re-ran `kartari_test.py` and `kartari_jan2027.py`; refreshed the day notes in every deep dive (`week_deep_dive.py --notes-only`, new); re-ran the outlooks and rebuilt both pages. | Fixed: `test_merge_keeps_continuations_and_pair_changes`, `test_published_kartari_windows_include_the_missing_ones`, `test_kartari_windows_never_overlap`, `test_day_notes_follow_the_corrected_windows` |
| I-1 | Medium | `.ics`: event IDs | 11 pairs of events shared a UID: the same rule fires twice at one moment with different content, such as the Hindu-year cabinet's roles at one Sun ingress. Calendar apps merge events that share a UID, so **11 events were lost on import**. | UID = sha1(rule ids + start + end), which is identical for both events. | The ID ignores the rest of the event. | `unique_uids()`: the stored UID, and for a repeat a deterministic `-2`, `-3` suffix, so every other ID stays stable. | Fixed: `test_ics_uids_are_unique_and_every_event_is_there`, `test_ny_to_utc_and_unique_uids` |
| I-2 | Medium | `.ics`: times | All **601 existing-calendar rows were written as all-day events**, losing their times. Windows lost their ends, so a several-day window showed as one day. The 18 Indian-civil-day windows were dated a day early. | 702 all-day events against 101 legitimate ones (90 day events plus 11 civil-date events). | These rows carry NY strings (`2027-01-24 15:01 EST`) but no `start_UTC`, and the writer read only `start_UTC`. | `ny_to_utc()` converts the NY strings. Those rows are now timed (2,110 timed, 101 all-day). | Fixed: `test_ics_keeps_the_times_of_existing_calendar_rows` |
| I-3 | Low | `.ics`: categories | The commas between categories were escaped, so 582 events had one merged category such as `general\,gold`. | The CATEGORIES lines. | Escaping applied to the joined list. | Each value is escaped on its own and the values are joined with plain commas. The 2 remaining escaped commas sit inside one category name, which is correct. | Fixed: `test_ics_categories_are_separate_values` |
| I-4 | Low | Page and `.ics`: scan edges | 12 rows (18 boundaries) showed the scan's edges as event boundaries: "2026-05-31 20:00 EDT → …" and "… → 2028-06-29 20:00 EDT". The data flags them `began_before_scan` / `continues_after_scan`, but the page did not show the flag. | 11 starts and 7 ends. | The flags were ignored by the renderers. | The page shows "before …" and "after …"; the `.ics` description says the true start is earlier or the true end later. | Fixed: `test_main_table_marks_windows_clipped_by_the_scan`, `test_ics_marks_windows_clipped_by_the_scan` |
| D-1 | Medium | Deep-dive day tables: times | 1,347 "exact degree aspect" times (44% of the 3,083 day events) come from the 10-minute grid. They are late by 0.0–10.0 minutes (mean 5.0, all 1,205 computable ones recomputed) and were not marked. **4 were listed on the wrong day**, their true moment being before midnight: Sun–Moon trine 17 Jan 23:57:35 EST (listed 18 Jan), Moon–Venus sextile 9 Mar 23:52:50, Moon–Mercury sextile 10 Mar 23:50:58, Moon–Mercury opposition 17 Sep 23:57:00 EDT. | Recomputation (see Method). No week boundary is crossed, so no week's statistics change. | Same root cause as the 2026 audit's F-06 (`sky_changes.computed_events` stamps the later grid point). | Marked "≈", with a note on every day that has them. Root fix: R-1. | Fixed (display): `test_event_when_marks_grid_times_and_civil_dates`, `test_page_marks_every_grid_event` |
| D-2 | Low | Deep-dive day tables: civil dates | The 19 combustion and rising events are dated by the Indian civil day, but were shown as "13:30 EST / 00:00 IST" (IST midnight) and listed on the NY day before. The main table shows the same events as "(IST civil date)". | 19 of 19 at 13:30 EST or 14:30 EDT. | Civil dates were rendered like instants. | Shown as "18 Jan (IST civil date)". | Fixed: same test |
| O-1 | Low | Headlines and year table | Once a month has several windows of one rule, the market repeats: May read "Mercury in Paap Kartari (B116) (Sensex and Sensex and Sensex)". This appeared after K-1 added May's windows. | The May headline. | Markets collected per item, not per topic. | Duplicate market names removed, in `month_outlook.headline` and `deep_dive_render.year_table`. | Fixed: `test_outlook_levels_follow_their_evidence` |
| O-2 | Low | Outlook wording | After K-1, B117 on the S&P reads "direction supported (51% vs 37%)" but is graded "no support", without saying why. | The February and August outlooks. | The grading rule (only a source's stated case counts) was not stated in the item. | The item now says B117 prints no direction (bearish is inferred from B116), so its record is not graded as support. | Fixed |
| A-1 | Low | Accessibility | The source and market filters had no accessible name. | Browser: labelled = [true, false, false]. | No label. | `aria-label` on all three controls. | Fixed: `test_filter_controls_are_labelled` (browser: [true, true, true]) |
| C-1 | Info | Code hygiene | Dead variables `tone` and `verdicts` in `build_pdf_calendar.py` (removed). Unused variables remain in `finastro/ephem.py` and `finastro/pdfref/detect.py`. The B023 warnings (`finastro/ephem.py`, `kartari_test.py`) are false positives: each lambda is called inside its own loop iteration. | pyflakes, ruff. | n/a | Removed the dead code in the audited file. | Partly |
| P-1 | Info | Performance | The page is 6.34 MB (event rows 3.81 MB, deep-dive sections 2.53 MB) with 128,970 DOM nodes. It loads in about 0.9–1.1 s locally, a filter takes 17–34 ms, and a re-render about 1 s. | Browser and profile. | Every day's tables are in the page from the start. | See R-2. | Open (recommendation) |
| X-1 | Info | Phone layout | Below 700 px the event table hides its market and source columns (4,422 cells) by design. The filters still work. | Browser. | Design. | n/a | n/a |
| X-2 | Info | Frozen Sensex sessions | Sensex sessions include BSE lunar-calendar holidays, which are not assumed until BSE publishes its 2027 list. The scorer only counts days that have a price bar (`november_review.actual_moves`), so such a day is skipped, not miscounted. Cross-check of the 2026 audit's F-03: the November review already supplies the missing 27 Nov 2026 Sensex close from a Yahoo quote (83,339.26). | Code. | Design. | R-4. | n/a |

### What K-1 changed (records, windows, gradings)

| Record (2000–2026) | Before | After |
|---|---|---|
| B116 windows | 236 | 308 |
| B116, Sensex, bearish | 94/197 (48% vs 41%), p 0.027 | 131/264 (50% vs 41%), **p 0.0019** |
| B116, Sensex, no benefic aspect (the graded case) | 50% vs 40%, p 0.032 (115 windows) | 53% vs 40%, **p 0.003** (159) |
| B116, S&P, bearish | 41% vs 39%, p 0.28 | 41% vs 39%, p 0.22 (not supported) |
| B117 windows | 42 | 52 |
| B117, S&P, bearish | 19/40 (48% vs 37%), p 0.12 | 25/49 (51% vs 37%), **p 0.034**; not graded, as B117 prints no direction (O-2) |
| B117, Sensex, bearish | 48% vs 42%, p 0.28 | 50% vs 43%, p 0.19 |

**Calls with some support that changed:**
- **Gained:** January, April and June gain "Mercury in Paap Kartari (B116) (Sensex)", from the restored windows 15–25 Jan, 28 Apr – 11 May and 27 May – 23 Jun, all without a benefic aspect.
- **Lost:** none.
- **Frozen calls:** none changed, because they do not store Kartari notes.
- **Shown but not graded:** February now shows Jupiter's window to 1 Mar, and August shows 3–11 Aug. B117 is never graded as support.

## Verified correct (evidence)

- **Event data:**
  - 2,211 of 2,211 events: the NY, IST and UTC times agree, and every EST/EDT label is right across 14 Mar and 7 Nov 2027.
  - The 18 `date_ET` mismatches are the Indian-civil-day windows, which are correct as NY time windows.
  - No event lies wholly outside 2027.
- **Astronomy:**
  - 868 of 868 planet-pair window boundaries fall on a sign change of either planet (±1 min).
  - 1,677 printed positions match within 0.0138°.
  - 16 of 17 Kartari boundaries are explained by planets passing or a sign change; the 17th was the K-1 file edge.
- **Deep dives:**
  - 3,083 day events: ET, IST, EST/EDT and the day assignment are all consistent with UTC. The grid timing is separate (D-1).
  - 59 weeks, 0 discrepancies: 24,260 direction q-values and lists, and 12,148 big-day p- and q-values.
  - The big-day follow-up reproduces: 2,032 distinct tests and its global q-values.
- **Gradings:** 272 of 272 outlook items follow their evidence rules, and every headline matches its gradings.
- **Frozen calls:** 12 of 12 months' session counts match the NYSE 2027 holidays (1 Jan, 18 Jan, 15 Feb, 26 Mar, 31 May, 18 Jun, 5 Jul, 6 Sep, 25 Nov, 24 Dec) and the fixed-date BSE holidays (26 Jan, 26 Mar, 14 Apr).
- **`.ics`:** CRLF only, lines ≤ 75 octets, UID, DTSTAMP and DTSTART in every event, DTEND after DTSTART, and timed events in UTC (`Z`) with `X-WR-TIMEZONE` set.
- **HTML:** 75 unique ids, 71 internal links resolve, no external resources, one inline script.
- **Browser:** no errors, no overflow, and dark mode works. The filters give: PDF 1,610; existing 601; gold 211; silver 203; sugar 88; general 1,406; "mercury" 757; reset 2,211.
- **Security:** all PDF-derived text is escaped, with `html.escape` in the HTML and `_ics_text` in the `.ics`.
- **Reproducibility:** before the fixes, a re-render equalled the published page byte for byte.

## Recommendations not applied

- **R-1:** interpolate the grid times in `sky_changes.computed_events`.
  - This fixes D-1 at its source, including the 4 wrong-day listings.
  - It changes the day events of every deep dive and the 2026 page, so do it with a full refresh.
- **R-2:** render each deep-dive day's tables only when the day is opened, or move each month to its own file. This would cut most of the page's 128,970 nodes.
- **R-3:** rename the master JSON's `date_ET` field: for the 18 civil-day rows it holds the IST civil date.
- **R-4:** when BSE publishes its 2027 holidays, add them to `forward_daybyday.CLOSED` and re-freeze the months that have not begun.
- **R-5:** earlier documents quote the old B116/B117 records (p 0.027/0.03 and p 0.12). Read them alongside the corrected table above.

## Change footprint

- **2027 page:**
  - **Event table:** only the 12 clipped rows changed, and only by "before"/"after". The new table checksum is `a329c1c2df9204486ad904358c202b13`, pinned by a test.
  - **Deep-dive sections:** "≈" marks with notes; civil dates; the corrected Kartari notes; the outlooks' B116/B117 items and gradings (January, April, June); the year table.
  - **Filters:** labelled.
- **2027 `.ics`:** rewritten from the same JSON. 2,211 events, unique IDs, existing rows timed, categories separate, clipped windows noted.
- **2026 page:** only the Kartari records it quotes changed: B117 25/49, previously 19/40.
- **Data files:**
  - `kartari_test_ET.json` and `kartari_jan2027_ET.json`;
  - the day notes in 13 months of deep dives and day caches;
  - the 12 outlooks;
  - the frozen calls: timestamps only, content unchanged.
