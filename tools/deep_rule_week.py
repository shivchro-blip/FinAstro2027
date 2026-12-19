"""One trading week's events (sourced rules, research features, outside ideas), each with its exact time and its
26-year record from tools/deep_rule_review.py. Frozen before the week; scored afterwards on the 5-session move.

    python tools/deep_rule_review.py --week 2026-12-21     # Monday of the week (ET)

Window: Sunday 18:00 ET before the Monday to the next Sunday 18:00 ET (holiday and weekend events count after the
next close, as in the review). Sessions: pandas_market_calendars CMEGlobex_Metals (a secondary source: CME's own
holiday page refuses automated access here). Times: pass 1 Swiss Ephemeris (the review's hourly grid with
interpolation); pass 2 astropy builtin ephemeris minus the Swiss Lahiri ayanamsa (Rahu by Meeus' mean-node formula),
for ingresses, tithis and exact aspects. Writes build/pdfref/week_events_<monday>_ET.json; never rewrites a file
whose week has started.
"""
from __future__ import annotations

import datetime as dt
import importlib.util
import json
import math
import sys
import warnings

import deep_rule_review as R

warnings.filterwarnings("ignore")
ROOT, NY, UTC = R.ROOT, R.NY, R.UTC


def sessions(d0, d1):
    import pandas_market_calendars as pmc
    cal = pmc.get_calendar("CMEGlobex_Metals")
    s = cal.schedule(str(d0), str(d1))
    return [(d.date(), o.to_pydatetime(), c.to_pydatetime()) for d, o, c in zip(s.index, s.market_open, s.market_close)]


# ---------------------------------------------------------------- pass 2
def pass2_setup():
    from astropy.utils import iers
    iers.conf.auto_download = False
    iers.conf.auto_max_age = None
    from astropy.time import Time
    from astropy.coordinates import get_body, GeocentricMeanEcliptic, solar_system_ephemeris
    solar_system_ephemeris.set("builtin")

    def ayan(t):
        return R.swe.get_ayanamsa_ut(R.jd(t))

    def lon(t, b):
        if b in ("Rahu", "Ketu"):
            T = (R.jd(t) - 2451545.0) / 36525
            x = (125.0445479 - 1934.1362891 * T + 0.0020754 * T * T + T ** 3 / 467441 - T ** 4 / 60616000 - ayan(t)) % 360
            return x if b == "Rahu" else (x + 180) % 360
        T = Time(t, scale="utc")
        return (get_body(b.lower(), T).transform_to(GeocentricMeanEcliptic(equinox=T)).lon.deg - ayan(t)) % 360
    return lon


def root(f, t, hours):
    a, b = t - dt.timedelta(hours=hours), t + dt.timedelta(hours=hours)
    fa = f(a)
    if (f(b) > 0) == (fa > 0):
        return None
    while (b - a).total_seconds() > 0.5:
        m = a + (b - a) / 2
        fm = f(m)
        if (fm > 0) == (fa > 0):
            a, fa = m, fm
        else:
            b = m
    return a + (b - a) / 2


def check(ev, lon):
    """Second-pass time for an event label, or None when the label has no single-boundary check."""
    k, t = ev["type"], ev["t"]
    span = 3 if "Moon" in k or "Tithi" in k else 48
    w = lambda x: ((x + 180) % 360) - 180
    if " enters " in k:
        b = k.split(" enters ")[0]
        lab = k.split(" enters ")[1]
        if b == "Pluto":
            return None
        if lab.startswith("pada "):
            nk, p = lab[5:].rsplit(" ", 1)
            bound = (R.NAKS.index(nk) * 4 + int(p) - 1) * R.PADA
        elif lab in R.NAKS:
            bound = R.NAKS.index(lab) * R.NAK
        else:
            bound = R.SIGNS.index(lab) * 30.0
        if ev.get("backward"):
            bound += {"pada": R.PADA, "nak": R.NAK}.get("pada" if lab.startswith("pada ") else "nak" if lab in R.NAKS else "", 30.0)
        return root(lambda x: w(lon(x, b) - bound), t, span)
    if k.startswith("Tithi "):
        n = int(k.split()[1])
        return root(lambda x: w((lon(x, "Moon") - lon(x, "Sun")) % 360 - (n - 1) * 12), t, 3)
    if k.endswith(" exact"):
        pair, nm = k[:-6].split(" ", 1)
        a, b = pair.split("-")
        if "Pluto" in (a, b):
            return None
        ang = {**{v: k_ for k_, v in R.MAJOR.items()}, **{v: k_ for k_, v in R.MINOR.items()}}[nm]
        s1 = (R.E.calc_ut_checked(R.jd(t), R.BODY[b], R.FL)[0][0] - R.E.calc_ut_checked(R.jd(t), R.BODY[a], R.FL)[0][0]) % 360
        tgt = min({ang % 360, (360 - ang) % 360}, key=lambda g: abs(w(s1 - g)))
        return root(lambda x: w((lon(x, b) - lon(x, a)) % 360 - tgt), t, span)
    return None


