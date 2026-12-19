"""tools/deep_rule_review.py: event timing, duplicate-free pada types, thinning and BH."""
import datetime as dt
import importlib.util
import pathlib

import pytest

ROOT = pathlib.Path(__file__).resolve().parent.parent
spec = importlib.util.spec_from_file_location("drr", ROOT / "tools" / "deep_rule_review.py")
drr = importlib.util.module_from_spec(spec)
spec.loader.exec_module(drr)


@pytest.fixture(scope="module")
def dec2026():
    drr.E.init()
    g0, L = drr.grid(dt.datetime(2026, 12, 10, tzinfo=drr.UTC), dt.datetime(2026, 12, 28, tzinfo=drr.UTC))
    return drr.research_events(g0, L)


def _one(ev, key):
    return [t.astimezone(drr.NY) for t in ev[key]]


def test_event_times_match_the_checked_values(dec2026):
    ev, _ = dec2026
    want = {"Moon enters Revati": dt.datetime(2026, 12, 18, 5, 40, 23),
            "Sun-Jupiter trine exact": dt.datetime(2026, 12, 18, 16, 21, 16),
            "Mercury enters Sagittarius": dt.datetime(2026, 12, 21, 21, 9, 42),
            "Moon-Saturn conjunction exact": dt.datetime(2026, 12, 18, 0, 20, 20)}
    for key, w in want.items():
        got = [t for t in _one(ev, key) if abs((t.replace(tzinfo=None) - w).total_seconds()) <= 3]
        assert len(got) == 1, (key, _one(ev, key))


def test_no_pada_one_duplicates_and_families(dec2026):
    ev, meta = dec2026
    assert not [k for k in ev if k.startswith(("Moon enters pada", "Sun enters pada")) and k.endswith(" 1")]
    assert meta["Sun-Pluto conjunction exact" if "Sun-Pluto conjunction exact" in meta else next(k for k in meta if "Pluto" in k)][0] == "outside"
    assert all(meta[k][0] == "outside" for k in meta if any(m in k for m in ("semi-sextile", "semi-square", "sesquiquadrate", "quincunx")))
    assert all(meta[k][0] == "research" for k in meta if k.startswith("Tithi"))


def test_thin_and_bh():
    assert drr.thin([10, 11, 14, 15, 21, 3]) == [3, 10, 15, 21]
    q = drr.bh([0.01, 0.04, 0.03, 0.5])
    assert q[0] == pytest.approx(0.04) and q[3] == pytest.approx(0.5) and q[1] == q[2] == pytest.approx(0.04 * 4 / 3)
