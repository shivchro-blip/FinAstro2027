"""Phase 3B.2 Workstream A: re-enumerate the Phase 3B competing-transition screen.

Method (docs/Phase3B_Boundary_Audit.md): for every UTC hour compare the
primitive state of all registered bodies (sign, nakshatra, navamsa,
retrograde) plus lunar phase, tithi and yoga at the two hour endpoints. When at
least two primitives change, bisect each changed primitive to the first whole
second, sort the distinct interior edges and probe the midpoint of every pair of
adjacent edges. A probe is *flagged* when a registered window predicate's value
at the midpoint differs from its value at both hour endpoints. For each flagged
probe the rule's actual detector is executed on that hour and the probe is
*omitted* when no detected window covering the midpoint carries the midpoint
value.

Run it against any checkout by putting that checkout first on PYTHONPATH; the
enumeration and the detector both come from that checkout. Read-only.

  PYTHONPATH=<tree> python tools/phase3b2_probe_screen.py --years 2000 2028 --out screen.json
"""
from __future__ import annotations

import argparse
import collections
import datetime as dt
import hashlib
import json
import time
from types import SimpleNamespace

from finastro import ephem
from finastro.pdfref import catalogue
from finastro.pdfref.engine import BODIES, Grid, snapshot

UTC = dt.timezone.utc
HOUR = dt.timedelta(hours=1)
SECOND = dt.timedelta(seconds=1)


def primitives(s):
    out = {}
    for b in BODIES:
        if b in s:
            p = s[b]
            out[(b, "sign")] = p.sign_i
            out[(b, "nak")] = p.nak_i
            out[(b, "nav")] = p.nav_i
            out[(b, "retro")] = p.retro
    out[("panchang", "paksha")] = s.paksha
    out[("panchang", "tithi")] = s.tithi
    out[("panchang", "yoga")] = s.yoga
    return out


def bisect(key, lo, hi, v_lo):
    """First whole second at which primitive `key` no longer equals v_lo."""
    while hi - lo > SECOND:
        mid = lo + (hi - lo) / 2
        mid = mid.replace(microsecond=0)
        if mid <= lo:
            mid = lo + SECOND
        if primitives(snapshot(mid))[key] == v_lo:
            lo = mid
        else:
            hi = mid
    return hi


def norm(v):
    return "False" if v is False or v is None else str(v)


def window_predicates():
    preds = {}
    for r in catalogue.RULES:
        det = getattr(r, "detector", None)
        if det is None or not det.__closure__ or det.__qualname__ != "windows.<locals>.run":
            continue  # window factories only (588 in the Phase 3B registry); entries and bespoke rules excluded
        cl = dict(zip(det.__code__.co_freevars, (c.cell_contents for c in det.__closure__)))
        if callable(cl.get("pred")):
            preds[r.id] = (r, cl["pred"])
    return preds


def screen(y0, y1):
    ephem.init()
    preds = window_predicates()
    t = dt.datetime(y0, 1, 1, tzinfo=UTC)
    stop = dt.datetime(y1, 1, 1, tzinfo=UTC)
    hours = multi = 0
    probes = []
    prev = primitives(snapshot(t))
    while t < stop:
        u = t + HOUR
        cur = primitives(snapshot(u))
        hours += 1
        changed = [k for k in prev if prev[k] != cur.get(k)]
        if len(changed) >= 2:
            multi += 1
            edges = sorted({bisect(k, t, u, prev[k]) for k in changed} - {t, u})
            for a, b in zip(edges, edges[1:]):
                probes.append((t, a, b))
        prev = cur
        t = u
        if hours % 8760 == 0:
            snapshot.cache_clear()
    flagged = []
    for t, a, b in probes:
        mid = a + (b - a) / 2
        s0, sm, s1 = snapshot(t), snapshot(mid), snapshot(t + HOUR)
        for rid, (rule, pred) in preds.items():
            vm = norm(pred(sm))
            if vm != norm(pred(s0)) and vm != norm(pred(s1)):
                flagged.append((rid, t, a, b, mid, vm))
    omitted, by_rule = [], collections.Counter()
    for rid, t, a, b, mid, vm in flagged:
        rule = preds[rid][0]
        hits = rule.detector(SimpleNamespace(grid=Grid(t, t + HOUR)))
        seen = [norm(h.facts.get("value", True)) for h in hits
                if h.start <= mid and (h.end is None or mid < h.end)]
        ok = bool(seen) == (vm != "False") and (vm == "False" or vm in seen or vm == "True")
        if not ok:
            omitted.append(dict(id=rid, hour_utc=t.isoformat(), from_utc=a.isoformat(),
                                until_utc=b.isoformat(), midpoint_value=vm, detected=seen))
            by_rule[rid] += 1
    return dict(hours=hours, multi_change_hours=multi, probes=len(probes),
                window_predicates=len(preds), flagged=len(flagged),
                flagged_rules=len({f[0] for f in flagged}),
                omitted=len(omitted), omitted_rules=len(by_rule),
                omitted_by_rule=dict(by_rule.most_common()),
                flagged_sha256=hashlib.sha256(json.dumps(
                    [[f[0], f[1].isoformat(), f[4].isoformat(), f[5]] for f in flagged]).encode()).hexdigest(),
                flagged_rows=[dict(id=f[0], hour_utc=f[1].isoformat(), from_utc=f[2].isoformat(),
                                   until_utc=f[3].isoformat(), midpoint_value=f[5]) for f in flagged],
                omitted_rows=omitted)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--years", nargs=2, type=int, default=[2000, 2028])
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    t0 = time.time()
    res = screen(*a.years)
    res.update(years=a.years, seconds=round(time.time() - t0, 1))
    json.dump(res, open(a.out, "w"), indent=1)
    print({k: v for k, v in res.items() if not k.endswith("_rows") and k != "omitted_by_rule"})


if __name__ == "__main__":
    main()
