"""Nitya Yoga astronomy: Lahiri frame, yoga numbering, exact transitions, rollover, DST/leap/month/year edges, validation."""
import datetime as dt
import sqlite3
from zoneinfo import ZoneInfo

import pytest

from nitya_yoga import astronomy, config as C, database as DB, validation as V, yoga_engine as Y
from nitya_yoga.astronomy import jd_from_utc

NY = ZoneInfo("America/New_York")
UTC = dt.timezone.utc


@pytest.fixture(scope="module")
def eph():
    return astronomy.Ephemeris()


@pytest.fixture(scope="module")
def cfg():
    return C.load("research_v1")


@pytest.fixture(scope="module")
def period(eph, cfg):
    ivs, tr = Y.intervals_for_period(eph, dt.date(2015, 1, 1), dt.date(2026, 11, 28), cfg["_classification"], cfg["config_version"], "test")
    return ivs, tr


def test_lahiri_applied_once(eph):
    for t in (dt.datetime(2000, 1, 1, 12, tzinfo=UTC), dt.datetime(2026, 3, 8, 7, tzinfo=UTC)):
        p = eph.positions(jd_from_utc(t))
        assert p["identity_error_arcsec"] < 1e-3                 # sidereal = tropical - ayanamsa exactly once
    a = eph.positions(2451545.0)["ayanamsa"]
    assert 23.85 < a < 23.87                                     # Lahiri at J2000 (about 23 deg 51')


def test_yoga_number_boundaries_and_rollover():
    arc = 360 / 27
    assert Y.yoga_number(0.0) == 1 and Y.yoga_number(360.0) == 1 and Y.yoga_number(720.5) == 1
    assert Y.yoga_number(arc - 1e-9) == 1 and Y.yoga_number(arc) == 2
    assert Y.yoga_number(359.9999999) == 27 and Y.yoga_number(-1e-7) == 27
    for k in range(27):
        assert Y.yoga_number(k * arc + arc / 2) == k + 1


def test_all_27_names_and_frozen_classification(cfg):
    cl = cfg["_classification"]["yogas"]
    assert [cl[n]["name"] for n in range(1, 28)] == list(C.YOGA_SEQUENCE)
    assert {cl[n]["name"] for n in cl if cl[n]["classification"] == "BULLISH"} == {"Priti", "Saubhagya", "Shiva"}
    assert {cl[n]["name"] for n in cl if cl[n]["classification"] == "BEARISH"} == {"Shukla", "Siddhi", "Dhriti", "Atiganda", "Vyaghata"}
    assert sum(1 for n in cl if cl[n]["classification"] == "NEUTRAL") == 19
    assert {n for n in cl if cl[n]["classification"] != "NEUTRAL"} == {2, 4, 6, 8, 13, 16, 20, 24}


def test_transitions_exact_and_verified(eph):
    tr = Y.find_transitions(eph, dt.datetime(2024, 1, 1, tzinfo=UTC), dt.datetime(2024, 2, 1, tzinfo=UTC))
    assert len(tr) >= 30
    for t in tr:
        assert t.verified and t.bracket_seconds < 0.01
        b = eph.combined(t.jd_ut - 0.5 / 86400)
        a = eph.combined(t.jd_ut + 0.5 / 86400)
        assert Y.yoga_number(b) == t.from_number and Y.yoga_number(a) == t.to_number
        assert abs(((eph.combined(t.jd_ut) - t.boundary_deg) + 180) % 360 - 180) < 1e-4


def test_rollover_27_to_1(period):
    _, tr = period
    roll = [t for t in tr if t.from_number == 27]
    assert roll and all(t.to_number == 1 and t.boundary_deg == 0.0 for t in roll)


def test_period_continuity_and_counts(period):
    ivs, tr = period
    s = V.structural(ivs, tr)
    assert s["ok"], s["failures"][:5]
    assert s["expected_transitions"] == len(tr) and 19.0 < s["min_duration_h"] and s["max_duration_h"] < 27.0


