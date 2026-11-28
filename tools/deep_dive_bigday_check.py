"""Follow-up for big-day results in the weekly deep dives.

    python tools/deep_dive_bigday_check.py

Every event class whose big-day test passes its week's Benjamini-Hochberg correction (q < 0.10) in any deep dive
(deep_dive_202*_ET.json) is checked again, because the deep dives run many tests:
  * the multiple-testing context: the correction over every distinct class-and-market big-day test the deep dives ran;
  * an independent recount from raw prices with separate code (big day = |close-to-close move of the session after the
    event| above that Nov-Nov year's 90th percentile, as tools/week_deep_dive.py defines it);
  * both halves of the record (2000-2013 and 2013-2026);
  * for the S&P 500, an out-of-sample test on 20 Nov 1928 - 19 Nov 2000 (spx_GSPC_daily_1928.csv), data the deep
    dives never used: the same event times and the same big-day definition;
  * the dates of the big days, so one episode cannot carry the result unseen.
Writes build/pdfref/deep_dive_bigday_check_ET.json (shown in the 2027 calendar's month updates).
"""
from __future__ import annotations

import bisect
import collections
import csv
import datetime as dt
import glob
import json
import math
import pathlib
import sys
from zoneinfo import ZoneInfo

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / "build" / "pdfref"
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT))
import week_deep_dive as W  # noqa: E402

UTC = dt.timezone.utc
FILES = {"spx": ("spx_GSPC_daily_2000.csv", "America/New_York", dt.time(16)), "sensex": ("sensex_BSESN_daily_2000.csv", "Asia/Kolkata", dt.time(15, 30)),
         "gold": ("gold_GC_F_daily_2000.csv", "America/New_York", dt.time(13, 30)), "silver": ("silver_SI_F_daily_2000.csv", "America/New_York", dt.time(13, 25)),
         "spx1928": ("spx_GSPC_daily_1928.csv", "America/New_York", dt.time(16))}
P0, SPLIT, P1 = dt.date(2000, 11, 20), dt.date(2013, 11, 20), dt.date(2026, 11, 20)
O0, O1 = dt.date(1928, 11, 20), dt.date(2000, 11, 20)


def nov_year(d):
    return d.year if d >= dt.date(d.year, 11, 20) else d.year - 1


def prices(key):
    f, tz, cl = FILES[key]
    rows = list(csv.DictReader(open(OUT / "backtest" / f)))
    D = [dt.date.fromisoformat(r["date"]) for r in rows]
    C = [float(r["close"]) for r in rows]
    thr = {}
    by = collections.defaultdict(list)
    for i in range(1, len(D) - 1):
        by[nov_year(D[i])].append(abs(C[i + 1] / C[i] - 1) * 100)
    for y, mv in by.items():
        mv.sort()
        thr[y] = mv[int(len(mv) * 0.9)]
    return D, C, ZoneInfo(tz), cl, thr


def binom_sf(k, n, p):
    if not n:
        return None
    return min(1.0, sum(math.comb(n, i) * p ** i * (1 - p) ** (n - i) for i in range(k, n + 1)))


def bh(ps):
    m = len(ps)
    order = sorted(range(m), key=lambda i: ps[i])
    q, prev = [1.0] * m, 1.0
    for rank in range(m, 0, -1):
        i = order[rank - 1]
        prev = min(prev, ps[i] * m / rank)
        q[i] = prev
    return q


def times_for(key, h0, h1):
    """Event instants for a class key between h0 and h1 (same finders as the deep dive)."""
    W.H0, W.H1 = h0, h1
    k = key.split("|")
    if k[0] == "asp":
        return W.aspect_times(k[1], k[2], W.ANG[k[3]])
    if k[0] == "station":
        return W.station_times(k[1], k[2])
    if k[0] == "fast":
        return W.fast_times(k[1], k[2])
    if k[0] == "overtake":
        return W.overtake_times(k[1], k[2])
    return None


def big_count(times, px, lo, hi):
    """Independent big-day count: the session after the event against that Nov-Nov year's 90th percentile."""
    D, C, tz, cl, thr = px
    n = big = 0
    hits = []
    for t in times:
        x = t.astimezone(tz)
        sday = x.date() + (dt.timedelta(days=1) if x.time() >= cl else dt.timedelta(0))
        i = bisect.bisect_left(D, sday) - 1
        if i < 1 or i + 1 >= len(D) or not (lo <= D[i] < hi):
            continue
        r = (C[i + 1] / C[i] - 1) * 100
        n += 1
        if abs(r) > thr[nov_year(D[i])]:
            big += 1
            hits.append(f"{D[i + 1]} {r:+.2f}%")
    return dict(n=n, big=big, pct=round(big / n * 100) if n else None, p=round(binom_sf(big, n, 0.10), 4) if n else None, hits=hits)


