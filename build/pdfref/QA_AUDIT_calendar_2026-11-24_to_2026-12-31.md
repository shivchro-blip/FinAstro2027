# QA audit: `calendar_2026-11-24_to_2026-12-31_ET.html` and its pipeline

Audit date: 28 Nov 2026.

**Subject:**

- The published page `reports/calendar_2026-11-24_to_2026-12-31_ET.html` and its JSON (`build/pdfref/calendar_2026-11-24_to_2026-12-31_ET.json`).
- The code that builds them: `tools/calendar_2026.py`, `forward_daybyday.py`, `sky_changes.py`, `month_outlook.py`, `deep_dive_render.py`, `publish_reports.py`, `fetch_prices.py` and `refresh_all.py`.
- Their inputs: the price files, 30+ JSON layers and `config/conventions.yaml`.
- The test suite.

Regression tests: `tests/test_audit_calendar_2026.py` (24 tests) and `tests/test_script_harnesses.py`. Run them with `python -m pytest -q tests/`.

## Verdict

**Ready for production, with conditions.**

- **Open issues:** after the fixes below, no Critical or High issue is open.
- **The page is correct and reproducible:**
  - It reproduces exactly from its inputs, and every check on it passes (31 of 31).
  - Its astronomy matches an independent ephemeris.
  - Its holidays match the exchanges' actual trading days.
  - It shows no browser errors on desktop or phone, in light or dark mode.
  - The full suite passes: 70 tests, including the 450 checks of the two script harnesses.
- **Conditions:** four recommendations are not applied, because each would change outputs other parts depend on: R-1 to R-4 below.
- **Scope:** this verdict is about software and data quality. Whether the calls predict markets is a separate question, answered in the project's own reviews: out of sample they do not beat chance.

## Method

1. **Baseline:**
   - Ran the whole test suite and the page's 31 built-in checks.
   - Ran static analysis: pyflakes, plus ruff rules for bugs and security (E9, F63, F7, F82, B006, B008, B904, S301/S307/S506/S602/S605/S608/S113/S501, BLE001, E722).
2. **Output validation:**
   - Parsed the HTML for ids, internal and cross-page links, external resources and scripts.
   - Validated the JSON: days, markets, probabilities and checks.
   - Recomputed every ET→IST pair and every weekday.
   - Loaded the page in Chromium (Playwright) at 1280 px and 390 px, light and dark. Captured console errors, horizontal overflow, hidden cells, DOM size, the theme toggle and URL-fragment handling.
3. **Data validation:**
   - Every price file checked for duplicates, ordering, weekends, missing values, non-positive closes, extreme moves and gaps.
   - Overlapping files cross-checked against each other.
   - Holidays checked against the bars actually present in the price files.
   - The page's 2026 holidays checked against the exchanges' published lists.
   - The configuration and the analysis log checked.
4. **Independent recomputation:**
   - Every planetary sign change on the page was recomputed with Swiss Ephemeris (sidereal Lahiri).
   - The 138 exact aspects between computable bodies were recomputed the same way.
   - The 801 rule start and end times were matched against exact astronomy events.
5. **Logic and edge cases:**
   - The freeze boundary and date-range input.
   - The year boundary, holiday detail, the naming scan and the publish selection.
   - Each suspect case was reproduced in temporary folders, without touching the real files.
6. **Security:**
   - Every HTML interpolation was traced back to its source, to confirm outside text is escaped.
   - Unsafe calls, secrets and network handling were checked.
7. **Performance and reproducibility:**
   - Profiled the build (cProfile).
   - Rebuilt the page and diffed it against the previous build.
8. **Fix verification:**
   - Each fix has a regression test.
   - The rebuilt page differs from the previous build only by the intended changes.
   - The 2027 page is byte-identical after the change to its renderer.

## Findings

Severity: Critical (wrong or unsafe output in normal use) › High (silent data corruption possible) › Medium (wrong or misleading output in a realistic case, or a QA blind spot) › Low (edge case, or a misleading message) › Info.

