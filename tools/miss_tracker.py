"""Where the calls went wrong: a running tracker of wrong gold and silver calls and the sky states behind them
(user request, 15 Dec 2026: "some planetary positions which is not in our rules might have failed").

    python tools/miss_tracker.py

For every scored day in build/pdfref/december_postmortem_ET.json (gold and silver, December 2026) it lists the sky
states at noon ET of the session. Covered:
  * the sign and nakshatra of the Sun, Mercury, Venus, Mars, Jupiter, Saturn and Rahu;
  * retrograde motion, stationary motion and combustion;
  * the sign relation of every pair (together, 2/12, 3/11, 4/10, 5/9, 6/8, 7/7).
The Moon is left out: it changes every day, so a handful of misses cannot tell its states apart.

Every state that was on during a wrong call is backtested on the same market, 20 Nov 2000 - 20 Nov 2026, by the
PROJECT_KNOWLEDGE.md section 6 daily method:
  * share of up sessions against the same Nov-Nov year's base, with a two-sided Poisson-binomial p;
  * Benjamini-Hochberg across every state tested;
  * both halves (split 20 Nov 2013);
  * volatility: the average of each session's absolute move divided by its year's average absolute move (1.0 = normal),
    so a slow state that happened to fall in a wild year (2008, 2020) is not mistaken for a volatile one;
  * episodes: how many separate runs the state had (slow states such as Saturn's sign have very few).
The miss days fall after the test window, so the records are not fitted on them. States already covered by a gold
or silver rule are marked, and the rest are flagged "not in our rules".
A state is never added as a rule here: the project adds a rule only when a source states it. A state that leans
against the call with q < 0.10 and holds in both halves goes on the watch list for a source search and an
out-of-sample check.
Writes build/pdfref/miss_tracker_ET.json.
"""
from __future__ import annotations

import collections
import csv
import datetime as dt
import json
import math
import pathlib
import sys
from zoneinfo import ZoneInfo

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from finastro.pdfref.engine import snapshot  # noqa: E402

OUT = ROOT / "build" / "pdfref" / "miss_tracker_ET.json"
PM = ROOT / "build" / "pdfref" / "december_postmortem_ET.json"
PRICES = {"gold": "gold_GC_F_daily_2000.csv", "silver": "silver_SI_F_daily_2000.csv"}
ET = ZoneInfo("America/New_York")
LO, SPLIT, HI = dt.date(2000, 11, 20), dt.date(2013, 11, 20), dt.date(2026, 11, 20)
BODIES = ("Sun", "Mercury", "Venus", "Mars", "Jupiter", "Saturn", "Rahu")
SIGNS = ("Aries", "Taurus", "Gemini", "Cancer", "Leo", "Virgo", "Libra", "Scorpio", "Sagittarius", "Capricorn",
         "Aquarius", "Pisces")
# stationary: daily motion under this many degrees (about 15% of each planet's mean speed)
STATIONARY = {"Mercury": 0.15, "Venus": 0.18, "Mars": 0.08, "Jupiter": 0.0125, "Saturn": 0.005}
# combustion orbs from the Sun (degrees; retrograde orb second), BPHS
COMBUST = {"Mercury": (14, 12), "Venus": (10, 8), "Mars": (17, 17), "Jupiter": (11, 11), "Saturn": (15, 15)}
REL = {0: "together", 1: "2/12", 11: "2/12", 2: "3/11", 10: "3/11", 3: "4/10", 9: "4/10", 4: "5/9", 8: "5/9",
       5: "6/8", 7: "6/8", 6: "7/7"}
# states a gold or silver rule already uses (catalogue / user / Brihat Samhita); the rest are "not in our rules"
IN_RULES = {
    "Jupiter retrograde": "K-B4 (gold); Retrograde Mercury or Jupiter (silver)",
    "Mars retrograde": "K-B4 (gold)", "Saturn retrograde": "K-B4 (gold)",
    "Mercury retrograde": "Retrograde Mercury or Jupiter (silver)",
    "Rahu in Dhanishta": "KD p.111 Rahu in Dhanishta (gold, silver)",
    "Saturn in Uttara Bhadrapada": "Brihat Samhita 10.17 (gold)",
    "Saturn in Pisces": "K-B5 Rahu or Saturn in a watery sign (gold)",
    "Sun–Mercury together": "U2 Mercury with the Sun (gold)",
    "Sun–Jupiter 5/9": "U2 Jupiter with / aspecting the Sun (gold)",
    "Sun–Saturn 5/9": "U4 Saturn with / aspecting the Sun (gold)",
    "Sun–Saturn 7/7": "U4 Saturn with / aspecting the Sun (gold)",
    "Sun–Jupiter 7/7": "U2 Jupiter with / aspecting the Sun (gold)",
    "Sun–Jupiter together": "U2 Jupiter with the Sun (gold)",
    "Sun–Saturn together": "U4 Saturn with the Sun (gold)",
}
FLAT = 0.5


