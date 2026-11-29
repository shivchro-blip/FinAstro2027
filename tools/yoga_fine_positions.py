"""Success vs failure within the same yoga: do small positional details separate them, and do the differences repeat?
(user question, 29 Nov 2026)

    python tools/yoga_fine_positions.py

Calls: the eight FinAstrology11 yogas at local sunrise, S&P 500 and BSE Sensex, 20 Nov 2000 - 31 Oct 2026, moves of 0.5% or
more; chance = the same-year up share for the call's direction (tools/yoga_claim.py).
Details at sunrise (sidereal Lahiri, mean node): how far into the yoga (thirds of its 13 deg 20'), Moon nakshatra, Moon sign,
Sun sign, sign of Mercury, Venus, Mars, Jupiter and Saturn, retrograde Mercury/Venus/Mars/Jupiter/Saturn, combust Mercury/
Venus/Mars/Jupiter/Saturn (finastro.combustion thresholds), paksha, weekday.
Method:
  discovery  2000-2013: every (yoga, detail, value) cell with 12+ calls; a "difference" is a cell whose success rate is 10+ points
             from chance with p < 0.10 (two-sided Poisson-binomial).
  test       2013-2026: each discovered cell scored again (failing cells inverted): how many keep their direction (half would by
             luck) and the pooled hit against chance.
  luck       the whole discovery repeated 200 times with outcomes shuffled within yoga, market and year: how many "differences"
             chance alone produces.
Nothing is added to the rules. Writes build/pdfref/yoga_fine_positions_ET.json.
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
spec = importlib.util.spec_from_file_location("yc_fp", ROOT / "tools" / "yoga_claim.py")
YC = importlib.util.module_from_spec(spec)
spec.loader.exec_module(YC)
from finastro import combustion, ephem  # noqa: E402
from nitya_yoga import stats as ST  # noqa: E402

OUT = ROOT / "build" / "pdfref" / "yoga_fine_positions_ET.json"
SIGNS = ("Aries", "Taurus", "Gemini", "Cancer", "Leo", "Virgo", "Libra", "Scorpio", "Sagittarius", "Capricorn", "Aquarius", "Pisces")
NAKS = ("Ashwini", "Bharani", "Krittika", "Rohini", "Mrigashira", "Ardra", "Punarvasu", "Pushya", "Ashlesha", "Magha", "Purva Phalguni",
        "Uttara Phalguni", "Hasta", "Chitra", "Swati", "Vishakha", "Anuradha", "Jyeshtha", "Mula", "Purva Ashadha", "Uttara Ashadha", "Shravana",
        "Dhanishta", "Shatabhisha", "Purva Bhadrapada", "Uttara Bhadrapada", "Revati")
PLANETS = ("Mercury", "Venus", "Mars", "Jupiter", "Saturn")
MIN_N, MIN_EDGE, MAX_P = 12, 10.0, 0.10
SHUFFLES = 200


def details(t, d):
    sun = ephem.position(t, "Sun").lon
    moon = ephem.position(t, "Moon").lon
    f = {"yoga third": ("early", "middle", "late")[min(2, int(((sun + moon) % (360 / 27)) / (360 / 81)))],
         "Moon nakshatra": NAKS[int(moon // (360 / 27))], "Moon sign": SIGNS[int(moon // 30)], "Sun sign": SIGNS[int(sun // 30)],
         "paksha": "Shukla" if (moon - sun) % 360 < 180 else "Krishna", "weekday": f"{d:%a}"}
    for b in PLANETS:
        p = ephem.position(t, b)
        retro = p.speed < 0
        f[f"{b} sign"] = SIGNS[int(p.lon // 30)]
        f[f"{b} retrograde"] = "yes" if retro else "no"
        f[f"{b} combust"] = "yes" if abs((p.lon - sun + 180) % 360 - 180) <= combustion.threshold(b, retro) else "no"
    return f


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
                out.append(dict(market=mk, date=x["d"], year=YC.nov_year(x["d"]), yoga=YC.YN[x["ys"]], ok=(x["r1"] > 0) == (c > 0),
                                chance=u if c > 0 else 1 - u, f=details(x["sunrise"], x["d"])))
    return out


def cells(calls):
    g = collections.defaultdict(list)
    for c in calls:
        for k, v in c["f"].items():
            g[(c["yoga"], k, v)].append(c)
    return g


def stat(cs, oks=None):
    oks = [c["ok"] for c in cs] if oks is None else oks
    k, probs = sum(oks), [c["chance"] for c in cs]
    return k, len(cs), (k - sum(probs)) / len(cs) * 100, ST.poisson_binomial_p(k, probs)


def discover(calls, oks=None):
    found = []
    idx = {id(c): i for i, c in enumerate(calls)}
    for key, cs in cells(calls).items():
        if len(cs) < MIN_N:
            continue
        k, n, edge, p = stat(cs, None if oks is None else [oks[idx[id(c)]] for c in cs])
        if abs(edge) >= MIN_EDGE and p < MAX_P:
            found.append(dict(yoga=key[0], detail=key[1], value=key[2], n=n, success=k, edge=round(edge, 1), p=round(p, 4)))
    return found


def main():
    ephem.init()
    YC.set_frame()
    calls = build()
    first = [c for c in calls if c["date"] < YC.SPLIT]
    second = [c for c in calls if c["date"] >= YC.SPLIT]
    n_cells = sum(1 for cs in cells(first).values() if len(cs) >= MIN_N)
    found = discover(first)
    later = cells(second)
    kept, items = 0, []
    for f in found:
        cs = later.get((f["yoga"], f["detail"], f["value"]), [])
        if not cs:
            f["later"] = None
            continue
        k, n, edge, p = stat(cs)
        f["later"] = dict(n=n, success=k, edge=round(edge, 1), p=round(p, 4), same_direction=(edge > 0) == (f["edge"] > 0))
        kept += f["later"]["same_direction"]
        sgn = 1 if f["edge"] > 0 else -1
        items += [(c["ok"] if sgn > 0 else not c["ok"], c["chance"] if sgn > 0 else 1 - c["chance"]) for c in cs]
    tested = sum(1 for f in found if f["later"])
    k = sum(o for o, _ in items)
    probs = [q for _, q in items]
    pooled = dict(n=len(items), hit=round(k / len(items) * 100, 1), chance=round(sum(probs) / len(items) * 100, 1),
                  p=round(ST.poisson_binomial_p(k, probs), 4)) if items else None
    rng = random.Random(20261129)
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
        counts.append(len(discover(first, oks)))
    res = dict(calls=len(calls), discovery_cells=n_cells, criteria=dict(min_calls=MIN_N, min_edge_points=MIN_EDGE, max_p=MAX_P),
               differences_found=len(found), luck=dict(shuffles=SHUFFLES, mean=round(float(np.mean(counts)), 1), p95=float(np.percentile(counts, 95)),
                                                       share_at_least_real=round(sum(c >= len(found) for c in counts) / SHUFFLES, 3)),
               later=dict(tested=tested, kept_direction=kept, binomial_p=ST.binom_two(kept, tested) if tested else None, pooled=pooled),
               by_yoga={y: dict(found=sum(1 for f in found if f["yoga"] == y), kept=sum(1 for f in found if f["yoga"] == y and f["later"] and f["later"]["same_direction"]))
                        for y in sorted({c["yoga"] for c in calls})},
               differences=sorted(found, key=lambda f: f["p"]))
    OUT.write_text(json.dumps(res, indent=1, default=str))
    print(f"{len(calls)} calls; {n_cells} cells tested on 2000-2013; differences found: {len(found)}; shuffled outcomes give {res['luck']['mean']} on average "
          f"(95th pct {res['luck']['p95']}; {res['luck']['share_at_least_real']*100:.0f}% of shuffles find at least as many)")
    print(f"2013-2026: {kept} of {tested} kept their direction (p {res['later']['binomial_p']}); pooled {pooled}")
    print("by yoga:", res["by_yoga"])
    for f in res["differences"][:12]:
        L = f["later"] or {}
        print(f"  {f['yoga']:<10} {f['detail']:<18} {f['value']:<17} 2000-13: {f['success']}/{f['n']} edge {f['edge']:+.1f} p {f['p']:.3f} -> "
              f"2013-26: {L.get('success')}/{L.get('n')} edge {L.get('edge')} {'KEPT' if L.get('same_direction') else 'reversed' if L else ''}")


if __name__ == "__main__":
    main()
