"""The 14-18 Dec 2026 aspect shortlist, run on every COMEX gold and silver session from Nov 2000 to 11 Dec 2026.

User, 18 Dec 2026: "run the 26 year test for gold and silver". The shortlist comes from tools/week_aspect_scan.py:
grouped counts of exact aspects that split the week's up days (Tue, Thu) from its down days (Mon, Wed, Fri), plus
tithi parity. Rules fixed before this run (threshold = one above the highest down-day count of that week):

    A1 Moon minor aspects (30/150) to any body        week 0,3,0,3,2   on if >= 3 -> up
    A2 Moon major aspects to Uranus/Neptune/Pluto     week 0,1,0,3,0   on if >= 1 -> up
    A3 Moon any aspect to Uranus/Neptune/Pluto        week 1,3,1,3,0   on if >= 2 -> up
    A4 all minor aspects                              week 0,4,0,3,2   on if >= 3 -> up
    A5 all soft aspects (60/120)                      week 1,3,0,2,1   on if >= 2 -> up
    A6 all major aspects (0/60/90/120/180)            week 3,5,1,4,2   on if >= 4 -> up
    A7 tithi parity                                   the week's up-day parity -> up

Counts are exact aspects (0, 30, 45, 60, 90, 120, 135, 150, 180 deg) between the Sun-Pluto and the mean nodes
falling inside the session (18:00 ET the day before to 17:00 ET), found on a 20-minute grid exactly as the week
scan finds them. Sessions from 14 Dec 2026 on are excluded (that week chose the rules). Outcome: session close
up or down (daily file); base = the same Nov-Nov year's up share (PROJECT_KNOWLEDGE section 6, daily factors).
Pass = BH q < 0.05 over the 14 tests AND the right side of base in both halves (split 20 Nov 2013).
Western aspect angles and outer planets are out of scope as rules: whatever this shows, they stay outside ideas.

Usage: python tools/aspect_shortlist_26y.py
"""
from __future__ import annotations

import csv
import datetime as dt
import json
import math
import pathlib
import sys
import time
from zoneinfo import ZoneInfo

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import swisseph as swe  # noqa: E402
from finastro import ephem as E  # noqa: E402

NY, UTC = ZoneInfo("America/New_York"), dt.timezone.utc
BT = ROOT / "build" / "pdfref" / "backtest"
OUT = ROOT / "build" / "pdfref" / "aspect_shortlist_26y_ET.json"
FL = swe.FLG_SWIEPH | swe.FLG_SIDEREAL
BODIES = {"Sun": swe.SUN, "Moon": swe.MOON, "Mercury": swe.MERCURY, "Venus": swe.VENUS, "Mars": swe.MARS,
          "Jupiter": swe.JUPITER, "Saturn": swe.SATURN, "Rahu": swe.MEAN_NODE, "Ketu": None,
          "Uranus": swe.URANUS, "Neptune": swe.NEPTUNE, "Pluto": swe.PLUTO}
ANG = {0: "conjunction", 30: "semi-sextile", 45: "semi-square", 60: "sextile", 90: "square", 120: "trine",
       135: "sesquiquadrate", 150: "quincunx", 180: "opposition"}
MINOR, SOFT, MAJOR = {30, 150}, {60, 120}, {0, 60, 90, 120, 180}
OUTER = {"Uranus", "Neptune", "Pluto"}
SPLIT = dt.date(2013, 11, 20)
FIRST_EXCLUDED = dt.date(2026, 12, 14)
STEP = dt.timedelta(minutes=20)

RULES = [("A1", "Moon minor aspects (30/150) to any body", 3),
         ("A2", "Moon major aspects to Uranus/Neptune/Pluto", 1),
         ("A3", "Moon any aspect to Uranus/Neptune/Pluto", 2),
         ("A4", "all minor aspects", 3),
         ("A5", "all soft aspects (60/120)", 2),
         ("A6", "all major aspects", 4)]


def jd(t):
    return swe.julday(t.year, t.month, t.day, t.hour + t.minute / 60 + t.second / 3600)


def longitudes(t0, n):
    js = [jd(t0 + i * STEP) for i in range(n)]
    L = {}
    for b, code in BODIES.items():
        if b == "Ketu":
            continue
        L[b] = np.array([E.calc_ut_checked(j, code, FL)[0][0] for j in js])
    L["Ketu"] = (L["Rahu"] + 180) % 360
    return L