def nov_year(d):
    return d.year if d >= dt.date(d.year, 11, 20) else d.year - 1


def p_pb(k, probs):
    n = len(probs)
    if not n:
        return None
    mu, var = sum(probs), sum(q * (1 - q) for q in probs)
    if var <= 0:
        return 1.0
    z = (abs(k - mu) - 0.5) / math.sqrt(var)
    return round(min(1.0, math.erfc(max(z, 0) / math.sqrt(2))), 4)


def bh(ps):
    idx = sorted(range(len(ps)), key=lambda i: ps[i])
    q, prev = [1.0] * len(ps), 1.0
    for rank in range(len(ps), 0, -1):
        i = idx[rank - 1]
        prev = min(prev, ps[i] * len(ps) / rank)
        q[i] = prev
    return q


def states(d):
    """Sky states at noon ET of session date d (sidereal Lahiri, mean node, as everywhere in the project)."""
    s = snapshot(dt.datetime.combine(d, dt.time(12), ET).astimezone(dt.timezone.utc))
    on = set()
    for b in BODIES:
        p = s[b]
        on.add(f"{b} in {p.sign}")
        on.add(f"{b} in {p.nak}")
        if b in STATIONARY:
            if p.retro:
                on.add(f"{b} retrograde")
            if abs(p.speed) < STATIONARY[b]:
                on.add(f"{b} stationary")
            orb = COMBUST[b][1 if p.retro else 0]
            if abs((p.lon - s["Sun"].lon + 180) % 360 - 180) < orb:
                on.add(f"{b} combust")
    for i, a in enumerate(BODIES):
        for b in BODIES[i + 1:]:
            if {a, b} == {"Rahu"}:
                continue
            on.add(f"{a}–{b} {REL[(SIGNS.index(s[b].sign) - SIGNS.index(s[a].sign)) % 12]}")
    if sum(abs(s[b].speed) < STATIONARY[b] for b in ("Mars", "Jupiter", "Saturn")) >= 2:
        on.add("Two slow planets (Mars, Jupiter, Saturn) stationary")
    return on


def load(market):
    rows = [r for r in csv.DictReader(open(ROOT / "build/pdfref/backtest" / PRICES[market])) if r["close"]]
    return [dt.date.fromisoformat(r["date"]) for r in rows], [float(r["close"]) for r in rows]


def record(name, sess, ret, share, yvol, tone_wanted):
    """Daily record of one state: up share against the same year's base; tone_wanted is the call it went against."""
    def part(sel):
        its = [(r > 0, share[nov_year(d)]) for d, r in sess if sel(d) and r]
        if not its:
            return dict(n=0)
        k, pr = sum(a for a, _ in its), [q for _, q in its]
        return dict(n=len(its), up=k, up_pct=round(k / len(its) * 100, 1), base_pct=round(sum(pr) / len(pr) * 100, 1),
                    p=p_pb(k, pr))
    a = part(lambda d: True)
    out = dict(state=name, all=a, first=part(lambda d: d < SPLIT), second=part(lambda d: d >= SPLIT))
    mv = [abs(r) / yvol[nov_year(d)] for d, r in sess]
    out["vol_ratio"] = round(sum(mv) / len(mv), 2) if mv else None
    days = sorted(ret)
    pos = {d: i for i, d in enumerate(days)}
    on = sorted(pos[d] for d, _ in sess)
    out["episodes"] = sum(1 for j, i in enumerate(on) if j == 0 or i != on[j - 1] + 1)
    if a.get("n"):
        lean = "down" if a["up_pct"] < a["base_pct"] else "up"
        out["lean"] = lean
        out["against_call"] = (lean == "down") == (tone_wanted == "Bullish")
        f, s2 = out["first"], out["second"]
        out["both_halves"] = bool(f.get("n") and s2.get("n") and (f["up_pct"] < f["base_pct"]) == (s2["up_pct"] < s2["base_pct"])
                                  == (lean == "down"))
    return out


