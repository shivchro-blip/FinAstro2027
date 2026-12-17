"""Five short-term "traditional financial astrology" timing rules (user, 29 Nov 2026), tested on the S&P 500 and the BSE Sensex,
20 Nov 2000 - 31 Oct 2026, and as filters on the FinAstrology11 yoga calls.

    python tools/western_timing_rules.py

The rules are Western-style (tropical signs, Ptolemaic aspects), so like every outside forecast they are checked and scored,
never added to our rules. Aspects between two bodies are the same in both zodiacs; ingresses and void-of-course use tropical
signs, as the tradition does. Prices: daily closes, each market in its own time.
  1 Lunar cycle   a) New Moon -> long bias: the 5 sessions after the first session on/after each New Moon, up vs the same-year
                     5-session up share (one call per lunation).  b) Full Moon -> tops: the 5 sessions after each Full Moon, down
                     vs chance; and Full-Moon-window volatility.  c) Void-of-course Moon (no exact major aspect - 0/60/90/120/180 -
                     to Sun..Pluto before the Moon leaves its tropical sign) -> drifting price: smaller daily moves.
  2 Mercury retrograde (and +-3 days of its stations) -> higher volatility, more reversals.
  3 Mars conjunct/square/opposite Saturn or Uranus (2 deg orb) -> sharper swings; also Mars hard aspects to any planet.
  4 Stations of Mercury/Venus/Mars and tropical ingresses of Mercury/Venus/Mars -> a swing high/low (close highest or lowest of
    the 11 sessions around it) within +-2 sessions, vs the same rate around every session.
  5 Not testable (use price confirmation).
Volatility is measured as |daily return| divided by that year's mean |daily return| (1.00 = normal); the difference between
event and other sessions uses standard errors clustered by calendar month (volatility clusters). Direction claims are scored
like everything else here (0.5% rule, same-year chance, two-sided p). Both halves (split 20 Nov 2013) are shown.
Writes build/pdfref/western_timing_rules_ET.json.
"""
from __future__ import annotations

import collections
import datetime as dt
import importlib.util
import json
import math
import pathlib
import sys

import numpy as np
import swisseph as swe
import sys as _sys
import pathlib as _pl
_sys.path.insert(0, str(_pl.Path(__file__).resolve().parents[1]))
from finastro.ephem import calc_ut_auto  # noqa: E402  checked pinned files; explicit Moshier only before 1800

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
spec = importlib.util.spec_from_file_location("yc_wt", ROOT / "tools" / "yoga_claim.py")
YC = importlib.util.module_from_spec(spec)
spec.loader.exec_module(YC)
from nitya_yoga import stats as ST  # noqa: E402

OUT = ROOT / "build" / "pdfref" / "western_timing_rules_ET.json"
UTC = dt.timezone.utc
T0 = dt.datetime(2000, 9, 1, tzinfo=UTC)
T1 = dt.datetime(2027, 3, 1, tzinfo=UTC)
BODIES = {"Sun": swe.SUN, "Moon": swe.MOON, "Mercury": swe.MERCURY, "Venus": swe.VENUS, "Mars": swe.MARS, "Jupiter": swe.JUPITER,
          "Saturn": swe.SATURN, "Uranus": swe.URANUS, "Neptune": swe.NEPTUNE, "Pluto": swe.PLUTO}
ASPECTS = (0, 60, 90, 120, 180)


def jd(t):
    return swe.julday(t.year, t.month, t.day, t.hour + t.minute / 60 + t.second / 3600)