def exact_counts(L, sess_idx, n_sess):
    """Per session: counts of exact aspects by (pair, angle), keyed into the rule groups and tithi parity."""
    names = list(BODIES)
    groups = {k: np.zeros(n_sess, int) for k, _, _ in RULES}
    for i, a in enumerate(names):
        for b in names[i + 1:]:
            if {a, b} == {"Rahu", "Ketu"}:
                continue
            s = (L[b] - L[a]) % 360
            moon = "Moon" in (a, b)
            outer = bool({a, b} & OUTER)
            for ang in ANG:
                for tgt in {ang, (360 - ang) % 360}:
                    f = ((s - tgt + 180) % 360) - 180
                    f0, f1 = f[:-1], f[1:]
                    hit = ((f0 == 0) | ((f0 < 0) != (f1 < 0))) & (np.abs(f0 - f1) < 90)
                    idx = sess_idx[:-1][hit]
                    idx = idx[idx >= 0]
                    c = np.bincount(idx, minlength=n_sess)
                    if moon and ang in MINOR:
                        groups["A1"] += c
                    if moon and outer and ang in MAJOR:
                        groups["A2"] += c
                    if moon and outer:
                        groups["A3"] += c
                    if ang in MINOR:
                        groups["A4"] += c
                    if ang in SOFT:
                        groups["A5"] += c
                    if ang in MAJOR:
                        groups["A6"] += c
    return groups


def session_frame(dates):
    """20-minute grid covering every session; sess_idx[i] = session of grid point i (or -1 in the 17-18 ET break)."""
    t0 = dt.datetime.combine(dates[0] - dt.timedelta(days=1), dt.time(18), NY).astimezone(UTC)
    t1 = dt.datetime.combine(dates[-1], dt.time(17), NY).astimezone(UTC)
    n = int((t1 - t0) / STEP) + 2
    sess_idx = np.full(n, -1)
    for k, d in enumerate(dates):
        a = dt.datetime.combine(d - dt.timedelta(days=1), dt.time(18), NY).astimezone(UTC)
        i = int((a - t0) / STEP)
        sess_idx[i:i + 69] = k
    return t0, n, sess_idx


