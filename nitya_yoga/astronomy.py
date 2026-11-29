"""Swiss Ephemeris positions for the Nitya Yoga engine: geocentric apparent Sun and Moon, sidereal Lahiri.

Approach (documented in documentation/METHODOLOGY.md): sidereal longitudes are taken directly from Swiss Ephemeris in
sidereal mode (SEFLG_SIDEREAL with SE_SIDM_LAHIRI). Swiss Ephemeris forms them as apparent tropical longitude (true
equinox of date: light time, aberration, nutation) minus the true Lahiri ayanamsa (mean ayanamsa plus nutation in
longitude), so the ayanamsa is applied exactly once. `positions()` also returns the tropical longitudes and the
ayanamsa so that the identity sidereal = tropical - ayanamsa is checked on every record (`identity_error_arcsec`).

Swiss Ephemeris keeps the sidereal mode as process-global state, which other code in the same process can change;
every call here sets Lahiri first. The compressed JPL-based files (sepl_18, semo_18) are required: if Swiss Ephemeris
falls back to its Moshier theory the call raises instead of returning less accurate positions silently.
"""
from __future__ import annotations

import datetime as dt
import hashlib
import pathlib

import swisseph as swe

from .config import ROOT

UTC = dt.timezone.utc
J2000 = dt.datetime(2000, 1, 1, 12, tzinfo=UTC)
EPHE_PATH = ROOT / "ephe"
FLAGS = swe.FLG_SWIEPH                       # geocentric, apparent (light time, aberration, nutation) by default
EPHE_FILES = ("sepl_18.se1", "semo_18.se1")


class EphemerisError(RuntimeError):
    pass


def jd_from_utc(t: dt.datetime) -> float:
    if t.tzinfo is None:
        raise ValueError("timestamps must be timezone-aware")
    return 2451545.0 + (t.astimezone(UTC) - J2000).total_seconds() / 86400.0


def utc_from_jd(jd: float) -> dt.datetime:
    return J2000 + dt.timedelta(seconds=round((jd - 2451545.0) * 86400.0, 3))


class Ephemeris:
    def __init__(self, ephe_path: pathlib.Path = EPHE_PATH):
        self.path = pathlib.Path(ephe_path)
        missing = [f for f in EPHE_FILES if not (self.path / f).is_file()]
        if missing:
            raise EphemerisError(f"Swiss Ephemeris files missing in {self.path}: {missing} (run tools/fetch_ephe.py)")
        swe.set_ephe_path(str(self.path))
        self._frame()

    @staticmethod
    def _frame():
        swe.set_sid_mode(swe.SIDM_LAHIRI, 0, 0)

    def _calc(self, jd, body, flags):
        pos, ret = swe.calc_ut(jd, body, flags)
        if not ret & swe.FLG_SWIEPH:
            raise EphemerisError("Swiss Ephemeris fell back from its JPL-based files; refusing lower-accuracy positions")
        return pos[0]

    def combined(self, jd: float) -> float:
        """(Sun + Moon) sidereal Lahiri longitude, 0 <= x < 360."""
        self._frame()
        f = FLAGS | swe.FLG_SIDEREAL
        x = (self._calc(jd, swe.SUN, f) + self._calc(jd, swe.MOON, f)) % 360.0
        return 0.0 if x >= 360.0 else x

    def positions(self, jd: float) -> dict:
        self._frame()
        f = FLAGS | swe.FLG_SIDEREAL
        sun_s, moon_s = self._calc(jd, swe.SUN, f), self._calc(jd, swe.MOON, f)
        sun_t, moon_t = self._calc(jd, swe.SUN, FLAGS), self._calc(jd, swe.MOON, FLAGS)
        aya = swe.get_ayanamsa_ex_ut(jd, FLAGS)[1]
        ident = max(abs(((sun_t - aya - sun_s) + 180) % 360 - 180), abs(((moon_t - aya - moon_s) + 180) % 360 - 180)) * 3600
        comb = (sun_s + moon_s) % 360.0
        return dict(jd_ut=jd, sun_tropical=sun_t, moon_tropical=moon_t, ayanamsa=aya, sun_sidereal=sun_s, moon_sidereal=moon_s,
                    combined=0.0 if comb >= 360.0 else comb, identity_error_arcsec=ident)

    def provenance(self) -> dict:
        files = {f: hashlib.sha256((self.path / f).read_bytes()).hexdigest() for f in EPHE_FILES}
        return dict(library="pyswisseph", swisseph_version=swe.version, flags="SEFLG_SWIEPH|SEFLG_SIDEREAL (geocentric, apparent)",
                    sidereal_mode="SE_SIDM_LAHIRI", files=files)
