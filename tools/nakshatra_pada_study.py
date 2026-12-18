"""Nakshatra and pada study: do nakshatra / pada positions or their change moments move gold and silver?

    python tools/nakshatra_pada_study.py [--no-fetch]

User request (18 Dec 2026), after a zig-zag week: "look deeply into nakshatra change and pada change ... we should
fail and correct again". Outside-forecast style: nothing here becomes a rule unless it holds out of sample.

Plan, fixed before any result was seen (iteration 1, primary tests):
  States, daily (COMEX sessions 18:00-17:00 ET, settlement to settlement, 2000-11-20 onward; value held for most of
  the session, 20-minute samples):
    S1 Moon nakshatra (27)     S2 Moon pada (108)     S3 Moon navamsa sign (12)     S4 Moon pada number (1-4)
    S5 Sun nakshatra (27)      S6 Sun pada (108)      (Sun states = calendar season; read as such)
    For each: chi-square of up/down across categories, and split-half replication (does a category's excess up
    share in 2000-11 to 2013-11 predict its excess in 2013-11 to 2026-12? Spearman rho, permutation p).
  Change moments, hourly (Yahoo COMEX hourly bars, kept and extended in build/pdfref/backtest/*_hourly.csv):
    E1 Moon nakshatra change   E2 Moon pada change
    For h = 1, 2, 3, 6 hours: reversal share (sign of the h hours before the event bar vs the h hours after it),
    post-event |move| and post-event up share, each against all bars of the same hour of the week; and swing
    points (hourly close highest/lowest within +-6 bars) within one bar of a change.
  Change moments, daily (2000-2026; entry = last close before the event, section 6):
    E3 Sun nakshatra change  E4 Sun pada change  E5 Mercury, E6 Venus, E7 Mars nakshatra change
    5-session reversal, 5-session |move| vs the year's normal, and daily swing points (+-5 sessions) within one
    session of the event.
  All iteration-1 p-values go into one Benjamini-Hochberg family.
Iteration 2 (refinements; chosen on the first half of each data set only, then scored once on the second half):
    R1 gandanta Moon crossings (Revati/Ashwini, Ashlesha/Magha, Jyeshtha/Mula)   R2 lord of the nakshatra entered
    (benefic Jupiter/Venus/Mercury/Moon vs malefic Saturn/Mars/Rahu/Ketu/Sun)   R3 changes inside the COMEX pit
    hours (08:20-13:30 ET) vs outside   R4 nakshatra nature class (fixed, movable, fierce, mixed, swift, soft,
    sharp)   R5 Moon in a vargottama pada.
Iteration 3 (fixed after iteration 2 failed; user's zig-zag idea):
    T  Tara bala of the Moon counted from the nakshatra of each gold karaka (Sun, Mars, Jupiter; user's karaka notes):
       tara = ((Moon nakshatra - karaka nakshatra) mod 27) mod 9 + 1; good 2, 4, 6, 8, 9; bad 3, 5, 7; 1 janma.
       The tara steps about once a day, so good and bad sessions alternate. Claim tested: good -> up, bad -> down;
       one test per karaka, trained 2000-2013 and confirmed 2013-2026 (the claim is classical, so both halves count).
    F  Moon pada and nakshatra changes on 5-minute bars (Yahoo, last 60 days): reversal over 15, 30 and 60 minutes.
Silver focus (user, 18 Dec 2026: "check the same nakshatra pattern for silver separately"; fixed before running):
    Silver's rulers in TA pp.31-39 are the Moon and Jupiter, its sign Cancer. These are rulership tables, not dated
    rules (catalogue entry: not applied as rules), so the hypotheses below are derived and stay research only:
    V1 Moon in its own nakshatras (Rohini, Hasta, Shravana) -> silver up
    V2 Moon in Cancer (Punarvasu 4, Pushya, Ashlesha) -> silver up
    V3 Moon in Jupiter's nakshatras (Punarvasu, Vishakha, Purva Bhadrapada) -> silver up
    V4 Moon's tara from Jupiter's nakshatra: good -> up, bad -> down
    V5 hourly: silver up in the 1, 2, 3 and 6 hours after the Moon enters a V1 or V3 nakshatra
    V6 (guard, added after seeing the table): count nakshatras >= 3 points from base on the same side in
       both halves, against a binomial null
    plus silver's 27-nakshatra table with both halves. Gold is shown beside each for comparison only.
Sidereal Lahiri (Swiss Ephemeris, pinned files), geocentric apparent. Market prices and astrology only.
Writes build/pdfref/nakshatra_pada_study_ET.json.
"""
from __future__ import annotations

import bisect
import csv
import datetime as dt
import json
import math
import pathlib
import random
import sys
import time
import urllib.request
from collections import Counter, defaultdict
from zoneinfo import ZoneInfo

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import swisseph as swe  # noqa: E402
from finastro import ephem as E  # noqa: E402

BT = ROOT / "build" / "pdfref" / "backtest"
OUT = ROOT / "build" / "pdfref" / "nakshatra_pada_study_ET.json"
NY = ZoneInfo("America/New_York")
UTC = dt.timezone.utc
FL = swe.FLG_SWIEPH | swe.FLG_SIDEREAL | swe.FLG_SPEED
NAK = 360 / 27
PADA = 360 / 108
NAKS = list(E.NAKSHATRAS)
LORDS = ["Ketu", "Venus", "Sun", "Moon", "Mars", "Rahu", "Jupiter", "Saturn", "Mercury"]
BENEFIC = {"Jupiter", "Venus", "Mercury", "Moon"}
# Muhurta nature classes (Muhurta Chintamani / BPHS tradition)
NATURE = {"fixed": {3, 11, 20, 25}, "movable": {6, 14, 21, 22, 23}, "fierce": {1, 9, 10, 19, 24},
          "mixed": {2, 15}, "swift": {0, 7, 12}, "soft": {4, 13, 16, 26}, "sharp": {5, 8, 17, 18}}
