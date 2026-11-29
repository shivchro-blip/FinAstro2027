"""Do the Sun's sign and the Moon's phase separate the yoga calls that worked from the ones that failed? (user question, 29 Nov 2026)

    python tools/yoga_sun_moon.py

Calls: the eight FinAstrology11 yogas at local sunrise on the S&P 500 (NYSE) and the BSE Sensex, 20 Nov 2000 - 31 Oct 2026
(tools/yoga_claim.py definitions). Scored on moves of 0.5% or more (PROJECT_KNOWLEDGE section 6); a call is a success when
the market moved its way, a failure otherwise; chance = the same-year up share for the call's direction.
At the same sunrise: the Sun's sidereal sign (Lahiri) and the Moon's phase from the Moon-Sun elongation (paksha: Shukla
0-180 deg, Krishna 180-360; quarter: 0-90, 90-180, 180-270, 270-360 deg; tithi 1-30).
Note: yoga ~ (2 x Sun + elongation) / 13 deg 20', so for one yoga the Sun's sign fixes the Moon's phase within a narrow band:
the two are not independent conditions once the yoga is given.
Tests: success rate against chance per Sun sign, paksha and quarter (pooled over the eight yogas and both markets), per yoga
x paksha (16 cells) and per yoga x Sun sign (96 cells), Benjamini-Hochberg within each family; and walk-forward: cells chosen on
2000-2013 (success or failure 10+ points from chance, 15+ calls) scored on 2013-2026 with the failures inverted.
Nothing is added to the rules. Writes build/pdfref/yoga_sun_moon_ET.json.
"""
from __future__ import annotations

import collections
import importlib.util
import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
spec = importlib.util.spec_from_file_location("yc_sm", ROOT / "tools" / "yoga_claim.py")
YC = importlib.util.module_from_spec(spec)
spec.loader.exec_module(YC)
from finastro import ephem  # noqa: E402
from nitya_yoga import stats as ST  # noqa: E402

OUT = ROOT / "build" / "pdfref" / "yoga_sun_moon_ET.json"
SIGNS = ("Aries", "Taurus", "Gemini", "Cancer", "Leo", "Virgo", "Libra", "Scorpio", "Sagittarius", "Capricorn", "Aquarius", "Pisces")
QUARTERS = ("waxing 0-90", "waxing 90-180", "waning 180-270", "waning 270-360")


