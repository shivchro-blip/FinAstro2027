"""Display-only clocks for TA 34 A10. No prices, votes or prediction features."""
from __future__ import annotations

import bisect
import datetime as dt
from zoneinfo import ZoneInfo

ET = ZoneInfo("America/New_York")
RULE = "ta_s34a10_sun_bharani_krittika_punarvasu_pushya"


def active(start, end, day):
    """Overlap of half-open astronomical and ET civil-day intervals."""
    midnight = dt.datetime.combine(day, dt.time(), ET)
    return start < midnight + dt.timedelta(days=1) and end > midnight


def _close_index(dates, instant):
    local = instant.astimezone(ET)
    # Same 17:00 ET proxy as backtest_gold.entry_idx and exit_idx.
    boundary = local.date() + dt.timedelta(days=int(local.hour >= 17))
    return bisect.bisect_left(dates, boundary) - 1


def plan(start, end, dates, horizon=5):
    """Describe an untruncated event using sorted daily bar dates only.

    A missing future observation must never turn a long window into an instant.
    The caller supplies observed dates only, through its reporting cutoff.
    """
    hours = (end.timestamp() - start.timestamp()) / 3600
    a, b = _close_index(dates, start), _close_index(dates, end)
    info = dict(active_from=start.astimezone(ET).isoformat(), active_until=end.astimezone(ET).isoformat(),
                score_mode="instant" if hours < 72 else "pending", entry_session=None,
                score_sessions=[], maturity_session=None, status="pending")
    if a < 0 or a + 1 >= len(dates):
        return info
    info["entry_session"] = dates[a].isoformat()
    if hours >= 72:
        # Wait for coverage of the end, unless two observed steps already
        # establish the window mode. Never infer a terminal bar from a gap.
        if b - a >= 2:
            info["score_mode"] = "window"
        if end.astimezone(ET).date() > dates[-1]:
            return info
        if b - a < 2:
            info["score_mode"] = "instant"
    if info["score_mode"] == "instant":
        b = a + horizon
    info["score_sessions"] = [x.isoformat() for x in dates[a + 1:b + 1]]
    if b < len(dates):
        info.update(maturity_session=dates[b].isoformat(), status="observed")
    return info


def describe(start, end, dates, day):
    """Daily cards are as of that ET day's close or the last bar, whichever is earlier."""
    info = plan(start, end, dates[:bisect.bisect_right(dates, day)])
    mode = {"instant": "5 observed sessions", "window": "last in-window close",
            "pending": "last in-window close if ≥2 steps, otherwise 5 sessions"}[info["score_mode"]]
    entry = info["entry_session"] or "pending"
    maturity = info["maturity_session"] or "pending"
    label = f"Active interval (ET). Score: {mode}. Entry close: {entry}. Outcome close: {maturity}."
    return info, label