GANDANTA = {(26, 0), (8, 9), (17, 18)}          # (from, to) nakshatra indices at water-fire sign junctions
START = dt.datetime(2000, 11, 1, tzinfo=UTC)
END = dt.datetime(2027, 1, 1, tzinfo=UTC)
SPLIT_DAILY = dt.date(2013, 11, 20)
SYMS = {"gold": ("GC%3DF", "gold_GC_F"), "silver": ("SI%3DF", "silver_SI_F")}


# ---------------------------------------------------------------- prices
def fetch_hourly(name):
    sym, stem = SYMS[name]
    path = BT / f"{stem}_hourly.csv"
    old = {}
    if path.exists():
        for r in csv.DictReader(open(path)):
            old[r["utc"]] = r
    url = f"https://query1.finance.yahoo.com/v8/finance/chart/{sym}?range=730d&interval=60m"
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    for k in range(4):
        try:
            res = json.load(urllib.request.urlopen(req, timeout=60))["chart"]["result"][0]
            break
        except Exception:
            time.sleep(2 ** k)
    else:
        raise SystemExit(f"hourly download failed for {name}")
    q = res["indicators"]["quote"][0]
    now = dt.datetime.now(UTC)
    for i, t in enumerate(res["timestamp"]):
        o, h, lo, c = q["open"][i], q["high"][i], q["low"][i], q["close"][i]
        st = dt.datetime.fromtimestamp(t, UTC)
        if None in (o, h, lo, c) or st + dt.timedelta(hours=1) > now:
            continue                                     # incomplete or still-forming bar
        old[st.strftime("%Y-%m-%dT%H:%M:%SZ")] = dict(utc=st.strftime("%Y-%m-%dT%H:%M:%SZ"), open=o, high=h, low=lo, close=c)
    rows = [old[k] for k in sorted(old)]
    tmp = path.with_suffix(".tmp")
    with open(tmp, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["utc", "open", "high", "low", "close"])
        w.writeheader()
        w.writerows(rows)
    tmp.replace(path)
    return len(rows)


