"""Adversarial primitive boundary tests independent of real ephemeris roots."""
import datetime as dt
from types import SimpleNamespace

import pytest

from finastro.pdfref import engine

UTC = dt.timezone.utc
T = dt.datetime(2027, 1, 1, 0, 0, tzinfo=UTC)


def sky(at, edges):
    bodies = {}
    for b, edge in edges.items():
        bodies[b] = SimpleNamespace(sign_i=int(at >= edge))
    return engine.Snapshot(at, bodies)


@pytest.mark.parametrize("gap", [2, 30, 300, 900])
def test_false_true_false_within_hour(monkeypatch, gap):
    first = T + dt.timedelta(minutes=10)
    second = first + dt.timedelta(seconds=gap)
    monkeypatch.setattr(engine, "snapshot", lambda t: sky(t, {"Sun": first, "Mercury": second}))
    grid = engine.Grid(T, T + dt.timedelta(hours=1))
    def pred(s):
        return s["Sun"].sign_i == 1 and s["Mercury"].sign_i == 0
    rows = engine.spans(grid, pred)
    assert len(rows) == 1
    assert abs((rows[0].start - first).total_seconds()) <= 30
    assert abs((rows[0].end - second).total_seconds()) <= 30
    assert rows[0].start < rows[0].end


def test_true_false_true_gap_within_hour(monkeypatch):
    a, b = T + dt.timedelta(minutes=10), T + dt.timedelta(minutes=20)
    monkeypatch.setattr(engine, "snapshot", lambda t: sky(t, {"Sun": a, "Mercury": b}))
    def pred(s):
        return s["Sun"].sign_i == s["Mercury"].sign_i
    rows = engine.spans(engine.Grid(T, T + dt.timedelta(hours=1)), pred)
    assert len(rows) == 2
    assert rows[0].open_start and rows[-1].open_end
    assert rows[0].end <= a + dt.timedelta(seconds=30)
    assert rows[-1].start >= b


def test_intermediate_attribution_kept(monkeypatch):
    a, b = T + dt.timedelta(minutes=10), T + dt.timedelta(minutes=20)
    monkeypatch.setattr(engine, "snapshot", lambda t: sky(t, {"Sun": a, "Mercury": b}))
    def pred(s):
        return (s["Sun"].sign_i, s["Mercury"].sign_i)
    rows = engine.value_windows(engine.Grid(T, T + dt.timedelta(hours=1)), pred)
    assert [r.value for r in rows] == [(0, 0), (1, 0), (1, 1)]


def test_fractional_grid_end_and_invalid_range(monkeypatch):
    monkeypatch.setattr(engine, "snapshot", lambda t: sky(t, {"Sun": T + dt.timedelta(minutes=11)}))
    grid = engine.Grid(T, T + dt.timedelta(minutes=15, microseconds=1))
    assert grid.times[-1] == grid.end and len(grid.times) == 2
    rows = engine.spans(grid, lambda s: s["Sun"].sign_i == 1)
    assert len(rows) == 1 and rows[0].end == grid.end
    with pytest.raises(ValueError):
        engine.Grid(T + dt.timedelta(seconds=1), T)