| ID | Sev. | Area | Finding | Evidence (reproducible) | Root cause | Fix | Status / test |
|---|---|---|---|---|---|---|---|
| F-01 | High | Data integrity: `fetch_prices.py` | A download that returns a truncated history (later start, fewer rows) silently overwrites the 26–98-year price files. Every backtest reads these files. | `write()` overwrites unconditionally and non-atomically. The download is not compared with the file on disk. | No validation between download and write. | `write()` refuses a download that starts more than 10 days later or has more than 5 fewer rows (`FORCE=1` overrides). It writes atomically through a temporary file and refuses an empty download. | Fixed: `test_fetch_write_refuses_to_shorten_a_history` |
| F-02 | Medium | Data integrity: `fetch_prices.py` | A run during a session stores the intraday price as that day's close (documented as a known limitation). Every scorer then treats it as final. | Docstring: "the last bar can be an intraday value". Nothing filters it out. | No check of the session state. | `rows_from()` leaves out a bar dated today, in exchange time, before the final time: 16:30 ET (S&P, NASDAQ), 16:00 IST (Sensex), 18:00 ET (COMEX). | Fixed: `test_fetch_leaves_out_an_intraday_bar_and_null_closes` |
| F-03 | Medium | Data completeness: `fetch_prices.py` | Bars that come back with no close are dropped without notice, so a trading day can disappear unseen. **The Sensex has no bar for Fri 27 Nov 2026,** a normal trading day: its 2026 missing weekdays are the BSE holiday list plus 27 Nov. The files were written at 28 Nov 00:51 UTC, after that session, and the S&P, gold and silver all have 27 Nov. | `if c is not None` with no report. | Silent filter. | Dropped bars are listed on stderr. The 27 Nov gap itself is in the source data; see R-3. | Fixed (reporting): same test. The data gap remains (R-3). |
| F-04 | Medium | Release: `publish_reports.py` | Publishing picks "the last `calendar_2026-*_ET.html` by name". Any ad-hoc build of another range is therefore published instead, and the full page is deleted from `reports/`. | With build files `…11-24_to_12-31…` and `…12-01_to_12-31…`, `reports/` ended up holding only the December-only page; the full page was removed. | A selection heuristic instead of the canonical name. | The two kept pages are published by their exact names. If one is missing, nothing is replaced or deleted (the run exits). | Fixed: `test_publish_keeps_the_full_2026_page_when_another_range_exists`, `test_publish_refuses_and_deletes_nothing_when_a_kept_page_is_missing` |
| F-05 | Medium | Scoring integrity: `month_outlook.freeze` | The documented contract is that calls are frozen until the day before the month and never after. In practice, if a month's file is missing, a run after the month starts creates it then, and later runs treat it as genuinely frozen. | With no file on 15 Jan 2027, `freeze()` wrote `january_2027_calls_ET.json` dated 15 Jan, and the run on 16 Jan kept it as frozen. | The guard only covered an existing file. | After the month starts, a missing file is not created: a warning, `missing=True`. The month update then says the month has no frozen record. | Fixed: `test_freeze_is_not_created_after_the_month_has_begun`, `test_freeze_before_the_month_writes_and_after_it_keeps`, `test_month_update_handles_a_month_without_a_frozen_record` |
| F-06 | Medium | Accuracy of displayed times | 387 of the 1,629 change times are shown to the minute with no warning, but come from a 10-minute grid: 154 exact degree aspects, 145 pada changes, and 88 whole-sign aspect starts and ends. They are late by 0.1–10.0 minutes (mean 4.9) against the true moment. Example: the Full Moon is "Sun–Moon exact opposition 10:00 EST", while the true opposition is 09:53:xx EST (the page's own Sky line says 09:53). The same mechanism can move an event past midnight onto the next day; this did not happen in this window. | Recomputing all 138 aspects between computable bodies: 100 were more than 2 minutes late, none was early. | `sky_changes.computed_events` stamps a crossing at the later grid point `t1` (the records carry `exact: False`); the page ignored the flag. | These times are now marked "≈", with a note explaining the 10-minute grid on every day that has them. Times computed to the minute are unmarked: the other 1,242, including all 801 rule starts and ends, which match exact astronomy events. Root fix: R-1. | Fixed (display): `test_change_row_marks_grid_times_only`, `test_page_marks_every_grid_time_and_no_other` |
| F-07 | Medium | QA integrity: page checks | The check "Every active rule shown with its record (or marked as having none)" was hard-coded to pass, so it reported a PASS without testing anything. | `add(…, True, …)` in `verify()`. | Placeholder never implemented. | `rule_record_check()` counts the rendered "no scored record" cells against the rules without a record: 1,594 of 1,594. | Fixed: `test_rule_record_check_counts_the_rendered_labels`, `test_published_rule_record_check_passes` |
| F-08 | Medium | QA process: tests | `pytest tests/` reported 50 errors. Two files are script-style harnesses whose check functions take arguments that pytest tries to resolve as fixtures. `refresh_all.py` ran only 2 of the 7 test files (7 tests), so 44 tests and the 450 harness checks never ran in the pipeline. | `100 passed, 50 errors`. The harnesses pass when run as scripts: 299/299 and 151/151. | Harness files collected by pytest; narrow test command. | `tests/conftest.py` keeps the harnesses out of collection, and `tests/test_script_harnesses.py` runs them as scripts. `refresh_all.py` and CLAUDE.md now run `pytest -q tests/`. | Fixed: 70 passed, 0 errors |
| F-09 | Low | Data provenance | The header said "Built … from prices to the 23 Nov 2026 close". The page also shows results scored with prices to 27 Nov, for example "27 Nov: said up, +1.60%". | Hard-coded string. | The model's fit end was confused with the data end. | The header is now built from the data: "model fitted to the 23 Nov 2026 close; scored results use prices to the 27 Nov 2026 close (Sensex 26 Nov)". | Fixed: `test_price_note`, `test_published_header_matches_the_price_files` |
| F-10 | Low | Page script | An unusual URL fragment (`#1`, `#%E2%9C%93`, `#a b`) throws "not a valid selector". The script then stops, and clicking a day link no longer opens that day. | Chromium: page error, and "open after click: false". | `document.querySelector(location.hash)`. | `byHash()` uses `getElementById(decodeURIComponent(…))` inside a try. | Fixed: `test_page_script_reads_the_fragment_safely`. In Chromium: no errors for 6 fragments, links open, a day fragment opens its day. |
| F-11 | Low | Input validation: `calendar_2026.py START END` | A reversed range crashes with an IndexError, and a range past February 2027 crashes with a TypeError, in both cases after about 50 s of work. | `2026-12-31 2026-11-24` and `2027-03-01 2027-03-05`. | No argument validation; the Solar return months are computed only to Feb 2027. | `parse_range()` rejects a malformed date, END before START, or END after 31 Jan 2027, with a clear message before any work. | Fixed: `test_parse_range` |
| F-12 | Low | Page checks | The holiday check's detail was a fixed string ("US: 26 Nov, 25 Dec closed; …"), so it would misreport for any other range. | `verify()`. | Hard-coded text. | `holiday_detail()` builds it from the day records; same text for the default range. | Fixed: `test_holiday_detail_from_the_days` |
| F-13 | Low | Year boundary | `_parse_ours()` hard-coded the year 2026, so an IST time on 1 Jan for a 31 Dec row would be read as a year earlier. | Code. | Fixed year. | The year nearest the row's own date is used. | Fixed: `test_parse_ours_year_boundary` |
| F-14 | Low | Naming check | The scan for "author" matched substrings, so a word like "authority" would fail the check falsely. | Code. | Substring match. | Whole-word match, `\bauthors?\b`. | Fixed: `test_naming_scan_is_word_based` |
| F-15 | Info | Code hygiene | 2 unused variables in `calendar_2026.py` (removed). Across the code there are 58 unused imports, 12 f-strings without placeholders, and `except Exception` in `author_forecasts.py`, `build_reference.py` (2) and `day_report.py`. No syntax errors or undefined names. | pyflakes, ruff. | n/a | Removed the 2 in the audited file; the rest are left (R-5). | Partly |
| F-16 | Info | Escaping | One internal, computed value (`w['sign']`, a sign name) is interpolated without `html.escape`. Every outside text is escaped: Global Predictions (WhatsApp), Solar return forecasts, rule texts. Not exploitable. | Interpolation trace. | n/a | n/a (R-5). | Open (cosmetic) |
| F-17 | Info | Analysis log | 66 file references point to HTML pages that are no longer in git. | Log scan. | By design (user, 27 Nov): only two pages are kept, and the others are rebuilt locally by their tools. | None needed. | n/a |

## Verified correct (evidence)

- **Page data:**
  - 38 contiguous days (24 Nov – 31 Dec) and 31/31 checks passing.
  - 624 probability values, all strictly between 0 and 100.
  - No probabilities on weekends or closed days.
- **Times:**
  - 1,629 of 1,629 ET→IST pairs are +10:30 (EST all window).
  - 38 of 38 weekday headers are right.
  - All 20 planetary sign changes match an independent Swiss Ephemeris computation within 0.03 minutes.
  - 799 of 801 rule start and end times coincide (±1 min) with exact astronomy events.
  - Positions are within 0.99′, per the page's own check.
- **Holidays:**
  - In the price data: no Sensex bar on 24 Nov (Guru Nanak Jayanti), no US bars on 26 Nov (Thanksgiving), and 27 Nov traded (early close).
  - The 2026 missing weekdays for the S&P and gold are exactly the NYSE holidays.
  - For the Sensex they are the BSE holidays, plus the 27 Nov data gap (F-03).
- **Price files** (9 files):
  - No duplicates, out-of-order dates, weekend rows, missing values or non-positive closes.
  - Overlapping files agree exactly: gold 2021+ vs 2000+, silver likewise, S&P 1928 vs 2000.
  - Moves above 15% are real events: 1933 bank holiday, 1987 crash, 2009 Sensex election day, 2011 and 30 Jan 2026 silver crashes.
- **HTML:**
  - 65 unique ids; all 61 internal links and 12 cross-page links resolve.
  - No external resources, one inline script, `lang` and viewport set.
- **Browser** (Chromium; desktop, phone and phone-dark):
  - No console or page errors.
  - No horizontal overflow at 390 px and no hidden table cells.
  - Dark mode and the theme toggle work.
- **Security:**
  - All outside text is escaped.
  - No `eval`/`exec`/pickle/unsafe YAML/`shell=True`/`os.system`.
  - No secrets in tracked files.
  - The network fetch has a timeout and fails closed on an error response.
- **Determinism:** a rebuild gives identical HTML and JSON apart from the timestamps.
- **Configuration:** `config/conventions.yaml` parses, and the keys the tools use are present. The analysis log has its required keys and its dates are in order.

## Recommendations not applied (would change outputs other parts depend on)

- **R-1 (root fix for F-06):** interpolate the crossing time inside the 10-minute step in `sky_changes.computed_events`, and set `exact: True`.
  - It moves 387 times on this page by up to 10 minutes, and changes event times in every deep dive and in the frozen 2027 calls.
  - Do it with a full refresh, and re-freeze only months that have not begun.
- **R-2 (performance):** narrow the grid in `forward_daybyday.catalogue()` to the requested range plus a look-back.
  - The build takes 54 s; 88% of it evaluates rules over a 25-month grid (Jun 2025 – Jun 2027) for a 38-day page: 18.4 M predicate calls, and 95.6 M calls to `sign_i`.
  - Narrowing could shift span starts, so compare outputs.
  - Separately, the page is 3.1 MB with 77,475 DOM nodes and 344 `<details>`. On phones, consider rendering each day's tables only when it is opened.
- **R-3 (data completeness):** after each fetch, check every market's bars against its exchange calendar.
  - Re-fetch, or record, the missing Sensex 27 Nov 2026 session.
  - The S&P, NASDAQ, gold and silver show no unexplained gaps in 2026.
- **R-4 (CLI scope):** compute the Solar return months from the requested END date if the page should ever be built beyond January 2027. For now, out-of-range requests are refused (F-11).
- **R-5 (hygiene):** remove unused imports; narrow the four broad `except Exception` handlers; escape `w['sign']` for consistency.

## Regression tests added

`tests/test_audit_calendar_2026.py`: one or more tests per fixed finding, plus these page invariants:
- ET+10:30 for every IST time.
- Unique ids and resolving links.
- Days, markets and checks.
- Holidays against the price files.
- The published copy equals the build.
- No unsafe calls or secrets in `tools/`.

`tests/test_script_harnesses.py` runs `test_rule_layer.py` (299 checks) and `test_2027_astronomy.py` (151 checks) as scripts.

Result: `python -m pytest -q tests/` gives **70 passed**.

## Change footprint

- **The 2026 page:** only the intended changes. Proven by removing exactly these changes and getting the previous build back:
  - the "≈" marks on 387 change times, and the 38 day notes;
  - the header's data statement;
  - the fragment-safe script;
  - the wording of the rule-record check.
- **The 2027 page:** byte-identical after the renderer change. Only the branch for a month without a frozen record changed.
