"""Astronomical validation of the yoga transitions.

1. Structural: continuity (each interval ends where the next begins), sequence (+1, 27 -> 1), duplicates, overlaps,
   durations inside the physical range (about 19.4-26.6 h), the transition count against the total advance of the
   combined longitude, and the sidereal = tropical - ayanamsa identity at every interval start.
2. Independent recomputation: Sun and Moon from astropy's built-in ephemeris (IAU SOFA/ERFA Earth ephemeris for the Sun,
   a truncated ELP2000-82 series for the Moon) in the true ecliptic of date, minus a Lahiri ayanamsa rebuilt from its
   definition (23 deg 15' 00.658" true ayanamsa at 1956-03-21 0h, carried by IAU 2006 general precession in longitude,
   plus IAU 2000A nutation from ERFA). No Swiss Ephemeris code is used. Every transition is re-solved by bisection.
3. Published reference: the yoga boundary times printed in the 2026 document (a Lahiri panchanga, IST, to the
   minute), read through the parent project's catalogue parser (read only). Marked unavailable if it cannot be read.
"""
from __future__ import annotations

import datetime as dt
import math
import re
import warnings

import numpy as np

from .yoga_engine import ARC

IST = dt.timezone(dt.timedelta(hours=5, minutes=30))
INDEPENDENT_TOL_S = 60.0
PUBLISHED_TOL_S = 90.0                 # printed to the minute, plus the panchanga's own rounding


def structural(intervals: list[dict], transitions) -> dict:
    fails = []
    for a, b in zip(intervals, intervals[1:]):
        if a["end_utc"] != b["start_utc"]:
            fails.append(dict(check="continuity", at=a["end_utc"], detail=f"gap/overlap to {b['start_utc']}"))
        if b["yoga_number"] != a["yoga_number"] % 27 + 1:
            fails.append(dict(check="sequence", at=b["start_utc"], detail=f"{a['yoga_number']} -> {b['yoga_number']}"))
    starts = [iv["start_utc"] for iv in intervals]
    dup = len(starts) - len(set(starts))
    if dup:
        fails.append(dict(check="duplicates", at="", detail=f"{dup} duplicate starts"))
    for iv in intervals:
        if not (19.0 <= iv["duration_hours"] <= 27.0):
            fails.append(dict(check="duration", at=iv["start_utc"], detail=f"{iv['duration_hours']:.3f} h"))
        if abs(((iv["start_combined_computed"] - iv["start_combined"]) + 180) % 360 - 180) > 1e-4:
            fails.append(dict(check="boundary", at=iv["start_utc"], detail="combined longitude at start is not the boundary"))
        if iv["validation_status"] != "verified":
            fails.append(dict(check="transition", at=iv["start_utc"], detail="before/after check or identity failed"))
    unver = [t for t in transitions if not t.verified]
    for t in unver:
        fails.append(dict(check="transition", at=t.utc.isoformat(), detail=f"{t.from_number} -> {t.to_number}"))
    # expected count from the total advance between the first and last transition
    adv = (transitions[-1].boundary_deg - transitions[0].boundary_deg) % 360 + 360 * round(
        (transitions[-1].jd_ut - transitions[0].jd_ut) * 14.2 / 360 - ((transitions[-1].boundary_deg - transitions[0].boundary_deg) % 360) / 360)
    expected = round(adv / ARC) + 1
    if expected != len(transitions):
        fails.append(dict(check="count", at="", detail=f"{len(transitions)} transitions, {expected} expected from the advance"))
    d = [iv["duration_hours"] for iv in intervals]
    return dict(intervals=len(intervals), transitions=len(transitions), expected_transitions=expected, duplicates=dup,
                min_duration_h=round(min(d), 4), max_duration_h=round(max(d), 4),
                max_bisection_bracket_s=round(max(t.bracket_seconds for t in transitions), 4), failures=fails, ok=not fails)