def calls():
    out = []
    for mk in ("spx", "sensex"):
        rows, _ = YC.read_prices(YC.MK[mk]["file"], mk)
        days = YC.sessions(mk, rows, YC.LO, YC.HI)
        sh = YC.up_shares(days)
        for x in days:
            c = YC.call_of(x["ys"])
            if not c or abs(x["r1"]) < YC.FLAT:
                continue
            sun, moon = ephem.longitude(x["sunrise"], "Sun"), ephem.longitude(x["sunrise"], "Moon")
            el = (moon - sun) % 360
            u = sh[YC.nov_year(x["d"])][1]
            out.append(dict(market=mk, date=x["d"], yoga=YC.YN[x["ys"]], call=c, ok=(x["r1"] > 0) == (c > 0), chance=u if c > 0 else 1 - u,
                            sign=SIGNS[int(sun // 30)], paksha="Shukla" if el < 180 else "Krishna", quarter=QUARTERS[int(el // 90)],
                            tithi=int(el // 12) + 1))
    return out


def score(cs):
    n = len(cs)
    if not n:
        return dict(n=0)
    k = sum(c["ok"] for c in cs)
    probs = [c["chance"] for c in cs]
    return dict(n=n, success=k, failure=n - k, hit=round(k / n * 100, 1), chance=round(sum(probs) / n * 100, 1),
                edge=round((k - sum(probs)) / n * 100, 1), p=ST.poisson_binomial_p(k, probs))


def table(cs, key, family):
    groups = collections.defaultdict(list)
    for c in cs:
        groups[c[key] if isinstance(key, str) else key(c)].append(c)
    rows = [dict(cell=g, **score(v)) for g, v in groups.items()]
    qs = ST.bh([r.get("p") for r in rows])
    for r, q in zip(rows, qs):
        r["q"] = q
    return dict(family=family, rows=sorted(rows, key=lambda r: str(r["cell"])))


def walk_forward(cs, key):
    first = [c for c in cs if c["date"] < YC.SPLIT]
    second = [c for c in cs if c["date"] >= YC.SPLIT]
    picked = {}
    for g, v in _group(first, key).items():
        s = score(v)
        if s["n"] >= 15 and abs(s["edge"]) >= 10:
            picked[g] = 1 if s["edge"] > 0 else -1          # -1: a failing cell, used inverted
    items = []
    for c in second:
        g = key(c)
        if g in picked:
            ok = c["ok"] if picked[g] > 0 else not c["ok"]
            items.append(dict(ok=ok, chance=c["chance"] if picked[g] > 0 else 1 - c["chance"]))
    k = sum(i["ok"] for i in items)
    probs = [i["chance"] for i in items]
    return dict(cells_chosen=len(picked), kept_as_success=sum(1 for v in picked.values() if v > 0), inverted_failures=sum(1 for v in picked.values() if v < 0),
                n=len(items), hit=round(k / len(items) * 100, 1) if items else None, chance=round(sum(probs) / len(items) * 100, 1) if items else None,
                p=ST.poisson_binomial_p(k, probs) if items else None)


def _group(cs, key):
    g = collections.defaultdict(list)
    for c in cs:
        g[key(c)].append(c)
    return g


def main():
    ephem.init()
    YC.set_frame()
    cs = calls()
    res = dict(window=[str(YC.LO), str(YC.HI)], calls=len(cs), overall=score(cs),
               by_success=dict(success={k: collections.Counter(c[k] for c in cs if c["ok"]) for k in ("sign", "paksha", "quarter")},
                               failure={k: collections.Counter(c[k] for c in cs if not c["ok"]) for k in ("sign", "paksha", "quarter")}),
               pooled=dict(sign=table(cs, "sign", "Sun sign (12)"), paksha=table(cs, "paksha", "paksha (2)"), quarter=table(cs, "quarter", "Moon quarter (4)")),
               per_yoga=dict(paksha=table(cs, lambda c: f"{c['yoga']} | {c['paksha']}", "yoga x paksha (16)"),
                             sign=table(cs, lambda c: f"{c['yoga']} | {c['sign']}", "yoga x Sun sign (96)")),
               walk_forward=dict(yoga_paksha=walk_forward(cs, lambda c: (c["yoga"], c["paksha"])),
                                 yoga_sign=walk_forward(cs, lambda c: (c["yoga"], c["sign"])),
                                 yoga_quarter=walk_forward(cs, lambda c: (c["yoga"], c["quarter"]))))
    cons = {}
    for mk in ("spx", "sensex"):
        for half, f in (("2000-2013", lambda c: c["date"] < YC.SPLIT), ("2013-2026", lambda c: c["date"] >= YC.SPLIT)):
            for grp, g in (("all eight", lambda c: True), ("bearish", lambda c: c["call"] < 0), ("bullish", lambda c: c["call"] > 0)):
                sub = [c for c in cs if c["market"] == mk and f(c) and g(c)]
                sk, kk = score([c for c in sub if c["paksha"] == "Shukla"]), score([c for c in sub if c["paksha"] == "Krishna"])
                cons[f"{mk} {half} {grp}"] = dict(shukla_paksha=[sk["hit"], sk["chance"], sk["n"]], krishna_paksha=[kk["hit"], kk["chance"], kk["n"]],
                                                   shukla_better=sk["edge"] > kk["edge"])
    res["paksha_consistency"] = cons
    for grp in ("all eight", "bearish", "bullish"):
        sub = [c for c in cs if grp == "all eight" or (c["call"] < 0) == (grp == "bearish")]
        a_, b_ = [c for c in sub if c["paksha"] == "Shukla"], [c for c in sub if c["paksha"] == "Krishna"]
        ea = sum(c["ok"] - c["chance"] for c in a_) / len(a_)
        eb = sum(c["ok"] - c["chance"] for c in b_) / len(b_)
        se = (sum(c["chance"] * (1 - c["chance"]) for c in a_) / len(a_) ** 2 + sum(c["chance"] * (1 - c["chance"]) for c in b_) / len(b_) ** 2) ** 0.5
        res.setdefault("paksha_difference", {})[grp] = dict(edge_shukla=round(ea * 100, 1), edge_krishna=round(eb * 100, 1),
                                                            difference=round((ea - eb) * 100, 1), p_two_sided=ST.norm_two_sided((ea - eb) / se))
    # confound check: every session (any yoga) by paksha - does the market itself fall more in Shukla paksha?
    base = {}
    for mk in ("spx", "sensex"):
        rows, _ = YC.read_prices(YC.MK[mk]["file"], mk)
        days = YC.sessions(mk, rows, YC.LO, YC.HI)
        sh = YC.up_shares(days)
        for half, f in (("2000-2013", lambda d: d < YC.SPLIT), ("2013-2026", lambda d: d >= YC.SPLIT), ("all", lambda d: True)):
            for pk in ("Shukla", "Krishna"):
                its = []
                for x in days:
                    if not f(x["d"]) or abs(x["r1"]) < YC.FLAT:
                        continue
                    el = (ephem.longitude(x["sunrise"], "Moon") - ephem.longitude(x["sunrise"], "Sun")) % 360
                    if (el < 180) == (pk == "Shukla"):
                        u = sh[YC.nov_year(x["d"])][1]
                        its.append(dict(ok=x["r1"] < 0, chance=1 - u, nonyoga=YC.call_of(x["ys"]) == 0))
                al, ny = score(its), score([i for i in its if i["nonyoga"]])
                base[f"{mk} {half} {pk}"] = dict(down_share_all_days=[al["hit"], al["chance"], al["n"], al["p"]],
                                                 down_share_non_call_days=[ny["hit"], ny["chance"], ny["n"]])
    res["paksha_all_sessions"] = base
    # interaction: bearish-yoga success beyond the down share of non-call days in the same market, year and paksha
    nc = collections.defaultdict(lambda: [0, 0])
    for mk in ("spx", "sensex"):
        rows, _ = YC.read_prices(YC.MK[mk]["file"], mk)
        for x in YC.sessions(mk, rows, YC.LO, YC.HI):
            if YC.call_of(x["ys"]) == 0 and abs(x["r1"]) >= YC.FLAT:
                el = (ephem.longitude(x["sunrise"], "Moon") - ephem.longitude(x["sunrise"], "Sun")) % 360
                k = (mk, YC.nov_year(x["d"]), "Shukla" if el < 180 else "Krishna")
                nc[k][0] += x["r1"] < 0
                nc[k][1] += 1
    inter = {}
    for pk in ("Shukla", "Krishna"):
        its = [c for c in cs if c["call"] < 0 and c["paksha"] == pk]
        probs = [nc[(c["market"], YC.nov_year(c["date"]), pk)][0] / max(nc[(c["market"], YC.nov_year(c["date"]), pk)][1], 1) for c in its]
        k = sum(c["ok"] for c in its)
        inter[pk] = dict(n=len(its), hit=round(k / len(its) * 100, 1), baseline_same_paksha=round(sum(probs) / len(its) * 100, 1),
                         excess=round((k - sum(probs)) / len(its) * 100, 1), var=sum(q * (1 - q) for q in probs) / len(its) ** 2, p=ST.poisson_binomial_p(k, probs))
    d = inter["Shukla"]["excess"] - inter["Krishna"]["excess"]
    se = (inter["Shukla"].pop("var") + inter["Krishna"].pop("var")) ** 0.5 * 100
    res["bearish_beyond_paksha"] = dict(by_paksha=inter, difference=round(d, 1), p_two_sided=ST.norm_two_sided(d / se))
    nominal = {f: sum(1 for r in t["rows"] if r.get("p") is not None and r["p"] < 0.05) for f, t in
               (("sign", res["pooled"]["sign"]), ("yoga_paksha", res["per_yoga"]["paksha"]), ("yoga_sign", res["per_yoga"]["sign"]))}
    res["nominal_p05"] = nominal
    res["lowest_q"] = {f: min((r["q"] for r in t["rows"] if r.get("q") is not None), default=None) for f, t in
                       (("sign", res["pooled"]["sign"]), ("paksha", res["pooled"]["paksha"]), ("quarter", res["pooled"]["quarter"]),
                        ("yoga_paksha", res["per_yoga"]["paksha"]), ("yoga_sign", res["per_yoga"]["sign"]))}
    OUT.write_text(json.dumps(res, indent=1, default=str))
    print("overall", res["overall"])
    for k in ("paksha", "quarter", "sign"):
        print(k, [(r["cell"], r["n"], r["hit"], r["chance"], round(r["p"], 3)) for r in res["pooled"][k]["rows"]])
    print("yoga x paksha", [(r["cell"], r["n"], r["hit"], r["chance"], round(r["p"], 3), round(r["q"], 2)) for r in res["per_yoga"]["paksha"]["rows"]])
    top = sorted(res["per_yoga"]["sign"]["rows"], key=lambda r: r["p"])[:6]
    print("yoga x sign, lowest p", [(r["cell"], r["n"], r["hit"], r["chance"], round(r["p"], 4), round(r["q"], 2)) for r in top])
    print("nominal p<0.05", nominal, "lowest q", res["lowest_q"])
    print("walk-forward", res["walk_forward"])
    print("paksha difference", res["paksha_difference"])
    print("bearish beyond paksha", res["bearish_beyond_paksha"])
    for k, v in res["paksha_all_sessions"].items():
        print("  ALL", k, v)
    for k, v in res["paksha_consistency"].items():
        print("  ", k, v)


if __name__ == "__main__":
    main()