def main():
    pm = json.loads(PM.read_text())
    scored = [t for t in pm["table"] if t["market"] in PRICES and t.get("result")]
    out = dict(made=dt.datetime.now(ET).strftime("%Y-%m-%d %H:%M ET"), window=[str(LO), str(HI)], split=str(SPLIT),
               method=("Sky states at noon ET of each session (signs and nakshatras of Sun, Mercury, Venus, Mars, Jupiter, Saturn, Rahu; "
                       "retrograde, stationary, combust; sign relation of every pair). Each state on during a wrong call is backtested on "
                       "the same market 2000-11-20 to 2026-11-20: up share vs the same Nov-Nov year's base, two-sided Poisson-binomial p, "
                       "Benjamini-Hochberg q across all states tested for that market, both halves, volatility (absolute move against the "
                       "same year's average, 1.0 = normal) and the number of separate episodes. Watch list: leans against the call, q < 0.10, same lean in both halves. Watch-list states "
                       "are not rules: a rule needs a source."),
               days=[], candidates={}, watch=[])
    for market in PRICES:
        D, C = load(market)
        idx = [i for i in range(1, len(D)) if LO <= D[i] <= HI]
        ret = {D[i]: (C[i] / C[i - 1] - 1) * 100 for i in idx}
        up = collections.defaultdict(lambda: [0, 0])
        for d, r in ret.items():
            if r:
                up[nov_year(d)][0] += r > 0
                up[nov_year(d)][1] += 1
        share = {y: a / b for y, (a, b) in up.items()}
        ya = collections.defaultdict(list)
        for d, r in ret.items():
            ya[nov_year(d)].append(abs(r))
        yvol = {y: sum(v) / len(v) for y, v in ya.items()}
        rows = [t for t in scored if t["market"] == market]
        if not rows:
            continue
        st = {t["date"]: states(dt.date.fromisoformat(t["date"])) for t in rows}
        wrong = [t for t in rows if t["result"].startswith("wrong")]
        cand = sorted(set().union(*(st[t["date"]] for t in wrong))) if wrong else []
        hist = {d: states(d) for d in ret} if cand else {}
        recs = []
        for name in cand:
            tone = collections.Counter(t["label"].split()[0] for t in wrong if name in st[t["date"]]).most_common(1)[0][0]
            r = record(name, [(d, ret[d]) for d in ret if name in hist[d]], ret, share, yvol, tone)
            r["misses"] = [t["date"] for t in wrong if name in st[t["date"]]]
            r["rights"] = [t["date"] for t in rows if not t["result"].startswith("wrong") and name in st[t["date"]]]
            r["in_rules"] = IN_RULES.get(name, "")
            recs.append(r)
        q = bh([r["all"].get("p") or 1.0 for r in recs])
        for r, qq in zip(recs, q):
            r["q"] = round(qq, 4)
            r["watch"] = bool(r.get("against_call") and qq < 0.10 and r.get("both_halves"))
        recs.sort(key=lambda r: (r["all"].get("p") or 1.0))
        out["candidates"][market] = recs
        out["watch"] += [dict(market=market, **{k: r[k] for k in ("state", "lean", "q", "in_rules")}) for r in recs if r["watch"]]
        rd = ROOT / "build/pdfref/gold_day_readings.json"
        published = {r["session"]: r["calendar"] for r in json.loads(rd.read_text())["readings"]} if rd.exists() and market == "gold" else {}
        prev = None
        for t in rows:
            on = st[t["date"]]
            new = sorted(on - st[prev]) if prev else []
            pub = published.get(t["date"])
            out["days"].append(dict(market=market, date=t["date"], label=t["label"], why=t.get("why", ""), move=t["move"], result=t["result"],
                                    published=pub if pub and not pub.startswith(t["label"]) else None,
                                    new_states=new, gone_states=sorted(st[prev] - on) if prev else []))
            prev = t["date"]
        out[f"{market}_tested"] = len(recs)
    OUT.write_text(json.dumps(out, indent=1, ensure_ascii=False) + "\n")
    for m, recs in out["candidates"].items():
        print(m, len(recs), "states tested; strongest:")
        for r in recs[:8]:
            a = r["all"]
            print(f"  {r['state']:<45} {a['up']}/{a['n']} up {a['up_pct']}% vs {a['base_pct']}%  p {a['p']} q {r['q']}  "
                  f"halves {r['first'].get('up_pct')}/{r['second'].get('up_pct')}  vol x{r['vol_ratio']} eps {r['episodes']}  "
                  f"{'[in rules] ' if r['in_rules'] else ''}{'WATCH' if r['watch'] else ''}")
    print("watch list:", out["watch"])
    print("wrote", OUT.relative_to(ROOT))


if __name__ == "__main__":
    main()
