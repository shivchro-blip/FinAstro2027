"""Deep rule review: every sourced rule and every research feature, timed to the event, scored on the 5-session move.

User, 19 Dec 2026: "a fresh deep analysis of all our rules and the one we recently did for Nakshatras and zodiac
signs ... combine all the rules and exact time of those. Run the same aspect check on next week's calendar."
Answers given before the run: pool = sourced rules + research features (outside ideas in their own table);
outcome = 5-session move; combining = single-rule screen, then a walk-forward vote; venue = COMEX, ET.

Plan, fixed before results were seen:
  Events (each with an exact time):
    SOURCED   every event of every gold / silver rule (TA, KD, the 2026 document, Brihat Samhita, the user's notes
              U1-U4 and karaka rules K-B1..K-S5, Kindle Ch.15) from the 26-year backtests
              (build/pdfref/<metal>_backtest_2000-11-20_to_2026-11-20_ET.json), split by stated tone.
    RESEARCH  (no stated direction; Vedic conventions: sidereal Lahiri, mean node, whole-sign drishti)
              Moon entering each nakshatra, pada (2-4; pada 1 is the nakshatra entry) and sign; Sun the same; Mercury, Venus, Mars entering each sign
              and nakshatra; Jupiter, Saturn, Rahu entering each sign; each tithi's start; exact Tajika aspects
              (0, 60, 90, 120, 180 deg) between Sun-Saturn and Rahu; stations of Mercury-Saturn; whole-sign
              yuti (same sign), samasaptaka (7th from each other) and the special drishti of Mars (4, 8),
              Jupiter (5, 9) and Saturn (3, 10) as they begin.
    OUTSIDE   (scored separately, never rules) minor angles 30/45/135/150 among the same bodies; any of the nine
              angles involving Uranus, Neptune or Pluto.
  Exact times: hourly ephemeris grid, crossing time by linear interpolation (about 1 s for the Moon).
  Outcome (PROJECT_KNOWLEDGE section 6): entry = last close before the event (at or after 17:00 ET counts after that
  day's close); move = 5 sessions later; |move| < 0.5% is FLAT; base = the share of 5-session moves in the same
  Nov-Nov year going each way. Events entering 20 Nov 2000 - 20 Nov 2026.
  Overlap: within one rule type an event is kept only if it enters 5+ sessions after the last kept one.
  Tests: sourced, one-sided in the stated direction; research, two-sided on the up share, with the direction taken
  from 2000-2013 and checked one-sided on 2013-2026. Minimum 15 decided events. BH over the main pool
  (sourced + research) per metal; outside ideas get their own BH. Pass = q < 0.05 and on the same side of base
  in both halves. Replication = the 2013-2026 one-sided p, BH over the pool.
  Walk-forward vote (test years Nov 2013 - Nov 2026): before each test year, pick main-pool types with at least 20
  decided training events and one-sided p < 0.05 (direction: stated tone, or the training direction); in the test
  year each session's vote is the sum of picked events entering at its close (equal weights; also z weights);
  calls are spaced 5 sessions apart and scored against chance for the same up/down mix.

Usage:
    python tools/deep_rule_review.py                  # 26-year review -> build/pdfref/deep_rule_review_ET.json
    python tools/deep_rule_review.py --week 2026-12-21  # that week's events with their records (needs the review)
"""
from __future__ import annotations

import bisect
import csv
import datetime as dt
import json
import math
import pathlib
import sys
import time
from collections import defaultdict
from zoneinfo import ZoneInfo

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import swisseph as swe  # noqa: E402
from finastro import ephem as E  # noqa: E402

NY, UTC = ZoneInfo("America/New_York"), dt.timezone.utc
PDF = ROOT / "build" / "pdfref"
OUT = PDF / "deep_rule_review_ET.json"
FL = swe.FLG_SWIEPH | swe.FLG_SIDEREAL
P0 = dt.date(2000, 11, 20)
P1 = dt.date(2026, 11, 20)            # last entry date scored (exclusive)
SPLIT = dt.date(2013, 11, 20)
H = 5
FLAT = 0.5
MIN_DECIDED = 15

