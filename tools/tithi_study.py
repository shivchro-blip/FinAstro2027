"""Tithi on the S&P 500 and the BSE Sensex, 20 Nov 2000 - 31 Oct 2026: every tithi, the classical groups, and the
tithis from now to the end of January 2027 with their records (user, 2 Dec 2026: "we are missing Tithi").

    python tools/tithi_study.py

A session's tithi is the one in force at local sunrise (New York for the S&P, Mumbai for the Sensex), as a panchang
reads it. Tithi = Moon - Sun elongation in 12-degree steps (frame-free: the ayanamsa cancels). Shukla 1-15 (Purnima = 15),
Krishna 16-30 (Amavasya = 30).
Tests (the PROJECT_KNOWLEDGE.md section 6 conventions):
  * direction: the session's close against the previous close, up share vs the same Nov-Nov year's up share among
    nonzero moves (chance for the same up/down mix), two-sided Poisson-binomial p; halves split 20 Nov 2013;
    Benjamini-Hochberg across every tithi and market;
  * volatility: |daily move| / that year's mean |daily move| (1.00 = normal); days of 2%+;
  * consistency: tithis leaning the same way in all four market-half cells, against shuffled outcomes;
  * walk-forward: tithis picked on 2000-2013 (10+ points from chance, p < 0.10, same sign on both markets) called on
    2013-2026.
Nothing here becomes a rule: no source states a market direction for a tithi by itself (the catalogue's tithi rules -
Ekadashi on Friday, Kshay/Vriddhi tithi, Shukla Trayodashi on Tuesday or Saturday - are tested in their own rows).
Writes build/pdfref/tithi_study_ET.json.
"""
from __future__ import annotations

import collections
import datetime as dt
import importlib.util
import json
import pathlib
import random
import sys
from zoneinfo import ZoneInfo

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
spec = importlib.util.spec_from_file_location("yc_tithi", ROOT / "tools" / "yoga_claim.py")
YC = importlib.util.module_from_spec(spec)
spec.loader.exec_module(YC)
from finastro import ephem, panchang  # noqa: E402
from finastro.config import CONF  # noqa: E402

OUT = ROOT / "build" / "pdfref" / "tithi_study_ET.json"
ET = ZoneInfo("America/New_York")
IST = ZoneInfo("Asia/Kolkata")
LO, HI, SPLIT = YC.LO, YC.HI, YC.SPLIT
FLAT = YC.FLAT
SHUFFLES = 200
SEED = 20261202
GROUPS = {"Nanda (1, 6, 11)": (1, 6, 11), "Bhadra (2, 7, 12)": (2, 7, 12), "Jaya (3, 8, 13)": (3, 8, 13), "Rikta (4, 9, 14)": (4, 9, 14),
          "Purna (5, 10, 15)": (5, 10, 15)}
SPECIAL = {"Ekadashi": (11, 26), "Purnima": (15,), "Amavasya": (30,), "Ashtami": (8, 23), "Chaturdashi": (14, 29), "Chaturthi": (4, 19),
           "Pratipada": (1, 16)}


def tname(n):
    """'Shukla Dashami', 'Krishna Ekadashi'; Purnima and Amavasya need no fortnight."""
    return panchang.tithi_name(n) if n in (15, 30) else f"{panchang.paksha_of(n)} {panchang.tithi_name(n)}"


def group_of(n):
    k = (n - 1) % 15 + 1
    return next(g for g, v in GROUPS.items() if k in v)