# ------------------------------------------------------------------ independent implementation (astropy / ERFA)
def _p_a(T):
    """IAU 2006 general precession in longitude, degrees (Capitaine et al. 2003)."""
    return (5028.796195 * T + 1.1054348 * T**2 + 0.00007964 * T**3 - 0.000023857 * T**4 - 0.0000000383 * T**5) / 3600.0


class Independent:
    def __init__(self):
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            from astropy.utils import iers
            iers.conf.auto_download = False
            import erfa
            from astropy.coordinates import GeocentricTrueEcliptic, get_body, solar_system_ephemeris
            from astropy.time import Time
        self.Time, self.get_body, self.GTE, self.sse, self.erfa = Time, get_body, GeocentricTrueEcliptic, solar_system_ephemeris, erfa
        t0 = Time(2435553.5, format="jd", scale="ut1")   # 1956-03-21 0h (UT1 ~ the ephemeris's own epoch to within a minute)
        tt0 = t0.tt
        dpsi0 = math.degrees(erfa.nut06a(tt0.jd1, tt0.jd2)[0])
        self.mean_t0 = 23.250182778 - dpsi0
        self.T0 = (tt0.jd - 2451545.0) / 36525.0

    def positions(self, jd_ut: np.ndarray) -> dict:
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            t = self.Time(jd_ut, format="jd", scale="utc")
            tt = t.tt
            with self.sse.set("builtin"):
                sun = self.get_body("sun", t).transform_to(self.GTE(equinox=t)).lon.deg
                moon = self.get_body("moon", t).transform_to(self.GTE(equinox=t)).lon.deg
            T = (tt.jd - 2451545.0) / 36525.0
            dpsi = np.degrees(self.erfa.nut06a(tt.jd1, tt.jd2)[0])
        aya = self.mean_t0 + _p_a(T) - _p_a(self.T0) + dpsi
        ss, ms = (sun - aya) % 360, (moon - aya) % 360
        return dict(sun_sidereal=ss, moon_sidereal=ms, ayanamsa=aya, combined=(ss + ms) % 360)

    def solve(self, jd_guess: np.ndarray, boundary: np.ndarray, half_window_s: float = 600.0, iters: int = 32):
        lo, hi = jd_guess - half_window_s / 86400, jd_guess + half_window_s / 86400

        def f(j):
            return ((self.positions(j)["combined"] - boundary + 180.0) % 360.0) - 180.0
        flo, fhi = f(lo), f(hi)
        bracketed = (flo < 0) & (fhi > 0)
        for _ in range(iters):
            mid = (lo + hi) / 2
            fm = f(mid)
            up = fm >= 0
            hi = np.where(up, mid, hi)
            lo = np.where(up, lo, mid)
        return (lo + hi) / 2, bracketed


def independent(intervals: list[dict], transitions) -> dict:
    try:
        ind = Independent()
    except Exception as ex:                          # astropy missing or broken: say so, never claim validation
        return dict(available=False, reason=f"astropy/ERFA unavailable: {ex}")
    jd = np.array([t.jd_ut for t in transitions])
    b = np.array([t.boundary_deg for t in transitions])
    root, ok = ind.solve(jd, b)
    dt_s = (root - jd) * 86400
    pos = ind.positions(np.array([iv["start_jd_ut"] for iv in intervals]))
    dsun = (((pos["sun_sidereal"] - np.array([iv["sun_sidereal"] for iv in intervals])) + 180) % 360 - 180) * 3600
    dmoon = (((pos["moon_sidereal"] - np.array([iv["moon_sidereal"] for iv in intervals])) + 180) % 360 - 180) * 3600
    daya = (pos["ayanamsa"] - np.array([iv["ayanamsa"] for iv in intervals])) * 3600
    bad = [dict(utc=transitions[i].utc.isoformat(), delta_s=round(float(dt_s[i]), 2), bracketed=bool(ok[i]))
           for i in range(len(jd)) if (not ok[i]) or abs(dt_s[i]) > INDEPENDENT_TOL_S]
    return dict(available=True, method="astropy builtin ephemeris (ERFA) + Lahiri from definition (IAU 2006 precession, IAU 2000A nutation)",
                transitions_checked=len(jd), verified=int(np.sum(ok & (np.abs(dt_s) <= INDEPENDENT_TOL_S))), tolerance_s=INDEPENDENT_TOL_S,
                max_abs_time_diff_s=round(float(np.max(np.abs(dt_s))), 3), mean_time_diff_s=round(float(np.mean(dt_s)), 3),
                p99_abs_time_diff_s=round(float(np.percentile(np.abs(dt_s), 99)), 3),
                max_abs_sun_diff_arcsec=round(float(np.max(np.abs(dsun))), 3), max_abs_moon_diff_arcsec=round(float(np.max(np.abs(dmoon))), 3),
                max_abs_ayanamsa_diff_arcsec=round(float(np.max(np.abs(daya))), 3), mean_ayanamsa_diff_arcsec=round(float(np.mean(daya)), 3),
                failures=bad, ok=not bad)