# ---------------------------------------------------------------- sourced rules for the week
def sourced_week(metal, a, b):
    spec = importlib.util.spec_from_file_location("bt_week", ROOT / "tools" / "backtest_gold.py")
    bt = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(bt)
    bt.configure_metal(metal)
    bt.P0 = dt.datetime(2026, 11, 1, tzinfo=bt.ET)
    bt.P1 = dt.datetime(2027, 1, 15, tzinfo=bt.ET)
    grid = bt.Grid(bt.utc(2026, 5, 1), bt.utc(2027, 1, 31))
    ctxs = [bt.Ctx(grid, bt.Sky.load(ROOT / "build" / f"astronomy_{y}.json"), y) for y in (2026, 2027)]
    out = []
    for e in bt.collect(ctxs):
        start = bt.onset(e["rule_id"], e["start"])
        end = e["end"] or e["start"]
        if e["day"] is not None:
            s0 = dt.datetime.combine(e["day"], dt.time(0), NY)
            begins = a <= s0 < b
            running = False
        else:
            begins = a <= start < b
            running = start < a <= end
        if begins or running:
            out.append(dict(rule_id=e["rule_id"], title=e["title"], tone=e["tone"], start=start, end=end, day=e["day"],
                            begins=begins, facts=e["facts"], refs=e["refs"]))
    return out


def record(rev, metal, key):
    for r in rev["metals"][metal]["rules"]:
        if r["type"] == key:
            a = r["all"]
            return dict(n=a.get("n", 0), rate=a.get("rate"), base=a.get("base"), diff=a.get("diff"), p=r["p"], q=r["q"],
                        passes=r["passes"], replicates=r["replicates"], direction=r["dir"], family=r["family"],
                        halves=[r["2000-2013"].get("diff"), r["2013-2026"].get("diff")])
    return None


def verdict(rec):
    if rec is None:
        return "no 26-year record"
    if rec["q"] is None:
        return f"too few events ({rec['n']} decided)"
    if rec["passes"]:
        return "PASSES"
    return "chance"


