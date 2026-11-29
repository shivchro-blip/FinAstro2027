"""Nitya Yoga numbers, exact transitions and intervals.

Yoga number = floor(Y / 13 deg 20') + 1 with Y = (Sun + Moon) sidereal mod 360, always 1..27.

Transitions: the combined longitude is sampled every 2 hours and unwrapped (it rises 12.8-15.4 deg a day, so it never
falls and a 2-hour step crosses at most one 13 deg 20' boundary; the shortest yoga lasts about 19.5 hours). Each crossing
of a boundary k * 13 deg 20' (in unwrapped degrees, so the 360/0 rollover needs no special case) is bracketed and solved
by bisection on f(t) = U(t) - boundary until the bracket is under 0.01 second. Every transition is then checked: the
yoga one second before differs from the yoga one second after, and the number advances by exactly one (27 -> 1).
"""
from __future__ import annotations

import dataclasses
import datetime as dt
import hashlib
from zoneinfo import ZoneInfo

from .astronomy import Ephemeris, jd_from_utc, utc_from_jd

ARC = 360.0 / 27.0
NY = ZoneInfo("America/New_York")
STEP_DAYS = 2.0 / 24.0
TOL_DAYS = 0.01 / 86400.0
ONE_SEC = 1.0 / 86400.0


def yoga_number(combined_longitude: float) -> int:
    x = combined_longitude % 360.0
    if x >= 360.0:                                     # float rounding of a value just below 360 after modulo
        x = 0.0
    n = int(x // ARC) + 1
    return min(max(n, 1), 27)


@dataclasses.dataclass(frozen=True)
class Transition:
    jd_ut: float
    utc: dt.datetime
    from_number: int
    to_number: int
    boundary_deg: float            # the crossed boundary, 0 <= b < 360
    bracket_seconds: float         # final bisection bracket width
    verified: bool                 # yoga 1 s before != 1 s after and advanced by one


def find_transitions(eph: Ephemeris, start: dt.datetime, end: dt.datetime) -> list[Transition]:
    """Every yoga transition in [start, end)."""
    j0, j1 = jd_from_utc(start), jd_from_utc(end)
    out = []
    t_prev, s_prev = j0, eph.combined(j0)
    u_prev = s_prev                                   # unwrapped combined longitude
    while t_prev < j1:
        t = min(t_prev + STEP_DAYS, j1)
        s = eph.combined(t)
        u = u_prev + ((s - s_prev) % 360.0)
        k_prev, k = int(u_prev // ARC), int(u // ARC)
        if k - k_prev > 1:
            raise RuntimeError(f"more than one boundary in one step at JD {t}: step too long")
        if k != k_prev:
            b = k * ARC                               # unwrapped boundary
            lo, hi = t_prev, t
            while hi - lo > TOL_DAYS:
                mid = (lo + hi) / 2
                um = u_prev + ((eph.combined(mid) - s_prev) % 360.0)
                if um >= b:
                    hi = mid
                else:
                    lo = mid
            n_before, n_after = yoga_number(eph.combined(hi - ONE_SEC)), yoga_number(eph.combined(hi + ONE_SEC))
            ok = n_before != n_after and n_after == n_before % 27 + 1
            out.append(Transition(hi, utc_from_jd(hi), n_before, n_after, b % 360.0, (hi - lo) * 86400.0, ok))
        t_prev, s_prev, u_prev = t, s, u
    return out


def calc_id(config_version: str, start_utc: dt.datetime) -> str:
    return hashlib.sha256(f"{config_version}|{start_utc.isoformat()}".encode()).hexdigest()[:20]


def build_intervals(eph: Ephemeris, transitions: list[Transition], classification: dict, config_version: str,
                    software_version: str) -> list[dict]:
    """Complete intervals between consecutive transitions, with positions at each start."""
    prov = eph.provenance()
    out = []
    for a, b in zip(transitions, transitions[1:]):
        p = eph.positions(a.jd_ut)
        y = classification["yogas"][a.to_number]
        status = "verified" if (a.verified and b.verified and b.from_number == a.to_number and p["identity_error_arcsec"] < 0.01) else "failed"
        out.append(dict(
            calc_id=calc_id(config_version, a.utc), date_ny=a.utc.astimezone(NY).date().isoformat(), yoga_number=a.to_number, yoga_name=y["name"],
            classification=y["classification"], direction=y["direction"], start_utc=a.utc.isoformat(), end_utc=b.utc.isoformat(),
            start_ny=a.utc.astimezone(NY).isoformat(), end_ny=b.utc.astimezone(NY).isoformat(),
            start_jd_ut=a.jd_ut, end_jd_ut=b.jd_ut, duration_hours=(b.jd_ut - a.jd_ut) * 24.0,
            start_combined=a.boundary_deg, end_combined=b.boundary_deg, start_combined_computed=p["combined"],
            sun_sidereal=p["sun_sidereal"], moon_sidereal=p["moon_sidereal"], ayanamsa=p["ayanamsa"],
            sun_tropical=p["sun_tropical"], moon_tropical=p["moon_tropical"],
            ephemeris_version=f"swisseph {prov['swisseph_version']}", software_version=software_version,
            config_version=config_version, classification_version=classification["version"], validation_status=status))
    return out


def intervals_for_period(eph: Ephemeris, start: dt.date, end: dt.date, classification: dict, config_version: str, software_version: str):
    """Complete intervals overlapping [start 00:00 NY, end 24:00 NY], searched with 3 days of margin either side."""
    a = dt.datetime.combine(start, dt.time(0), NY) - dt.timedelta(days=3)
    b = dt.datetime.combine(end + dt.timedelta(days=1), dt.time(0), NY) + dt.timedelta(days=3)
    tr = find_transitions(eph, a, b)
    ivs = build_intervals(eph, tr, classification, config_version, software_version)
    lo = dt.datetime.combine(start, dt.time(0), NY).astimezone(dt.timezone.utc).isoformat()
    hi = dt.datetime.combine(end + dt.timedelta(days=1), dt.time(0), NY).astimezone(dt.timezone.utc).isoformat()
    keep = [iv for iv in ivs if iv["end_utc"] > lo and iv["start_utc"] < hi]
    return keep, tr
