# How to run things

Every command runs from the repository folder (`FinAstro2027/`). Each block is one command: copy it, paste it, press Enter.

## 1. First time on a new computer

```bash
pip install -r requirements.txt
```

```bash
bash gold_trading/setup.sh
```

The second command is needed only for the gold trading test (section 4). It puts the Aurum engine in its own folder, `build/gold_trading/venv`, and leaves FinAstro's Python alone.

## 2. Gold swing trade: what to do today

```bash
python gold_trading/next_calls.py
```

Use your own account size:

```bash
python gold_trading/next_calls.py --account 25000
```

The command prints three things:

- **TODAY:** BUY, SELL or *no trade*. Only gold calls marked **Moderate** or **High** are traded; Low calls are ignored.
- **Size:** the ounces for a full position on your account, so the account would swing about 10% a year. Halve it after a 10% fall in the account, and quarter it after a 15% fall.
- **Next calls to trade:** every coming Moderate or High window. Enter at the open of the first session and exit at the open of the session after the last one.

Extra options:

- `--all` also lists the Low calls, for information only.
- `--date 2027-08-02` shows what the command would say on that day.

The same list is in the 2026 calendar, section **Gold trading test**, under **How to use it**.

**Status: promising, not proven.** Paper-trade it through 2027 first: write down each trade with its entry and exit prices, without real money. Compare the result with simply holding gold.

## 3. See the calendars

Open these files in a browser:

| File | What it shows |
|---|---|
| `reports/calendar_2026-11-24_to_2026-12-31_ET.html` | Now to the end of 2026. It starts with *All findings in one place* and includes the gold trading test. |
| `reports/calendar_2027_NY_master.html` | 2027, in New York time. |
| `reports/nitya_yoga_dashboard.html` | The Nitya Yoga engine's results. |

## 4. Re-run the gold trading test

Run this after new prices come in, or after the gold rules change. It takes about 5 minutes.

```bash
python gold_trading/export_signals.py
```

```bash
build/gold_trading/venv/bin/python gold_trading/run_test.py
```

```bash
python tools/calendar_2026.py && python tools/publish_reports.py
```

- The first command writes our gold calls and the gold prices.
- The second trades them in Aurum and runs the luck test.
- The third puts the result in the calendar.

The result file is `build/pdfref/gold_trading_test_ET.json`. The method is described in `gold_trading/README.md`.

## 5. Refresh everything

Run this to fetch new prices and rebuild every report, calendar, tracker and test. It does not include the gold trading test (section 4).

```bash
python tools/refresh_all.py --prices
```

The same rebuild without downloading prices:

```bash
python tools/refresh_all.py
```

## 6. Check that nothing is broken

```bash
python -m pytest -q tests/
```

## 7. Other tools

| Command | What it does |
|---|---|
| `python tools/gold_tracker.py` | Gold tracker (`build/pdfref/GOLD_TRACKER.md`) |
| `python tools/gold_tracker.py --metal silver` | Silver tracker (`build/pdfref/SILVER_TRACKER.md`) |
| `python tools/gold_signal_table.py 2026-11-22 2027-12-31` | Rebuild the gold call windows that `next_calls.py` reads |
| `python tools/miss_tracker.py` | Where the calls went wrong: every miss and the planetary states behind it, tested since 2000 (calendar section *Where the calls went wrong*) |
| `python tools/nakshatra_pada_study.py [--no-fetch]` | Nakshatra and pada study: Moon/Sun nakshatra and pada states and change moments, tara bala, on daily, hourly and 5-minute gold and silver; also keeps the hourly price files (`build/pdfref/nakshatra_pada_study_ET.json`) |
| `python tools/week_aspect_scan.py [out.json]` | One-week aspect scan (14–18 Dec 2026): every degree aspect, graha drishti and yuti per COMEX session against gold and silver moves, with a check of how many features match the week's other possible up/down patterns; for narrowing only (`build/pdfref/week_aspects_2026-12-14_to_18_ET.json`) |
| `python tools/aspect_shortlist_26y.py` | The week scan's shortlist (six aspect counts and tithi parity) tested on every gold and silver session Nov 2000 – 11 Dec 2026, by half, with BH (`build/pdfref/aspect_shortlist_26y_ET.json`) |
| `python tools/deep_rule_review.py` | Deep rule review: every sourced rule, research feature (nakshatra, pada, sign entries, tithi, Tajika aspects, drishti, stations) and outside idea, timed to the second, scored on the 5-session move over 2000–2026 with BH and a walk-forward vote (`build/pdfref/deep_rule_review_ET.json`) |
| `python tools/deep_rule_review.py --week 2026-12-21` | One week's events (Monday given, ET) with exact times, second-pass check, CME sessions and each event's 26-year record; frozen once the week starts (`build/pdfref/week_events_<monday>_ET.json`) |
| `python -m nitya_yoga configs` | Nitya Yoga engine; see `nitya_yoga/documentation/README.md` |

## Where things are explained

| File | Contents |
|---|---|
| `PROJECT_KNOWLEDGE.md` | Sources, rules, decisions, every finding |
| `gold_trading/README.md` | The gold trading test, step by step |
| `build/pdfref/analysis_log.json` | Log of every analysis |
| `README.md` | How the original 2027 calendar was built |
