"""The user's gold karaka rules (9 Dec 2026; Reference_materials/user_notes_gold_karakas.md) tested on COMEX gold,
20 Nov 2000 - 20 Nov 2026, by the PROJECT_KNOWLEDGE.md section 6 method.

    python tools/gold_karaka_rules.py

The rules are the catalogue's K-B1 ... K-S5 (finastro/pdfref/user_rules.py), evaluated on every COMEX session (18:00 ET
the evening before -> 17:00 ET) at four instants (18:00, 00:00, 06:00, 12:00 ET); a rule holds for a session when it
holds at two or more of them (the section 6 daily-factor convention: at least half the session).
  * Daily factor: the session's move (close against the previous close) up or down, against the share of up sessions
    in the same Nov-Nov year (FLAT < 0.5% left out in the second reading).
  * Episodes: each run of consecutive sessions with the rule on, scored from the close before it to the last close
    inside it (5 sessions for runs under 3 sessions), against the same-length base of that year.
  * Both halves (split 20 Nov 2013); Benjamini-Hochberg across every rule; K-B4 by how many planets are retrograde;
    the net of the user's bullish minus bearish rules per session.
The 26-year episode records of the same rules from tools/backtest_gold.py (the gold report's scoring) are in
build/pdfref/gold_backtest_2000-11-20_to_2026-11-20_ET.json and shown on the calendar's day cards.
Writes build/pdfref/gold_karaka_rules_ET.json.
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
from finastro.pdfref import user_rules as U  # noqa: E402
from finastro.pdfref.engine import snapshot  # noqa: E402

OUT = ROOT / "build" / "pdfref" / "gold_karaka_rules_ET.json"
ET = ZoneInfo("America/New_York")
LO, SPLIT, HI = dt.date(2000, 11, 20), dt.date(2013, 11, 20), dt.date(2026, 11, 20)
FLAT = 0.5
RULES = {
    "K-B1": ("Bullish", "Sun, Mars or Jupiter in own, exaltation or friendly sign", U._k_dignity(True)),
    "K-B2": ("Bullish", "Sun aspected by a benefic (Jupiter or the waxing Moon)", U._k_sun_benefic_aspect),
    "K-B3": ("Bullish", "Sun with Jupiter or Venus in a sign friendly to the Sun", U._k_sun_benefic_friendly),
    "K-B4": ("Bullish", "Mars, Saturn or Jupiter retrograde", U._k_retro),
    "K-B5": ("Bullish", "Rahu or Saturn in a watery sign", U._k_in_watery(("Rahu", "Saturn"))),
    "K-B6": ("Bullish", "Sun, Mars or Jupiter in trine with or conjunct Rahu", U._k_contact(("Rahu",), "trine_or_conjunct")),
    "K-S1": ("Bearish", "Sun, Jupiter or Mars in debilitation or an inimical sign", U._k_dignity(False)),
    "K-S2": ("Bearish", "Sun, Mars or Jupiter aspected by Saturn (Ketu casts no aspect)", U._k_contact(("Saturn", "Ketu"), "aspect")),
    "K-S3": ("Bearish", "Sun, Mars or Jupiter conjunct Saturn or Ketu", U._k_contact(("Saturn", "Ketu"), "conjunct")),
    "K-S4": ("Bearish", "Ketu in a watery sign", U._k_in_watery(("Ketu",))),
    "K-S5": ("Bearish", "Sun, Mars or Jupiter in trine with or conjunct Ketu", U._k_contact(("Ketu",), "trine_or_conjunct")),
}


def nov_year(d):
    return d.year if d >= dt.date(d.year, 11, 20) else d.year - 1


def p_pb(k, probs):
    """Two-sided Poisson-binomial p (normal approximation with continuity correction; n is large here)."""
    n = len(probs)
    if not n:
        return None
    mu = sum(probs)
    var = sum(q * (1 - q) for q in probs)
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


def main():
    rows = [r for r in csv.DictReader(open(ROOT / "build/pdfref/backtest/gold_GC_F_daily_2000.csv")) if r["close"]]
    D = [dt.date.fromisoformat(r["date"]) for r in rows]
    C = [float(r["close"]) for r in rows]
    idx = [i for i, d in enumerate(D) if LO <= d <= HI and i > 0]
    state = {k: [] for k in RULES}
    nretro = []
    for i in idx:
        d = D[i]
        ts = [dt.datetime.combine(d - dt.timedelta(days=1), dt.time(18), ET)] + [dt.datetime.combine(d, dt.time(h), ET) for h in (0, 6, 12)]
        snaps = [snapshot(t.astimezone(dt.timezone.utc).replace(microsecond=0)) for t in ts]
        for k, (_, _, f) in RULES.items():
            state[k].append(sum(bool(f(s)) for s in snaps) >= 2)
        nretro.append(sum(snaps[3][b].retro for b in ("Mars", "Saturn", "Jupiter")))
    ret = [(C[i] / C[i - 1] - 1) * 100 for i in idx]
    years = [nov_year(D[i]) for i in idx]
    up = collections.defaultdict(lambda: [0, 0])
    for r, y in zip(ret, years):
        if r:
            up[y][0] += r > 0
            up[y][1] += 1
    share = {y: a / b for y, (a, b) in up.items()}
    # same-length base for episodes
    base_n = {}

    def base(y, n, tone):
        key = (y, n)
        if key not in base_n:
            u = dn = 0
            for j, i in enumerate(idx):
                if years[j] == y and j + n < len(idx):
                    r = (C[idx[j + n]] / C[i] - 1) * 100
                    u += r > FLAT
                    dn += r < -FLAT
            base_n[key] = u / max(1, u + dn)
        return base_n[key] if tone == "Bullish" else 1 - base_n[key]

    res = dict(window=[str(LO), str(HI)], sessions=len(idx), rules={})
    fam = []
    for k, (tone, title, _) in RULES.items():
        on = state[k]
        out = dict(title=title, tone=tone, share_of_sessions=round(sum(on) / len(on) * 100, 1))

        def daily(sel, rule=False):
            its = [((r > 0) == (tone == "Bullish"), share[y] if tone == "Bullish" else 1 - share[y]) for j, (r, y) in enumerate(zip(ret, years))
                   if on[j] and sel(D[idx[j]]) and r and (not rule or abs(r) >= FLAT)]
            if not its:
                return dict(n=0)
            kk = sum(a for a, _ in its)
            pr = [q for _, q in its]
            return dict(n=len(its), right=kk, hit=round(kk / len(its) * 100, 1), chance=round(sum(pr) / len(pr) * 100, 1), p=p_pb(kk, pr))
        out["daily"] = dict(all=daily(lambda d: True), first=daily(lambda d: d < SPLIT), second=daily(lambda d: d >= SPLIT), rule05=daily(lambda d: True, True))
        # episodes
        eps, j = [], 0
        while j < len(on):
            if on[j]:
                s0 = j
                while j + 1 < len(on) and on[j + 1]:
                    j += 1
                n = j - s0 + 1
                if s0 >= 1:
                    e = j if n >= 3 else min(s0 - 1 + 5, len(idx) - 1)
                    r = (C[idx[e]] / C[idx[s0 - 1]] - 1) * 100
                    eps.append(dict(d=D[idx[s0]], r=r, n=e - (s0 - 1), y=years[s0]))
            j += 1

        def epi(sel):
            its = [x for x in eps if sel(x["d"]) and abs(x["r"]) >= FLAT]
            kk = sum((x["r"] > 0) == (tone == "Bullish") for x in its)
            pr = [base(x["y"], x["n"], tone) for x in its]
            return dict(n=len(its), right=kk, hit=round(kk / len(its) * 100, 1) if its else None, chance=round(sum(pr) / len(pr) * 100, 1) if its else None,
                        p=p_pb(kk, pr) if its else None)
        out["episodes"] = dict(count=len(eps), all=epi(lambda d: True), first=epi(lambda d: d < SPLIT), second=epi(lambda d: d >= SPLIT))
        fam.append((k, out["daily"]["all"].get("p") or 1.0))
        res["rules"][k] = out
    q = bh([p for _, p in fam])
    for (k, _), qq in zip(fam, q):
        res["rules"][k]["daily"]["all"]["q"] = round(qq, 4)
    # K-B4 dose-response
    dose = {}
    for m in range(4):
        sel = [(r > 0, share[y]) for r, y, n in zip(ret, years, nretro) if n == m and r]
        if sel:
            kk = sum(a for a, _ in sel)
            dose[m] = dict(n=len(sel), up=round(kk / len(sel) * 100, 1), chance=round(sum(q_ for _, q_ in sel) / len(sel) * 100, 1), p=p_pb(kk, [q_ for _, q_ in sel]))
    res["retrograde_count"] = dose
    # net of the user's bullish minus bearish rules
    net = collections.defaultdict(list)
    for j, (r, y) in enumerate(zip(ret, years)):
        if not r:
            continue
        nb = sum(state[k][j] for k in RULES if RULES[k][0] == "Bullish") - sum(state[k][j] for k in RULES if RULES[k][0] == "Bearish")
        net[max(-3, min(3, nb))].append((r > 0, share[y], D[idx[j]]))
    res["net"] = {str(k): dict(n=len(v), up=round(sum(a for a, _, _ in v) / len(v) * 100, 1), chance=round(sum(q_ for _, q_, _ in v) / len(v) * 100, 1),
                               p=p_pb(sum(a for a, _, _ in v), [q_ for _, q_, _ in v]),
                               first_up=round(sum(a for a, _, d in v if d < SPLIT) / max(1, sum(1 for *_, d in v if d < SPLIT)) * 100, 1),
                               second_up=round(sum(a for a, _, d in v if d >= SPLIT) / max(1, sum(1 for *_, d in v if d >= SPLIT)) * 100, 1))
                  for k, v in sorted(net.items())}
    # net as a call: bullish when net > 0, bearish when < 0, by half
    calls = {"all": [], "first": [], "second": []}
    for k, v in net.items():
        if k == 0:
            continue
        for a, q_, d in v:
            it = (a == (k > 0), q_ if k > 0 else 1 - q_)
            calls["all"].append(it)
            calls["first" if d < SPLIT else "second"].append(it)
    res["net_call"] = {h: dict(n=len(v), hit=round(sum(a for a, _ in v) / len(v) * 100, 1), chance=round(sum(q_ for _, q_ in v) / len(v) * 100, 1),
                              p=p_pb(sum(a for a, _ in v), [q_ for _, q_ in v])) for h, v in calls.items() if v}
    lo = min(res["rules"].items(), key=lambda kv: kv[1]["daily"]["all"].get("q", 1))
    res["lowest_q"] = dict(rule=lo[0], q=lo[1]["daily"]["all"]["q"])
    held = [k for k, v in res["rules"].items() if all(v["daily"][h].get("hit", 0) > v["daily"][h].get("chance", 100) for h in ("first", "second"))]
    res["held_both_halves_daily"] = held
    OUT.write_text(json.dumps(res, indent=1, default=str))
    for k, v in res["rules"].items():
        a, f, s_, e = v["daily"]["all"], v["daily"]["first"], v["daily"]["second"], v["episodes"]["all"]
        print(f"{k} {v['tone'][:4]} on {v['share_of_sessions']:5.1f}% | daily {a['hit']}% vs {a['chance']}% p {a['p']} q {a['q']:.2f} | halves {f['hit']}/{f['chance']} {s_['hit']}/{s_['chance']} "
              f"| episodes {e['n']}: {e['hit']}% vs {e['chance']}% p {e['p']}")
    print("retro count", dose)
    print("net", res["net"])
    print("net call", res["net_call"], "lowest q", res["lowest_q"], "held both halves", held)


if __name__ == "__main__":
    main()