def tithi_at(t):
    return int(ephem.elongation_angle(t) // 12) + 1


def market_days(mk):
    rows, _ = YC.read_prices(YC.MK[mk]["file"], mk)
    loc = CONF["locations"][YC.MK[mk]["loc"]]
    out = []
    for i in range(1, len(rows)):
        d, o, c = rows[i]
        if not (LO <= d <= HI):
            continue
        sr = panchang.sunrise(d, loc)
        out.append(dict(d=d, r1=(c / rows[i - 1][2] - 1) * 100, t=tithi_at(sr)))
    return out


def shares(days):
    s = collections.defaultdict(lambda: [0, 0])
    for x in days:
        if x["r1"] != 0:
            s[YC.nov_year(x["d"])][0] += x["r1"] > 0
            s[YC.nov_year(x["d"])][1] += 1
    return {k: u / n for k, (u, n) in s.items()}


def ups(days, sel, sh, rule=False):
    """Up share on the selected sessions vs chance (the same years' up share)."""
    its = [(x["r1"] > 0, sh[YC.nov_year(x["d"])]) for x in days if sel(x) and x["r1"] != 0 and (not rule or abs(x["r1"]) >= FLAT)]
    if not its:
        return dict(n=0)
    k = sum(a for a, _ in its)
    pr = [q for _, q in its]
    exp = sum(pr) / len(pr) * 100
    return dict(n=len(its), up=round(k / len(its) * 100, 1), chance=round(exp, 1), edge=round(k / len(its) * 100 - exp, 1), p=round(YC.p_two(k, pr), 4))


def calls(days, sel_dir, sh):
    """Direction calls: sel_dir(x) -> +1 / -1 / 0; right share vs chance for the same up/down mix."""
    its = []
    for x in days:
        c = sel_dir(x)
        if not c or abs(x["r1"]) < FLAT:
            continue
        u = sh[YC.nov_year(x["d"])]
        its.append(((x["r1"] > 0) == (c > 0), u if c > 0 else 1 - u))
    if not its:
        return dict(n=0)
    k = sum(a for a, _ in its)
    pr = [q for _, q in its]
    return dict(n=len(its), right=k, hit=round(k / len(its) * 100, 1), chance=round(sum(pr) / len(pr) * 100, 1), p=round(YC.p_two(k, pr), 4))


def vol(days, sel):
    ym = collections.defaultdict(list)
    for x in days:
        ym[YC.nov_year(x["d"])].append(abs(x["r1"]))
    ym = {k: np.mean(v) for k, v in ym.items()}
    ev = [abs(x["r1"]) / ym[YC.nov_year(x["d"])] for x in days if sel(x)]
    big = [abs(x["r1"]) >= 2 for x in days if sel(x)]
    allbig = np.mean([abs(x["r1"]) >= 2 for x in days]) * 100
    return dict(sessions=len(ev), size=round(float(np.mean(ev)), 2) if ev else None, big=round(float(np.mean(big)) * 100, 1) if big else None, big_all=round(float(allbig), 1))


def consistent_count(by):
    """Tithis whose edge has the same sign in all four market-half cells."""
    n = 0
    for t in range(1, 31):
        e = [by[mk][h][t]["edge"] for mk in ("spx", "sensex") for h in ("first", "second") if by[mk][h][t].get("n")]
        if len(e) == 4 and (all(v > 0 for v in e) or all(v < 0 for v in e)):
            n += 1
    return n


def main():
    YC.set_frame()
    data = {mk: market_days(mk) for mk in ("spx", "sensex")}
    res = dict(window=[str(LO), str(HI)], split=str(SPLIT), reading="tithi at local sunrise (New York for the S&P, Mumbai for the Sensex)", markets={})
    by = {}
    fam = []
    for mk, days in data.items():
        sh = shares(days)
        first = [x for x in days if x["d"] < SPLIT]
        second = [x for x in days if x["d"] >= SPLIT]
        shf, shs = shares(first), shares(second)
        rows = []
        by[mk] = {"first": {}, "second": {}}
        for t in range(1, 31):
            s = ups(days, lambda x, t=t: x["t"] == t, sh)
            f = ups(first, lambda x, t=t: x["t"] == t, shf)
            g = ups(second, lambda x, t=t: x["t"] == t, shs)
            by[mk]["first"][t], by[mk]["second"][t] = f, g
            rows.append(dict(tithi=t, name=tname(t), group=group_of(t), all=s, first=f, second=g, rule=ups(days, lambda x, t=t: x["t"] == t, sh, rule=True),
                             vol=vol(days, lambda x, t=t: x["t"] == t)))
            fam.append((mk, t, s["p"]))
        grp = {g: dict(all=ups(days, lambda x, v=v: (x["t"] - 1) % 15 + 1 in v, sh), first=ups(first, lambda x, v=v: (x["t"] - 1) % 15 + 1 in v, shf),
                       second=ups(second, lambda x, v=v: (x["t"] - 1) % 15 + 1 in v, shs), vol=vol(days, lambda x, v=v: (x["t"] - 1) % 15 + 1 in v)) for g, v in GROUPS.items()}
        spc = {k: dict(all=ups(days, lambda x, v=v: x["t"] in v, sh), first=ups(first, lambda x, v=v: x["t"] in v, shf),
                       second=ups(second, lambda x, v=v: x["t"] in v, shs), vol=vol(days, lambda x, v=v: x["t"] in v)) for k, v in SPECIAL.items()}
        pak = {p: dict(all=ups(days, lambda x, p=p: panchang.paksha_of(x["t"]) == p, sh), first=ups(first, lambda x, p=p: panchang.paksha_of(x["t"]) == p, shf),
                       second=ups(second, lambda x, p=p: panchang.paksha_of(x["t"]) == p, shs)) for p in ("Shukla", "Krishna")}
        res["markets"][mk] = dict(sessions=len(days), tithis=rows, groups=grp, special=spc, paksha=pak)
    q = YC.bh([p for _, _, p in fam])
    for (mk, t, _), qq in zip(fam, q):
        res["markets"][mk]["tithis"][t - 1]["all"]["q"] = round(qq, 4)
    lo = sorted(((qq, mk, t) for (mk, t, _), qq in zip(fam, q)))[0]
    res["lowest_q"] = dict(q=round(lo[0], 4), market=lo[1], tithi=tname(lo[2]))
    # consistency vs shuffled outcomes (shuffle each market's moves within each year)
    real = consistent_count(by)
    rng = random.Random(SEED)
    counts = []
    for _ in range(SHUFFLES):
        sb = {}
        for mk, days in data.items():
            yr = collections.defaultdict(list)
            for x in days:
                yr[YC.nov_year(x["d"])].append(x["r1"])
            for v in yr.values():
                rng.shuffle(v)
            it = {k: iter(v) for k, v in yr.items()}
            sh_days = [dict(d=x["d"], t=x["t"], r1=next(it[YC.nov_year(x["d"])])) for x in days]
            fi = [x for x in sh_days if x["d"] < SPLIT]
            se = [x for x in sh_days if x["d"] >= SPLIT]
            a, b = shares(fi), shares(se)
            sb[mk] = {"first": {t: ups(fi, lambda x, t=t: x["t"] == t, a) for t in range(1, 31)},
                      "second": {t: ups(se, lambda x, t=t: x["t"] == t, b) for t in range(1, 31)}}
        counts.append(consistent_count(sb))
    cons = [tname(t) + (" (up)" if by["spx"]["first"][t]["edge"] > 0 else " (down)") for t in range(1, 31)
            if all(by[mk][h][t].get("n") for mk in by for h in ("first", "second"))
            and len({by[mk][h][t]["edge"] > 0 for mk in by for h in ("first", "second")}) == 1]
    res["consistency"] = dict(consistent=real, tithis=cons, shuffled_mean=round(float(np.mean(counts)), 2),
                              share_shuffles_at_least=round(float(np.mean([c >= real for c in counts])), 3))
    # walk-forward
    pick = {}
    for t in range(1, 31):
        f = [by[mk]["first"][t] for mk in by]
        if all(x.get("n") and abs(x["edge"]) >= 10 and x["p"] < 0.10 for x in f) and len({x["edge"] > 0 for x in f}) == 1:
            pick[t] = 1 if f[0]["edge"] > 0 else -1
    if not pick:          # looser: either market
        for t in range(1, 31):
            f = [by[mk]["first"][t] for mk in by]
            e = [x["edge"] for x in f if x.get("n")]
            if any(x.get("n") and abs(x["edge"]) >= 8 and x["p"] < 0.10 for x in f) and (all(v > 0 for v in e) or all(v < 0 for v in e)):
                pick[t] = 1 if e[0] > 0 else -1
    wf = {}
    for mk, days in data.items():
        second = [x for x in days if x["d"] >= SPLIT]
        wf[mk] = calls(second, lambda x: pick.get(x["t"], 0), shares(second))
    res["walk_forward"] = dict(picked={tname(t): ("up" if c > 0 else "down") for t, c in pick.items()}, scores=wf)
    # tithis from 1 Nov 2026 to 31 Jan 2027, with each tithi's record
    a = dt.datetime(2026, 11, 1, tzinfo=ET)
    b = dt.datetime(2027, 2, 1, tzinfo=ET)
    bd = panchang.tithi_boundaries(a, b)
    first_t = tithi_at(a)
    spans = []
    prev, cur = a, first_t
    for x in bd:
        spans.append(dict(tithi=cur, name=tname(cur), start=prev.astimezone(ET).isoformat(timespec="minutes"),
                          end=x.instant.astimezone(ET).isoformat(timespec="minutes"), started_before=prev == a))
        prev, cur = x.instant, x.num_to
    spans.append(dict(tithi=cur, name=tname(cur), start=prev.astimezone(ET).isoformat(timespec="minutes"), end=None, started_before=False))
    res["spans"] = spans
    sess = {}
    for mk in ("spx", "sensex"):
        loc = CONF["locations"][YC.MK[mk]["loc"]]
        d = dt.date(2026, 11, 1)
        while d <= dt.date(2027, 1, 31):
            if d.weekday() < 5:
                sess.setdefault(str(d), {})[mk] = tithi_at(panchang.sunrise(d, loc))
            d += dt.timedelta(days=1)
    res["sunrise_tithi"] = sess
    res["verdict"] = verdict(res)
    OUT.write_text(json.dumps(res, indent=1, default=str))
    for v in res["verdict"]:
        print("-", v)


def verdict(res):
    m = res["markets"]
    best = sorted(((r["all"]["p"], mk, r) for mk in m for r in m[mk]["tithis"]), key=lambda x: x[0])[:3]
    c, w = res["consistency"], res["walk_forward"]
    out = [f"Every tithi on both markets ({len(m['spx']['tithis']) * 2} tests): the lowest Benjamini-Hochberg q is {res['lowest_q']['q']} "
           f"({res['lowest_q']['tithi']}, {YC.MK[res['lowest_q']['market']]['short']}). Strongest nominal: "
           + "; ".join(f"{r['name']} on the {YC.MK[mk]['short']} up {r['all']['up']}% vs {r['all']['chance']}% (p {r['all']['p']})" for _, mk, r in best) + ".",
           f"Same direction in all four market-half cells: {c['consistent']} tithis ({', '.join(c['tithis']) or 'none'}), against {c['shuffled_mean']} on shuffled "
           f"outcomes ({c['share_shuffles_at_least'] * 100:.0f}% of shuffles find as many).",
           "Picked on 2000-2013 and called on 2013-2026: " + (", ".join(f"{k} {v}" for k, v in w["picked"].items()) or "nothing qualified") + "; "
           + "; ".join(f"{YC.MK[mk]['short']} {s['right']}/{s['n']} = {s['hit']}% vs {s['chance']}% (p {s['p']})" if s.get("n") else f"{YC.MK[mk]['short']} no calls"
                       for mk, s in w["scores"].items()) + ".",
           "Groups (Nanda, Bhadra, Jaya, Rikta, Purna) and special tithis (Ekadashi, Purnima, Amavasya, Ashtami, Chaturdashi): "
           + "; ".join(f"{g} {YC.MK[mk]['short']} {m[mk]['groups'][g]['all']['up']}% vs {m[mk]['groups'][g]['all']['chance']}%" for g in ("Rikta (4, 9, 14)",) for mk in m)
           + "; " + "; ".join(f"{k} {YC.MK[mk]['short']} {m[mk]['special'][k]['all']['up']}% vs {m[mk]['special'][k]['all']['chance']}%" for k in ("Ekadashi", "Purnima", "Amavasya") for mk in m) + "."]
    return out


if __name__ == "__main__":
    main()
