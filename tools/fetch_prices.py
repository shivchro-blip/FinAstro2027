"""Download COMEX gold (GC=F) and silver (SI=F), S&P 500 (^GSPC) and BSE Sensex (^BSESN) daily bars from Yahoo Finance.

    python tools/fetch_prices.py

Writes build/pdfref/backtest/{gold_GC_F,silver_SI_F}_daily.csv (1 Jan 2021 onward,
used by tools/backtest_gold.py) and *_daily_2000.csv (Aug 2000 onward, used by
tools/test_source_rules.py and tools/build_bs41_model.py). Dates are New York
trading dates. A bar dated today before the session's final time is an intraday value and is left out; bars without
a close are left out and listed; a download that would shorten a file's history is refused (FORCE=1 overrides);
files are written atomically.
Needs the environment to allow query1.finance.yahoo.com (added to the FinAstro2027
environment on 20 Nov 2026; stooq.com blocks automated downloads).
"""
from __future__ import annotations

import datetime as dt
import json
import os
import pathlib
import sys
import time
import urllib.request
from zoneinfo import ZoneInfo

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / "build" / "pdfref" / "backtest"
NY = ZoneInfo("America/New_York")
SYMBOLS = {"gold_GC_F": "GC%3DF", "silver_SI_F": "SI%3DF"}
INDICES = {"spx_GSPC": ("%5EGSPC", "America/New_York"), "sensex_BSESN": ("%5EBSESN", "Asia/Kolkata"),
           "nasdaq_IXIC": ("%5EIXIC", "America/New_York")}   # dates in each exchange's own time zone


# the time after which a day's bar is final (exchange time): cash index close, or the end of the COMEX day for futures
FINAL = {"America/New_York": dt.time(16, 30), "Asia/Kolkata": dt.time(16, 0)}
FUTURES_FINAL = dt.time(18, 0)


def rows_from(r, tz, final=None, now=None):
    """Daily rows from a Yahoo chart result. A bar dated today (exchange time) before `final` is an intraday value and
    is left out; bars without a close are left out and reported."""
    q = r["indicators"]["quote"][0]
    now = (now or dt.datetime.now(dt.timezone.utc)).astimezone(tz)
    meta = r.get("meta", {})
    rows, dropped = [], []
    n = len(r["timestamp"])
    for i, (t, o, h, lo, c) in enumerate(zip(r["timestamp"], q["open"], q["high"], q["low"], q["close"])):
        d = dt.datetime.fromtimestamp(t, tz).date()
        if rows and rows[-1][0] == d.isoformat() and t > r["timestamp"][i - 1]:
            # Yahoo appends the futures' live next session under the settlement's date (a second bar stamped after the
            # settlement): it is not a final daily bar, so it is left out.
            dropped.append(f"{d} (second bar, live session)")
            continue
        if c is None and i == n - 1 and meta.get("regularMarketPrice") and final:
            # the day's bar has no close yet, but the quote's last trade came after the session's final time that day:
            # that last trade is the close (Yahoo fills the bar later)
            mt = dt.datetime.fromtimestamp(meta.get("regularMarketTime", 0), tz)
            if mt.date() == d and mt.time() >= dt.time(final.hour - 1, final.minute):
                c = meta["regularMarketPrice"]
                h = max(h or c, meta.get("regularMarketDayHigh") or c)
                lo = min(lo or c, meta.get("regularMarketDayLow") or c)
                print(f"  {d}: close taken from the quote's last trade at {mt:%H:%M} ({c})", file=sys.stderr)
        if c is None:
            dropped.append(d.isoformat())
            continue
        if final and d == now.date() and now.time() < final:
            dropped.append(f"{d} (intraday)")
            continue
        rows.append((d.isoformat(), o, h, lo, c))
    dates = [x[0] for x in rows]
    if len(dates) != len(set(dates)):
        raise ValueError("duplicate dates in the download")
    if dropped:
        print(f"  left out {len(dropped)} bar(s) without a final close: {', '.join(dropped[-5:])}", file=sys.stderr)
    return rows


def fetch(sym, start, tz=NY, final=None, now=None):
    url = (f"https://query1.finance.yahoo.com/v8/finance/chart/{sym}?period1={int(start.timestamp())}"
           f"&period2={int(time.time()) + 86400}&interval=1d")
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    r = json.load(urllib.request.urlopen(req, timeout=90))["chart"]["result"][0]
    return rows_from(r, tz, final, now)


def write(path, rows, tolerance_days=10):
    """Write a price file atomically. A download that starts later than the file on disk, or has fewer rows, is
    refused (a truncated answer must not shorten a long history); FORCE=1 overrides."""
    path = pathlib.Path(path)
    if path.exists() and os.environ.get("FORCE") != "1":
        with open(path) as f:
            old = [line.split(",", 1)[0] for line in f.read().splitlines()[1:] if line]
        if old and rows:
            first_old, first_new = dt.date.fromisoformat(old[0]), dt.date.fromisoformat(rows[0][0])
            if (first_new - first_old).days > tolerance_days or len(rows) < len(old) - 5:
                raise SystemExit(f"refusing to overwrite {path.name}: the download starts {first_new} with {len(rows)} rows, "
                                 f"the file starts {first_old} with {len(old)} rows (set FORCE=1 to override)")
    if not rows:
        raise SystemExit(f"refusing to write {path.name}: the download is empty")
    tmp = path.with_suffix(path.suffix + ".tmp")
    with open(tmp, "w") as f:
        f.write("date,open,high,low,close\n")
        for x in rows:
            f.write(",".join(str(v) for v in x) + "\n")
    os.replace(tmp, path)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    for name, sym in SYMBOLS.items():
        rows = fetch(sym, dt.datetime(2000, 1, 1, tzinfo=dt.timezone.utc), NY, FUTURES_FINAL)
        write(OUT / f"{name}_daily_2000.csv", rows)
        write(OUT / f"{name}_daily.csv", [x for x in rows if x[0] >= "2021-01-01"])
        print(name, len(rows), rows[0][0], "->", rows[-1][0], rows[-1][4])
    for name, (sym, tz) in INDICES.items():
        rows = fetch(sym, dt.datetime(1999, 1, 1, tzinfo=dt.timezone.utc), ZoneInfo(tz), FINAL[tz])
        write(OUT / f"{name}_daily_2000.csv", rows)
        print(name, len(rows), rows[0][0], "->", rows[-1][0], rows[-1][4])
    rows = fetch("%5EGSPC", dt.datetime(1927, 1, 1, tzinfo=dt.timezone.utc), NY, FINAL["America/New_York"])   # S&P 500 back to 1928
    write(OUT / "spx_GSPC_daily_1928.csv", rows)
    print("spx_GSPC 1928", len(rows), rows[0][0], "->", rows[-1][0])


if __name__ == "__main__":
    main()