# ------------------------------------------------------------------ published reference: the 2026 document
def published(eph) -> dict:
    """Each printed boundary is compared with the transition the engine computes around it (two days either side)."""
    try:
        import sys
        from .config import ROOT
        if str(ROOT) not in sys.path:
            sys.path.insert(0, str(ROOT))
        from finastro.rules.catalogue import B
        rows = []
        for r in B(96).tables[0].rows:
            m = re.search(r"[0-9]{1,2}:[0-9]{2}", r[2])
            rows.append((f"{r[0]} {m.group()}", f"B96 {r[1]} {r[2]}"))
        rows += [(f"{r[3]} {r[4]}", f"B56 {r[0]} ends") for r in B(56).tables[0].rows if r[4] and r[3].endswith("-26")]
    except Exception as ex:
        return dict(available=False, reason=f"2026 document table not readable: {ex}")
    from .yoga_engine import find_transitions
    out = []
    for text, label in rows:
        when = dt.datetime.strptime(text, "%d-%b-%y %H:%M").replace(tzinfo=IST)
        tr = find_transitions(eph, when - dt.timedelta(days=2), when + dt.timedelta(days=2))
        near = min(tr, key=lambda t: abs((t.utc - when).total_seconds()))
        out.append(dict(printed_ist=text, label=label, ours_utc=near.utc.isoformat(), yoga_from=near.from_number, yoga_to=near.to_number,
                        delta_s=round((near.utc - when).total_seconds(), 1)))
    worst = max(abs(o["delta_s"]) for o in out)
    return dict(available=True, source="2026 document (Lahiri panchanga, IST, minute precision): rules B96 and B56", compared=len(out),
                verified=sum(abs(o["delta_s"]) <= PUBLISHED_TOL_S for o in out), tolerance_s=PUBLISHED_TOL_S,
                max_abs_time_diff_s=worst, rows=out, ok=worst <= PUBLISHED_TOL_S)


def report(intervals, transitions, eph, with_independent=True) -> dict:
    s = structural(intervals, transitions)
    ind = independent(intervals, transitions) if with_independent else dict(available=False, reason="skipped")
    pub = published(eph)
    status = "passed" if s["ok"] and ind.get("ok", False) and pub.get("ok", True) else ("failed" if not s["ok"] or ind.get("ok") is False or pub.get("ok") is False else "partial")
    return dict(status=status, structural=s, independent=ind, published=pub,
                summary=dict(transitions_calculated=len(transitions), independently_verified=ind.get("verified", 0),
                             max_timestamp_diff_s=ind.get("max_abs_time_diff_s"),
                             max_longitude_diff_arcsec=max(ind.get("max_abs_sun_diff_arcsec", 0), ind.get("max_abs_moon_diff_arcsec", 0)) if ind.get("available") else None,
                             failed=len(s["failures"]) + len(ind.get("failures", [])) + (0 if pub.get("ok", True) else 1)))
