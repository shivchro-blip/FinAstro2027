"""Phase 3B.2 B2-EVIDENCE-11: compare baseline and candidate metal backtest captures.

Read-only. Inputs are two ``tools/backtest_gold.py --metal M --years 26`` JSON
outputs produced in separate disposable checkouts with identical tracked prices
and pinned Swiss files. Nothing is rescored, refitted or rebuilt here: the
financial fields compared are those each revision's own unchanged scorer wrote.

Pairing is conservative: exact (rule, start, end) first, then a one-to-one
same-rule match by the smallest combined start/end displacement, accepted only
when the intervals overlap (or lie within 60 s) and the displacement is at most
``tol`` seconds. Anything else is reported as unmatched, never forced.

Optional ``--ingress EPHE_DIR`` solves independent sidereal (Lahiri) sign and
nakshatra ingress roots with direct swisseph calls (no FinAstro imports) around
every unmatched candidate/baseline row and every pair whose start or end moved
more than 60 s, so each changed boundary can be checked against geometry.

Usage:
  python tools/phase3b2_metal_capture_compare.py --metal gold \
      --base base/gold.json --cand cand/gold.json --out gold_compare.json \
      [--ingress ephe]
"""
from __future__ import annotations

import argparse
import collections
import datetime as dt
import hashlib
import json
import pathlib

FIN = ("entry_date", "exit_date", "entry_close", "exit_close", "ret", "outcome",
       "n_days", "mode", "fwd", "max_up", "max_dn", "year", "still_open")
ROW = ("rule_id", "tone", "start", "end", "entry_date", "exit_date", "ret", "outcome", "n_days")
RULE_FIELDS = ("n", "worked", "failed", "flat", "not_scored", "hit_rate", "base_rate",
               "avg_dir_ret", "p_value", "p_value_fail", "verdict", "years_wrong")
PINNED = {"sepl_18.se1": "ca1393ce", "semo_18.se1": "1ca07bd6", "seas_18.se1": "a2cd8fc3"}


def ts(x):
    """Parse an event time; date-only point events become noon ET; missing ends sort first."""
    if x is None:
        return dt.datetime(1900, 1, 1, tzinfo=dt.timezone.utc)
    if "T" not in x:
        x += "T12:00:00-05:00"
    return dt.datetime.fromisoformat(x)


def _end(e):
    return e.get("end") or e.get("start")


def pair(base, cand, tol=3 * 86400):
    by_b, by_c = collections.defaultdict(list), collections.defaultdict(list)
    for i, e in enumerate(base):
        by_b[e["rule_id"]].append(i)
    for j, e in enumerate(cand):
        by_c[e["rule_id"]].append(j)
    pairs, only_b, only_c = [], [], []
    for rule in sorted(set(by_b) | set(by_c)):
        bi, ci = by_b.get(rule, []), by_c.get(rule, [])
        used_b, used_c = set(), set()
        exact = {}
        for j in ci:
            exact.setdefault((cand[j]["start"], cand[j].get("end")), []).append(j)
        for i in bi:
            for j in exact.get((base[i]["start"], base[i].get("end")), []):
                if j not in used_c:
                    pairs.append((i, j, "exact"))
                    used_b.add(i)
                    used_c.add(j)
                    break
        scored = []
        for i in bi:
            if i in used_b:
                continue
            bs, be = ts(base[i]["start"]), ts(_end(base[i]))
            for j in ci:
                if j in used_c:
                    continue
                cs, ce = ts(cand[j]["start"]), ts(_end(cand[j]))
                d = abs((cs - bs).total_seconds()) + abs((ce - be).total_seconds())
                overlap = cs < be and bs < ce
                if d <= tol and (overlap or d <= 60):
                    scored.append((d, i, j))
        for d, i, j in sorted(scored):
            if i in used_b or j in used_c:
                continue
            pairs.append((i, j, "shift"))
            used_b.add(i)
            used_c.add(j)
        only_b += [i for i in bi if i not in used_b]
        only_c += [j for j in ci if j not in used_c]
    return pairs, only_b, only_c


