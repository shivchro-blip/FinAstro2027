# FinAstro 2027: notes for Claude Code sessions

Read `PROJECT_KNOWLEDGE.md` first. It holds the sources, conventions, user decisions, code map, findings and rebuild commands for all gold and silver work. Only two HTML pages are kept (user, 27 Nov 2026): `reports/calendar_2026-11-24_to_2026-12-31_ET.html` (now to the end of 2026) and `reports/calendar_2027_NY_master.html` (2027, New York time); `build/calendar_2027.html` stays because the tests read it. A third page, `reports/nitya_yoga_dashboard.html`, is the Nitya Yoga Research Engine's dashboard (user request, 29 Nov 2026). Every other generated HTML page is git-ignored and not published; tools still write their JSON (which the calendar reads). Refresh with `tools/refresh_all.py`, never by editing the copies. The original 2027 calendar build is described in `README.md` and `build/NEXT_SESSION.md`.

## Decisions to respect

- Implement a rule only when a source states it. Do not extrapolate; for example, there is no Moon mirror of the gold Sun rules for silver.
- **Vedic sources are in scope:** TA, KD, the 2026 document, the user's notes, Brihat Samhita, BPHS for Shadbala, and the NYSE monthly solar-return technique ("Investing in Stock Market with Vedic Astrology", Vol. II; shared 24 Nov 2026). Reference charts: NYSE (17 May 1792, New York) and USA (4 Jul 1776, Sibly time) in `tools/nyse_charts.py`; their Vimshottari dashas (Maha → Antar → Pratyantar → Sookshma → Prana) with transits in `tools/dasha_transits.py` and `tools/dasha_combinations.py`.
- **Bayer and the Western sources are out of scope:** McWhirter, Williams, Weingarten, Timing Solutions, and the 'Moon and Silver' guide.
- Reports use US Eastern time (America/New_York). Calculations use sidereal Lahiri, mean node and whole-sign drishti.
- Stock market work uses the S&P 500 and the BSE Sensex (user's choice, 23 Nov 2026), each scored in its own exchange time; the rule set is every catalogue rule tagged "general".
- Analysis uses market prices and astrology only; news and fundamentals are not used or recorded (user, 24 Nov 2026).
- **Dashas are parked** (user, 24 Nov 2026): tested at every level and as classical combinations, no S&P edge. They are kept as reference reports but not used in the combined model or the day-by-day pages (`USE_DASHA = False` in `tools/forward_daybyday.py`). Work continues with the Solar return method.
- Call the NYSE solar-return astrologer's material **Solar return** in reports, never "the author" (user, 24 Nov 2026).
- **Outside forecasts** (Western-style or unsourced) are checked and scored, never added to the rules: the earlier infographics model, **Global Predictions** (a WhatsApp forecaster the user follows; tracked in `tools/global_predictions.py`), and the **FinAstrology11 yoga claim** (an X post of 28 Nov 2026 naming bullish and bearish nithya yogas for the Nifty; tracked in `tools/yoga_claim.py`; at chance over 2000–2026, its 65–74% only on the last 12 months of the Sensex).
- **Nitya Yoga Research Engine** (`nitya_yoga/`, user request 29 Nov 2026): an independent subproject testing the FinAstrology11 yoga classification on gold. Keep it isolated from the rule engines (it reads parent price files only as hashed sources) and outside `tools/refresh_all.py`; it has its own configs, SQLite store in `build/nitya_yoga/` (git-ignored), tests (`tests/test_nitya_yoga_*.py`) and docs (`nitya_yoga/documentation/`). Configurations and the classification are versioned and frozen: never edit a version, create a new one. Completed runs are immutable. Result so far: at chance on GC=F daily (2015–2026) and hourly (2024–2026); spot XAUUSD minute data was unreachable here.
- Silver has no sign in Brihat Samhita Ch.41. Model v1.0 reports "Insufficient data" for silver.
- **After the November 2026 review** (`tools/november_review.py`, 28 Nov 2026): out of sample (clean walk-forward 2013–2026) neither the table labels nor the combined model beat chance on any market. The calendars therefore show Low labels in grey as leans and do not colour the model's probabilities as calls. In the clean big-day test (`tools/bigday_clean_test.py`, factors chosen on 2000–2013 only) just two volatility factors held: Venus retrograde (S&P and Sensex) and Jupiter–Pluto 5/9 (S&P). Every other volatility factor is marked "in sample only", and the model's big-day chance is shown as untested. Do not undo this without new out-of-sample evidence; judge any call against chance for the same up/down mix, not against 50%.
- **Each coming month's calls are frozen** in `build/pdfref/<month>_<year>_calls_ET.json` (every month of 2027). `tools/month_outlook.py` rewrites each file until the day before its month starts (ET) and never after. Score a month from its frozen file, not from rebuilt days.
- Back every new rule or claim with a backtest using the method in `PROJECT_KNOWLEDGE.md` §6, and state results plainly, including when nothing works.
- Log every analysis in `build/pdfref/analysis_log.json` and regenerate the trackers.
- Work on branch `claude/affectionate-goldberg-fhy3zb`. Open a PR and merge only when the user asks.

## Commands

    python tools/refresh_all.py [--prices]                       # rebuild everything and run the tests
    python -m pytest -q tests/                                    # all tests: unit, page regressions, the two script harnesses
