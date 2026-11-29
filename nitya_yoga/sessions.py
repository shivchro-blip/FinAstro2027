"""Versioned trading-session schedules (research conventions), built in New York local time and stored as UTC intervals.

comex_globex_v1  COMEX gold on CME Globex: Sunday 18:00 ET to Friday 17:00 ET with a daily 17:00-18:00 ET maintenance
                 halt. Closed for the session ending on New Year's Day, Good Friday and Christmas (observed). On the other
                 US federal market holidays (MLK, Presidents', Memorial, Juneteenth from 2022, Independence, Labor,
                 Thanksgiving) the session ending that day halts at 14:30 ET (13:30 CT); the day after Thanksgiving and
                 24 Dec halt at 13:45 ET (12:45 CT). NYSE days of mourning are not COMEX holidays (GC=F traded through
                 9 Jan 2025). This is a documented approximation of CME's holiday notices (the exact historical notices
                 were not available here; the 14:30 ET halt agrees with GC=F bars running past 14:00 ET on Memorial Day
                 2025); bars seen outside these hours are flagged by the data-quality report.
                 XAUUSD is an OTC instrument and does not follow COMEX hours: using them is a research convention only.
nyse_v1          NYSE: Monday-Friday 09:30-16:00 ET; NYSE holidays by rule (Juneteenth from 2022) plus the national days of
                 mourning of 5 Dec 2018 and 9 Jan 2025; 13:00 ET early closes on 3 Jul (Mon-Thu), the day after
                 Thanksgiving and 24 Dec (Mon-Thu).
Daylight saving: every boundary is a local wall-clock time converted with America/New_York, so EST/EDT is automatic.
"""
from __future__ import annotations

import bisect
import dataclasses
import datetime as dt
from zoneinfo import ZoneInfo

NY = ZoneInfo("America/New_York")
UTC = dt.timezone.utc
VERSIONS = ("comex_globex_v1", "nyse_v1")


def easter(y: int) -> dt.date:
    a, b, c = y % 19, y // 100, y % 100
    d, e = b // 4, b % 4
    f = (b + 8) // 25
    g = (b - f + 1) // 3
    h = (19 * a + b - d - g + 15) % 30
    i, k = c // 4, c % 4
    l_ = (32 + 2 * e + 2 * i - h - k) % 7
    m = (a + 11 * h + 22 * l_) // 451
    month, day = divmod(h + l_ - 7 * m + 114, 31)
    return dt.date(y, month, day + 1)


def _nth_weekday(y, month, weekday, n):
    d = dt.date(y, month, 1)
    d += dt.timedelta(days=(weekday - d.weekday()) % 7)
    return d + dt.timedelta(weeks=n - 1)


def _last_weekday(y, month, weekday):
    d = dt.date(y, month + 1, 1) - dt.timedelta(days=1) if month < 12 else dt.date(y, 12, 31)
    return d - dt.timedelta(days=(d.weekday() - weekday) % 7)


def _observed(d: dt.date, saturday_to_friday=True) -> dt.date | None:
    if d.weekday() == 5:
        return d - dt.timedelta(days=1) if saturday_to_friday else None
    if d.weekday() == 6:
        return d + dt.timedelta(days=1)
    return d


def us_holidays(y: int) -> dict:
    """NYSE full-day holidays of year y: date -> name."""
    h = {}
    ny = _observed(dt.date(y, 1, 1), saturday_to_friday=False)      # NYSE does not close on Fri 31 Dec for a Saturday New Year
    if ny:
        h[ny] = "New Year's Day"
    h[_nth_weekday(y, 1, 0, 3)] = "Martin Luther King Jr. Day"
    h[_nth_weekday(y, 2, 0, 3)] = "Presidents' Day"
    h[easter(y) - dt.timedelta(days=2)] = "Good Friday"
    h[_last_weekday(y, 5, 0)] = "Memorial Day"
    if y >= 2022:
        h[_observed(dt.date(y, 6, 19))] = "Juneteenth"
    h[_observed(dt.date(y, 7, 4))] = "Independence Day"
    h[_nth_weekday(y, 9, 0, 1)] = "Labor Day"
    h[_nth_weekday(y, 11, 3, 4)] = "Thanksgiving"
    h[_observed(dt.date(y, 12, 25))] = "Christmas"
    for d, n in ((dt.date(2018, 12, 5), "National day of mourning (G. H. W. Bush)"), (dt.date(2025, 1, 9), "National day of mourning (J. Carter)")):
        if d.year == y:
            h[d] = n
    return h


