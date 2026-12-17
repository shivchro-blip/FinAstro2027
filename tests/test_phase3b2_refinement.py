import datetime as dt
import pytest
from finastro.pdfref import engine

@pytest.mark.parametrize("offset", [0, 100000, 900000])
@pytest.mark.parametrize("width", [1.1, 1.5, 2.1, 30.1])
def test_fractional_bracket(monkeypatch, offset, width):
    lo = dt.datetime(2027, 1, 1, tzinfo=dt.timezone.utc).replace(microsecond=offset)
    hi = lo + dt.timedelta(seconds=width)
    root = lo + (hi-lo)/2
    monkeypatch.setattr(engine, "snapshot", lambda t: t)
    edge = engine._refine(lambda t: t >= root, lo, hi, False, dt.timedelta(seconds=1))
    assert root <= edge <= hi
    assert edge-root <= dt.timedelta(seconds=1)

def test_invalid_resolution():
    t = dt.datetime(2027, 1, 1, tzinfo=dt.timezone.utc)
    with pytest.raises(ValueError):
        engine._refine(lambda s: False, t, t, False, dt.timedelta(0))


@pytest.mark.parametrize("before", [False, True])
@pytest.mark.parametrize("micros", [1, 100, 10000])
def test_subsecond_window_precision(monkeypatch, before, micros):
    lo = dt.datetime(2027, 1, 1, tzinfo=dt.timezone.utc)
    root = lo + dt.timedelta(seconds=12, microseconds=345678)
    monkeypatch.setattr(engine, "snapshot", lambda t: t)
    def pred(t):
        return before if t < root else not before
    pred.boundary_resolution = dt.timedelta(microseconds=micros)
    # Isolate final refinement from primitive discovery.
    monkeypatch.setattr(engine.Grid, "competing_edges", lambda self: [()])
    rows = engine.value_windows(engine.Grid(lo, lo + dt.timedelta(minutes=1)), pred)
    assert len(rows) == 2
    assert root <= rows[0].end <= root + pred.boundary_resolution
    assert rows[0].end == rows[1].start

def test_reversed_bracket():
    t = dt.datetime(2027, 1, 1, tzinfo=dt.timezone.utc)
    with pytest.raises(ValueError):
        engine._refine(lambda s: False, t, t-dt.timedelta(seconds=1), False)
