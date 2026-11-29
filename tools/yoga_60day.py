"""Use the past 60 days as an out-of-sample test of the yoga ideas, and repeat the same test every 60 days since 2001
(user question, 29 Nov 2026).

    python tools/yoga_60day.py

Markets: S&P 500 (NYSE) and BSE Sensex (Nifty stand-in), yoga at local sunrise, close against the previous close, moves of
0.5% or more (PROJECT_KNOWLEDGE section 6). Every candidate is fixed from data strictly before the window it is scored on.
Candidates:
  claimed list          the FinAstrology11 list as posted (note: the post came on 28 Nov 2026, after the window, so for its
                        author these 60 days are not unseen data)
  recent-fit list       the 3 yogas that rose most and the 5 that fell most over the 365 days before the window (the way a
                        65-74% figure is usually produced)
  history-fit list      the same choice made on all history before the window, by edge over chance
  bearish in Shukla     the claimed bearish yogas, only in Shukla paksha (Moon-Sun 0-180 deg at sunrise)
  trend                 up if the previous close is above its 50-session average, down otherwise (no astrology)
  claimed + trend       the claimed list only when it agrees with the trend
  always up             the market's own drift (a baseline)
Chance for a call = the share of 0.5%+ sessions that went its way in the same window; two-sided Poisson-binomial p.
Writes build/pdfref/yoga_60day_ET.json.
"""
from __future__ import annotations

import collections
import datetime as dt
import importlib.util
import json
import pathlib
import sys

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
spec = importlib.util.spec_from_file_location("yc_60", ROOT / "tools" / "yoga_claim.py")
YC = importlib.util.module_from_spec(spec)
spec.loader.exec_module(YC)
from finastro import ephem  # noqa: E402
from nitya_yoga import stats as ST  # noqa: E402

OUT = ROOT / "build" / "pdfref" / "yoga_60day_ET.json"
LAST = (dt.date(2026, 9, 30), dt.date(2026, 11, 27))
START = dt.date(2001, 11, 20)
STEP = dt.timedelta(days=60)
NAMES = ("claimed list", "recent-fit list", "history-fit list", "bearish in Shukla", "trend", "claimed + trend", "always up")


def load():
    out = {}
    for mk in ("spx", "sensex"):
        rows, _ = YC.read_prices(YC.MK[mk]["file"], mk)
        days = YC.sessions(mk, rows, YC.LO, dt.date(2026, 11, 28))
        closes = {r[0]: r[2] for r in rows}
        ds = [r[0] for r in rows]
        for x in days:
            i = ds.index(x["d"])
            prev = [closes[ds[k]] for k in range(i - 50, i)]
            x["trend"] = 1 if closes[ds[i - 1]] > sum(prev) / 50 else -1
            el = (ephem.longitude(x["sunrise"], "Moon") - ephem.longitude(x["sunrise"], "Sun")) % 360
            x["shukla"] = el < 180
        out[mk] = days
    return out


def best_list(hist, by_edge):
    """3 bullish + 5 bearish yogas from history: by raw up share (recent) or edge over the history's own up share."""
    dec = [x for x in hist if abs(x["r1"]) >= YC.FLAT]
    if len(dec) < 50:
        return None
    base = np.mean([x["r1"] > 0 for x in dec])
    up = collections.defaultdict(lambda: [0, 0])
    for x in dec:
        up[x["ys"]][0] += x["r1"] > 0
        up[x["ys"]][1] += 1
    score = {y: (k / n - (base if by_edge else 0)) for y, (k, n) in up.items() if n >= 3}
    order = sorted(score, key=score.get)
    return set(order[-3:]), set(order[:5])


def calls_for(name, x, lists):
    c = YC.call_of(x["ys"])
    if name == "claimed list":
        return c
    if name in ("recent-fit list", "history-fit list"):
        bl = lists.get(name)
        if not bl:
            return 0
        return 1 if x["ys"] in bl[0] else -1 if x["ys"] in bl[1] else 0
    if name == "bearish in Shukla":
        return -1 if c < 0 and x["shukla"] else 0
    if name == "trend":
        return x["trend"]
    if name == "claimed + trend":
        return c if c and c == x["trend"] else 0
    return 1


