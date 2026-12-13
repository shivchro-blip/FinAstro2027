"""Step 1 of the gold trading test: write our daily gold calls and COMEX gold prices as two CSV files.

    python gold_trading/export_signals.py          # FinAstro's own Python; about 1 minute

Writes build/gold_trading/gold_bars_D1.csv and build/gold_trading/gold_calls.csv (git-ignored). Step 2
(gold_trading/run_test.py, in the trading engine's own environment) reads them.

Prices: COMEX gold futures (GC=F, Yahoo daily), one bar per COMEX session. A session dated d runs from
18:00 ET on the day before to 17:00 ET on d, so each bar's open time is 18:00 ET the evening before.

Calls, one row per session, +1 = bullish, -1 = bearish, 0 = none. Every call is known before its session
starts (it depends only on the sky), so the engine may act on it at the session's open.
- label: the calendar's gold label from the signal table, walk-forward version (its data-picked parts
  re-picked on 2000-2013 data only, so the calls from 20 Nov 2013 on are a fair out-of-sample test).
  label_strength keeps Low / Moderate / High.
- v1: gold model v1.0 (Brihat Samhita Ch.41 + Shadbala), a source rule that was never fitted to prices.
- karaka: the user's gold karaka rules K-B1..K-S5 (9 Dec 2026) as one net call: bullish rules on minus
  bearish rules on; a rule is on for a session when it holds at 2 of 18:00 / 00:00 / 06:00 / 12:00 ET.
Sessions after the last price (to 31 Dec 2026) carry the calendar's published label and v1 bias, so step 2
can say what each strategy would hold next.
"""
from __future__ import annotations

import csv
import datetime as dt
import importlib.util
import json
import pathlib
import sys
from zoneinfo import ZoneInfo

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))
OUT = ROOT / "build" / "gold_trading"
PRICES = ROOT / "build" / "pdfref" / "backtest" / "gold_GC_F_daily_2000.csv"
CAL = ROOT / "build" / "pdfref" / "calendar_2026-11-24_to_2026-12-31_ET.json"
ET = ZoneInfo("America/New_York")
BARS_FROM = dt.date(2011, 1, 1)          # a year and more of warm-up before the test for volatility and trend
CALLS_FROM = dt.date(2013, 11, 20)       # first out-of-sample session of the walk-forward labels
END_OF_CALENDAR = dt.date(2026, 12, 31)


def _load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def sign_of(text):
    t = (text or "").lower()
    return 1 if "bull" in t else -1 if "bear" in t else 0


def open_time(d):
    """UTC open of the COMEX session dated d: 18:00 ET the evening before."""
    return dt.datetime.combine(d - dt.timedelta(days=1), dt.time(18), ET).astimezone(dt.timezone.utc)


def karaka_net(days):
    from finastro.pdfref.engine import snapshot
    GK = _load("gk_export", ROOT / "tools" / "gold_karaka_rules.py")
    out = {}
    for d in days:
        ts = [dt.datetime.combine(d - dt.timedelta(days=1), dt.time(18), ET)] + [dt.datetime.combine(d, dt.time(h), ET) for h in (0, 6, 12)]
        snaps = [snapshot(t.astimezone(dt.timezone.utc).replace(microsecond=0)) for t in ts]
        net = 0
        for tone, _, f in GK.RULES.values():
            if sum(bool(f(s)) for s in snaps) >= 2:
                net += 1 if tone == "Bullish" else -1
        out[d] = (net > 0) - (net < 0)
    return out


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    rows = [r for r in csv.DictReader(open(PRICES)) if r["close"]]
    bars = []
    for r in rows:
        d = dt.date.fromisoformat(r["date"])
        o, h, lo, c = (float(r[k]) for k in ("open", "high", "low", "close"))
        if d < BARS_FROM or not (lo <= min(o, c) and max(o, c) <= h and lo > 0):
            continue
        bars.append((d, o, h, lo, c))
    with open(OUT / "gold_bars_D1.csv", "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["time", "open", "high", "low", "close"])
        for d, o, h, lo, c in bars:
            w.writerow([open_time(d).strftime("%Y-%m-%d %H:%M:%S+00:00"), o, h, lo, c])

    CP = _load("cp_export", ROOT / "tools" / "combined_probability.py")
    last = bars[-1][0]
    data = {r["d"]: r for r in CP.build(last)["gold"]}
    cal = {x["date"]: x for x in json.load(open(CAL))["days"]}
    days = [d for d, *_ in bars if d >= CALLS_FROM]
    nxt = sorted(dt.date.fromisoformat(k) for k, x in cal.items()
                 if dt.date.fromisoformat(k) > last and not x.get("closed") and dt.date.fromisoformat(k).weekday() < 5)
    nxt = [d for d in nxt if d <= END_OF_CALENDAR]
    kn = karaka_net(days + nxt)
    with open(OUT / "gold_calls.csv", "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["session", "bar_open_utc", "label", "label_strength", "v1", "karaka", "has_price"])
        for d in days:
            r = data.get(d)
            if not r:
                continue
            t = r["st_wf"]["table"].split()
            w.writerow([d, open_time(d).isoformat(), sign_of(t[0] if t else ""), t[1] if len(t) > 1 else "",
                        sign_of(r["st_wf"]["v1"]), kn[d], 1])
        for d in nxt:
            x = cal[str(d)]
            g = (x.get("signals") or {}).get("Gold") or [{}]
            w.writerow([d, open_time(d).isoformat(), sign_of(g[0].get("sig")), g[0].get("st") or "",
                        sign_of((x.get("v1") or {}).get("bias")), kn[d], 0])
    print(f"bars {len(bars)} ({bars[0][0]} to {last}); calls {len(days)} sessions with prices + {len(nxt)} ahead (to {nxt[-1] if nxt else '-'})")


if __name__ == "__main__":
    main()