def main(monday):
    mon = dt.date.fromisoformat(monday)
    a = dt.datetime.combine(mon - dt.timedelta(days=1), dt.time(18), NY)
    b = a + dt.timedelta(days=7)
    out_path = R.PDF / f"week_events_{mon}_ET.json"
    if out_path.exists() and dt.datetime.now(NY) >= a:
        print("frozen: the week has started; not rewriting", out_path)
        return
    rev = json.load(open(R.OUT))
    R.E.init()
    g0, L = R.grid((a - dt.timedelta(days=3)).astimezone(UTC), (b + dt.timedelta(days=3)).astimezone(UTC))
    ev, meta = R.research_events(g0, L)
    back = {}
    for body in ("Moon", "Sun", "Mercury", "Venus", "Mars", "Jupiter", "Saturn", "Rahu"):
        for unit, n in ((R.NAK, 27), (R.PADA, 108), (30.0, 12)):
            for t, idx, fwd in R.boundary_events(g0, L[body], unit, n):
                if not fwd:
                    back[(body, t)] = True
    sess = sessions(mon - dt.timedelta(days=7), mon + dt.timedelta(days=21))
    closes = [(d, c) for d, o, c in sess]

    def place(t):
        for d, o, c in sess:
            if o <= t < c:
                return f"in the {d:%a %d %b} session"
        return "market closed"

    def entry_exit(t=None, day=None):
        if day is None:
            ref = t
        else:
            ref = dt.datetime.combine(day, dt.time(0), NY)
        prior = [(d, c) for d, c in closes if c <= ref]
        if not prior:
            return None, None
        i = closes.index(prior[-1])
        return str(closes[i][0]), (str(closes[i + R.H][0]) if i + R.H < len(closes) else None)
    lon2 = pass2_setup()
    rows = []
    for key, ts in ev.items():
        fam, grp = meta[key]
        for t in ts:
            if not (a <= t < b):
                continue
            body = key.split(" ")[0]
            e = dict(type=key, t=t, family=fam, group=grp, backward=back.get((body, t), False))
            t2 = check(e, lon2)
            en, ex = entry_exit(t=t)
            rows.append(dict(time_ET=t.astimezone(NY).strftime("%a %d %b %Y %H:%M:%S %Z"), time_UTC=t.strftime("%Y-%m-%d %H:%M:%S"),
                             type=key, family=fam, group=grp, where=place(t), entry_close=en, exit_close=ex,
                             pass2_diff_s=None if t2 is None else round((t2 - t).total_seconds(), 1),
                             record={m: record(rev, m, key) for m in ("gold", "silver")}))
    src_rows, running = [], []
    for metal in ("gold", "silver"):
        for e in sourced_week(metal, a, b):
            key = f"{e['rule_id']} [{e['tone']}]"
            rec = record(rev, metal, key) if e["tone"] in ("Bullish", "Bearish") else None
            item = dict(metal=metal, rule_id=e["rule_id"], title=e["title"], tone=e["tone"], facts=e["facts"],
                        start_ET=e["start"].astimezone(NY).strftime("%a %d %b %Y %H:%M:%S %Z"),
                        end_ET=e["end"].astimezone(NY).strftime("%a %d %b %Y %H:%M:%S %Z"), day=str(e["day"]) if e["day"] else None,
                        record=rec, verdict=verdict(rec))
            if e["begins"]:
                en, ex = entry_exit(t=e["start"]) if e["day"] is None else entry_exit(day=e["day"])
                item.update(family="sourced", where=place(e["start"]) if e["day"] is None else f"day rule ({e['day']:%a %d %b})",
                            entry_close=en, exit_close=ex)
                src_rows.append(item)
            else:
                running.append(item)
    for r in rows:
        r["verdict"] = {m: verdict(r["record"][m]) for m in ("gold", "silver")}
    rows.sort(key=lambda r: r["time_UTC"])
    src_rows.sort(key=lambda r: r["start_ET"])
    p2 = [abs(r["pass2_diff_s"]) for r in rows if r["pass2_diff_s"] is not None]
    allrec = [(r["type"], m, r["verdict"][m]) for r in rows for m in ("gold", "silver")] + \
             [(r["rule_id"], r["metal"], r["verdict"]) for r in src_rows]
    res = dict(made=dt.datetime.now(NY).strftime("%Y-%m-%d %H:%M ET"), week=f"{a:%a %d %b %Y %H:%M} ET to {b:%a %d %b %Y %H:%M} ET",
               sessions=[dict(date=str(d), open_ET=o.astimezone(NY).strftime("%a %d %b %H:%M"), close_ET=c.astimezone(NY).strftime("%a %d %b %H:%M"))
                         for d, o, c in sess if a <= c < b + dt.timedelta(days=1)],
               session_source="pandas_market_calendars CMEGlobex_Metals (secondary; CME's page not reachable from here)",
               counts=dict(research_and_outside_events=len(rows), sourced_events_beginning=len(src_rows), sourced_rules_running=len(running),
                           with_passing_record=sorted({x for x in allrec if x[2] == "PASSES"})),
               pass2=dict(checked=len(p2), max_abs_diff_s=max(p2) if p2 else None,
                          note="astropy builtin minus the Swiss Lahiri ayanamsa; Pluto, stations and sign-formation events not re-timed. "
                               "The builtin ephemeris is good to arcseconds (Moon) or up to about an arcminute (slow planets), so a "
                               "pair that closes slowly (Saturn-Rahu, Mars-Saturn) can differ by minutes to over an hour; Swiss "
                               "bisection reproduces pass 1 to 2 s. Treat |pass2_diff_s| as that event's timing uncertainty."),
               scoring="After the week: for each event, the 5-session move from entry_close to exit_close (|move| < 0.5% FLAT), "
                       "against the record's direction where it passes, else recorded only.",
               events=rows, sourced_beginning=src_rows, sourced_running=running)
    out_path.write_text(json.dumps(res, indent=1, default=str))
    print("written", out_path, res["counts"]["research_and_outside_events"], "events;", len(src_rows), "sourced beginning;",
          len(running), "running; pass2 max", res["pass2"]["max_abs_diff_s"], "s")
    print("passing records this week:", res["counts"]["with_passing_record"] or "none")


if __name__ == "__main__":
    main(sys.argv[1])