BODY = {"Sun": swe.SUN, "Moon": swe.MOON, "Mercury": swe.MERCURY, "Venus": swe.VENUS, "Mars": swe.MARS,
        "Jupiter": swe.JUPITER, "Saturn": swe.SATURN, "Rahu": swe.MEAN_NODE,
        "Uranus": swe.URANUS, "Neptune": swe.NEPTUNE, "Pluto": swe.PLUTO}
VEDIC = ["Sun", "Moon", "Mercury", "Venus", "Mars", "Jupiter", "Saturn", "Rahu"]
GRAHAS9 = VEDIC + ["Ketu"]
OUTER = ["Uranus", "Neptune", "Pluto"]
NAKS = list(E.NAKSHATRAS)
SIGNS = list(E.SIGNS)
NAK = 360 / 27
PADA = 360 / 108
MAJOR = {0: "conjunction", 60: "sextile", 90: "square", 120: "trine", 180: "opposition"}
MINOR = {30: "semi-sextile", 45: "semi-square", 135: "sesquiquadrate", 150: "quincunx"}
SPECIAL = {"Mars": (4, 8), "Jupiter": (5, 9), "Saturn": (3, 10)}
TITHI = [f"Shukla {i}" for i in range(1, 16)] + [f"Krishna {i}" for i in range(1, 15)] + ["Amavasya"]
TITHI[14] = "Purnima"
STEP_H = 1.0
ORD = {3: "3rd", 4: "4th", 5: "5th", 8: "8th", 9: "9th", 10: "10th"}


# ---------------------------------------------------------------- ephemeris grid
def jd(t):
    return swe.julday(t.year, t.month, t.day, t.hour + t.minute / 60 + t.second / 3600)


