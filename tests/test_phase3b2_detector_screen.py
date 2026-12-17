"""Workstream A6 screen: helpers and a one-year independent-root check of engine instants."""
import datetime as dt
import importlib.util
from pathlib import Path

path = Path(__file__).resolve().parents[1] / "tools" / "phase3b2_detector_screen.py"
spec = importlib.util.spec_from_file_location("detscreen", path)
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)

UTC = dt.timezone.utc


def test_falsy_predicate_values_mean_no_state():
    assert m.norm([]) == m.norm(None) == m.norm(False) == m.norm("") == "False"
    assert m.norm("Venus in Ashwini") == "Venus in Ashwini"


def test_one_to_one_matching_reports_extra_and_missed():
    t = dt.datetime(2006, 1, 1, tzinfo=UTC)
    s = dt.timedelta(seconds=1)
    err, extra, missed = m.match([t, t + 1000 * s], [t + 20 * s, t + 5000 * s], tol=120)
    assert err == [-20.0] and extra == [(t + 1000 * s).isoformat()] and missed == [(t + 5000 * s).isoformat()]


def test_engine_instants_match_independent_roots_2006():
    res = m.part_instants(2006, 2007)
    assert res["sankranti (Sun sign)"]["matched"] == 12
    for name, r in res.items():
        assert not r["missed"] and not r["extra"], name
        assert r["max_abs_s"] <= 30.5, name
    assert res["sankranti (Sun sign)"]["max_abs_s"] <= 1.0