def main():
    files = sorted(glob.glob(str(OUT / "deep_dive_202*_ET.json")))
    pairs, flagged = {}, {}
    for f in files:
        dd = json.load(open(f))
        lab2key = {c["label"]: k for k, c in dd["classes"].items()}
        for k, c in dd["classes"].items():
            for mk in ("spx", "sensex", "gold", "silver"):
                b = c["stats"][mk]["big"]
                if b.get("p") is not None and (k, mk) not in pairs:
                    pairs[(k, mk)] = b["p"]
        for x in dd["big_significant"]:
            key = (lab2key[x["label"]], x["market"])
            flagged.setdefault(key, dict(label=x["label"], market=x["market"], key=key[0], weeks=[], deep_dive=x))
            flagged[key]["weeks"].append(f"{dd['start']}..{dd['end']}")
    keys = list(pairs)
    qs = dict(zip(keys, bh([pairs[k] for k in keys])))
    res = dict(made=dt.datetime.now(UTC).strftime("%Y-%m-%d %H:%M UTC"), distinct_tests=len(keys),
               expected_at_or_below={f"{t}": round(len(keys) * t, 2) for t in (0.001, 0.0005)}, results=[])
    px = {k: prices(k) for k in FILES}
    for (key, mk), fl in flagged.items():
        t26 = times_for(key, dt.datetime(2000, 11, 1, tzinfo=UTC), dt.datetime(2026, 11, 25, tzinfo=UTC))
        r = dict(fl, global_q=round(qs[(key, mk)], 4))
        if t26 is None:
            r["note"] = "class kind not covered by this follow-up"
            res["results"].append(r)
            continue
        r["recount"] = big_count(t26, px[mk], P0, P1)
        r["recount_matches"] = (r["recount"]["n"], r["recount"]["big"]) == (fl["deep_dive"]["n"], fl["deep_dive"]["big"])
        r["first_half"] = big_count(t26, px[mk], P0, SPLIT)
        r["second_half"] = big_count(t26, px[mk], SPLIT, P1)
        if mk == "spx":
            t28 = times_for(key, dt.datetime(1928, 11, 1, tzinfo=UTC), dt.datetime(2000, 11, 25, tzinfo=UTC))
            r["out_of_sample_1928_2000"] = big_count(t28, px["spx1928"], O0, O1)
        res["results"].append(r)
    oos_rows = [r for r in res["results"] if r.get("out_of_sample_1928_2000", {}).get("p") is not None]
    for r, q in zip(oos_rows, bh([r["out_of_sample_1928_2000"]["p"] for r in oos_rows])):
        r["out_of_sample_1928_2000"]["q"] = round(q, 4)        # correction over the out-of-sample tests themselves
    for r in res["results"]:
        if "recount" not in r:
            continue
        glob_txt = f"the correction over all {len(keys)} deep-dive big-day tests gives q {r['global_q']}"
        oos = r.get("out_of_sample_1928_2000")
        if oos:
            ok = oos.get("q") is not None and oos["q"] < 0.05
            r["verdict"] = ("Holds out of sample on the S&P 1928–2000" if ok else "Does not hold out of sample on the S&P 1928–2000") + f"; {glob_txt}"
        elif all(r[h]["p"] is not None and r[h]["p"] < 0.05 for h in ("first_half", "second_half")):
            r["verdict"] = ("More big days in both halves (p < 0.05 in each), but this market has no prices before 2000 to test it on, and "
                            f"{glob_txt}: a lead, not a finding")
        else:
            r["verdict"] = ("Does not hold in both halves (" + "; ".join(f"{nm} {r[h]['big']} of {r[h]['n']}, p {r[h]['p']}" for h, nm in
                                                                         (("first_half", "2000–2013"), ("second_half", "2013–2026"))) + f"), and {glob_txt}")
    W.H0, W.H1 = dt.datetime(2000, 11, 1, tzinfo=UTC), dt.datetime(2026, 11, 25, tzinfo=UTC)
    (OUT / "deep_dive_bigday_check_ET.json").write_text(json.dumps(res, indent=1, default=str))
    print(f"{len(keys)} distinct class-and-market big-day tests; {len(flagged)} passed a week's correction")
    for r in res["results"]:
        print(f"{r['label']} | {r['market']}: deep dive {r['deep_dive']['big']}/{r['deep_dive']['n']} (p {r['deep_dive']['p']}, week q {r['deep_dive']['q']}); "
              f"global q {r['global_q']}; recount {r.get('recount', {}).get('big')}/{r.get('recount', {}).get('n')} match={r.get('recount_matches')}")
        for h in ("first_half", "second_half", "out_of_sample_1928_2000"):
            if r.get(h):
                print(f"   {h}: {r[h]['big']}/{r[h]['n']} ({r[h]['pct']}%, p {r[h]['p']}" + (f", q {r[h]['q']}" if "q" in r[h] else "") + ")")
        print("   hits 2000-2026:", r.get("recount", {}).get("hits"))
        print("   verdict:", r.get("verdict"))


if __name__ == "__main__":
    main()