def grid(t0, t1):
    n = int((t1 - t0).total_seconds() // 3600) + 1
    js = np.array([jd(t0) + i / 24 for i in range(n)])
    L = {}
    for b, code in BODY.items():
        L[b] = np.array([E.calc_ut_checked(j, code, FL)[0][0] for j in js])
    L["Ketu"] = (L["Rahu"] + 180) % 360
    return t0, L


def tm(t0, k, frac):
    return (t0 + dt.timedelta(hours=k + frac)).replace(microsecond=0)


def boundary_events(t0, lon, unit, n):
    """Every entry into a new `unit` segment: (time, entered index, forward?)."""
    a0 = lon[:-1]
    d = ((lon[1:] - a0 + 180) % 360) - 180
    a1 = a0 + d
    i0, i1 = np.floor(a0 / unit), np.floor(a1 / unit)
    out = []
    for k in np.nonzero(i0 != i1)[0]:
        fwd = d[k] > 0
        b = (i0[k] + 1) * unit if fwd else i0[k] * unit
        frac = (b - a0[k]) / d[k]
        entered = int((i0[k] + 1) % n) if fwd else int((i0[k] - 1) % n)
        out.append((tm(t0, int(k), float(frac)), entered, bool(fwd)))
    return out


def angle_events(t0, la, lb, ang):
    s = (lb - la) % 360
    out = []
    for tgt in sorted({ang % 360, (360 - ang) % 360}):
        f = ((s - tgt + 180) % 360) - 180
        f0, f1 = f[:-1], f[1:]
        hit = np.nonzero(((f0 == 0) | ((f0 < 0) != (f1 < 0))) & (np.abs(f0 - f1) < 90))[0]
        for k in hit:
            frac = 0.0 if f0[k] == 0 else f0[k] / (f0[k] - f1[k])
            out.append(tm(t0, int(k), float(frac)))
    return out


def station_events(t0, lon):
    d = ((lon[1:] - lon[:-1] + 180) % 360) - 180
    out = []
    for k in np.nonzero((d[:-1] > 0) != (d[1:] > 0))[0]:
        out.append((tm(t0, int(k) + 1, 0.0), "R" if d[k] > 0 else "D"))
    return out


def sign_formation(t0, L, cond, bodies):
    """Times a whole-sign condition starts; the exact time is the triggering body's sign ingress."""
    s = {b: np.floor(L[b] / 30).astype(int) for b in bodies}
    c = cond(s)
    out = []
    for k in np.nonzero(~c[:-1] & c[1:])[0]:
        best = None
        for b in bodies:
            if s[b][k] != s[b][k + 1]:
                ev = boundary_events(t0 + dt.timedelta(hours=int(k)), L[b][k:k + 2], 30.0, 12)
                if ev and (best is None or ev[0][0] < best):
                    best = ev[0][0]
        out.append(best or tm(t0, int(k) + 1, 0.0))
    return out


def research_events(t0, L):
    """{type: (family, group, [times])}."""
    ev = defaultdict(list)
    meta = {}

    def add(key, fam, grp, t):
        ev[key].append(t)
        meta[key] = (fam, grp)
    for b, units in (("Moon", ("nak", "pada", "sign")), ("Sun", ("nak", "pada", "sign")),
                     ("Mercury", ("nak", "sign")), ("Venus", ("nak", "sign")), ("Mars", ("nak", "sign")),
                     ("Jupiter", ("sign",)), ("Saturn", ("sign",)), ("Rahu", ("sign",))):
        for u in units:
            unit, n = {"nak": (NAK, 27), "pada": (PADA, 108), "sign": (30.0, 12)}[u]
            for t, idx, fwd in boundary_events(t0, L[b], unit, n):
                if u == "pada" and idx % 4 == 0:
                    continue                    # pada 1 entry is the nakshatra entry itself
                lab = NAKS[idx] if u == "nak" else f"{NAKS[idx // 4]} {idx % 4 + 1}" if u == "pada" else SIGNS[idx]
                add(f"{b} enters {lab}" if u != "pada" else f"{b} enters pada {lab}", "research", f"{b} {u} entry", t)
    el = (L["Moon"] - L["Sun"]) % 360
    for t, idx, fwd in boundary_events(t0, el, 12.0, 30):
        add(f"Tithi {idx + 1} ({TITHI[idx]}) begins", "research", "tithi start", t)
    names = VEDIC + OUTER
    for i, a in enumerate(names):
        for b in names[i + 1:]:
            outer = a in OUTER or b in OUTER
            for ang, nm in {**MAJOR, **MINOR}.items():
                fam = "outside" if (outer or ang in MINOR) else "research"
                grp = ("outer-planet aspect" if outer else "minor-angle aspect") if fam == "outside" else "Tajika aspect exact"
                for t in angle_events(t0, L[a], L[b], ang):
                    add(f"{a}-{b} {nm} exact", fam, grp, t)
    for b in ("Mercury", "Venus", "Mars", "Jupiter", "Saturn"):
        for t, kind in station_events(t0, L[b]):
            add(f"{b} stations {'retrograde' if kind == 'R' else 'direct'}", "research", "station", t)
    for i, a in enumerate(GRAHAS9):
        for b in GRAHAS9[i + 1:]:
            if {a, b} == {"Rahu", "Ketu"}:
                continue
            for t in sign_formation(t0, L, lambda s, a=a, b=b: s[a] == s[b], (a, b)):
                add(f"{a} and {b} in one sign (yuti) begins", "research", "yuti begins", t)
            if "Rahu" not in (a, b) and "Ketu" not in (a, b):
                for t in sign_formation(t0, L, lambda s, a=a, b=b: (s[b] - s[a]) % 12 == 6, (a, b)):
                    add(f"{a} and {b} 7th from each other (samasaptaka) begins", "research", "samasaptaka begins", t)
    for a, houses in SPECIAL.items():
        for b in VEDIC:
            if b == a:
                continue
            for h in houses:
                for t in sign_formation(t0, L, lambda s, a=a, b=b, h=h: (s[b] - s[a]) % 12 + 1 == h, (a, b)):
                    add(f"{a} {ORD[h]}-house drishti on {b} begins", "research", "special drishti begins", t)
    return ev, meta


# ---------------------------------------------------------------- prices and scoring
def load_prices(metal):
    f = PDF / "backtest" / f"{'gold_GC_F' if metal == 'gold' else 'silver_SI_F'}_daily_2000.csv"
    r = list(csv.DictReader(open(f)))
    return [dt.date.fromisoformat(x["date"]) for x in r if x["close"]], [float(x["close"]) for x in r if x["close"]]


def nov_year(d):
    return d.year if (d.month, d.day) >= (11, 20) else d.year - 1


class Market:
    def __init__(self, metal):
        self.metal = metal
        self.D, self.C = load_prices(metal)
        up, dn = defaultdict(int), defaultdict(int)
        for i in range(len(self.D) - H):
            r = 100 * (self.C[i + H] / self.C[i] - 1)
            y = nov_year(self.D[i])
            if r >= FLAT:
                up[y] += 1
            elif r <= -FLAT:
                dn[y] += 1
        self.p_up = {y: up[y] / (up[y] + dn[y]) for y in up}

    def entry(self, t=None, day=None):
        if day is None:
            x = t.astimezone(NY)
            day = x.date() + (dt.timedelta(days=1) if x.hour >= 17 else dt.timedelta(0))
        return bisect.bisect_left(self.D, day) - 1

    def outcome(self, i):
        if i < 0 or i + H >= len(self.D):
            return None
        return 100 * (self.C[i + H] / self.C[i] - 1)


def thin(idxs):
    keep, last = [], -10**9
    for i in sorted(idxs):
        if i >= last + H:
            keep.append(i)
            last = i
    return keep


def zstat(k, e, v):
    return (k - e) / math.sqrt(v) if v > 0 else 0.0


def p1(z):
    return 0.5 * math.erfc(z / math.sqrt(2))


def tally(mkt, idxs, direction):
    """direction +1 (up), -1 (down) or 0 (two-sided on the up share). Returns stats over decided events."""
    k = e = v = 0.0
    n = 0
    rets = []
    for i in idxs:
        r = mkt.outcome(i)
        if r is None or abs(r) < FLAT:
            continue
        p = mkt.p_up[nov_year(mkt.D[i])]
        pd = p if direction >= 0 else 1 - p
        hit = (r > 0) if direction >= 0 else (r < 0)
        k += hit
        e += pd
        v += pd * (1 - pd)
        n += 1
        rets.append(r)
    if n == 0:
        return dict(n=0)
    z = zstat(k, e, v)
    return dict(n=n, rate=round(100 * k / n, 1), base=round(100 * e / n, 1), diff=round(100 * (k - e) / n, 1), z=round(z, 2),
                p_one=round(p1(z), 5), p_two=round(min(1.0, 2 * p1(abs(z))), 5), mean_ret=round(sum(rets) / n, 3))


def bh(ps):
    n = len(ps)
    if not n:
        return []
    order = sorted(range(n), key=lambda i: ps[i])
    q, prev = [0.0] * n, 1.0
    for rank, i in reversed(list(enumerate(order, 1))):
        prev = min(prev, ps[i] * n / rank)
        q[i] = prev
    return q


def sourced_events(metal):
    R = json.load(open(PDF / f"{metal}_backtest_2000-11-20_to_2026-11-20_ET.json"))
    ev = defaultdict(list)
    meta = {}
    for e in R["events"]:
        if e["tone"] not in ("Bullish", "Bearish"):
            continue
        key = f"{e['rule_id']} [{e['tone']}]"
        start = dt.datetime.fromisoformat(e.get("effect_start") or e["start"])
        ev[key].append(("day", dt.date.fromisoformat(e["day"])) if e.get("day") else ("t", start))
        meta[key] = ("sourced", e["title"], +1 if e["tone"] == "Bullish" else -1, e["refs"][0] if e["refs"] else "")
    return ev, meta


def score_type(mkt, raw, direction):
    """raw: list of datetimes or ('day', date)/('t', datetime). Returns stats dict."""
    idx = []
    for x in raw:
        kind, v = x if isinstance(x, tuple) else ("t", x)
        day = v if kind == "day" else v.astimezone(NY).date()
        if not (P0 <= day < P1):
            continue
        i = mkt.entry(day=v) if kind == "day" else mkt.entry(t=v)
        if i >= 0:
            idx.append(i)
    th = thin(idx)
    first = [i for i in th if mkt.D[i] < SPLIT]
    second = [i for i in th if mkt.D[i] >= SPLIT]
    out = dict(events=len(idx), kept=len(th))
    if direction:
        out["all"] = tally(mkt, th, direction)
        out["2000-2013"] = tally(mkt, first, direction)
        out["2013-2026"] = tally(mkt, second, direction)
        out["dir"] = direction
        out["p"] = out["all"].get("p_one", 1.0)
        out["p_rep"] = out["2013-2026"].get("p_one", 1.0)
    else:
        out["all"] = tally(mkt, th, +1)
        out["2000-2013"] = tally(mkt, first, +1)
        tr = out["2000-2013"]
        d = +1 if tr.get("n") and tr["diff"] >= 0 else -1
        out["dir"] = d
        out["2013-2026"] = tally(mkt, second, d)
        out["p"] = out["all"].get("p_two", 1.0)
        out["p_rep"] = out["2013-2026"].get("p_one", 1.0)
    out["idx"] = idx
    return out


def walk_forward(mkt, types):
    """types: {key: dict(dir=+1/-1/0, idx=[...])} main pool."""
    years = list(range(2013, 2026))
    res = []
    tot = dict(eq=[0, 0.0, 0.0, 0], zw=[0, 0.0, 0.0, 0])
    for y in years:
        cut = bisect.bisect_left(mkt.D, dt.date(y, 11, 20))
        end = bisect.bisect_left(mkt.D, dt.date(y + 1, 11, 20))
        picked = {}
        for key, t in types.items():
            tr = [i for i in thin(t["idx"]) if i + H < cut and mkt.D[i] >= P0]
            if t["dir"]:
                s = tally(mkt, tr, t["dir"])
                d = t["dir"]
            else:
                s0 = tally(mkt, tr, +1)
                if not s0.get("n"):
                    continue
                d = +1 if s0["diff"] >= 0 else -1
                s = tally(mkt, tr, d)
            if s.get("n", 0) >= 20 and s["p_one"] < 0.05:
                picked[key] = (d, s["z"])
        votes_eq, votes_z = defaultdict(float), defaultdict(float)
        for key, (d, z) in picked.items():
            for i in types[key]["idx"]:
                if cut <= i < end:
                    votes_eq[i] += d
                    votes_z[i] += d * abs(z)
        row = dict(year=f"{y}-{(y + 1) % 100:02d}", picked=len(picked),
                   picked_examples=sorted(picked, key=lambda k: -abs(picked[k][1]))[:5])
        for nm, votes in (("eq", votes_eq), ("zw", votes_z)):
            k = e = v = 0.0
            n = 0
            last = -10**9
            for i in sorted(votes):
                if votes[i] == 0 or i < last + H:
                    continue
                last = i
                r = mkt.outcome(i)
                if r is None or abs(r) < FLAT:
                    continue
                p = mkt.p_up[nov_year(mkt.D[i])]
                d = 1 if votes[i] > 0 else -1
                pd = p if d > 0 else 1 - p
                k += (r > 0) == (d > 0)
                e += pd
                v += pd * (1 - pd)
                n += 1
            row[nm] = dict(calls=n, right=round(100 * k / n, 1) if n else None, chance=round(100 * e / n, 1) if n else None)
            tot[nm][0] += n
            tot[nm][1] += k
            tot[nm][2] += e
            tot[nm][3] += v
        res.append(row)
    summ = {}
    for nm, (n, k, e, v) in tot.items():
        z = zstat(k, e, v)
        summ[nm] = dict(calls=n, right=round(100 * k / n, 1) if n else None, chance=round(100 * e / n, 1) if n else None,
                        z=round(z, 2), p_one=round(p1(z), 4))
    return dict(years=res, overall=summ)


def review():
    E.init()
    t = time.time()
    t0 = dt.datetime(2000, 10, 1, tzinfo=UTC)
    g0, L = grid(t0, dt.datetime(2026, 12, 1, tzinfo=UTC))
    print("grid", f"{time.time() - t:.0f}s", flush=True)
    rev, rmeta = research_events(g0, L)
    print("research types", len(rev), "events", sum(len(v) for v in rev.values()), f"{time.time() - t:.0f}s", flush=True)
    res = dict(made=dt.datetime.now(NY).strftime("%Y-%m-%d %H:%M ET"), plan=__doc__.split("Usage:")[0].strip(), metals={})
    for metal in ("gold", "silver"):
        mkt = Market(metal)
        sev, smeta = sourced_events(metal)
        rows, pool = [], {}
        for key, raw in sev.items():
            fam, title, d, ref = smeta[key]
            s = score_type(mkt, raw, d)
            rows.append(dict(type=key, family="sourced", group=title, ref=ref, **{k: v for k, v in s.items() if k != "idx"}))
            pool[key] = dict(dir=d, idx=s["idx"])
        for key, raw in rev.items():
            fam, grp = rmeta[key]
            s = score_type(mkt, raw, 0)
            rows.append(dict(type=key, family=fam, group=grp, **{k: v for k, v in s.items() if k != "idx"}))
            if fam == "research":
                pool[key] = dict(dir=0, idx=s["idx"])
        for fams in (("sourced", "research"), ("outside",)):
            tested = [r for r in rows if r["family"] in fams and r["all"].get("n", 0) >= MIN_DECIDED]
            for r, q, qr in zip(tested, bh([r["p"] for r in tested]), bh([r["p_rep"] for r in tested])):
                r["q"] = round(q, 4)
                r["q_rep"] = round(qr, 4)
                a, b = r["2000-2013"], r["2013-2026"]
                if r["family"] == "sourced":        # both halves measured in the stated direction
                    same = bool(a.get("n") and b.get("n") and a["diff"] > 0 and b["diff"] > 0)
                else:                               # first half on the up share; second in the first half's direction
                    same = bool(a.get("n") and b.get("n") and a["diff"] != 0 and b["diff"] > 0
                                and (r["all"]["diff"] > 0) == (r["dir"] > 0))
                r["passes"] = bool(q < 0.05 and same)
                r["replicates"] = bool(qr < 0.05)
        for r in rows:
            if "q" not in r:
                r["q"] = r["q_rep"] = None
                r["passes"] = r["replicates"] = False
                r["note"] = f"fewer than {MIN_DECIDED} decided events"
        tested = [r for r in rows if r["q"] is not None]
        summary = {}
        for fam in ("sourced", "research", "outside"):
            tt = [r for r in tested if r["family"] == fam]
            summary[fam] = dict(types=sum(r["family"] == fam for r in rows), tested=len(tt), passing=[r["type"] for r in tt if r["passes"]],
                                replicating=[r["type"] for r in tt if r["replicates"]],
                                p_below_05=sum(r["p"] < 0.05 for r in tt), expected_by_chance=round(0.05 * len(tt), 1),
                                min_q=min((r["q"] for r in tt), default=None))
        by_group = defaultdict(lambda: dict(tested=0, p_below_05=0, passing=0))
        for r in tested:
            g = by_group[f"{r['family']}: {r['group'] if r['family'] != 'sourced' else 'sourced rules'}"]
            g["tested"] += 1
            g["p_below_05"] += r["p"] < 0.05
            g["passing"] += r["passes"]
        wf = walk_forward(mkt, pool)
        print(metal, {k: (v["tested"], len(v["passing"]), v["p_below_05"], v["expected_by_chance"], v["min_q"]) for k, v in summary.items()},
              wf["overall"], f"{time.time() - t:.0f}s", flush=True)
        rows.sort(key=lambda r: (r["q"] is None, r["q"] if r["q"] is not None else 1, r["p"]))
        res["metals"][metal] = dict(summary=summary, by_group=dict(by_group), walk_forward=wf, rules=rows)
    OUT.write_text(json.dumps(res, indent=1, default=str))
    print("written", OUT, f"{time.time() - t:.0f}s")


if __name__ == "__main__":
    if "--week" in sys.argv:
        import importlib
        sys.path.insert(0, str(ROOT / "tools"))
        importlib.import_module("deep_rule_week").main(sys.argv[sys.argv.index("--week") + 1])
    else:
        review()
