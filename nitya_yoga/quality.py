"""Data-quality report for one dataset. Problems are flagged with examples; nothing is deleted or altered.

Checks: duplicate timestamps; gaps longer than one bar while the session schedule says the market is open; invalid
OHLC (high below open/close, low above them, high < low); zero or negative prices; bars during declared closures
(weekend, maintenance, holidays); bars off the interval grid; missing bid/ask; abnormal spreads (bid >= ask, or a spread
over 10x its median); return outliers (|log return| over 8 robust standard deviations, using the median absolute
deviation); price discontinuities (gaps between one bar's close and the next bar's open over 1%, typical of futures
rolls); coverage by year.
"""
from __future__ import annotations

import collections
import datetime as dt

import numpy as np

from .sessions import Schedule

UTC = dt.timezone.utc


def _iso(t):
    return dt.datetime.fromtimestamp(int(t), UTC).isoformat()


def report(bars, interval_seconds: int, schedule: Schedule | None = None, max_examples: int = 25) -> dict:
    n = len(bars)
    out = dict(records=n, interval_seconds=interval_seconds, checks={}, coverage_by_year={})
    if not n:
        out["status"] = "empty"
        return out
    ts, o, h, lo, c = bars.ts_start, bars.open, bars.high, bars.low, bars.close

    def add(name, idx, detail):
        idx = list(idx)
        out["checks"][name] = dict(count=len(idx), detail=detail, examples=[_iso(ts[i]) for i in idx[:max_examples]])

    add("duplicate_timestamps", [i for i in range(1, n) if ts[i] == ts[i - 1]], "same start timestamp twice")
    ohlc = ~np.isnan(o) & ~np.isnan(h) & ~np.isnan(lo)
    bad = np.where(ohlc & ((h < np.maximum(o, c) - 1e-9) | (lo > np.minimum(o, c) + 1e-9) | (h < lo)))[0]
    add("invalid_ohlc", bad, "high below open/close, low above them, or high < low")
    add("zero_or_negative_price", np.where((c <= 0) | (ohlc & ((o <= 0) | (lo <= 0))))[0], "price <= 0")
    add("missing_bid_ask", np.where(np.isnan(bars.bid) | np.isnan(bars.ask))[0] if not np.all(np.isnan(bars.bid)) else [],
        "bid or ask missing on some bars" if not np.all(np.isnan(bars.bid)) else "source provides no bid/ask at all (see bid_ask_available)")
    out["bid_ask_available"] = bool(not np.all(np.isnan(bars.bid)))
    if out["bid_ask_available"]:
        sp = bars.ask - bars.bid
        med = np.nanmedian(sp)
        add("abnormal_spread", np.where((sp <= 0) | (sp > 10 * med))[0], f"bid >= ask or spread > 10x median ({med:.4f})")
    with np.errstate(divide="ignore", invalid="ignore"):
        lr = np.diff(np.log(np.where(c > 0, c, np.nan)))
    fin = lr[np.isfinite(lr)]
    mad = np.median(np.abs(fin - np.median(fin))) * 1.4826 if len(fin) else 0
    add("return_outliers", (np.where(np.isfinite(lr) & (np.abs(lr) > 8 * mad))[0] + 1) if mad > 0 else [], f"|log return| > 8 robust sd ({8 * mad:.5f}); flagged, not removed")
    if not bars.point_observations:
        with np.errstate(divide="ignore", invalid="ignore"):
            jump = np.abs(o[1:] / np.where(c[:-1] > 0, c[:-1], np.nan) - 1)
        add("price_discontinuity", np.where(~np.isnan(jump) & (jump > 0.01))[0] + 1, "open differs from the previous close by over 1% (e.g. futures roll)")
        add("off_grid_timestamps", np.where(ts % interval_seconds != 0)[0] if interval_seconds < 86400 else [],
            f"start not on a {interval_seconds}s grid")
    if schedule is not None:
        closed = [i for i in range(n) if not schedule.is_open(dt.datetime.fromtimestamp(int(ts[i]), UTC))
                  and not schedule.is_open(dt.datetime.fromtimestamp(int(bars.ts_end[i]), UTC))]
        add("bars_outside_session", closed, f"bar neither starts nor ends inside {schedule.version} hours"
            + (" (expected for an instrument trading outside NYSE hours: such bars are simply not executable in this session)" if schedule.version.startswith("nyse") else ""))
        if not bars.point_observations:
            gaps = []
            for i in range(1, n):
                if ts[i] - bars.ts_end[i - 1] > interval_seconds:
                    mid = dt.datetime.fromtimestamp(int((bars.ts_end[i - 1] + ts[i]) // 2), UTC)
                    if schedule.is_open(mid):
                        gaps.append(i)
            add("missing_bars_in_session", gaps, f"gap longer than one bar while {schedule.version} is open")
        else:
            days = {dt.datetime.fromtimestamp(int(t), UTC).date() for t in ts}
            exp = [w.session_date for w in schedule.windows if ts[0] <= w.close_utc.timestamp() <= ts[-1]]
            miss = sorted(d for d in exp if d not in days)
            out["checks"]["missing_sessions"] = dict(count=len(miss), detail=f"{schedule.version} session dates with no daily price",
                                                     examples=[str(d) for d in miss[:max_examples]])
    byy = collections.Counter(dt.datetime.fromtimestamp(int(t), UTC).year for t in ts)
    out["coverage_by_year"] = dict(sorted((str(k), v) for k, v in byy.items()))
    out["first"], out["last"] = _iso(ts[0]), _iso(ts[-1])
    out["volume_available"] = bool(not np.all(np.isnan(bars.volume)))
    keys = ("duplicate_timestamps", "zero_or_negative_price") + (() if bars.point_observations else ("invalid_ohlc",))
    serious = sum(out["checks"][k]["count"] for k in keys if k in out["checks"])
    if bars.point_observations and out["checks"]["invalid_ohlc"]["count"]:
        out["checks"]["invalid_ohlc"]["detail"] += " (open/high/low are not used for timed point observations; only the close is)"
    out["status"] = "fail" if serious else ("warn" if any(v["count"] for v in out["checks"].values()) else "pass")
    return out
