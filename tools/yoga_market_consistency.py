"""Which nithya yogas fail on the stock markets, and is any failure (or success) consistent? (user question, 29 Nov 2026)

    python tools/yoga_market_consistency.py

Markets only (S&P 500 for the NYSE, BSE Sensex for the Nifty), 20 Nov 2000 - 31 Oct 2026, yoga at local sunrise, close
against the previous close, chance = the same-year up share (as tools/yoga_claim.py, whose functions are reused).
  1. The eight claimed yogas: right vs chance in each half (split 20 Nov 2013) and market; years worse than 50%.
  2. All 27 yogas as an "up" reading (moves of 0.5% or more): the edge in the four cells (2 markets x 2 halves); a yoga is
     consistent when all four cells share a sign. Chance alone makes 1 in 8 consistent; the count is tested (binomial).
  3. Walk-forward: directions fixed on 2000-2013 where both markets agree, scored on 2013-2026 only.
  4. Shukla, the one claimed yoga that never flipped, in detail (three readings of the day's yoga, years, both markets).
The FinAstrology11 list stays an outside forecast: nothing here is added to the rules.
Writes build/pdfref/yoga_market_consistency_ET.json.
"""
from __future__ import annotations

import collections
import importlib.util
import json
import pathlib
import sys

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
spec = importlib.util.spec_from_file_location("yc_mc", ROOT / "tools" / "yoga_claim.py")
YC = importlib.util.module_from_spec(spec)
spec.loader.exec_module(YC)
from nitya_yoga import stats as ST  # noqa: E402

OUT = ROOT / "build" / "pdfref" / "yoga_market_consistency_ET.json"


def judge_for(days, y, direction, a=None, b=None, key="ys", which="all"):
    sh = YC.up_shares(days)
    items = [(direction, x["r1"], sh[YC.nov_year(x["d"])]) for x in days if x[key] == y and (a is None or x["d"] >= a) and (b is None or x["d"] < b)]
    return YC.judge(items, which)


def main():
    YC.set_frame()
    YN, LO, HI, SPLIT = YC.YN, YC.LO, YC.HI, YC.SPLIT
    D = {}
    for mk in ("spx", "sensex"):
        rows, _ = YC.read_prices(YC.MK[mk]["file"], mk)
        D[mk] = YC.sessions(mk, rows, LO, HI)
    claimed = []
    for y in sorted(YC.BULL | YC.BEAR, key=lambda v: (v not in YC.BULL, v)):
        c = YC.call_of(y)
        row = dict(yoga=YN[y], call=YC.word(c), markets={})
        for mk, days in D.items():
            yrs = collections.defaultdict(lambda: [0, 0])
            for x in days:
                if x["ys"] == y and x["r1"] != 0:
                    yrs[x["d"].year][0] += (x["r1"] > 0) == (c > 0)
                    yrs[x["d"].year][1] += 1
            full = [k / n for k, n in yrs.values() if n >= 4]
            row["markets"][mk] = dict(first_half=judge_for(days, y, c, b=SPLIT), second_half=judge_for(days, y, c, a=SPLIT),
                                      years_below_50=sum(v < 0.5 for v in full), years=len(full))
        claimed.append(row)
    cells = []
    for y in range(27):
        cs = [judge_for(D[mk], y, 1, a, b, which="rule") for mk in D for a, b in ((None, SPLIT), (SPLIT, None))]
        signs = {np.sign(c["edge"]) for c in cs}
        cells.append(dict(yoga=YN[y], claimed=YC.word(YC.call_of(y)), edges=[c["edge"] for c in cs], p=[c["p"] for c in cs], n=[c["n"] for c in cs],
                          consistent=("up" if cs[0]["edge"] > 0 else "down") if len(signs) == 1 else None))
    cons = sum(1 for c in cells if c["consistent"])
    picked = [(YN.index(c["yoga"]), 1 if c["edges"][0] > 0 else -1) for c in cells if np.sign(c["edges"][0]) == np.sign(c["edges"][2]) and c["edges"][0] != 0]
    wf = {}
    for mk, days in D.items():
        sh = YC.up_shares(days)
        items = [(d, x["r1"], sh[YC.nov_year(x["d"])]) for y, d in picked for x in days if x["ys"] == y and x["d"] >= SPLIT]
        wf[mk] = dict(rule=YC.judge(items, "rule"), all=YC.judge(items, "all"))
    sy = YN.index("Shukla")
    shukla = {mk: {lab: dict(all=judge_for(days, sy, -1, key=k), rule=judge_for(days, sy, -1, key=k, which="rule"))
                   for k, lab in (("ys", "sunrise"), ("yo", "open"), ("ym", "most of session"))} for mk, days in D.items()}
    for mk, days in D.items():
        yrs = collections.defaultdict(lambda: [0, 0])
        for x in days:
            if x["ys"] == sy and x["r1"] != 0:
                yrs[x["d"].year][0] += x["r1"] < 0
                yrs[x["d"].year][1] += 1
        shukla[mk]["years_right"] = [sum(1 for k, n in yrs.values() if n >= 4 and k / n > 0.5), sum(1 for k, n in yrs.values() if n >= 4)]
    sh = {mk: YC.up_shares(days) for mk, days in D.items()}
    pooled = [(-1, x["r1"], sh[mk][YC.nov_year(x["d"])]) for mk, days in D.items() for x in days if x["ys"] == sy]
    shukla["pooled"] = dict(all=YC.judge(pooled, "all"), rule=YC.judge(pooled, "rule"))
    res = dict(window=[str(LO), str(HI)], split=str(SPLIT), claimed=claimed, all27=cells,
               consistency=dict(consistent=cons, expected=27 / 8, p_at_least=ST.binom_sf(cons, 27, 1 / 8),
                                up=[c["yoga"] for c in cells if c["consistent"] == "up"], down=[c["yoga"] for c in cells if c["consistent"] == "down"]),
               walk_forward=dict(picked=[f"{YN[y]}{'+' if d > 0 else '-'}" for y, d in picked], scores=wf), shukla=shukla)
    always_failed = [r["yoga"] for r in claimed if all(r["markets"][mk][h]["hit"] < r["markets"][mk][h]["chance"] for mk in D for h in ("first_half", "second_half"))]
    res["claimed_failing_everywhere"] = always_failed
    OUT.write_text(json.dumps(res, indent=1, default=str))
    print(f"claimed yogas below chance in every half and market: {always_failed or 'none'}")
    print(f"consistent yogas (all 4 cells): {cons} of 27 (chance {27 / 8:.1f}, p {res['consistency']['p_at_least']:.3f}); up {res['consistency']['up']}; down {res['consistency']['down']}")
    print("walk-forward 2013-2026: " + "; ".join(f"{mk} {v['rule']['hit']}% vs {v['rule']['chance']}% (p {v['rule']['p']})" for mk, v in wf.items()))
    print(f"Shukla pooled: {shukla['pooled']['rule']['hit']}% vs {shukla['pooled']['rule']['chance']}% (p {shukla['pooled']['rule']['p']})")
    print(f"wrote {OUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