def ephemeris():
    """Hourly tropical longitudes and speeds."""
    swe.set_ephe_path(str(ROOT / "ephe"))
    n = int((T1 - T0).total_seconds() // 3600) + 1
    j0 = jd(T0)
    lon = {b: np.empty(n) for b in BODIES}
    spd = {b: np.empty(n) for b in BODIES}
    for i in range(n):
        j = j0 + i / 24
        for b, k in BODIES.items():
            x = calc_ut_auto(j, k, swe.FLG_SWIEPH | swe.FLG_SPEED)[0]
            lon[b][i], spd[b][i] = x[0], x[3]
    return lon, spd, n


def hour_index(t):
    return int((t - T0).total_seconds() // 3600)


def events(lon, spd, n):
    ev = collections.defaultdict(list)
    el = (lon["Moon"] - lon["Sun"]) % 360
    for i in range(1, n):
        if el[i] < el[i - 1] - 180:
            ev["new_moon"].append(i)
        if el[i - 1] < 180 <= el[i]:
            ev["full_moon"].append(i)
    for b in ("Mercury", "Venus", "Mars"):
        s = spd[b]
        for i in range(1, n):
            if np.sign(s[i]) != np.sign(s[i - 1]):
                ev[f"{b} station"].append(i)
            if int(lon[b][i] // 30) != int(lon[b][i - 1] // 30):
                ev[f"{b} ingress"].append(i)
    for other in ("Sun", "Mercury", "Venus", "Jupiter", "Saturn", "Uranus", "Neptune", "Pluto"):
        sep = np.abs(((lon["Mars"] - lon[other]) + 180) % 360 - 180)
        hard = np.min(np.abs(sep[:, None] - np.array([0, 90, 180])[None, :]), axis=1) <= 2.0
        ev[f"Mars hard {other}"] = hard            # boolean per hour
    ev["mercury_rx"] = spd["Mercury"] < 0
    return ev


def voc_hours(lon, n):
    """Boolean per hour: Moon void of course (no exact major aspect to Sun..Pluto before it leaves its tropical sign)."""
    moon = lon["Moon"]
    sign = (moon // 30).astype(int)
    last_aspect = np.zeros(n, dtype=bool)
    for b in BODIES:
        if b == "Moon":
            continue
        a = (moon - lon[b]) % 360
        for asp in ASPECTS:
            for target in ((asp,) if asp in (0, 180) else (asp, 360 - asp)):
                d = (a - target + 180) % 360 - 180
                cross = np.where((d[:-1] < 0) & (d[1:] >= 0))[0] + 1
                last_aspect[cross] = True
    voc = np.zeros(n, dtype=bool)
    nxt = n
    has_aspect_ahead = False
    for i in range(n - 1, -1, -1):        # walk backwards: within a sign, VOC until the next aspect time
        if i < n - 1 and sign[i] != sign[i + 1]:
            has_aspect_ahead = False
        if last_aspect[i]:
            has_aspect_ahead = True
        voc[i] = not has_aspect_ahead
    return voc


def market(mk):
    rows, _ = YC.read_prices(YC.MK[mk]["file"], mk)
    D = [r[0] for r in rows]
    C = np.array([r[2] for r in rows])
    tz, oc = YC.MK[mk]["tz"], (YC.MK[mk]["open"], YC.MK[mk]["close"])
    return D, C, tz, oc


def cluster_diff(x, ev, months):
    """Mean of x on event sessions minus others, with standard error clustered by month."""
    x, ev = np.asarray(x), np.asarray(ev, bool)
    if ev.sum() < 5 or (~ev).sum() < 5:
        return None
    d = x[ev].mean() - x[~ev].mean()
    resid = np.where(ev, x - x[ev].mean(), x - x[~ev].mean())
    w = np.where(ev, 1 / ev.sum(), -1 / (~ev).sum())
    g = collections.defaultdict(float)
    for m, r_, w_ in zip(months, resid, w):
        g[m] += r_ * w_
    se = math.sqrt(sum(v * v for v in g.values()))
    return dict(event=round(float(x[ev].mean()), 3), other=round(float(x[~ev].mean()), 3), sessions=int(ev.sum()),
                p=ST.norm_two_sided(d / se) if se > 0 else None)


def main():
    lon, spd, n = ephemeris()
    ev = events(lon, spd, n)
    voc = voc_hours(lon, n)
    res = dict(window=[str(YC.LO), str(YC.HI)], markets={})
    for mk in ("spx", "sensex"):
        D, C, tz, (o_t, c_t) = market(mk)
        idx = [i for i, d in enumerate(D) if YC.LO <= d <= YC.HI and i >= 5]
        r1 = np.array([(C[i] / C[i - 1] - 1) * 100 for i in idx])
        years = [YC.nov_year(D[i]) for i in idx]
        ymean = collections.defaultdict(list)
        for y, r in zip(years, r1):
            ymean[y].append(abs(r))
        ym = {y: np.mean(v) for y, v in ymean.items()}
        vol = np.array([abs(r) / ym[y] for r, y in zip(r1, years)])
        big = np.abs(r1) >= 2.0
        months = [f"{D[i]:%Y-%m}" for i in idx]
        halves = np.array([D[i] >= YC.SPLIT for i in idx])
        sess = []
        for i in idx:
            a = dt.datetime.combine(D[i], o_t, tz).astimezone(UTC)
            b = dt.datetime.combine(D[i], c_t, tz).astimezone(UTC)
            sess.append((max(0, hour_index(a)), min(n - 1, hour_index(b))))
        def during(flag):
            return np.array([flag[a:b + 1].mean() >= 0.5 if b > a else bool(flag[a]) for a, b in sess])
        def near_dates(hours, days):
            dts = sorted((T0 + dt.timedelta(hours=h)).astimezone(tz).date() for h in hours)
            out = np.zeros(len(idx), dtype=bool)
            for k, i in enumerate(idx):
                j = np.searchsorted(np.array(dts, dtype="datetime64[D]"), np.datetime64(D[i]))
                for jj in (j - 1, j):
                    if 0 <= jj < len(dts) and abs((D[i] - dts[jj]).days) <= days:
                        out[k] = True
            return out
        R = {}
        def volrow(name, flag):
            R[name] = dict(all=cluster_diff(vol, flag, months), first=cluster_diff(vol[~halves], flag[~halves], [m for m, h in zip(months, halves) if not h]),
                           second=cluster_diff(vol[halves], flag[halves], [m for m, h in zip(months, halves) if h]),
                           big_day_rate=[round(float(big[flag].mean()) * 100, 1), round(float(big[~flag].mean()) * 100, 1)] if flag.any() else None)
        # 1a/1b direction: one call per lunation, 5 sessions after the first session on/after the event
        sh5 = {}
        for y in set(years):
            ii = [k for k, yy in enumerate(years) if yy == y]
            r5 = [(C[idx[k] + 5] / C[idx[k]] - 1) * 100 for k in ii if idx[k] + 5 < len(C)]
            u, dn = sum(x > YC.FLAT for x in r5), sum(x < -YC.FLAT for x in r5)
            sh5[y] = u / (u + dn) if u + dn else 0.5
        def lunation(key, direction):
            items = {"all": [], "first": [], "second": []}
            for h in ev[key]:
                t = (T0 + dt.timedelta(hours=h)).astimezone(tz).date()
                k = next((k for k, i in enumerate(idx) if D[i] >= t), None)
                if k is None or idx[k] + 5 >= len(C):
                    continue
                i = idx[k]
                r = (C[i + 5] / C[i - 1] - 1) * 100
                if abs(r) < YC.FLAT:
                    continue
                u = sh5[years[k]]
                it = ((r > 0) == (direction > 0), u if direction > 0 else 1 - u)
                items["all"].append(it)
                items["second" if D[i] >= YC.SPLIT else "first"].append(it)
            out = {}
            for kk, its in items.items():
                k_ = int(sum(a for a, _ in its))
                pr = [q for _, q in its]
                out[kk] = dict(n=len(its), right=k_, hit=round(k_ / len(its) * 100, 1), chance=round(sum(pr) / len(its) * 100, 1),
                               p=round(ST.poisson_binomial_p(k_, pr), 4)) if its else dict(n=0)
            return out
        R["1a New Moon -> up over next 5 sessions"] = lunation("new_moon", 1)
        R["1b Full Moon -> down over next 5 sessions"] = lunation("full_moon", -1)
        volrow("1b Full Moon window (+-2 days) volatility", near_dates(ev["full_moon"], 2))
        volrow("1c Void-of-course Moon (most of the session) volatility", during(voc))
        volrow("2 Mercury retrograde volatility", during(ev["mercury_rx"]))
        volrow("2 Mercury station (+-3 days) volatility", near_dates(ev["Mercury station"], 3))
        rev = np.array([abs(r1[k]) >= 1 and abs(r1[k - 1]) >= 1 and np.sign(r1[k]) != np.sign(r1[k - 1]) for k in range(len(r1))])
        mr = during(ev["mercury_rx"])
        R["2 Mercury retrograde sharp reversals (1%+ either way)"] = dict(event_pct=round(float(rev[mr].mean()) * 100, 2), other_pct=round(float(rev[~mr].mean()) * 100, 2),
                                                                          diff=cluster_diff(rev.astype(float), mr, months))
        hard_su = ev["Mars hard Saturn"] | ev["Mars hard Uranus"]
        volrow("3 Mars hard aspect to Saturn or Uranus (2 deg) volatility", during(hard_su))
        anyhard = np.zeros(n, dtype=bool)
        for o in ("Sun", "Mercury", "Venus", "Jupiter", "Saturn", "Uranus", "Neptune", "Pluto"):
            anyhard |= ev[f"Mars hard {o}"]
        volrow("3 Mars hard aspect to any planet (2 deg) volatility", during(anyhard))
        # 4 pivots
        piv = np.zeros(len(idx), dtype=bool)
        for k, i in enumerate(idx):
            if i + 5 < len(C):
                w = C[i - 5:i + 6]
                piv[k] = C[i] in (w.max(), w.min())
        near_piv = np.array([piv[max(0, k - 2):k + 3].any() for k in range(len(idx))])
        base = float(near_piv.mean())
        p4 = {}
        for key in ("Mercury station", "Venus station", "Mars station", "Mercury ingress", "Venus ingress", "Mars ingress"):
            hits = []
            for h in ev[key]:
                t = (T0 + dt.timedelta(hours=h)).astimezone(tz).date()
                k = next((k for k, i in enumerate(idx) if D[i] >= t), None)
                if k is not None and YC.LO <= t <= YC.HI:
                    hits.append(near_piv[k])
            p4[key] = dict(events=len(hits), with_pivot_pct=round(float(np.mean(hits)) * 100, 1) if hits else None, base_pct=round(base * 100, 1),
                           p=round(ST.binom_two(int(sum(hits)), len(hits), base), 4) if hits else None)
        R["4 stations / ingresses -> swing high or low within +-2 sessions"] = p4
        # 5 yoga calls filtered by the rules
        rows, _ = YC.read_prices(YC.MK[mk]["file"], mk)
        days = {x["d"]: x for x in YC.sessions(mk, rows, YC.LO, YC.HI)}
        sh = YC.up_shares(list(days.values()))
        flags = {"none": np.ones(len(idx), bool), "not Mercury retrograde": ~mr, "no Mars hard aspect": ~during(anyhard), "not void-of-course": ~during(voc),
                 "calm (no Mercury Rx, Mars hard, VOC)": ~mr & ~during(anyhard) & ~during(voc), "bullish yogas within 2 days of New Moon": near_dates(ev["new_moon"], 2)}
        yo = {}
        for name, fl in flags.items():
            its = []
            for k, i in enumerate(idx):
                x = days.get(D[i])
                if not x or not fl[k]:
                    continue
                c = YC.call_of(x["ys"])
                if not c or (name.startswith("bullish") and c < 0) or abs(x["r1"]) < YC.FLAT:
                    continue
                u = sh[YC.nov_year(D[i])][1]
                its.append(((x["r1"] > 0) == (c > 0), u if c > 0 else 1 - u))
            k_ = int(sum(a for a, _ in its))
            pr = [q for _, q in its]
            yo[name] = dict(n=len(its), hit=round(k_ / len(its) * 100, 1), chance=round(sum(pr) / len(its) * 100, 1), p=round(ST.poisson_binomial_p(k_, pr), 4)) if its else dict(n=0)
        R["5 yoga calls filtered by the rules"] = yo
        res["markets"][mk] = R
    # the sky now: these events from 20 Nov 2026 to 15 Jan 2027, each with the record of its rule
    SIGNS = ("Aries", "Taurus", "Gemini", "Cancer", "Leo", "Virgo", "Libra", "Scorpio", "Sagittarius", "Capricorn", "Aquarius", "Pisces")
    w0, w1 = dt.datetime(2026, 11, 20, tzinfo=UTC), dt.datetime(2027, 1, 15, tzinfo=UTC)
    h0, h1 = hour_index(w0), hour_index(w1)
    now = []
    for key in ("new_moon", "full_moon", "Mercury station", "Venus station", "Mars station", "Mercury ingress", "Venus ingress", "Mars ingress"):
        for h in ev[key]:
            if h0 <= h <= h1:
                b_ = key.split()[0]
                if key == "new_moon":
                    text, rule = "New Moon", "1a New Moon -> up over next 5 sessions"
                elif key == "full_moon":
                    text, rule = "Full Moon", "1b Full Moon -> down over next 5 sessions"
                elif "ingress" in key:
                    text, rule = f"{b_} enters {SIGNS[int(lon[b_][h] // 30)]} (tropical)", key
                else:
                    text, rule = f"{b_} stations {'direct' if spd[b_][h] > 0 else 'retrograde'}", key
                now.append(dict(at=T0 + dt.timedelta(hours=h), end=None, kind=key, rule=rule, text=text))
    for o in ("Saturn", "Uranus", "Sun", "Mercury", "Venus", "Jupiter", "Neptune", "Pluto"):
        f = ev[f"Mars hard {o}"]
        h = h0
        while h < h1:
            if f[h]:
                e_ = h
                while e_ < n - 1 and f[e_ + 1]:
                    e_ += 1
                k = (h + e_) // 2
                sep = abs(((lon["Mars"][k] - lon[o][k]) + 180) % 360 - 180)
                asp = min(((abs(sep - t), nm) for t, nm in ((0, "conjunct"), (90, "square"), (180, "opposite"))))[1]
                rule = "3 Mars hard aspect to Saturn or Uranus (2 deg) volatility" if o in ("Saturn", "Uranus") else "3 Mars hard aspect to any planet (2 deg) volatility"
                now.append(dict(at=T0 + dt.timedelta(hours=h), end=T0 + dt.timedelta(hours=e_), kind="Mars hard", rule=rule,
                                text=f"Mars {asp} {o} (within 2 deg)", already=h == h0))
                h = e_ + 1
            else:
                h += 1
    res["sky_now"] = [dict(at=x["at"].astimezone(YC.ET).isoformat(timespec="minutes"), end=x["end"].astimezone(YC.ET).isoformat(timespec="minutes") if x["end"] else None,
                           **{k: v for k, v in x.items() if k not in ("at", "end")}) for x in sorted(now, key=lambda x: x["at"])]
    rx = [(T0 + dt.timedelta(hours=h)) for h in range(hour_index(dt.datetime(2026, 11, 29, 17, tzinfo=UTC)), hour_index(dt.datetime(2026, 11, 29, 18, tzinfo=UTC)))]
    hh = rx[0]
    k = hour_index(hh)
    el = (lon["Moon"][k] - lon["Sun"][k]) % 360
    res["now"] = dict(at=hh.astimezone(YC.ET).strftime("%a %d %b %Y %H:%M ET"), moon_sun_elongation=round(float(el), 1),
                      mercury_retrograde=bool(spd["Mercury"][k] < 0), voc=bool(voc[k]))
    # Benjamini-Hochberg across every full-period test (both markets), and the two-half / two-market consistency check
    fam = []
    for mk, R in res["markets"].items():
        for name, v in R.items():
            if name.startswith("4 "):
                for k2, v2 in v.items():
                    fam.append((mk, f"{name} | {k2}", v2.get("p")))
            elif name.startswith("5 "):
                for k2, v2 in v.items():
                    fam.append((mk, f"{name} | {k2}", v2.get("p")))
            elif "all" in v and v["all"]:
                fam.append((mk, name, v["all"].get("p")))
            elif "diff" in v and v["diff"]:
                fam.append((mk, name, v["diff"].get("p")))
    fam = [f for f in fam if f[2] is not None]
    q = ST.bh([f[2] for f in fam])
    res["family"] = dict(tests=len(fam), lowest=sorted(({"market": m, "test": t, "p": round(p_, 4), "bh_q": round(float(qq), 3)}
                                                        for (m, t, p_), qq in zip(fam, q)), key=lambda x: x["p"])[:8])
    OUT.write_text(json.dumps(res, indent=1, default=str))
    print(json.dumps(res["now"]))
    for x in res["sky_now"]:
        print("  ", x["at"], x["end"] or "", x["text"])
    print("\nfamily", json.dumps(res["family"], indent=1))
    for mk, R in res["markets"].items():
        print("\n==", mk)
        for k, v in R.items():
            print(" ", k, json.dumps(v, default=str)[:600])


if __name__ == "__main__":
    main()