def test_multiple_transitions_in_one_new_york_day(period):
    ivs, _ = period
    by = {}
    for iv in ivs:
        by.setdefault(iv["start_ny"][:10], []).append(iv)
    days = [d for d, v in by.items() if len(v) >= 2]
    assert days                                                   # a <24 h yoga can begin and end inside one civil day
    v = by[days[0]]
    assert v[0]["end_utc"] == v[1]["start_utc"]


@pytest.mark.parametrize("day", ["2016-02-29", "2024-02-29", "2026-03-08", "2026-11-01", "2025-12-31", "2026-01-01", "2026-01-31"])
def test_edge_days_covered_continuously(period, day):
    ivs, _ = period
    lo = dt.datetime.combine(dt.date.fromisoformat(day), dt.time(0), NY).astimezone(UTC).isoformat()
    hi = dt.datetime.combine(dt.date.fromisoformat(day) + dt.timedelta(days=1), dt.time(0), NY).astimezone(UTC).isoformat()
    cover = [iv for iv in ivs if iv["end_utc"] > lo and iv["start_utc"] < hi]
    assert cover and cover[0]["start_utc"] <= lo and cover[-1]["end_utc"] >= hi
    for a, b in zip(cover, cover[1:]):
        assert a["end_utc"] == b["start_utc"]


def test_new_york_offsets_follow_dst(period):
    ivs, _ = period
    before = [iv for iv in ivs if "2026-03-01" <= iv["start_ny"][:10] <= "2026-03-07"]
    after = [iv for iv in ivs if "2026-03-09" <= iv["start_ny"][:10] <= "2026-03-15"]
    assert all(iv["start_ny"].endswith("-05:00") for iv in before) and all(iv["start_ny"].endswith("-04:00") for iv in after)


def test_independent_recomputation_sample(eph):
    pytest.importorskip("astropy")
    ivs, tr = Y.intervals_for_period(eph, dt.date(2019, 6, 1), dt.date(2019, 6, 20), C.load("research_v1")["_classification"], "x", "test")
    r = V.independent(ivs, tr)
    assert r["available"] and r["ok"] and r["max_abs_time_diff_s"] < 60 and r["max_abs_ayanamsa_diff_arcsec"] < 1


def test_published_reference(eph):
    r = V.published(eph)
    if not r["available"]:
        pytest.skip(r["reason"])
    assert r["compared"] >= 13 and r["ok"] and r["max_abs_time_diff_s"] <= 90


def test_config_validation_and_versioning(tmp_path, cfg):
    bad = dict(C.yaml.safe_load((C.CONFIG_DIR / "research_v1.yaml").read_text()))
    bad["astrology"] = dict(bad["astrology"], zodiac="tropical")
    with pytest.raises(C.ConfigError):
        C.validate(bad)
    bad = dict(C.yaml.safe_load((C.CONFIG_DIR / "research_v1.yaml").read_text()))
    bad["splits"] = {"train": ["2015-01-01", "2022-12-31"], "validation": ["2021-01-01", "2023-12-31"], "test": ["2024-01-01", "2026-11-28"]}
    with pytest.raises(C.ConfigError):
        C.validate(bad)
    conn = DB.connect(tmp_path / "c.sqlite")
    DB.migrate(conn)
    pid = DB.ensure_project(conn)
    DB.register_configuration(conn, cfg, pid)
    changed = dict(cfg, hash="0" * 64)
    with pytest.raises(ValueError):
        DB.register_configuration(conn, changed, pid)           # an edited version is refused


def test_ephemeris_requires_jpl_files(tmp_path):
    with pytest.raises(astronomy.EphemerisError):
        astronomy.Ephemeris(tmp_path)
    astronomy.Ephemeris()                                        # restore the global ephemeris path


def test_intervals_table_constraints(tmp_path):
    conn = DB.connect(tmp_path / "k.sqlite")
    DB.migrate(conn)
    with pytest.raises(sqlite3.IntegrityError):
        conn.execute("INSERT INTO yoga_intervals VALUES ('c','i','2026-01-01',28,'X','BULLISH','b','a','','',0,0,0,0,0,0,0,'','','','','')")
