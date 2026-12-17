"""Phase 3B.2 Workstream A6: screen the detectors outside the 588 window factories.

Read-only. Three parts, each run against whichever tree is first on PYTHONPATH:

* ``reversal``: the hourly hidden-reversal probe screen of
  ``phase3b2_probe_screen.py`` applied to the 20 ``entries`` factories and the
  25 Sarvatobhadra vedha rules (window rules whose predicate is built per
  context, so the window screen's closure filter could not see them). The vedha
  predicate is captured by intercepting ``catalogue.windows`` for one call.
* ``instants``: every engine instant used by the station (6), conjunction (5),
  overtaking (2) and Sankranti (6) rules, 2000-2027, compared one-to-one with
  independent Swiss Ephemeris roots (bisection to 1e-9 day on the of-date
  (tropical) speed, as the engine's retrograde flag defines stations,
  wrapped longitude difference and the Sun's sidereal longitude; sidereal
  Lahiri, pinned files, returned flags checked).
* ``eclipses``: eclipse maxima in the astronomy layers against
  ``swe.lun_eclipse_when`` / ``swe.sol_eclipse_when_glob``.

  PYTHONPATH=<tree> python tools/phase3b2_detector_screen.py --part instants --out out.json
"""
from __future__ import annotations

import argparse
import collections
import datetime as dt
import json
import sys
import time
from pathlib import Path

ROOT = Path.cwd()
sys.path.insert(0, str(Path(__file__).resolve().parent))

import swisseph as swe  # noqa: E402

from finastro import ephem  # noqa: E402
from finastro.pdfref import catalogue  # noqa: E402
from finastro.pdfref import engine as EN  # noqa: E402
from finastro.pdfref.detect import Ctx  # noqa: E402
from finastro.pdfref.engine import Grid, snapshot  # noqa: E402
from finastro.sky import Sky  # noqa: E402

UTC = dt.timezone.utc
HOUR = dt.timedelta(hours=1)
SWE_ID = {"Sun": swe.SUN, "Moon": swe.MOON, "Mercury": swe.MERCURY, "Venus": swe.VENUS, "Mars": swe.MARS,
          "Jupiter": swe.JUPITER, "Saturn": swe.SATURN, "Uranus": swe.URANUS, "Neptune": swe.NEPTUNE,
          "Pluto": swe.PLUTO}
FLAGS = swe.FLG_SWIEPH | swe.FLG_SIDEREAL | swe.FLG_SPEED
STATIONS = ("Jupiter", "Mercury", "Saturn", "Pluto")
CONJ = (("Sun", "Mercury"), ("Sun", "Neptune"), ("Mercury", "Venus"), ("Venus", "Neptune"),
        ("Mercury", "Neptune"), ("Mars", "Jupiter"))


def jd(t):
    return swe.julday(t.year, t.month, t.day, t.hour + t.minute / 60 + (t.second + t.microsecond / 1e6) / 3600)


def from_jd(x):
    return dt.datetime(2000, 1, 1, 12, tzinfo=UTC) + dt.timedelta(days=x - 2451545.0)


def calc(x, body, flags=FLAGS):
    v, f = swe.calc_ut(x, SWE_ID[body], flags)
    if not f & swe.FLG_SWIEPH:
        raise RuntimeError(f"Swiss fallback at {x} for {body}")
    return v


def bisect_root(fn, lo, hi, tol=1e-9):
    """Sign-change root by plain bisection (no third-party solver needed in CI)."""
    flo = fn(lo)
    while hi - lo > tol:
        mid = (lo + hi) / 2
        fm = fn(mid)
        if (fm < 0) == (flo < 0):
            lo, flo = mid, fm
        else:
            hi = mid
    return (lo + hi) / 2


def roots(fn, a, b, step, jump=90):
    out, x0, f0 = [], a, fn(a)
    x = a + step
    while x <= b + 1e-9:
        f1 = fn(x)
        if (f0 < 0) != (f1 < 0) and abs(f0 - f1) < jump:
            out.append(bisect_root(fn, x0, x))
        x0, f0 = x, f1
        x += step
    return out


