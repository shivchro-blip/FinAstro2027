"""December 2026 so far: what the 2026 calendar said for the S&P 500 and the Sensex against what happened, and a post-mortem
of the Sensex's 2-3 December fall under a "Bullish Moderate" label (user, 4 Dec 2026).

    python tools/december_postmortem.py            # after tools/fetch_prices.py and tools/calendar_2026.py

Market prices and astrology only. Every figure is computed from the price files and the calendar's own data:
  * the day table: each session's label, the model's chance of a rise that day against its normal rate, and the move;
  * the rule behind the Sensex label (Moon-Rahu 6/8, TA p.96): its record as scored (5 sessions from the close before the
    episode starts), by half and for the last three years; the same episodes read day by day, as the calendar paints them;
    how often an episode opened with two down sessions and how those episodes finished; the current episode so far;
  * the other rules active on the Sensex those days, bullish against bearish, with their records;
  * the price context (the session before was a 2% rise to a new high) and its base rate;
  * the volatility read and the other layers (Solar return, Bhadra, tithi, yoga claim, the 2026 document's rows).
Writes build/pdfref/december_postmortem_ET.json.
"""
from __future__ import annotations

import bisect
import collections
import csv
import sys
import datetime as dt
import gzip
import json
import math
import pathlib
from zoneinfo import ZoneInfo

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
from backtest_market import nyse_early_closes
EARLY = nyse_early_closes()
OUT = ROOT / "build" / "pdfref"
BT = OUT / "backtest"
ET, IST = ZoneInfo("America/New_York"), ZoneInfo("Asia/Kolkata")
TZ = {"spx": ET, "sensex": IST, "gold": ET, "silver": ET}
CLOSE = {"spx": dt.time(16, 0), "sensex": dt.time(15, 30)}
FILE = {"spx": "spx_GSPC_daily_2000.csv", "sensex": "sensex_BSESN_daily_2000.csv", "gold": "gold_GC_F_daily_2000.csv", "silver": "silver_SI_F_daily_2000.csv"}
NAME = {"spx": "S&P 500", "sensex": "BSE Sensex", "gold": "Gold", "silver": "Silver"}
LO, SPLIT, HI = dt.date(2000, 11, 20), dt.date(2013, 11, 20), dt.date(2026, 11, 20)
RECENT = dt.date(2023, 11, 20)
FLAT = 0.5
RULE = "ta_s25_moon_rahu_6"
DEC0 = dt.date(2026, 12, 1)


def prices(mk):
    rows = [r for r in csv.DictReader(open(BT / FILE[mk])) if r["close"]]
    D = [dt.date.fromisoformat(r["date"]) for r in rows]
    return D, [float(r["open"]) for r in rows], [float(r["high"]) for r in rows], [float(r["low"]) for r in rows], [float(r["close"]) for r in rows]


def nov_year(d):
    return d.year if d >= dt.date(d.year, 11, 20) else d.year - 1


def p_two(k, n, p):
    if n == 0:
        return None
    lg = math.lgamma
    pmf = [math.exp(lg(n + 1) - lg(i + 1) - lg(n - i + 1) + i * math.log(p) + (n - i) * math.log(1 - p)) for i in range(n + 1)]
    return round(min(1.0, sum(x for x in pmf if x <= pmf[k] * (1 + 1e-9))), 4)


def session_day(mk, t, D):
    x = t.astimezone(TZ[mk])
    d = x.date() + (dt.timedelta(days=1) if x.time() >= (EARLY.get(x.date(), CLOSE[mk]) if mk == "spx" else CLOSE[mk]) else dt.timedelta(0))
    i = bisect.bisect_left(D, d)
    return i if i < len(D) else None


def pct(a, b):
    return (b / a - 1) * 100


