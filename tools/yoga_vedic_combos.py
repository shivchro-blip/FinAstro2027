"""Yoga + Moon strength, nakshatra, weekday and aspects: is there a combination that is right 60%+ and stays so on unseen years?
(user request, 29 Nov 2026: "think like a pro Vedic astrologer ... find a combination that crosses 60%")

    python tools/yoga_vedic_combos.py

Calls: the eight FinAstrology11 yogas at local sunrise, S&P 500 and BSE Sensex, 20 Nov 2000 - 31 Oct 2026, moves of 0.5% or more,
chance = the same-year up share for the call's direction (tools/yoga_claim.py). Sidereal Lahiri, mean node; aspects by the
project's whole-sign graha drishti (all planets 7th; Mars 4/8; Jupiter 5/9; Saturn 3/10; Rahu 7th; Ketu conjunction only).

A. CLASSICAL RULE, FIXED BEFORE TESTING (written before any result was seen; not tuned afterwards):
   Moon strength at sunrise = +1 Moon in Taurus (exalted) or Cancer (own) / -1 in Scorpio (debilitated)
                              +1 Shukla paksha / -1 Krishna paksha
                              +1 Jupiter joins or aspects the Moon; +1 Venus joins or aspects it
                              -1 Saturn joins or aspects it; -1 Mars joins or aspects it; -1 Rahu or Ketu joins it (Rahu also by 7th)
   A bullish yoga's call is taken only when Moon strength >= +1 (the yoga's promise supported); a bearish yoga's only when
   <= -1 (afflicted Moon confirms). Secondary, also fixed in advance: the stricter thresholds +2 / -2.
B. SEARCH WITH A HOLD-OUT: every (yoga, detail, value) cell - Moon nakshatra, Moon sign, weekday, Moon strength, and whether
   each of Jupiter, Venus, Saturn, Mars, Rahu/Ketu touches the Moon - with 20+ calls on 2000-2013 and a success rate of 60%+
   (p < 0.05) is chosen there and re-scored on 2013-2026; the same search on 200 shuffles of the outcomes (within yoga,
   market and year) shows how many such cells chance produces.
Nothing is added to the rules. Writes build/pdfref/yoga_vedic_combos_ET.json.
"""
from __future__ import annotations

import collections
import importlib.util
import json
import pathlib
import random
import sys

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
spec = importlib.util.spec_from_file_location("yc_vc", ROOT / "tools" / "yoga_claim.py")
YC = importlib.util.module_from_spec(spec)
spec.loader.exec_module(YC)
from finastro import ephem  # noqa: E402
from nitya_yoga import stats as ST  # noqa: E402

OUT = ROOT / "build" / "pdfref" / "yoga_vedic_combos_ET.json"
SIGNS = ("Aries", "Taurus", "Gemini", "Cancer", "Leo", "Virgo", "Libra", "Scorpio", "Sagittarius", "Capricorn", "Aquarius", "Pisces")
NAKS = ("Ashwini", "Bharani", "Krittika", "Rohini", "Mrigashira", "Ardra", "Punarvasu", "Pushya", "Ashlesha", "Magha", "Purva Phalguni",
        "Uttara Phalguni", "Hasta", "Chitra", "Swati", "Vishakha", "Anuradha", "Jyeshtha", "Mula", "Purva Ashadha", "Uttara Ashadha", "Shravana",
        "Dhanishta", "Shatabhisha", "Purva Bhadrapada", "Uttara Bhadrapada", "Revati")
DRISHTI = {"Sun": (7,), "Mercury": (7,), "Venus": (7,), "Moon": (7,), "Mars": (4, 7, 8), "Jupiter": (5, 7, 9), "Saturn": (3, 7, 10), "Rahu": (7,), "Ketu": ()}
MIN_N, MIN_HIT, MAX_P, SHUFFLES = 20, 60.0, 0.05, 200


def touches(planet_sign, moon_sign, planet):
    house = (moon_sign - planet_sign) % 12 + 1
    return house == 1 or house in DRISHTI[planet]


