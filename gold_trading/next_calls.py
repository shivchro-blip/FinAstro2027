"""Gold swing-trade helper: today's gold call, the next Moderate / High calls, and the position size.

Usage (FinAstro's own Python, no engine needed):
    python gold_trading/next_calls.py                    # $100,000 account
    python gold_trading/next_calls.py --account 25000    # your account size
    python gold_trading/next_calls.py --all              # also list the Low calls (not traded)

Reads build/pdfref/gold_signals_2026-11-22_to_2027-12-31_ET.json (the calendar's gold calls) and
build/pdfref/gold_trading_test_ET.json (the test result and the current gold volatility).
"""
import argparse
import datetime as dt
import json
import pathlib
from zoneinfo import ZoneInfo

ROOT = pathlib.Path(__file__).resolve().parents[1]
SIGNALS = ROOT / "build/pdfref/gold_signals_2026-11-22_to_2027-12-31_ET.json"
TEST = ROOT / "build/pdfref/gold_trading_test_ET.json"
TRADED = ("Moderate", "High")
VOL_TARGET = 0.10  # the test's yearly volatility target


def today_et():
    return dt.datetime.now(ZoneInfo("America/New_York")).date()


def position_oz(account, vol_pct, price):
    """Ounces for a full call: the account would swing about 10% a year."""
    return account * VOL_TARGET / (vol_pct / 100 * price)


def call_on(rows, day):
    iso = day.isoformat()
    return next((r for r in rows if r["frm"] <= iso <= r["to"]), None)


def upcoming(rows, day, strengths=TRADED):
    iso = day.isoformat()
    return [r for r in rows if r["to"] >= iso and r["st"] in strengths]


def fmt(r):
    f0, t0 = dt.date.fromisoformat(r["frm"]), dt.date.fromisoformat(r["to"])
    span = f"{f0:%a %d %b %Y}" if f0 == t0 else f"{f0:%a %d %b %Y} – {t0:%a %d %b %Y}"
    act = "BUY" if r["sig"] == "Bullish" else "SELL"
    return f"  {span:<34} {act:<5} {r['sig']} {r['st']:<9} {'; '.join(r['why'])}"


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--account", type=float, default=100_000, help="account size in dollars (default 100000)")
    ap.add_argument("--all", action="store_true", help="also list Low calls (shown for information, not traded)")
    ap.add_argument("--date", help="pretend today is this date (YYYY-MM-DD)")
    a = ap.parse_args(argv)

    rows = json.loads(SIGNALS.read_text())
    gt = json.loads(TEST.read_text())
    day = dt.date.fromisoformat(a.date) if a.date else today_et()
    sz = gt["sizing_now"]
    oz = position_oz(a.account, sz["gold_vol_pct"], sz["price"])
    mh = gt["strategies"]["label_mh"]

    print(f"Gold swing calls, {day:%a %d %b %Y} (US Eastern)")
    print(f"Test result for Moderate/High calls: {mh['verdict']} "
          f"($100,000 -> ${mh['final']:,}, worst fall {abs(mh['worst_drop_pct']):.0f}%, 2013-11 to {gt['prices']['last_session']})\n")

    now = call_on(rows, day)
    if now and now["st"] in TRADED:
        print(f"TODAY: {'BUY' if now['sig'] == 'Bullish' else 'SELL'} ({now['sig']} {now['st']}, until {now['to']}): {'; '.join(now['why'])}")
    elif now:
        print(f"TODAY: no trade (gold call is {now['sig']} {now['st']}; Low calls are not traded)")
    else:
        print("TODAY: no trade (no gold call)")

    print(f"\nSize for a ${a.account:,.0f} account: about {oz:.1f} oz "
          f"(gold moves about {sz['gold_vol_pct']:.0f}% a year at {sz['price']:,.0f} $/oz; "
          f"{oz / 10:.1f} micro contracts of 10 oz, {oz / 100:.2f} of a 100-oz contract).")
    if oz < 10:
        print("That is less than one 10-oz micro contract: use a product you can trade in ounces, or round down.")
    print("Halve it after a 10% fall in the account; quarter it after 15%.\n")

    print("Next calls to trade (Moderate or High):")
    nxt = upcoming(rows, day)
    print("\n".join(fmt(r) for r in nxt) if nxt else "  none listed yet")
    if a.all:
        print("\nLow calls (information only, not traded):")
        print("\n".join(fmt(r) for r in upcoming(rows, day, ("Low",))) or "  none")
    print("\nHow the test traded: enter at the open of the first session, exit at the open of the session after the last;"
          " no trade outside these windows. Paper-trade through 2027 first.")


if __name__ == "__main__":
    main()