def score_window(days, a, b, all_days):
    """Scores of every candidate on [a, b], each fixed from data before a."""
    win = [x for x in days if a <= x["d"] <= b and abs(x["r1"]) >= YC.FLAT]
    if not win:
        return {}
    u = np.mean([x["r1"] > 0 for x in win])
    hist = [x for x in all_days if x["d"] < a]
    lists = {"recent-fit list": best_list([x for x in hist if x["d"] >= a - dt.timedelta(days=365)], False),
             "history-fit list": best_list(hist, True)}
    out = {}
    for n in NAMES:
        its = [(c, x["r1"] > 0) for x in win if (c := calls_for(n, x, lists))]
        out[n] = dict(right=sum((c > 0) == up for c, up in its), n=len(its), exp=sum(u if c > 0 else 1 - u for c, _ in its),
                      probs=[u if c > 0 else 1 - u for c, _ in its])
    out["_lists"] = {k: (sorted(YC.YN[y] for y in v[0]), sorted(YC.YN[y] for y in v[1])) if v else None for k, v in lists.items()}
    return out


def summary(acc):
    k, n = sum(a["right"] for a in acc), sum(a["n"] for a in acc)
    probs = [p for a in acc for p in a["probs"]]
    if not n:
        return dict(n=0)
    return dict(n=n, right=k, hit=round(k / n * 100, 1), chance=round(sum(probs) / n * 100, 1), edge=round((k - sum(probs)) / n * 100, 1),
                p=round(ST.poisson_binomial_p(k, probs), 4), windows_above_chance=None)


def main():
    ephem.init()
    YC.set_frame()
    data = load()
    res = dict(last_60_days=dict(window=[str(LAST[0]), str(LAST[1])], markets={}), rolling=dict(step_days=60, start=str(START), markets={}))
    for mk, days in data.items():
        sw = score_window(days, *LAST, days)
        res["last_60_days"]["markets"][mk] = dict(lists=sw.pop("_lists"), scores={n: summary([v]) for n, v in sw.items()})
        per = collections.defaultdict(list)
        a = START
        wins = 0
        while a <= LAST[0]:
            b = a + STEP - dt.timedelta(days=1)
            if a >= LAST[0]:
                break
            sw = score_window(days, a, min(b, LAST[0] - dt.timedelta(days=1)), days)
            sw.pop("_lists", None)
            for n, v in sw.items():
                per[n].append(v)
            wins += 1
            a += STEP
        roll = {}
        for n, acc in per.items():
            s = summary(acc)
            s["windows_above_chance"] = f"{sum(1 for v in acc if v['n'] and v['right'] > v['exp'])} of {sum(1 for v in acc if v['n'])}"
            roll[n] = s
        res["rolling"]["markets"][mk] = dict(windows=wins, scores=roll)
    OUT.write_text(json.dumps(res, indent=1, default=str))
    for mk in data:
        L = res["last_60_days"]["markets"][mk]
        print(f"\n== {mk}: last 60 days {LAST[0]} - {LAST[1]}")
        print("   lists fixed before the window:", L["lists"])
        for n, s in L["scores"].items():
            print(f"   {n:<18} {s.get('right', 0)}/{s['n']} = {s.get('hit')}% vs chance {s.get('chance')}% (p {s.get('p')})")
        R = res["rolling"]["markets"][mk]
        print(f"== {mk}: every 60 days since {START} ({R['windows']} windows, each refit on earlier data only)")
        for n, s in R["scores"].items():
            print(f"   {n:<18} {s['right']}/{s['n']} = {s['hit']}% vs chance {s['chance']}% (edge {s['edge']:+}, p {s['p']}); windows above chance {s['windows_above_chance']}")
    print(f"\nwrote {OUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