def tithi_parity(L, sess_idx, n_sess):
    ti = (((L["Moon"] - L["Sun"]) % 360) // 12).astype(int) + 1         # tithi number 1-30
    mid = sess_idx.copy()
    out = np.zeros(n_sess, int)
    odd = np.bincount(mid[mid >= 0], weights=(ti[mid >= 0] % 2 == 1), minlength=n_sess)
    tot = np.bincount(mid[mid >= 0], minlength=n_sess)
    out[:] = (odd * 2 > tot).astype(int)                                  # 1 = odd tithi for most of the session
    return out


def load(name):
    r = list(csv.reader(open(BT / f"{name}_daily_2000.csv")))[1:]
    return [(dt.date.fromisoformat(x[0]), float(x[4])) for x in r if x[4]]


def rows_for(name):
    ser = load(name)
    yr, tmp = {}, []
    for (d0, c0), (d1, c1) in zip(ser, ser[1:]):
        if d1 < dt.date(2000, 11, 20) or d1 >= FIRST_EXCLUDED or c1 == c0:
            continue
        y = d1.year if (d1.month, d1.day) >= (11, 20) else d1.year - 1
        yr.setdefault(y, [0, 0])
        yr[y][0] += 1
        yr[y][1] += c1 > c0
        tmp.append((d1, c1 > c0, y, 100 * (c1 / c0 - 1)))
    return [dict(date=d, up=u, base=yr[y][1] / yr[y][0], ret=r) for d, u, y, r in tmp]


def score(rows, on):
    """Up share when on vs base; calls right (on->up, off->down) vs chance."""
    x = [r for r, o in zip(rows, on) if o]
    y = [r for r, o in zip(rows, on) if not o]
    if not x or not y:
        return None
    k, e = sum(r["up"] for r in x), sum(r["base"] for r in x)
    v = sum(r["base"] * (1 - r["base"]) for r in x)
    z = (k - e) / math.sqrt(v)
    right = k + sum(1 - r["up"] for r in y)
    chance = e + sum(1 - r["base"] for r in y)
    vv = v + sum(r["base"] * (1 - r["base"]) for r in y)
    z2 = (right - chance) / math.sqrt(vv)
    return dict(on_n=len(x), on_up=round(100 * k / len(x), 1), base=round(100 * e / len(x), 1),
                diff=round(100 * (k - e) / len(x), 1), z=round(z, 2), p=round(0.5 * math.erfc(z / math.sqrt(2)), 4),
                off_n=len(y), off_up=round(100 * sum(r["up"] for r in y) / len(y), 1),
                calls_right=round(100 * right / len(rows), 1), calls_chance=round(100 * chance / len(rows), 1),
                p_calls=round(0.5 * math.erfc(z2 / math.sqrt(2)), 4),
                mean_ret_on=round(sum(r["ret"] for r in x) / len(x), 3), mean_ret_off=round(sum(r["ret"] for r in y) / len(y), 3))


def bh(ps):
    n = len(ps)
    order = sorted(range(n), key=lambda i: ps[i])
    q, prev = [0.0] * n, 1.0
    for rank, i in reversed(list(enumerate(order, 1))):
        prev = min(prev, ps[i] * n / rank)
        q[i] = prev
    return q


def features(dates):
    t0, n, sidx = session_frame(dates)
    L = longitudes(t0, n)
    g = exact_counts(L, sidx, len(dates))
    g["A7"] = tithi_parity(L, sidx, len(dates))
    return g


def main():
    E.init()
    t = time.time()
    week = [dt.date(2026, 12, d) for d in (14, 15, 16, 17, 18)]
    wk = features(week)
    week_counts = {k: v.tolist() for k, v in wk.items()}
    up_parity = int(wk["A7"][1])                                         # Tue 15 Dec, an up day
    assert wk["A7"][3] == up_parity and all(wk["A7"][i] != up_parity for i in (0, 2, 4)), week_counts["A7"]
    res = dict(made=dt.datetime.now(NY).strftime("%Y-%m-%d %H:%M ET"), plan=__doc__.split("Usage")[0].strip(),
               week_check=week_counts, tithi_up_parity="odd" if up_parity else "even", tests=[], dose_response={})
    rows = {m: rows_for(f"{m}_{s}") for m, s in (("gold", "GC_F"), ("silver", "SI_F"))}
    dates = sorted({r["date"] for m in rows for r in rows[m]})
    feat = features(dates)
    pos = {d: i for i, d in enumerate(dates)}
    print("features", f"{time.time() - t:.0f}s", flush=True)
    rules = RULES + [("A7", f"tithi parity ({res['tithi_up_parity']} tithi -> up)", None)]
    for m, R in rows.items():
        for key, label, thr in rules:
            c = feat[key][[pos[r["date"]] for r in R]]
            on = (c == up_parity) if key == "A7" else (c >= thr)
            row = dict(market=m, rule=key, label=label, threshold=thr)
            for hn, cond in (("2000-2013", lambda d: d < SPLIT), ("2013-2026", lambda d: d >= SPLIT), ("all", lambda d: True)):
                sel = [i for i, r in enumerate(R) if cond(r["date"])]
                row[hn] = score([R[i] for i in sel], [bool(on[i]) for i in sel])
            res["tests"].append(row)
            if key != "A7":
                lv = {}
                for v in sorted(set(c.tolist())):
                    x = [r for r, cc in zip(R, c) if cc == v]
                    if len(x) >= 30:
                        lv[str(v)] = dict(n=len(x), up=round(100 * sum(r["up"] for r in x) / len(x), 1),
                                          base=round(100 * sum(r["base"] for r in x) / len(x), 1))
                res["dose_response"][f"{m} {key}"] = lv
    for t_, q in zip(res["tests"], bh([t_["all"]["p"] for t_ in res["tests"]])):
        t_["q"] = round(q, 4)
        t_["passes"] = bool(q < 0.05 and t_["2000-2013"]["diff"] > 0 and t_["2013-2026"]["diff"] > 0)
    # post hoc (seen in the dose-response table after the run, not a planned test): exactly two
    res["post_hoc"] = dict(note="Noticed after the run among the %d count-level cells of the dose-response table; not a planned test."
                                % sum(len(v) for v in res["dose_response"].values()), cells=[])
    for key in ("A1", "A4"):
        for m, R in rows.items():
            c = feat[key][[pos[r["date"]] for r in R]]
            for hn, cond in (("2000-2013", lambda d: d < SPLIT), ("2013-2026", lambda d: d >= SPLIT)):
                sel = [i for i, r in enumerate(R) if cond(r["date"])]
                s_ = score([R[i] for i in sel], [bool(c[i] == 2) for i in sel])
                res["post_hoc"]["cells"].append(dict(rule=f"{key} == 2", market=m, half=hn, n=s_["on_n"], up=s_["on_up"], base=s_["base"], p=s_["p"]))
    res["verdict"] = ("PASS: " + ", ".join(f"{t_['market']} {t_['rule']}" for t_ in res["tests"] if t_["passes"])) \
        if any(t_["passes"] for t_ in res["tests"]) else "No rule passes (BH q < 0.05 and above base in both halves)."
    OUT.write_text(json.dumps(res, indent=1))
    print(res["verdict"], f"{time.time() - t:.0f}s")


if __name__ == "__main__":
    main()