def pair_sweep(base, cand, tol=3 * 86400):
    """Same contract as pair() but O(n log n) per rule: candidates limited by start-time window."""
    import bisect
    by_b, by_c = collections.defaultdict(list), collections.defaultdict(list)
    for i, e in enumerate(base):
        by_b[e["rule_id"]].append(i)
    for j, e in enumerate(cand):
        by_c[e["rule_id"]].append(j)
    pairs, only_b, only_c = [], [], []
    for rule in sorted(set(by_b) | set(by_c)):
        bi, ci = by_b.get(rule, []), by_c.get(rule, [])
        used_b, used_c = set(), set()
        exact = {}
        for j in ci:
            exact.setdefault((cand[j]["start"], cand[j].get("end")), []).append(j)
        for i in bi:
            for j in exact.get((base[i]["start"], base[i].get("end")), []):
                if j not in used_c:
                    pairs.append((i, j, "exact"))
                    used_b.add(i)
                    used_c.add(j)
                    break
        rest_c = sorted((ts(cand[j]["start"]).timestamp(), j) for j in ci if j not in used_c)
        keys = [k for k, _ in rest_c]
        scored = []
        for i in bi:
            if i in used_b:
                continue
            bs, be = ts(base[i]["start"]), ts(_end(base[i]))
            lo = bisect.bisect_left(keys, bs.timestamp() - tol)
            hi = bisect.bisect_right(keys, bs.timestamp() + tol)
            for _, j in rest_c[lo:hi]:
                cs, ce = ts(cand[j]["start"]), ts(_end(cand[j]))
                d = abs((cs - bs).total_seconds()) + abs((ce - be).total_seconds())
                if d <= tol and ((cs < be and bs < ce) or d <= 60):
                    scored.append((d, i, j))
        for d, i, j in sorted(scored):
            if i in used_b or j in used_c:
                continue
            pairs.append((i, j, "shift"))
            used_b.add(i)
            used_c.add(j)
        only_b += [i for i in bi if i not in used_b]
        only_c += [j for j in ci if j not in used_c]
    return pairs, only_b, only_c


def _bucket(s):
    s = abs(s)
    return "0" if s == 0 else "<=1s" if s <= 1 else "<=30s" if s <= 30 else ">30s"


def compare(b, c):
    B, C = b["events"], c["events"]
    pairs, ob, oc = pair(B, C)
    fin = [(i, j) for i, j, _ in pairs if any(B[i].get(f) != C[j].get(f) for f in FIN)]
    hist_s, hist_e, large = collections.Counter(), collections.Counter(), []
    for i, j, _ in pairs:
        ds = (ts(C[j]["start"]) - ts(B[i]["start"])).total_seconds()
        de = (ts(_end(C[j])) - ts(_end(B[i]))).total_seconds()
        hist_s[_bucket(ds)] += 1
        hist_e[_bucket(de)] += 1
        if abs(ds) > 60 or abs(de) > 60:
            large.append({"rule_id": B[i]["rule_id"], "base": {k: B[i].get(k) for k in ROW},
                          "cand": {k: C[j].get(k) for k in ROW}, "start_shift_s": ds, "end_shift_s": de})
    rb = {r.get("id", r.get("rule_id")): r for r in b["rules"]}
    rc = {r.get("id", r.get("rule_id")): r for r in c["rules"]}
    rule_changes = {}
    for k in sorted(set(rb) | set(rc)):
        d = {f: [rb.get(k, {}).get(f), rc.get(k, {}).get(f)] for f in RULE_FIELDS
             if rb.get(k, {}).get(f) != rc.get(k, {}).get(f)}
        if d:
            rule_changes[k] = d
    return {
        "events": [len(B), len(C)],
        "totals": [b.get("totals"), c.get("totals")],
        "pairs": dict(collections.Counter(k for *_, k in pairs)),
        "start_shift_hist": dict(hist_s), "end_shift_hist": dict(hist_e),
        "only_base": [{k: B[i].get(k) for k in ROW} for i in ob],
        "only_cand": [{k: C[j].get(k) for k in ROW} for j in oc],
        "paired_financial_changes": [{"rule_id": B[i]["rule_id"], "base": {k: B[i].get(k) for k in ROW},
                                      "cand": {k: C[j].get(k) for k in ROW}} for i, j in fin],
        "large_boundary_moves": large,
        "rule_summary_changes": rule_changes,
        "verdict_changes": {k: v["verdict"] for k, v in rule_changes.items() if "verdict" in v},
    }


# ---------------- independent ingress roots (direct swisseph, no FinAstro imports)
BODIES = ("Sun", "Moon", "Mercury", "Venus", "Mars", "Jupiter", "Saturn", "Rahu")