def load_hourly(name):
    rows = list(csv.DictReader(open(BT / f"{SYMS[name][1]}_hourly.csv")))
    return [(dt.datetime.strptime(r["utc"], "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=UTC), float(r["open"]), float(r["close"])) for r in rows]


def load_daily(name):
    r = list(csv.reader(open(BT / f"{SYMS[name][1]}_daily_2000.csv")))[1:]
    return [(dt.date.fromisoformat(x[0]), float(x[4])) for x in r if x[4]]


# ---------------------------------------------------------------- astronomy
def jd(t): return swe.julday(t.year, t.month, t.day, t.hour + t.minute / 60 + t.second / 3600)
def fromjd(j):
    y, m, d, h = swe.revjul(j)
    return (dt.datetime(y, m, d, tzinfo=UTC) + dt.timedelta(hours=h)).replace(microsecond=0)
def lon(j, b): return E.calc_ut_checked(j, b, FL)[0][0]


def change_events(body, unit, step_h, start=START, end=END):
    """Every crossing of a multiple of `unit` degrees by `body` (direct or retrograde), bisected to 1 s."""
    out = []
    j, j1, st = jd(start), jd(end), step_h / 24
    prev = lon(j, body)
    while j < j1:
        k = j + st
        cur = lon(k, body)
        a, b = int(prev // unit), int(cur // unit)
        if a != b:
            fwd = ((cur - prev) % 360) < 180
            bnd = (b if fwd else a) * unit % 360
            lo, hi = j, k
            f = lambda x: ((lon(x, body) - bnd + 180) % 360) - 180
            flo = f(lo)
            while (hi - lo) * 86400 > 1:
                m = (lo + hi) / 2
                fm = f(m)
                if (fm > 0) == (flo > 0):
                    lo, flo = m, fm
                else:
                    hi = m
            out.append(dict(t=fromjd((lo + hi) / 2), frm=a % int(round(360 / unit)), to=b % int(round(360 / unit)), fwd=fwd))
        j, prev = k, cur
    return out


def grid(start, end, step_min=20):
    """Moon and Sun sidereal longitude on a regular grid (for session states). Samples sit mid-way in 20-minute bins
    (hh:10, hh:30, hh:50), so a 23-hour session has 69 samples and its majority value can never tie."""
    t, out = start + dt.timedelta(minutes=step_min // 2), {}
    while t <= end:
        j = jd(t)
        out[t] = (lon(j, swe.MOON), lon(j, swe.SUN))
        t += dt.timedelta(minutes=step_min)
    return out


# ---------------------------------------------------------------- statistics
def bh(ps):
    idx = sorted(range(len(ps)), key=lambda i: ps[i])
    q = [0.0] * len(ps)
    run = 1.0
    for r in range(len(ps) - 1, -1, -1):
        i = idx[r]
        run = min(run, ps[i] * len(ps) / (r + 1))
        q[i] = min(1.0, run)
    return q


def chi2_sf(x, k):
    """Upper tail of chi-square with k dof (Wilson-Hilferty)."""
    if k <= 0:
        return 1.0
    z = ((x / k) ** (1 / 3) - (1 - 2 / (9 * k))) / math.sqrt(2 / (9 * k))
    return 0.5 * math.erfc(z / math.sqrt(2))


def two_prop(k1, n1, k2, n2):
    if not n1 or not n2:
        return float("nan"), 1.0
    p = (k1 + k2) / (n1 + n2)
    se = math.sqrt(p * (1 - p) * (1 / n1 + 1 / n2))
    z = (k1 / n1 - k2 / n2) / se if se else 0.0
    return z, math.erfc(abs(z) / math.sqrt(2))


def spearman(a, b):
    def rank(v):
        o = sorted(range(len(v)), key=lambda i: v[i])
        r = [0.0] * len(v)
        for pos, i in enumerate(o):
            r[i] = pos
        return r
    ra, rb = rank(a), rank(b)
    n = len(a)
    ma, mb = sum(ra) / n, sum(rb) / n
    num = sum((x - ma) * (y - mb) for x, y in zip(ra, rb))
    den = math.sqrt(sum((x - ma) ** 2 for x in ra) * sum((y - mb) ** 2 for y in rb))
    return num / den if den else 0.0


def category_test(rows, key, label, seed=7):
    """rows: dicts with 'cat', 'up' (bool), 'base' (year base), 'date'. Chi-square homogeneity and split-half rho."""
    cats = sorted({r["cat"] for r in rows}, key=str)
    tab = {}
    for c in cats:
        rr = [r for r in rows if r["cat"] == c]
        k = sum(r["up"] for r in rr)
        e = sum(r["base"] for r in rr)
        tab[c] = dict(n=len(rr), up=round(100 * k / len(rr), 1), exp=round(100 * e / len(rr), 1),
                      z=round((k - e) / math.sqrt(sum(r["base"] * (1 - r["base"]) for r in rr)), 2))
    n = len(rows)
    pu = sum(r["up"] for r in rows) / n
    x2 = 0.0
    for c in cats:
        rr = [r for r in rows if r["cat"] == c]
        k = sum(r["up"] for r in rr)
        e1 = len(rr) * pu
        x2 += (k - e1) ** 2 / e1 + ((len(rr) - k) - len(rr) * (1 - pu)) ** 2 / (len(rr) * (1 - pu))
    p_chi = chi2_sf(x2, len(cats) - 1)

    def excess(sub):
        v = []
        for c in cats:
            rr = [r for r in sub if r["cat"] == c]
            v.append((sum(r["up"] for r in rr) - sum(r["base"] for r in rr)) / max(1, len(rr)))
        return v
    h1 = [r for r in rows if r["date"] < SPLIT_DAILY]
    h2 = [r for r in rows if r["date"] >= SPLIT_DAILY]
    e1, e2 = excess(h1), excess(h2)
    rho = spearman(e1, e2)
    rnd = random.Random(seed)
    perm = 0
    for _ in range(2000):
        s = e2[:]
        rnd.shuffle(s)
        perm += spearman(e1, s) >= rho
    best = sorted(tab.items(), key=lambda kv: -kv[1]["z"])
    return dict(test=label, categories=len(cats), sessions=n, chi2=round(x2, 1), p_chi2=round(p_chi, 4),
                split_half_rho=round(rho, 3), p_rho=round((perm + 1) / 2001, 4),
                top3=[(str(c), v) for c, v in best[:3]], bottom3=[(str(c), v) for c, v in best[-3:]], table={str(c): v for c, v in tab.items()})


# ---------------------------------------------------------------- hourly event study
def hourly_event_study(bars, events, label, hs=(1, 2, 3, 6), sel=None, bar=dt.timedelta(hours=1), swing_n=6):
    """bars: [(start_utc, open, close)]. events: [{'t': utc}]. Returns reversal/vol/direction vs same hour-of-week."""
    starts = [b[0] for b in bars]
    idx = {b[0]: i for i, b in enumerate(bars)}

    def contiguous(i, j):
        return 0 <= i and j < len(bars) and (bars[j][0] - bars[i][0]) == bar * (j - i)

    def windows(k, h):
        # pre: h bars ending before bar k; post: h bars after bar k
        if not contiguous(k - h, k + h):
            return None
        pre = bars[k - 1][2] / bars[k - h][1] - 1
        post = bars[k + h][2] / bars[k + 1][1] - 1
        return pre, post
    ev_bars = set()
    for e in events:
        k = bisect.bisect_right(starts, e["t"]) - 1
        if k >= 0 and bars[k][0] <= e["t"] < bars[k][0] + bar:
            if sel is None or sel(e):
                ev_bars.add(k)
    out = dict(test=label, events_in_bars=len(ev_bars), horizons={})
    how = lambda k: bars[k][0].astimezone(NY).weekday() * 24 + bars[k][0].astimezone(NY).hour
    for h in hs:
        base = defaultdict(lambda: [0, 0, 0.0, 0, 0])      # n, reversals, sum|post|, ups, nonzero
        evs = []
        for k in range(len(bars)):
            w = windows(k, h)
            if not w or w[0] == 0 or w[1] == 0:
                continue
            if k in ev_bars:
                evs.append((k, w))
            else:
                b = base[how(k)]
                b[0] += 1
                b[1] += (w[0] > 0) != (w[1] > 0)
                b[2] += abs(w[1])
                b[3] += w[1] > 0
        if not evs:
            continue
        rev = sum((w[0] > 0) != (w[1] > 0) for _, w in evs)
        exp_rev = sum(base[how(k)][1] / base[how(k)][0] for k, _ in evs if base[how(k)][0])
        var_rev = sum((base[how(k)][1] / base[how(k)][0]) * (1 - base[how(k)][1] / base[how(k)][0]) for k, _ in evs if base[how(k)][0])
        ups = sum(w[1] > 0 for _, w in evs)
        exp_up = sum(base[how(k)][3] / base[how(k)][0] for k, _ in evs if base[how(k)][0])
        var_up = sum((base[how(k)][3] / base[how(k)][0]) * (1 - base[how(k)][3] / base[how(k)][0]) for k, _ in evs if base[how(k)][0])
        vol = sum(abs(w[1]) for _, w in evs)
        exp_vol = sum(base[how(k)][2] / base[how(k)][0] for k, _ in evs if base[how(k)][0])
        resid = [abs(w[1]) - base[how(k)][2] / base[how(k)][0] for k, w in evs if base[how(k)][0]]
        mr = sum(resid) / len(resid)
        sd = math.sqrt(sum((x - mr) ** 2 for x in resid) / max(1, len(resid) - 1))
        zr = (rev - exp_rev) / math.sqrt(var_rev) if var_rev else 0
        zu = (ups - exp_up) / math.sqrt(var_up) if var_up else 0
        zv = mr / (sd / math.sqrt(len(resid))) if sd else 0
        out["horizons"][h] = dict(n=len(evs), reversal=round(100 * rev / len(evs), 1), reversal_expected=round(100 * exp_rev / len(evs), 1),
                                  z_rev=round(zr, 2), p_rev=round(math.erfc(abs(zr) / math.sqrt(2)), 4),
                                  up_after=round(100 * ups / len(evs), 1), up_expected=round(100 * exp_up / len(evs), 1), z_up=round(zu, 2),
                                  p_up=round(math.erfc(abs(zu) / math.sqrt(2)), 4),
                                  vol_ratio=round(vol / exp_vol, 3) if exp_vol else None, z_vol=round(zv, 2), p_vol=round(math.erfc(abs(zv) / math.sqrt(2)), 4))
    # swing points: close extreme within +-6 contiguous bars
    sw, near_sw, all_n, near_all = 0, 0, 0, 0
    evset = ev_bars
    for k in range(swing_n, len(bars) - swing_n):
        if not contiguous(k - swing_n, k + swing_n):
            continue
        all_n += 1
        near = any(j in evset for j in (k - 1, k, k + 1))
        near_all += near
        win = [bars[j][2] for j in range(k - swing_n, k + swing_n + 1)]
        if bars[k][2] == max(win) or bars[k][2] == min(win):
            sw += 1
            near_sw += near
    z, p = two_prop(near_sw, sw, near_all - near_sw, all_n - sw) if sw else (0, 1)
    out["swing"] = dict(swings=sw, swings_near_event=round(100 * near_sw / sw, 1) if sw else None,
                        bars_near_event=round(100 * near_all / all_n, 1) if all_n else None, z=round(z, 2), p=round(p, 4))
    return out


# ---------------------------------------------------------------- daily event study
def daily_event_study(series, events, label, sel=None):
    """series: [(date, close)]; event counts from the first session whose 17:00 ET close is after it."""
    dates = [d for d, _ in series]
    close = [c for _, c in series]
    yr = lambda d: d.year if (d.month, d.day) >= (11, 20) else d.year - 1
    # base by year: 5-session reversal share and mean |5-session move|
    base = defaultdict(lambda: [0, 0, 0.0])
    def win(i):
        if i - 6 < 0 or i + 4 >= len(close):
            return None
        return close[i - 1] / close[i - 6] - 1, close[i + 4] / close[i - 1] - 1
    for i in range(len(close)):
        w = win(i)
        if w and w[0] and w[1]:
            b = base[yr(dates[i])]
            b[0] += 1
            b[1] += (w[0] > 0) != (w[1] > 0)
            b[2] += abs(w[1])
    idx = []
    for e in events:
        if sel and not sel(e):
            continue
        et = e["t"].astimezone(NY)
        d = et.date() if et.time() < dt.time(17) else et.date() + dt.timedelta(days=1)
        i = bisect.bisect_left(dates, d)
        if i < len(dates) and dates[0] + dt.timedelta(days=10) < d:
            idx.append(i)
    idx = sorted(set(idx))
    ev = [(i, win(i)) for i in idx if win(i) and win(i)[0] and win(i)[1]]
    rev = sum((w[0] > 0) != (w[1] > 0) for _, w in ev)
    exp = sum(base[yr(dates[i])][1] / base[yr(dates[i])][0] for i, _ in ev)
    var = sum((base[yr(dates[i])][1] / base[yr(dates[i])][0]) * (1 - base[yr(dates[i])][1] / base[yr(dates[i])][0]) for i, _ in ev)
    vol = sum(abs(w[1]) for _, w in ev)
    evol = sum(base[yr(dates[i])][2] / base[yr(dates[i])][0] for i, _ in ev)
    resid = [abs(w[1]) - base[yr(dates[i])][2] / base[yr(dates[i])][0] for i, w in ev]
    mr = sum(resid) / len(resid)
    sd = math.sqrt(sum((x - mr) ** 2 for x in resid) / max(1, len(resid) - 1))
    zr = (rev - exp) / math.sqrt(var) if var else 0
    zv = mr / (sd / math.sqrt(len(resid))) if sd else 0
    sw = near = alln = nearall = 0
    evs = set(idx)
    for i in range(5, len(close) - 5):
        alln += 1
        nr = any(j in evs for j in (i - 1, i, i + 1))
        nearall += nr
        w = close[i - 5:i + 6]
        if close[i] == max(w) or close[i] == min(w):
            sw += 1
            near += nr
    zs, ps = two_prop(near, sw, nearall - near, alln - sw)
    return dict(test=label, events=len(ev), reversal=round(100 * rev / len(ev), 1), reversal_expected=round(100 * exp / len(ev), 1),
                z_rev=round(zr, 2), p_rev=round(math.erfc(abs(zr) / math.sqrt(2)), 4), vol_ratio=round(vol / evol, 3), z_vol=round(zv, 2),
                p_vol=round(math.erfc(abs(zv) / math.sqrt(2)), 4),
                swing=dict(swings=sw, near_event=round(100 * near / sw, 1), bars_near_event=round(100 * nearall / alln, 1), z=round(zs, 2), p=round(ps, 4)))


# ---------------------------------------------------------------- main
def main():
    E.init()
    if "--no-fetch" not in sys.argv:
        for m in SYMS:
            print(m, "hourly bars:", fetch_hourly(m), flush=True)
    t0 = time.time()
    ev = dict(
        moon_nak=change_events(swe.MOON, NAK, 1.0), moon_pada=change_events(swe.MOON, PADA, 0.5),
        sun_nak=change_events(swe.SUN, NAK, 24.0), sun_pada=change_events(swe.SUN, PADA, 24.0),
        mercury_nak=change_events(swe.MERCURY, NAK, 12.0), venus_nak=change_events(swe.VENUS, NAK, 12.0), mars_nak=change_events(swe.MARS, NAK, 24.0))
    print("events", {k: len(v) for k, v in ev.items()}, f"{time.time() - t0:.0f}s", flush=True)

    daily = {m: load_daily(m) for m in SYMS}
    hourly = {m: load_hourly(m) for m in SYMS}
    res = dict(made=dt.datetime.now(NY).strftime("%Y-%m-%d %H:%M ET"), plan=__doc__.split("Plan, fixed")[1].split("Sidereal")[0].strip(),
               data={m: dict(daily=f"{daily[m][0][0]} to {daily[m][-1][0]} ({len(daily[m])})",
                             hourly=f"{hourly[m][0][0]:%Y-%m-%d %H:%M} to {hourly[m][-1][0]:%Y-%m-%d %H:%M} UTC ({len(hourly[m])})") for m in SYMS},
               events={k: len(v) for k, v in ev.items()}, iteration1=[], iteration2=[])

    # session states
    g = grid(START, END)
    gkeys = sorted(g)
    def session_state(d0, d1):
        a = dt.datetime.combine(d0, dt.time(18), NY).astimezone(UTC)
        b = dt.datetime.combine(d1, dt.time(17), NY).astimezone(UTC)
        i = bisect.bisect_left(gkeys, a)
        j = bisect.bisect_left(gkeys, b)
        cnt = defaultdict(Counter)
        for t in gkeys[i:j]:
            mo, su = g[t]
            cnt["moon_nak"][int(mo // NAK)] += 1
            cnt["moon_pada"][int(mo // PADA)] += 1
            cnt["sun_nak"][int(su // NAK)] += 1
            cnt["sun_pada"][int(su // PADA)] += 1
        return {k: c.most_common(1)[0][0] for k, c in cnt.items()}
    rows = {}
    for m in SYMS:
        ser = daily[m]
        yrb = defaultdict(lambda: [0, 0])
        tmp = []
        for (d0, c0), (d1, c1) in zip(ser, ser[1:]):
            if d1 < dt.date(2000, 11, 20) or c1 == c0:
                continue
            y = d1.year if (d1.month, d1.day) >= (11, 20) else d1.year - 1
            yrb[y][0] += 1
            yrb[y][1] += c1 > c0
            tmp.append((d0, d1, c1 > c0, y))
        rows[m] = [dict(date=d1, up=up, base=yrb[y][1] / yrb[y][0], st=session_state(d0, d1)) for d0, d1, up, y in tmp]
    print("session states", f"{time.time() - t0:.0f}s", flush=True)

    fam = []
    for m in SYMS:
        R = rows[m]
        for key, lab, f in (("moon_nak", "S1 Moon nakshatra", lambda v: NAKS[v]), ("moon_pada", "S2 Moon pada", lambda v: f"{NAKS[v // 4]} {v % 4 + 1}"),
                            ("moon_pada", "S3 Moon navamsa sign", lambda v: v % 12), ("moon_pada", "S4 Moon pada number", lambda v: v % 4 + 1),
                            ("sun_nak", "S5 Sun nakshatra (season)", lambda v: NAKS[v]), ("sun_pada", "S6 Sun pada (season)", lambda v: f"{NAKS[v // 4]} {v % 4 + 1}")):
            rr = [dict(date=r["date"], up=r["up"], base=r["base"], cat=f(r["st"][key])) for r in R]
            t = category_test(rr, key, f"{lab} - {m}")
            fam.append((t, "p_chi2"))
            fam.append((t, "p_rho"))
            res["iteration1"].append(t)
        # daily events
        for key, lab in (("sun_nak", "E3 Sun nakshatra change"), ("sun_pada", "E4 Sun pada change"), ("mercury_nak", "E5 Mercury nakshatra change"),
                         ("venus_nak", "E6 Venus nakshatra change"), ("mars_nak", "E7 Mars nakshatra change")):
            t = daily_event_study(daily[m], ev[key], f"{lab} - {m}")
            for p in ("p_rev", "p_vol"):
                fam.append((t, p))
            fam.append((t["swing"], "p"))
            res["iteration1"].append(t)
        # hourly events
        for key, lab in (("moon_nak", "E1 Moon nakshatra change (hourly)"), ("moon_pada", "E2 Moon pada change (hourly)")):
            t = hourly_event_study(hourly[m], ev[key], f"{lab} - {m}")
            for h, v in t["horizons"].items():
                for p in ("p_rev", "p_up", "p_vol"):
                    fam.append((v, p))
            fam.append((t["swing"], "p"))
            res["iteration1"].append(t)
    qs = bh([d[p] for d, p in fam])
    for (d, p), q in zip(fam, qs):
        d["q" + p[1:]] = round(q, 4)
    res["iteration1_family"] = dict(tests=len(fam), min_p=min(d[p] for d, p in fam), min_q=round(min(qs), 4),
                                    passing_q05=[(d.get("test", ""), p) for (d, p), q in zip(fam, qs) if q < 0.05])
    print("iteration 1 done", res["iteration1_family"], f"{time.time() - t0:.0f}s", flush=True)

    # ---------------- iteration 2: refinements, chosen on the first half, scored on the second
    refinements = {
        "R1 gandanta crossing": lambda e: (e["frm"], e["to"]) in GANDANTA or (e["to"], e["frm"]) in GANDANTA,
        "R2 entering a benefic-lord nakshatra": lambda e: LORDS[e["to"] % 9] in BENEFIC,
        "R2 entering a malefic-lord nakshatra": lambda e: LORDS[e["to"] % 9] not in BENEFIC,
        "R3 change in pit hours 08:20-13:30 ET": lambda e: dt.time(8, 20) <= e["t"].astimezone(NY).time() < dt.time(13, 30),
        "R3 change outside pit hours": lambda e: not (dt.time(8, 20) <= e["t"].astimezone(NY).time() < dt.time(13, 30)),
    }
    for nat, s in NATURE.items():
        refinements[f"R4 entering a {nat} nakshatra"] = (lambda s: lambda e: e["to"] in s)(s)
    for m in SYMS:
        H = hourly[m]
        mid = H[len(H) // 2][0]
        first = [b for b in H if b[0] < mid]
        second = [b for b in H if b[0] >= mid]
        cands = []
        for name, sel in refinements.items():
            for key in ("moon_nak",):
                tr = hourly_event_study(first, ev[key], f"{name} - {m} (train)", sel=sel)
                for h, v in tr["horizons"].items():
                    for metric in ("rev", "up", "vol"):
                        cands.append((v[f"p_{metric}"], name, key, h, metric, v))
        cands.sort(key=lambda c: c[0])
        pick = cands[:3]                                  # the three best on the training half
        for p, name, key, h, metric, v in pick:
            te = hourly_event_study(second, ev[key], f"{name} - {m} (test)", hs=(h,), sel=refinements[name])
            res["iteration2"].append(dict(market=m, data="hourly", refinement=name, horizon_h=h, metric=metric, candidates_tried=len(cands),
                                          train=dict(first=f"{first[0][0]:%Y-%m-%d}", last=f"{first[-1][0]:%Y-%m-%d}", **v),
                                          test=dict(first=f"{second[0][0]:%Y-%m-%d}", last=f"{second[-1][0]:%Y-%m-%d}", **te["horizons"].get(h, {}))))
        # daily refinements on Moon-nakshatra state classes and vargottama
        R = rows[m]
        def cls_rows(fn):
            return [dict(date=r["date"], up=r["up"], base=r["base"], cat=fn(r["st"])) for r in R]
        fams = {
            "R2 Moon nakshatra lord benefic/malefic": lambda s: "benefic" if LORDS[s["moon_nak"] % 9] in BENEFIC else "malefic",
            "R2 Moon nakshatra lord": lambda s: LORDS[s["moon_nak"] % 9],
            "R4 Moon nakshatra nature": lambda s: next((k for k, v in NATURE.items() if s["moon_nak"] in v), "?"),
            "R5 Moon vargottama pada": lambda s: "vargottama" if (s["moon_pada"] % 12) == (s["moon_pada"] // 9) else "not",
            "R1 Moon in a gandanta pada (last of Revati/Ashlesha/Jyeshtha or first of Ashwini/Magha/Mula)":
                lambda s: "gandanta" if s["moon_pada"] in {107, 0, 35, 36, 71, 72} else "not",
        }
        for name, fn in fams.items():
            rr = cls_rows(fn)
            tr = [r for r in rr if r["date"] < SPLIT_DAILY]
            te = [r for r in rr if r["date"] >= SPLIT_DAILY]
            def excess(sub):
                o = {}
                for c in sorted({r["cat"] for r in sub}, key=str):
                    x = [r for r in sub if r["cat"] == c]
                    k = sum(r["up"] for r in x)
                    e = sum(r["base"] for r in x)
                    v = sum(r["base"] * (1 - r["base"]) for r in x)
                    o[c] = dict(n=len(x), up=round(100 * k / len(x), 1), exp=round(100 * e / len(x), 1), z=round((k - e) / math.sqrt(v), 2))
                return o
            a, b = excess(tr), excess(te)
            best = max(a, key=lambda c: abs(a[c]["z"]))
            zt = b.get(best, {}).get("z", 0)
            same_dir = (zt > 0) == (a[best]["z"] > 0)
            res["iteration2"].append(dict(market=m, data="daily", refinement=name, picked_on_train=str(best), train=a[best], test=b.get(best),
                                          test_p_one_sided=round(0.5 * math.erfc((zt if a[best]["z"] > 0 else -zt) / math.sqrt(2)), 4),
                                          held=same_dir and abs(zt) >= 1.645, all_train=a, all_test=b))
    tp = [r.get("test_p_one_sided") if r["data"] == "daily" else r["test"].get(f"p_{r['metric']}") for r in res["iteration2"]]
    qs2 = bh([p if p is not None else 1.0 for p in tp])
    for r, q in zip(res["iteration2"], qs2):
        r["test_q"] = round(q, 4)
    res["iteration3"] = iteration3(rows, ev, t0)
    res["forward_checks"] = FORWARD
    res["silver_focus"] = silver_focus(rows, ev, hourly)
    OUT.write_text(json.dumps(res, indent=1, default=str) + "\n")
    print("written", OUT.relative_to(ROOT), f"{time.time() - t0:.0f}s")


# Leads written down on 18 Dec 2026 before any later data existed; score them only on bars after that date.
FORWARD = [
    dict(lead="Silver falls in the 60 minutes after a Moon pada change (5-minute bars)",
         seen="9 Oct - 18 Dec 2026: up 35.9% of 153 changes vs 45.3% for the same hours (p 0.017, one of 36 five-minute tests, not corrected)",
         check="bars from 19 Dec 2026 onward, once at least 150 new changes are in market hours (about mid-February 2027)",
         passes_if="up share at least 5 points below the same-hour rate with one-sided p < 0.05"),
    dict(lead="Moon's tara counted from the Sun's nakshatra: good taras (2, 4, 6, 8, 9) rise more often than bad ones (3, 5, 7)",
         seen="gold 55.0% vs 51.3% in 2000-2013 (p 0.024), then 52.9% vs 51.7% in 2013-2026 (p 0.27); silver the same shape",
         check="COMEX sessions from 19 Dec 2026 to 18 Dec 2027",
         passes_if="good minus bad at least 3 points on gold with one-sided p < 0.05"),
    dict(lead="Silver by Moon nakshatra: Uttara Bhadrapada and Chitra sessions up more often; Pushya, Jyeshtha, Mrigashira and Hasta less often",
         seen="the six nakshatras at least 3 points from base on the same side in both 2000-2013 and 2013-2026; 6 found vs 3.5 by chance (p 0.13), so not significant",
         check="COMEX silver sessions from 19 Dec 2026 onward; about 55 such sessions a year, so judge after two years (Dec 2028)",
         passes_if="the two 'up' nakshatras beat base and the four 'down' ones fall below it, pooled, each side with one-sided p < 0.05"),
]


MOON_OWN = {3, 12, 21}
JUP_OWN = {6, 15, 24}


def silver_focus(rows, ev, hourly):
    """Silver-specific nakshatra checks (V1-V5) and silver's per-nakshatra table by half."""
    out = dict(note="Derived from TA rulership tables (silver: Moon, Jupiter; Cancer), not from dated rules; research only.",
               states=[], tara_from_jupiter=None, hourly=[], nakshatra_table={})
    jup = {}
    for m in SYMS:
        for r in rows[m]:
            if r["date"] not in jup:
                jup[r["date"]] = int(lon(jd(dt.datetime.combine(r["date"], dt.time(4, 30), NY).astimezone(UTC)), swe.JUPITER) // NAK)
    preds = {"V1 Moon in its own nakshatras (Rohini, Hasta, Shravana)": lambda st: st["moon_nak"] in MOON_OWN,
             "V2 Moon in Cancer (Punarvasu 4, Pushya, Ashlesha)": lambda st: 27 <= st["moon_pada"] <= 35,
             "V3 Moon in Jupiter's nakshatras (Punarvasu, Vishakha, Purva Bhadrapada)": lambda st: st["moon_nak"] in JUP_OWN}
    halves = (("2000-2013", lambda d: d < SPLIT_DAILY), ("2013-2026", lambda d: d >= SPLIT_DAILY), ("all", lambda d: True))
    for name, f in preds.items():
        row = dict(test=name)
        for m in ("silver", "gold"):
            for hn, cond in halves:
                x = [r for r in rows[m] if cond(r["date"]) and f(r["st"])]
                k = sum(r["up"] for r in x)
                e = sum(r["base"] for r in x)
                v = sum(r["base"] * (1 - r["base"]) for r in x)
                z = (k - e) / math.sqrt(v)
                row[f"{m} {hn}"] = dict(n=len(x), up=round(100 * k / len(x), 1), expected=round(100 * e / len(x), 1),
                                        z=round(z, 2), p_up=round(0.5 * math.erfc(z / math.sqrt(2)), 4))
        out["states"].append(row)
    row = dict(test="V4 Moon's tara from Jupiter's nakshatra (good up, bad down)")
    for m in ("silver", "gold"):
        for hn, cond in halves:
            g = [r for r in rows[m] if cond(r["date"]) and tara(r["st"]["moon_nak"], jup[r["date"]]) in GOOD]
            b = [r for r in rows[m] if cond(r["date"]) and tara(r["st"]["moon_nak"], jup[r["date"]]) in BAD]
            kg, kb = sum(r["up"] for r in g), sum(r["up"] for r in b)
            z, _ = two_prop(kg, len(g), kb, len(b))
            row[f"{m} {hn}"] = dict(good_n=len(g), good_up=round(100 * kg / len(g), 1), bad_n=len(b), bad_up=round(100 * kb / len(b), 1),
                                    z=round(z, 2), p_one_sided=round(0.5 * math.erfc(z / math.sqrt(2)), 4))
    out["tara_from_jupiter"] = row
    ps = [r["silver 2013-2026"]["p_up"] for r in out["states"]] + [row["silver 2013-2026"]["p_one_sided"]]
    for r, q in zip(out["states"] + [row], bh(ps)):
        r["silver_test_half_q"] = round(q, 4)
    for name, sel in (("V5 Moon enters its own nakshatra", lambda e: e["to"] in MOON_OWN),
                      ("V5 Moon enters a Jupiter nakshatra", lambda e: e["to"] in JUP_OWN)):
        for m in ("silver", "gold"):
            out["hourly"].append(hourly_event_study(hourly[m], ev["moon_nak"], f"{name} - {m}", sel=sel))
    for m in ("silver", "gold"):
        tab = {}
        for i, nk in enumerate(NAKS):
            cell = {}
            for hn, cond in halves[:2]:
                x = [r for r in rows[m] if cond(r["date"]) and r["st"]["moon_nak"] == i]
                k = sum(r["up"] for r in x)
                e = sum(r["base"] for r in x)
                cell[hn] = dict(n=len(x), up=round(100 * k / len(x), 1), expected=round(100 * e / len(x), 1))
            cell["same_side_both_halves"] = (cell["2000-2013"]["up"] > cell["2000-2013"]["expected"]) == (cell["2013-2026"]["up"] > cell["2013-2026"]["expected"])
            tab[nk] = cell
        out["nakshatra_table"][m] = tab
    out["tail_consistency"] = tail_consistency(out["nakshatra_table"])
    return out


def tail_consistency(tables, gap=3.0, sims=20000, seed=7):
    """Nakshatras at least `gap` points from base on the same side in both halves, versus a binomial null
    (each nakshatra-half drawn at its own expected rate). Guards against reading the table's tails as a pattern."""
    import numpy as np
    rng = np.random.default_rng(seed)
    out = {}
    for m, tab in tables.items():
        hits, null = [], np.zeros(sims)
        for nk, c in tab.items():
            a, b = c["2000-2013"], c["2013-2026"]
            da, db = a["up"] - a["expected"], b["up"] - b["expected"]
            if abs(da) >= gap and abs(db) >= gap and (da > 0) == (db > 0):
                hits.append(dict(nakshatra=nk, first=round(da, 1), second=round(db, 1)))
            xa = rng.binomial(a["n"], a["expected"] / 100, sims) / a["n"] * 100 - a["expected"]
            xb = rng.binomial(b["n"], b["expected"] / 100, sims) / b["n"] * 100 - b["expected"]
            null += (np.abs(xa) >= gap) & (np.abs(xb) >= gap) & (np.sign(xa) == np.sign(xb))
        out[m] = dict(gap_points=gap, consistent=len(hits), expected_by_chance=round(float(null.mean()), 1),
                      p=round(float((null >= len(hits)).mean()), 3), nakshatras=hits)
    return out


def tara(moon_nak, ref_nak):
    return ((moon_nak - ref_nak) % 27) % 9 + 1


TARA_NAMES = {1: "Janma", 2: "Sampat", 3: "Vipat", 4: "Kshema", 5: "Pratyak", 6: "Sadhaka", 7: "Vadha", 8: "Mitra", 9: "Parama mitra"}
GOOD, BAD = {2, 4, 6, 8, 9}, {3, 5, 7}


def fetch_5m(name):
    url = f"https://query1.finance.yahoo.com/v8/finance/chart/{SYMS[name][0]}?range=60d&interval=5m"
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    res = json.load(urllib.request.urlopen(req, timeout=60))["chart"]["result"][0]
    q = res["indicators"]["quote"][0]
    now = dt.datetime.now(UTC)
    out = []
    for i, t in enumerate(res["timestamp"]):
        st = dt.datetime.fromtimestamp(t, UTC)
        if q["open"][i] is None or q["close"][i] is None or st + dt.timedelta(minutes=5) > now:
            continue
        out.append((st, q["open"][i], q["close"][i]))
    return out


def iteration3(rows, ev, t0):
    out = dict(tara=[], five_minute=[])
    # karaka nakshatras at each session midpoint
    mid = {}
    for m in SYMS:
        for r in rows[m]:
            d = r["date"]
            if d in mid:
                continue
            t = dt.datetime.combine(d, dt.time(4, 30), NY).astimezone(UTC)        # mid-session (18:00 -> 17:00)
            j = jd(t)
            mid[d] = {k: int(lon(j, b) // NAK) for k, b in (("Sun", swe.SUN), ("Mars", swe.MARS), ("Jupiter", swe.JUPITER))}
    for m in SYMS:
        for kar in ("Sun", "Mars", "Jupiter"):
            res = {}
            for half, cond in (("2000-2013 (train)", lambda d: d < SPLIT_DAILY), ("2013-2026 (test)", lambda d: d >= SPLIT_DAILY), ("all", lambda d: True)):
                good = [r for r in rows[m] if cond(r["date"]) and tara(r["st"]["moon_nak"], mid[r["date"]][kar]) in GOOD]
                bad = [r for r in rows[m] if cond(r["date"]) and tara(r["st"]["moon_nak"], mid[r["date"]][kar]) in BAD]
                kg, kb = sum(r["up"] for r in good), sum(r["up"] for r in bad)
                z, p = two_prop(kg, len(good), kb, len(bad))
                right = kg + (len(bad) - kb)
                exp = sum(r["base"] for r in good) + sum(1 - r["base"] for r in bad)
                res[half] = dict(good_n=len(good), good_up=round(100 * kg / len(good), 1), bad_n=len(bad), bad_up=round(100 * kb / len(bad), 1),
                                 z=round(z, 2), p_one_sided=round(0.5 * math.erfc(z / math.sqrt(2)), 4),
                                 calls_right=round(100 * right / (len(good) + len(bad)), 1), chance=round(100 * exp / (len(good) + len(bad)), 1))
            per = {}
            for tv in range(1, 10):
                x = [r for r in rows[m] if tara(r["st"]["moon_nak"], mid[r["date"]][kar]) == tv]
                per[f"{tv} {TARA_NAMES[tv]}"] = dict(n=len(x), up=round(100 * sum(r["up"] for r in x) / len(x), 1),
                                                    exp=round(100 * sum(r["base"] for r in x) / len(x), 1))
            out["tara"].append(dict(market=m, karaka=kar, **res, by_tara=per))
    ps = [t["2013-2026 (test)"]["p_one_sided"] for t in out["tara"]]
    for t, q in zip(out["tara"], bh(ps)):
        t["test_q"] = round(q, 4)
    # this week's taras (for the user's zig-zag)
    wk = {}
    for d in (dt.date(2026, 12, 14), dt.date(2026, 12, 15), dt.date(2026, 12, 16), dt.date(2026, 12, 17), dt.date(2026, 12, 18)):
        r = next((x for x in rows["gold"] if x["date"] == d), None)
        if r is None:
            a = dt.datetime.combine(d - dt.timedelta(days=1), dt.time(18), NY).astimezone(UTC)
            mn = Counter(int(lon(jd(a + dt.timedelta(minutes=20 * i + 10)), swe.MOON) // NAK) for i in range(69)).most_common(1)[0][0]
        else:
            mn = r["st"]["moon_nak"]
        j = jd(dt.datetime.combine(d, dt.time(4, 30), NY).astimezone(UTC))
        wk[str(d)] = {k: f"{tara(mn, int(lon(j, b) // NAK))} {TARA_NAMES[tara(mn, int(lon(j, b) // NAK))]}"
                      for k, b in (("Sun", swe.SUN), ("Mars", swe.MARS), ("Jupiter", swe.JUPITER))}
        wk[str(d)]["Moon nakshatra"] = NAKS[mn]
    out["this_week"] = wk
    # 5-minute bars, last 60 days
    for m in SYMS:
        try:
            b5 = fetch_5m(m)
        except Exception as e:
            out["five_minute"].append(dict(market=m, error=str(e)))
            continue
        for key, lab in (("moon_pada", "Moon pada change"), ("moon_nak", "Moon nakshatra change")):
            t = hourly_event_study(b5, ev[key], f"{lab} - {m} (5-min bars, h in 5-min steps)", hs=(3, 6, 12), bar=dt.timedelta(minutes=5), swing_n=12)
            t["bars"] = f"{b5[0][0]:%Y-%m-%d %H:%M} to {b5[-1][0]:%Y-%m-%d %H:%M} UTC ({len(b5)})"
            out["five_minute"].append(t)
    print("iteration 3 done", f"{time.time() - t0:.0f}s", flush=True)
    return out


if __name__ == "__main__":
    main()
