"""Checks for tools/nakshatra_pada_study.py: event timing, the tara count, class tables and the session sampling."""
import datetime as dt
import importlib.util
import pathlib

import pytest

ROOT = pathlib.Path(__file__).resolve().parent.parent
spec = importlib.util.spec_from_file_location("nps", ROOT / "tools" / "nakshatra_pada_study.py")
nps = importlib.util.module_from_spec(spec)
spec.loader.exec_module(nps)
UTC = dt.timezone.utc


@pytest.fixture(scope="module", autouse=True)
def ephem():
    nps.E.init()


def test_moon_enters_revati_18_dec_2026():
    ev = nps.change_events(nps.swe.MOON, nps.NAK, 1.0, dt.datetime(2026, 12, 18, tzinfo=UTC), dt.datetime(2026, 12, 19, tzinfo=UTC))
    hit = [e for e in ev if nps.NAKS[e["to"]] == "Revati"]
    assert len(hit) == 1 and hit[0]["fwd"]
    assert abs((hit[0]["t"] - dt.datetime(2026, 12, 18, 10, 40, 23, tzinfo=UTC)).total_seconds()) <= 2


def test_pada_changes_four_per_nakshatra():
    a, b = dt.datetime(2026, 12, 1, tzinfo=UTC), dt.datetime(2026, 12, 29, tzinfo=UTC)
    nak = nps.change_events(nps.swe.MOON, nps.NAK, 1.0, a, b)
    pada = nps.change_events(nps.swe.MOON, nps.PADA, 0.5, a, b)
    assert abs(len(pada) - 4 * len(nak)) <= 4
    for e in nak:                       # every nakshatra boundary is also a pada boundary (each bisected to 1 s)
        assert min(abs((e["t"] - p["t"]).total_seconds()) for p in pada) <= 2


def test_retrograde_crossing_goes_backwards():
    ev = nps.change_events(nps.swe.JUPITER, nps.NAK, 24, dt.datetime(2027, 1, 1, tzinfo=UTC), dt.datetime(2027, 1, 31, tzinfo=UTC))
    assert [(nps.NAKS[e["frm"]], nps.NAKS[e["to"]], e["fwd"]) for e in ev] == [("Magha", "Ashlesha", False)]


def test_tara_count():
    assert nps.tara(0, 0) == 1
    assert nps.tara(25, 18) == 8        # Uttara Bhadrapada counted from Mula: Mitra
    assert nps.tara(5, 23) == 1         # wraps through Revati
    assert nps.GOOD.isdisjoint(nps.BAD) and nps.GOOD | nps.BAD | {1} == set(range(1, 10))


def test_nature_classes_cover_27_once():
    seen = sorted(x for v in nps.NATURE.values() for x in v)
    assert seen == list(range(27))


def test_session_samples_are_odd():
    g = nps.grid(dt.datetime(2026, 12, 16, 23, tzinfo=UTC), dt.datetime(2026, 12, 17, 22, tzinfo=UTC))
    inside = [t for t in g if dt.datetime(2026, 12, 16, 23, tzinfo=UTC) <= t < dt.datetime(2026, 12, 17, 22, tzinfo=UTC)]
    assert len(inside) == 69


def test_bh_monotone():
    q = nps.bh([0.01, 0.04, 0.03, 0.5])
    assert q[0] <= q[2] <= q[1] <= q[3] and max(q) <= 1