def moon_strength(t):
    s = {b: int(ephem.position(t, b).lon // 30) for b in ("Moon", "Jupiter", "Venus", "Saturn", "Mars", "Rahu", "Ketu")}
    sun, moon = ephem.position(t, "Sun").lon, ephem.position(t, "Moon").lon
    m = s["Moon"]
    t_ = dict(jupiter=touches(s["Jupiter"], m, "Jupiter"), venus=touches(s["Venus"], m, "Venus"), saturn=touches(s["Saturn"], m, "Saturn"),
              mars=touches(s["Mars"], m, "Mars"), node=touches(s["Rahu"], m, "Rahu") or s["Ketu"] == m)
    score = (1 if m in (1, 3) else -1 if m == 7 else 0) + (1 if (moon - sun) % 360 < 180 else -1)
    score += t_["jupiter"] + t_["venus"] - t_["saturn"] - t_["mars"] - t_["node"]
    return score, t_, NAKS[int(moon // (360 / 27))], SIGNS[m]


def build():
    out = []
    for mk in ("spx", "sensex"):
        rows, _ = YC.read_prices(YC.MK[mk]["file"], mk)
        days = YC.sessions(mk, rows, YC.LO, YC.HI)
        sh = YC.up_shares(days)
        for x in days:
            c = YC.call_of(x["ys"])
            if c and abs(x["r1"]) >= YC.FLAT:
                u = sh[YC.nov_year(x["d"])][1]
                score, t_, nak, msign = moon_strength(x["sunrise"])
                f = {"Moon nakshatra": nak, "Moon sign": msign, "weekday": f"{x['d']:%a}", "Moon strength": str(max(-3, min(3, score))),
                     **{f"{k.capitalize() if k != 'node' else 'Rahu/Ketu'} touches Moon": "yes" if v else "no" for k, v in t_.items()}}
                out.append(dict(market=mk, date=x["d"], year=YC.nov_year(x["d"]), yoga=YC.YN[x["ys"]], call=c, ok=(x["r1"] > 0) == (c > 0),
                                chance=u if c > 0 else 1 - u, score=score, f=f))
    return out


def summ(cs, oks=None):
    if not cs:
        return dict(n=0)
    oks = [c["ok"] for c in cs] if oks is None else oks
    k, probs = sum(oks), [c["chance"] for c in cs]
    return dict(n=len(cs), right=k, hit=round(k / len(cs) * 100, 1), chance=round(sum(probs) / len(cs) * 100, 1), p=round(ST.poisson_binomial_p(k, probs), 4))


def rule(cs, th):
    return [c for c in cs if (c["call"] > 0 and c["score"] >= th) or (c["call"] < 0 and c["score"] <= -th)]


def search(calls, oks=None):
    idx = {id(c): i for i, c in enumerate(calls)}
    g = collections.defaultdict(list)
    for c in calls:
        for k, v in c["f"].items():
            g[(c["yoga"], k, v)].append(c)
    found = []
    for key, cs in g.items():
        if len(cs) < MIN_N:
            continue
        s = summ(cs, None if oks is None else [oks[idx[id(c)]] for c in cs])
        if s["hit"] >= MIN_HIT and s["p"] < MAX_P:
            found.append(dict(yoga=key[0], detail=key[1], value=key[2], **s))
    return found, sum(1 for cs in g.values() if len(cs) >= MIN_N)


def main():
    ephem.init()
    YC.set_frame()
    calls = build()
    first = [c for c in calls if c["date"] < YC.SPLIT]
    second = [c for c in calls if c["date"] >= YC.SPLIT]
    A = {}
    for th in (1, 2):
        A[f"threshold {th}"] = {"all": summ(rule(calls, th)), "2000-2013": summ(rule(first, th)), "2013-2026": summ(rule(second, th)),
                                "S&P": summ(rule([c for c in calls if c["market"] == "spx"], th)), "Sensex": summ(rule([c for c in calls if c["market"] == "sensex"], th)),
                                "bullish only": summ([c for c in rule(calls, th) if c["call"] > 0]), "bearish only": summ([c for c in rule(calls, th) if c["call"] < 0])}
    found, n_cells = search(first)
    later = collections.defaultdict(list)
    for c in second:
        for k, v in c["f"].items():
            later[(c["yoga"], k, v)].append(c)
    held = []
    for f in found:
        s = summ(later.get((f["yoga"], f["detail"], f["value"]), []))
        f["later"] = s
        if s["n"] and s["hit"] >= MIN_HIT:
            held.append(f)
    pooled = summ([c for f in found for c in later.get((f["yoga"], f["detail"], f["value"]), [])])
    rng = random.Random(7)
    strata = collections.defaultdict(list)
    for i, c in enumerate(first):
        strata[(c["yoga"], c["market"], c["year"])].append(i)
    counts = []
    for _ in range(SHUFFLES):
        oks = [c["ok"] for c in first]
        for ix in strata.values():
            vals = [oks[i] for i in ix]
            rng.shuffle(vals)
            for i, v in zip(ix, vals):
                oks[i] = v
        counts.append(len(search(first, oks)[0]))
    res = dict(calls=len(calls), classical_rule=A,
               search=dict(cells_tested=n_cells, criteria=dict(min_calls=MIN_N, min_hit=MIN_HIT, max_p=MAX_P), found_2000_2013=len(found),
                           shuffled_mean=round(float(np.mean(counts)), 1), shuffled_p95=float(np.percentile(counts, 95)),
                           share_shuffles_at_least=round(sum(c >= len(found) for c in counts) / SHUFFLES, 3),
                           still_60_on_2013_2026=len(held), pooled_2013_2026=pooled, cells=sorted(found, key=lambda f: -f["hit"])))
    OUT.write_text(json.dumps(res, indent=1, default=str))
    print("A. classical rule (fixed in advance):")
    for k, v in A.items():
        print(" ", k, {kk: (vv["n"], vv.get("hit"), vv.get("chance"), vv.get("p")) for kk, vv in v.items()})
    print(f"B. search: {n_cells} cells; {len(found)} at 60%+ (p<0.05) on 2000-2013; shuffled outcomes give {res['search']['shuffled_mean']} "
          f"({res['search']['share_shuffles_at_least']*100:.0f}% of shuffles find as many); still 60%+ on 2013-2026: {len(held)}; pooled later {pooled}")
    for f in res["search"]["cells"]:
        L = f["later"]
        print(f"   {f['yoga']:<10} {f['detail']:<22} {f['value']:<18} 2000-13 {f['right']}/{f['n']} = {f['hit']}% (chance {f['chance']}) -> 2013-26 "
              f"{L.get('right')}/{L.get('n')} = {L.get('hit')}% (chance {L.get('chance')}, p {L.get('p')})")


if __name__ == "__main__":
    main()