def match(eng, ind, tol=120.0):
    """One-to-one nearest matching within tol seconds; returns errors (engine - independent)."""
    ind = sorted(ind)
    used, err, extra = set(), [], []
    for t in sorted(eng):
        best = min((i for i in range(len(ind)) if i not in used), key=lambda i: abs((t - ind[i]).total_seconds()),
                   default=None)
        if best is not None and abs((t - ind[best]).total_seconds()) <= tol:
            used.add(best)
            err.append((t - ind[best]).total_seconds())
        else:
            extra.append(t.isoformat())
    missed = [ind[i].isoformat() for i in range(len(ind)) if i not in used]
    return err, extra, missed


def summarize(err, extra, missed, n_eng, n_ind):
    a = sorted(abs(e) for e in err)
    return dict(engine=n_eng, independent=n_ind, matched=len(err), extra=extra, missed=missed,
                max_abs_s=round(a[-1], 3) if a else None, median_abs_s=round(a[len(a) // 2], 3) if a else None,
                within_1s=sum(x <= 1 for x in a), within_30s=sum(x <= 30.5 for x in a),
                mean_signed_s=round(sum(err) / len(err), 3) if err else None)


def part_instants(y0, y1):
    ephem.init()
    swe.set_sid_mode(swe.SIDM_LAHIRI)
    res = {}
    acc = collections.defaultdict(lambda: dict(eng=[], ind=[]))
    for y in range(y0, y1):
        g = Grid(dt.datetime(y, 1, 1, tzinfo=UTC), dt.datetime(y + 1, 1, 1, tzinfo=UTC))
        a, b = jd(g.start), jd(g.end)
        for body in STATIONS:
            eng = [t for t, _, _ in EN.crossings(g, lambda s, body=body: s[body].retro)]
            ind = [from_jd(x) for x in roots(lambda x, body=body: calc(x, body, swe.FLG_SWIEPH | swe.FLG_SPEED)[3], a, b, 0.5)]
            acc[f"station {body}"]["eng"] += eng
            acc[f"station {body}"]["ind"] += ind
        for p, q in CONJ:
            eng = [t for t, _ in EN.conjunction_instants(g, p, q)]
            ind = [from_jd(x) for x in roots(lambda x, p=p, q=q: (calc(x, p)[0] - calc(x, q)[0] + 180) % 360 - 180,
                                             a, b, 0.25)]
            acc[f"conjunction {p}-{q}"]["eng"] += eng
            acc[f"conjunction {p}-{q}"]["ind"] += ind
        eng = [t for t, _, _ in EN.crossings(g, lambda s: s["Sun"].sign)]
        ind = [from_jd(x) for x in roots(lambda x: (calc(x, "Sun")[0] + 15) % 30 - 15, a, b, 1.0, jump=15)]
        acc["sankranti (Sun sign)"]["eng"] += eng
        acc["sankranti (Sun sign)"]["ind"] += ind
        EN.snapshot.cache_clear()
    for k, v in acc.items():
        err, extra, missed = match(v["eng"], v["ind"])
        res[k] = summarize(err, extra, missed, len(v["eng"]), len(v["ind"]))
    return res


def part_bespoke(y0, y1):
    """Engine primitives behind the window-engine bespoke rules vs independent roots.

    Panchak (Moon from 293 1/3 deg sidereal), Stambhi Mars (Mars sign), equinoxes
    (tropical Sun 0/180), lunations (elongation 0/180) and the Sun's Leo ingress
    (covered by the Sankranti check). Mars stations are also measured against the
    nearest sign boundary: a hidden double crossing needs a station on a cusp.
    """
    from finastro.pdfref.catalogue import PANCHAK_START
    ephem.init()
    swe.set_sid_mode(swe.SIDM_LAHIRI)
    acc = collections.defaultdict(lambda: dict(eng=[], ind=[]))
    station_cusp = []
    for y in range(y0, y1):
        g = Grid(dt.datetime(y, 1, 1, tzinfo=UTC), dt.datetime(y + 1, 1, 1, tzinfo=UTC))
        a, b = jd(g.start), jd(g.end)
        cases = {
            "panchak (Moon 293 1/3 deg and 0 deg)": (
                lambda s: s["Moon"].lon >= PANCHAK_START,
                [lambda x: (calc(x, "Moon")[0] - PANCHAK_START + 180) % 360 - 180,
                 lambda x: (calc(x, "Moon")[0] + 180) % 360 - 180], 0.1),
            "stambhi Mars (Mars sign)": (
                lambda s: s["Mars"].sign, [lambda x: (calc(x, "Mars")[0] + 15) % 30 - 15], 1.0),
            "equinox (tropical Sun 0/180)": (
                lambda s: int(ephem.position(s.t, "Sun", sidereal=False).lon // 180),
                [lambda x: (calc(x, "Sun", swe.FLG_SWIEPH)[0] + 90) % 180 - 90], 1.0),
            "lunation (elongation 0/180)": (
                lambda s: int(((s["Moon"].lon - s["Sun"].lon) % 360) // 180),
                [lambda x: ((calc(x, "Moon")[0] - calc(x, "Sun")[0]) + 90) % 180 - 90], 0.25),
        }
        for name, (fn, fs, step) in cases.items():
            acc[name]["eng"] += [t for t, _, _ in EN.crossings(g, fn)]
            for f in fs:
                acc[name]["ind"] += [from_jd(x) for x in roots(f, a, b, step, jump=15)]
        for x in roots(lambda x: calc(x, "Mars", swe.FLG_SWIEPH | swe.FLG_SPEED)[3], a, b, 0.5):
            lon = calc(x, "Mars")[0]
            station_cusp.append(dict(utc=from_jd(x).isoformat(), deg_from_cusp=round(min(lon % 30, 30 - lon % 30), 4)))
        EN.snapshot.cache_clear()
    res = {}
    for k, v in acc.items():
        err, extra, missed = match(v["eng"], v["ind"])
        res[k] = summarize(err, extra, missed, len(v["eng"]), len(v["ind"]))
    res["Mars stations nearest sign cusp"] = dict(stations=len(station_cusp),
                                                  min_deg=min((r["deg_from_cusp"] for r in station_cusp), default=None),
                                                  rows=station_cusp)
    return res


def _capture_vedha(rule, ctx):
    got = {}
    real = catalogue.windows

    def fake(pred, *a, **k):
        got["pred"] = pred
        return lambda ctx: []
    catalogue.windows = fake
    try:
        rule.detector(ctx)
    finally:
        catalogue.windows = real
    return got.get("pred")


def norm(v):
    """Falsy predicate values (False, None, empty list, empty string) all mean 'no state'."""
    return "False" if not v else str(v)


def part_reversal(y0, y1):
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import phase3b2_probe_screen as S
    ephem.init()
    ent, ved = {}, []
    for r in catalogue.RULES:
        det = getattr(r, "detector", None)
        if det is None:
            continue
        if det.__qualname__ == "entries.<locals>.run":
            cl = dict(zip(det.__code__.co_freevars, (c.cell_contents for c in det.__closure__)))
            ent[r.id] = (r, cl["pred"])
        elif det.__qualname__ in ("vedha_rule.<locals>.run", "nak_vedha_rule.<locals>.run",
                                  "_graha_vedha_table.<locals>.run"):
            ved.append(r)
    skies = {}
    probes = []
    t = dt.datetime(y0, 1, 1, tzinfo=UTC)
    stop = dt.datetime(y1, 1, 1, tzinfo=UTC)
    prev = S.primitives(snapshot(t))
    while t < stop:
        u = t + HOUR
        cur = S.primitives(snapshot(u))
        changed = [k for k in prev if prev[k] != cur.get(k)]
        if len(changed) >= 2:
            edges = sorted({S.bisect(k, t, u, prev[k]) for k in changed} - {t, u})
            probes += [(t, a, b) for a, b in zip(edges, edges[1:])]
        prev, t = cur, u
        if t.hour == 0 and t.day == 1 and t.month == 1:
            snapshot.cache_clear()
    flagged, omitted = [], []
    vpred = {}
    for t, a, b in probes:
        y = t.year
        if y not in skies:
            skies[y] = Sky.load(ROOT / "build" / f"astronomy_{y}.json")
        ctx = Ctx(Grid(t, t + HOUR), skies[y], y)
        mid = a + (b - a) / 2
        s0, sm, s1 = snapshot(t), snapshot(mid), snapshot(t + HOUR)
        preds = [(rid, r, p, "entry") for rid, (r, p) in ent.items()]
        for r in ved:
            key = (r.id, y)
            if key not in vpred:
                vpred[key] = _capture_vedha(r, ctx)
            preds.append((r.id, r, vpred[key], "window"))
        for rid, r, p, kind in preds:
            vm, v0, v1 = (norm(p(x)) for x in (sm, s0, s1))
            if vm == v0 or vm == v1:
                continue
            flagged.append((rid, t.isoformat(), a.isoformat(), b.isoformat(), vm, kind))
            hits = r.detector(ctx)
            if kind == "window":
                seen = [norm(h.facts.get("value", True)) for h in hits
                        if h.start <= mid and (h.end is None or mid < h.end)]
                ok = bool(seen) == (vm != "False")
            else:
                # truthy in the middle: an entry must start in (t, mid]; falsy: a re-entry in (mid, t+1h)
                ok = any(t < h.start <= mid for h in hits) if vm != "False" else any(mid < h.start < t + HOUR for h in hits)
            if not ok:
                omitted.append(dict(id=rid, kind=kind, hour_utc=t.isoformat(), from_utc=a.isoformat(),
                                    until_utc=b.isoformat(), midpoint_value=vm))
    return dict(probes=len(probes), entry_rules=len(ent), vedha_rules=len(ved), flagged=len(flagged),
                flagged_by_kind=dict(collections.Counter(f[5] for f in flagged)),
                flagged_rules=len({f[0] for f in flagged}), omitted=len(omitted),
                omitted_by_rule=dict(collections.Counter(o["id"] for o in omitted)), omitted_rows=omitted)


def part_eclipses(y0, y1):
    ephem.init()
    eng = collections.defaultdict(list)
    for y in range(y0, y1):
        sky = Sky.load(ROOT / "build" / f"astronomy_{y}.json")
        for r in sky.class_records("eclipse"):
            fam = r["rule_family"]
            mx = (r["time"].get("contacts_global") or {}).get("max") or {}
            t = dt.datetime.fromisoformat((mx.get("utc") or r["time"]["t_start_utc"]).replace("Z", "+00:00"))
            eng["lunar" if "lunar" in fam else "solar"].append(t)
    ind = collections.defaultdict(list)
    x = jd(dt.datetime(y0, 1, 1, tzinfo=UTC))
    end = jd(dt.datetime(y1, 1, 1, tzinfo=UTC))
    while True:
        r, tret = swe.lun_eclipse_when(x, swe.FLG_SWIEPH, 0)
        if tret[0] >= end:
            break
        ind["lunar"].append(from_jd(tret[0]))
        x = tret[0] + 20
    x = jd(dt.datetime(y0, 1, 1, tzinfo=UTC))
    while True:
        r, tret = swe.sol_eclipse_when_glob(x, swe.FLG_SWIEPH, 0)
        if tret[0] >= end:
            break
        ind["solar"].append(from_jd(tret[0]))
        x = tret[0] + 20
    res = {}
    for k in ("lunar", "solar"):
        e = sorted(set(eng[k]))
        err, extra, missed = match(e, ind[k], tol=3600)
        res[k] = summarize(err, extra, missed, len(e), len(ind[k]))
    return res


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--part", choices=("instants", "reversal", "eclipses", "bespoke"), required=True)
    ap.add_argument("--years", nargs=2, type=int, default=[2000, 2028])
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    t0 = time.time()
    res = dict(part=a.part, years=a.years, engine=EN.__file__)
    res["result"] = {"instants": part_instants, "reversal": part_reversal, "eclipses": part_eclipses,
                     "bespoke": part_bespoke}[a.part](*a.years)
    res["seconds"] = round(time.time() - t0, 1)
    Path(a.out).write_text(json.dumps(res, indent=1, default=str))
    print(json.dumps({k: v for k, v in res.items() if k != "result"}))


if __name__ == "__main__":
    main()