def ingress_roots(ephe, t0, t1, step=30, tol=0.001, pada=False):
    import swisseph as swe
    ephe = pathlib.Path(ephe)
    for f, h in PINNED.items():
        if not hashlib.sha256((ephe / f).read_bytes()).hexdigest().startswith(h):
            raise RuntimeError(f"pinned ephemeris mismatch: {f}")
    swe.set_ephe_path(str(ephe))
    swe.set_sid_mode(swe.SIDM_LAHIRI)
    flags = swe.FLG_SWIEPH | swe.FLG_SIDEREAL | swe.FLG_SPEED
    ids = dict(zip(BODIES, (swe.SUN, swe.MOON, swe.MERCURY, swe.VENUS, swe.MARS,
                            swe.JUPITER, swe.SATURN, swe.MEAN_NODE)))

    def state(b, t):
        u = t.astimezone(dt.timezone.utc)
        jd = swe.julday(u.year, u.month, u.day, u.hour + u.minute / 60 + u.second / 3600 + u.microsecond / 3.6e9)
        x, fl = swe.calc_ut(jd, ids[b], flags)
        if not (fl & swe.FLG_SWIEPH and fl & swe.FLG_SIDEREAL):
            raise RuntimeError(f"unexpected returned flags {fl}")
        lon = x[0] % 360
        return (int(lon // 30), int(lon // (360 / 27))) + ((int(lon // (360 / 108)),) if pada else ())

    out = []
    for b in BODIES:
        t, s = t0, state(b, t0)
        while t < t1:
            u = min(t + dt.timedelta(seconds=step), t1)
            v = state(b, u)
            if v != s:
                lo, hi = t, u
                while (hi - lo).total_seconds() > tol:
                    m = lo + (hi - lo) / 2
                    if state(b, m) == s:
                        lo = m
                    else:
                        hi = m
                out.append({"root": hi.isoformat(timespec="milliseconds"), "body": b,
                            "kind": "sign" if v[0] != s[0] else "nakshatra" if v[1] != s[1] else "pada",
                            "from": list(s), "to": list(v)})
            t, s = u, v
    return sorted(out, key=lambda r: r["root"])


def nearest(roots, t):
    if not roots or t is None:
        return None
    t = ts(t)
    r = min(roots, key=lambda r: abs((dt.datetime.fromisoformat(r["root"]) - t).total_seconds()))
    return {**r, "offset_s": round((t - dt.datetime.fromisoformat(r["root"])).total_seconds(), 3)}


def check_boundaries(ephe, result, pad_min=20):
    rows = [("only_cand", r) for r in result["only_cand"]] + [("only_base", r) for r in result["only_base"]]
    rows += [("moved_cand", m["cand"]) for m in result["large_boundary_moves"]]
    checked = []
    for kind, r in rows:
        if r.get("end") is None:
            continue
        t0 = ts(r["start"]) - dt.timedelta(minutes=pad_min)
        t1 = ts(r["end"]) + dt.timedelta(minutes=pad_min)
        if (t1 - t0).total_seconds() > 6 * 3600:  # long windows: check each end separately
            roots = ingress_roots(ephe, t0, ts(r["start"]) + dt.timedelta(minutes=pad_min)) + \
                ingress_roots(ephe, ts(r["end"]) - dt.timedelta(minutes=pad_min), t1)
        else:
            roots = ingress_roots(ephe, t0, t1)
        checked.append({"set": kind, "rule_id": r["rule_id"], "start": r["start"], "end": r["end"],
                        "start_root": nearest(roots, r["start"]), "end_root": nearest(roots, r["end"])})
    return checked


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--metal", required=True)
    ap.add_argument("--base", required=True)
    ap.add_argument("--cand", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--ingress")
    a = ap.parse_args()
    raw = {k: pathlib.Path(p).read_bytes() for k, p in (("base", a.base), ("cand", a.cand))}
    res = compare(json.loads(raw["base"]), json.loads(raw["cand"]))
    res["metal"] = a.metal
    res["input_sha256"] = {k: hashlib.sha256(v).hexdigest() for k, v in raw.items()}
    if a.ingress:
        import swisseph as swe
        res["swisseph_version"] = swe.version
        res["ingress_checks"] = check_boundaries(a.ingress, res)
    pathlib.Path(a.out).write_text(json.dumps(res, indent=1, sort_keys=True, default=str))
    print(a.metal, "events", res["events"], "pairs", res["pairs"], "only base", len(res["only_base"]),
          "only cand", len(res["only_cand"]), "paired financial changes", len(res["paired_financial_changes"]),
          "verdict changes", res["verdict_changes"])


if __name__ == "__main__":
    main()