def main():
    cal = json.load(open(OUT / "calendar_2026-11-24_to_2026-12-31_ET.json"))
    days = {x["date"]: x for x in cal["days"]}
    res = dict(made=dt.datetime.now(ET).isoformat(timespec="minutes"), markets={})
    P = {mk: prices(mk) for mk in ("spx", "sensex", "gold", "silver")}
    # 1. the day table, December so far (all four markets; gold and silver are COMEX settlements)
    table = []
    for mk in ("spx", "sensex", "gold", "silver"):
        D, O, H, L, C = P[mk]
        for i, d in enumerate(D):
            if d < DEC0 or str(d) not in days:
                continue
            x = days[str(d)]
            sg = x["signals"][NAME[mk]][0]
            pr = x["prob"].get(mk) or {}
            mv = pct(C[i - 1], C[i])
            lab = sg["sig"] if sg["sig"] in ("Bullish", "Bearish") else None
            res_ = None if not lab else ("right" if (mv > 0) == (lab == "Bullish") else "wrong") + (" (under 0.5%)" if abs(mv) < FLAT else "")
            table.append(dict(market=mk, date=str(d), label=f"{sg['sig']} {sg['st']}".strip(), why=sg["why"], up1=pr.get("all", {}).get("up1"),
                              base1=pr.get("base", {}).get("up1"), close=round(C[i], 2), move=round(mv, 2),
                              range=round((H[i] - L[i]) / C[i - 1] * 100, 2), result=res_))
    res["table"] = table
    # 2. the rule behind the label, Sensex (and S&P for comparison)
    ev = [e for e in json.load(gzip.open(BT / "market_events_2000-2026.json.gz")) if e["rule_id"] == RULE]
    rule = {}
    for mk in ("spx", "sensex"):
        D, O, H, L, C = P[mk]
        yr_up = collections.defaultdict(lambda: [0, 0])
        yr5 = collections.defaultdict(lambda: [0, 0])
        for i in range(1, len(D)):
            r = pct(C[i - 1], C[i])
            if r:
                yr_up[nov_year(D[i])][0] += r > 0
                yr_up[nov_year(D[i])][1] += 1
            if i + 5 < len(D):
                r5 = pct(C[i], C[i + 5])
                if abs(r5) >= FLAT:
                    yr5[nov_year(D[i + 1])][0] += r5 > 0
                    yr5[nov_year(D[i + 1])][1] += 1
        u1 = {k: a / b for k, (a, b) in yr_up.items() if b}
        u5 = {k: a / b for k, (a, b) in yr5.items() if b}
        epi, dayrows, open2 = [], [], []
        for e in ev:
            s = dt.datetime.fromisoformat(e["start"])
            en = dt.datetime.fromisoformat(e["end"])
            a = session_day(mk, s, D)
            if a is None or a < 1 or a + 5 >= len(D) or not (LO <= D[a] <= HI):
                continue
            entry = a - 1
            r5 = pct(C[entry], C[entry + 5])
            epi.append(dict(d=D[a], r5=r5, p=u5.get(nov_year(D[a]), 0.56)))
            b = session_day(mk, en, D)
            last = min(b if b is not None and D[b] <= en.astimezone(TZ[mk]).date() else (b - 1 if b else a), a + 4)
            for k in range(a, max(a, last) + 1):
                r1 = pct(C[k - 1], C[k])
                if r1:
                    dayrows.append(dict(d=D[k], up=r1 > 0, p=u1.get(nov_year(D[k]), 0.53)))
            if a + 1 < len(D):
                d1, d2 = pct(C[a - 1], C[a]), pct(C[a], C[a + 1])
                if d1 < 0 and d2 < 0:
                    open2.append(dict(d=D[a], r5=r5))

        def score_ep(sel):
            its = [x for x in epi if sel(x["d"]) and abs(x["r5"]) >= FLAT]
            k = sum(x["r5"] > 0 for x in its)
            exp = sum(x["p"] for x in its)
            return dict(n=len(its), right=k, hit=round(k / len(its) * 100, 1) if its else None, chance=round(exp / len(its) * 100, 1) if its else None,
                        avg=round(sum(x["r5"] for x in epi if sel(x["d"])) / max(1, sum(1 for x in epi if sel(x["d"]))), 2))

        def score_day(sel):
            its = [x for x in dayrows if sel(x["d"])]
            k = sum(x["up"] for x in its)
            exp = sum(x["p"] for x in its)
            return dict(n=len(its), up=round(k / len(its) * 100, 1) if its else None, chance=round(exp / len(its) * 100, 1) if its else None,
                        p=p_two(k, len(its), exp / len(its)) if its else None)
        o2 = [x for x in open2 if LO <= x["d"] <= HI]
        rule[mk] = dict(
            episodes=dict(all=score_ep(lambda d: True), first=score_ep(lambda d: d < SPLIT), second=score_ep(lambda d: d >= SPLIT), recent=score_ep(lambda d: d >= RECENT)),
            days=dict(all=score_day(lambda d: True), first=score_day(lambda d: d < SPLIT), second=score_day(lambda d: d >= SPLIT), recent=score_day(lambda d: d >= RECENT)),
            open_two_down=dict(n=len(o2), share_of_episodes=round(len(o2) / max(1, len(epi)) * 100, 1),
                               finished_up=sum(1 for x in o2 if x["r5"] >= FLAT), finished_down=sum(1 for x in o2 if x["r5"] <= -FLAT)))
        cur = [e for e in ev if dt.datetime.fromisoformat(e["start"]).date() >= dt.date(2026, 11, 28)]
        if not cur:            # the event file ends in Nov 2026: the current episode is the one the calendar shows
            cur = []
        rule[mk]["prob_two_down_given_label"] = None
    res["rule"] = dict(id=RULE, title="Moon-Rahu 6/8 (Shadashtak)", source="TA p.96 [printed 66] Section 25, Moon with Rahu", tone="Bullish", markets=rule)
    # the current episode: from the calendar (label days) and the price file
    D, O, H, L, C = P["sensex"]
    lab_days = [t["date"] for t in table if t["market"] == "sensex" and "Moon-Rahu 6/8" in t["why"]]
    cur = {}
    if lab_days:
        a = D.index(dt.date.fromisoformat(lab_days[0]))
        entry = a - 1
        so_far = len(D) - 1 - entry
        cur = dict(first_label_day=lab_days[0], entry_close=round(C[entry], 2), entry_date=str(D[entry]), sessions_so_far=min(so_far, 5),
                   so_far_pct=round(pct(C[entry], C[min(len(D) - 1, entry + 5)]), 2), scored_on=str(D[entry + 5]) if entry + 5 < len(D) else "the 5th session after the entry",
                   needed_close=round(C[entry] * (1 + FLAT / 100), 2))
    res["current_episode"] = cur
    # 3. other rules active on the Sensex those days
    act = {}
    for d in ("2026-12-02", "2026-12-03"):
        x = days[d]
        rows = []
        for r in x["rules"]:
            rc = r["record"].get("sensex")
            if rc and rc.get("status") in ("Strongest", "Supported", "Consistent"):
                rows.append(dict(title=r["title"], tone=r["tone"], status=rc["status"], record=rc["text"]))
        act[d] = rows
    res["active_rules"] = act
    # 4. price context: the session before the label was a 2%+ rise to a high
    i30 = D.index(dt.date(2026, 11, 30))
    prev_high = max(C[i30 - 250:i30])
    after = []
    for i in range(1, len(D) - 3):
        if LO <= D[i] <= HI and pct(C[i - 1], C[i]) >= 2.0:
            after.append(pct(C[i], C[i + 3]))
    up3 = []
    for i in range(1, len(D) - 3):
        if LO <= D[i] <= HI:
            up3.append(pct(C[i], C[i + 3]))
    res["context"] = dict(nov30_move=round(pct(C[i30 - 1], C[i30]), 2), nov30_close=round(C[i30], 2), above_prior_250_high=C[i30] > prev_high,
                          prior_250_high=round(prev_high, 2), after_2pct_days=len(after),
                          after_2pct_down3_share=round(sum(x < 0 for x in after) / len(after) * 100, 1) if after else None,
                          all_days_down3_share=round(sum(x < 0 for x in up3) / len(up3) * 100, 1))
    # 5. volatility of 2 Dec against the year
    rngs = [(H[i] - L[i]) / C[i - 1] * 100 for i in range(1, len(D)) if D[i] >= dt.date(2025, 11, 20) and D[i] < DEC0]
    i2 = D.index(dt.date(2026, 12, 2))
    res["volatility"] = dict(dec2_range=round((H[i2] - L[i2]) / C[i2 - 1] * 100, 2), median_range_last_year=round(sorted(rngs)[len(rngs) // 2], 2),
                             share_of_days_wider=round(sum(r > (H[i2] - L[i2]) / C[i2 - 1] * 100 for r in rngs) / len(rngs) * 100, 1))
    # 6. the other layers, as the calendar shows them
    yc = json.load(open(OUT / "yoga_claim_ET.json"))
    yrow = {r["date"]: r for r in yc["forward"]["calls"]}
    ti = json.load(open(OUT / "tithi_study_ET.json"))
    cmpj = json.load(open(OUT / "doc_dec2026_compare_ET.json"))
    lay = {}
    for d in ("2026-12-02", "2026-12-03"):
        x = days[d]
        t = ti["sunrise_tithi"].get(d, {}).get("sensex")
        trow = ti["markets"]["sensex"]["tithis"][t - 1] if t else None
        docs = [f"{r['printed']['event']} ({r['printed']['inference']})" for r in cmpj["rows"]
                if r["printed"]["start"] and r["printed"]["start"] <= d <= (r["printed"]["end"] if r["printed"]["end"] and r["printed"]["end"][:2] == "20" else r["printed"]["start"])
                and r["printed"]["start"] >= "2026-12-01"]
        y = yrow.get(d, {}).get("sensex", {})
        lay[d] = dict(solar_return=x["author"].get("call") if isinstance(x.get("author"), dict) else None,
                      yoga=f"{y.get('yoga')} ({y.get('call')})" if y else None,
                      tithi=f"{trow['name']}: up {trow['all']['up']}% vs {trow['all']['chance']}%" if trow else None, document=docs)
    res["layers"] = lay
    OUT.joinpath("december_postmortem_ET.json").write_text(json.dumps(res, indent=1, default=str))
    print(json.dumps({k: res[k] for k in ("current_episode", "context", "volatility")}, indent=1))
    for t in table:
        print(t)
    print(json.dumps(res["rule"]["markets"]["sensex"], indent=1))


if __name__ == "__main__":
    main()
