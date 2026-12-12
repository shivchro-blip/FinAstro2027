"""Rebuild every gold / silver analysis in dependency order.

    python tools/refresh_all.py              # rebuild from the price files in the repo
    python tools/refresh_all.py --prices     # first download fresh GC=F / SI=F closes (tools/fetch_prices.py)

Order: prices -> rule docs and NY calendar -> gold / silver reports -> 1- and
5-year backtests (gold, silver) -> source-rule test 2000-2026 -> Model v1.0 (BS41)
-> trackers -> Markdown -> HTML renders -> tests -> copies into reports/. The 2021-2024 astronomy layers
are rebuilt on demand by backtest_gold.py. See PROJECT_KNOWLEDGE.md.
"""
from __future__ import annotations

import pathlib
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
PY = sys.executable
STEPS = [
    ["tools/build_pdf_calendar.py"],
    ["tools/validate_pdfref.py"],
    ["tools/pdfref_docs.py"],
    ["tools/build_metal_report.py", "gold"],
    ["tools/build_metal_report.py", "silver"],
    ["tools/backtest_gold.py"],
    ["tools/backtest_gold.py", "--years", "5"],
    ["tools/backtest_gold.py", "--metal", "silver"],
    ["tools/backtest_gold.py", "--metal", "silver", "--years", "5"],
    ["tools/backtest_gold.py", "--years", "26"],
    ["tools/backtest_gold.py", "--metal", "silver", "--years", "26"],
    ["tools/test_source_rules.py"],
    ["tools/test_speed_principle.py"],
    ["tools/test_venus_visibility.py"],
    ["tools/big_move_analysis.py"],
    ["tools/big_move_forward.py", "2026-11-22", "2027-12-31"],
    ["tools/build_bs41_model.py"],
    ["tools/gold_deep_analysis.py", "2026-11-22", "2026-12-31"],
    ["tools/gold_tracker.py"],
    ["tools/gold_tracker.py", "--metal", "silver"],
    ["tools/gold_outlook.py", "2026-11-22", "2027-12-31"],
    ["tools/fast_trigger_analysis.py", "2026-11-22", "2027-12-31"],
    ["tools/test_signal_table.py"],
    ["tools/gold_signal_table.py", "2026-11-22", "2027-12-31"],
    ["tools/big_move_analysis.py", "--metal", "silver"],
    ["tools/big_move_forward.py", "2026-11-22", "2027-12-31", "--metal", "silver"],
    ["tools/gold_outlook.py", "2026-11-22", "2027-12-31", "--metal", "silver"],
    ["tools/fast_trigger_analysis.py", "2026-11-22", "2027-12-31", "--metal", "silver"],
    ["tools/test_signal_table.py", "--metal", "silver"],
    ["tools/gold_signal_table.py", "2026-11-22", "2027-12-31", "--metal", "silver"],
    # stock market (S&P 500, BSE Sensex): market_events.py runs first only if its cache is missing (about 30 min)
    ["tools/backtest_market.py"],
    ["tools/big_move_analysis.py", "--metal", "spx"],
    ["tools/big_move_analysis.py", "--metal", "sensex"],
    ["tools/big_move_forward.py", "2026-11-22", "2027-12-31", "--metal", "spx"],
    ["tools/big_move_forward.py", "2026-11-22", "2027-12-31", "--metal", "sensex"],
    ["tools/market_summary.py"],
    ["tools/calendar_rules_backtest.py"],
    ["tools/market_signal_table.py"],
    ["tools/validate_external_model.py"],
    ["tools/trigger_study.py"],
    ["tools/nyse_charts.py"],
    ["tools/author_forecasts.py"],
    ["tools/global_predictions.py"],
    ["tools/solar_return_generate.py"],
    ["tools/solar_return_engine.py"],
    ["tools/dasha_transits.py"],
    ["tools/model_check_60d.py"],
    ["tools/combined_probability.py"],
    ["tools/dasha_combinations.py"],
    ["tools/forward_daybyday.py", "2026-11-01", "2026-11-23"],
    ["tools/kartari_test.py"],
    ["tools/kartari_jan2027.py"],
    ["tools/doc_dec2026_check.py"],
    ["tools/gold_jupiter_crash.py"],
    ["tools/gold_turns.py"],
    ["tools/jupiter_saturn_gold.py"],
    ["tools/new_sources_test.py"],
    ["tools/new_sources_leftover.py"],
    ["tools/week_deep_dive.py"],
    ["tools/deep_dive_bigday_check.py"],               # big-day classes that passed a week's correction: global correction, recount, halves, S&P 1928-2000
    ["tools/bigday_clean_test.py"],                    # big-day volatility factors chosen on 2000-2013 only, scored 2013-2026 (read by the review and calendars)
    ["tools/november_review.py"],                      # November 2026 scored against the markets; its changes are applied by the two calendars
    ["tools/edge_check.py"],                           # the review's call lists as trades: Sharpe, deflated Sharpe (third_party/qtmath), chance (read by the 2026 calendar)
    ["tools/yoga_claim.py"],                           # FinAstrology11 yoga claim (outside forecast): November with and without all our methods (reads the
                                                       # November day data and review), long records, forward calls; read by the 2026 calendar
    ["tools/month_outlook.py"],                        # each 2027 month with day data: calls with their evidence; freezes each month's calls until the month starts
    ["tools/build_pdf_calendar.py", "--html-only"],   # re-render the 2027 calendar with the deep dives (and the November review's changes)
    ["tools/doc_dec2026_compare.py"],                  # the 2026 document's December table regenerated by us, row by row (read by the 2026 calendar)
    ["tools/tithi_study.py"],                          # every tithi on the S&P and Sensex, tithi spans and sunrise tithis (read by the 2026 calendar)
    ["tools/western_timing_rules.py"],                 # the five traditional timing rules (outside forecast; read by the 2026 calendar)
    ["tools/calendar_2026.py"],
    ["tools/doc_dec2026_coverage.py"],                 # every December entry of the 2026 document against the calendar (re-runs the calendar if it changed)
    ["tools/december_postmortem.py"],                  # December so far: calendar vs market, and the Sensex 2-3 Dec post-mortem (re-runs the calendar if it changed)
    ["tools/rule_tally.py", "2026-11-20", "2026-11-23"],
]


def run(args):
    print(">>", " ".join(args), flush=True)
    r = subprocess.run([PY] + args, cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    tail = r.stdout.strip().splitlines()[-2:]
    for line in tail:
        print("   ", line[:200])
    if r.returncode:
        print(r.stdout[-3000:])
        raise SystemExit(f"step failed: {' '.join(args)}")


def main():
    if "--prices" in sys.argv:
        run(["tools/fetch_prices.py"])
    for s in STEPS:
        if s == ["tools/backtest_market.py"] and not (ROOT / "build/pdfref/backtest/market_events_2000-2026.json.gz").exists():
            run(["tools/market_events.py"])
        feeds = {"tools/doc_dec2026_coverage.py": "doc_dec2026_coverage_ET.json", "tools/december_postmortem.py": "december_postmortem_ET.json"}
        f = ROOT / "build/pdfref" / feeds[s[0]] if s[0] in feeds else None
        before = f.read_bytes() if f and f.exists() else None
        run(s)
        if f and f.read_bytes() != before:
            run(["tools/calendar_2026.py"])                # the calendar shows these files, so rebuild it once with the new one
    run(["-m", "pytest", "-q", "tests/"])                  # every test file, the script harnesses (tests/conftest.py) and the audit regressions
    run(["tools/publish_reports.py"])
    print("all steps done")


if __name__ == "__main__":
    main()