def nyse_early_closes(y: int) -> dict:
    out, hol = {}, us_holidays(y)
    j3 = dt.date(y, 7, 3)
    if j3.weekday() <= 3 and j3 not in hol:
        out[j3] = "Day before Independence Day"
    out[_nth_weekday(y, 11, 3, 4) + dt.timedelta(days=1)] = "Day after Thanksgiving"
    c24 = dt.date(y, 12, 24)
    if c24.weekday() <= 3 and c24 not in hol:
        out[c24] = "Christmas Eve"
    return out


@dataclasses.dataclass(frozen=True)
class Window:
    open_utc: dt.datetime
    close_utc: dt.datetime
    session_date: dt.date          # the NY date on which the session closes
    kind: str                      # normal | early | ...
    note: str = ""


def _local(d: dt.date, h: int, m: int = 0) -> dt.datetime:
    return dt.datetime.combine(d, dt.time(h, m), NY).astimezone(UTC)


def build(version: str, start: dt.date, end: dt.date) -> list[Window]:
    out = []
    d = start - dt.timedelta(days=7)
    hol = {}
    for y in range(d.year, end.year + 2):
        hol |= us_holidays(y)
    while d <= end + dt.timedelta(days=7):
        if d.weekday() < 5:
            if version == "nyse_v1":
                if d not in hol:
                    early = nyse_early_closes(d.year).get(d)
                    out.append(Window(_local(d, 9, 30), _local(d, 13 if early else 16), d, "early" if early else "normal", early or ""))
            elif version == "comex_globex_v1":
                name = hol.get(d)
                if name and name.startswith("National day of mourning"):
                    name = None                                              # NYSE-only closures
                if name in ("New Year's Day", "Good Friday", "Christmas"):
                    pass                                                     # no session ends on these days
                else:
                    start_local = d - dt.timedelta(days=1)                   # Monday's session opens Sunday 18:00
                    if name:
                        close, kind, note = _local(d, 14, 30), "early", f"{name}: early halt 14:30 ET"
                    elif d == _nth_weekday(d.year, 11, 3, 4) + dt.timedelta(days=1) or (d.month == 12 and d.day == 24):
                        close, kind, note = _local(d, 13, 45), "early", "early halt 13:45 ET"
                    else:
                        close, kind, note = _local(d, 17), "normal", ""
                    out.append(Window(_local(start_local, 18), close, d, kind, note))
            else:
                raise ValueError(f"unknown session version {version}")
        d += dt.timedelta(days=1)
    return out


class Schedule:
    """Open windows of one session version with lookups and trading-time arithmetic (all UTC)."""

    def __init__(self, version: str, start: dt.date, end: dt.date):
        self.version = version
        self.windows = build(version, start, end)
        self._opens = [w.open_utc for w in self.windows]
        self._closes = [w.close_utc for w in self.windows]
        cum, acc = [], 0.0
        for w in self.windows:
            cum.append(acc)
            acc += (w.close_utc - w.open_utc).total_seconds()
        self._cum = cum                      # open seconds before each window

    def window_index(self, t: dt.datetime) -> int | None:
        """Index of the window containing t (open <= t <= close), else None."""
        i = bisect.bisect_right(self._opens, t) - 1
        if i >= 0 and t <= self._closes[i]:
            return i
        return None

    def is_open(self, t: dt.datetime) -> bool:
        return self.window_index(t) is not None

    def trading_seconds_before(self, t: dt.datetime) -> float:
        """Open session seconds from the first window to t."""
        i = bisect.bisect_right(self._opens, t) - 1
        if i < 0:
            return 0.0
        return self._cum[i] + max(0.0, (min(t, self._closes[i]) - self._opens[i]).total_seconds())

    def add_trading_hours(self, t: dt.datetime, hours: float) -> dt.datetime | None:
        """The instant at which `hours` of open session time have elapsed after t (None past the schedule's end)."""
        target = self.trading_seconds_before(t) + hours * 3600.0
        i = bisect.bisect_right(self._cum, target) - 1
        while i < len(self.windows):
            if i >= 0:
                w = self.windows[i]
                inside = target - self._cum[i]
                if inside <= (w.close_utc - w.open_utc).total_seconds():
                    return w.open_utc + dt.timedelta(seconds=inside)
            i += 1
        return None

    def next_session_close(self, t: dt.datetime) -> dt.datetime | None:
        """Close of the session after the one containing t (or after the next open, if t is outside a session)."""
        i = self.window_index(t)
        j = (i + 1) if i is not None else bisect.bisect_right(self._opens, t)
        return self.windows[j].close_utc if j < len(self.windows) else None
