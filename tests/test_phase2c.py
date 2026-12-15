"""Independent review cases for forecast and index conventions."""
import datetime as dt
from pathlib import Path
import sys

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import backtest_market as bm
import combined_probability as model
import test_signal_table as signals


def test_frozen_definition_is_price_and_publication_independent():
    a = dt.date(2011, 1, 4)
    b = dt.date(2027, 1, 4)
    inputs = dict(f={"lead"}, fast={"fast"}, src_bull=1, src_bear=0)
    days = [dict(inputs, date=a, ret=-10), dict(inputs, date=b)]
    signals.classify(days, {"lead":dict(strong=True, lean="up")}, {"fast"})
    history = dict(schema="frozen-v2", through=str(b), feature_cutoff_exclusive=str(model.FIT_FROM),
                   walk_forward={str(x["date"]):[x["sig"],x["st"]] for x in days},
                   in_sample={str(b):["Bearish","High"]})
    for metal in ("gold","silver"):
        frozen = model.frozen_labels(history,b)
        train = model.predictive_state(metal,a,frozen,"mixed")
        history["in_sample"].clear()
        future = model.predictive_state(metal,b,model.frozen_labels(history,b),"mixed")
        assert train == future
        assert future["table"] == "Bullish High"
        assert set(future) == set(model.RESEARCH[metal])
    with pytest.raises(ValueError):
        model.frozen_labels(history, b+dt.timedelta(days=1))
    with pytest.raises(ValueError):
        model.frozen_labels(dict(history,schema="legacy"),b)


@pytest.mark.parametrize("key", ["sensex","spx"])
def test_day_open_and_matched_comparator(key):
    m = bm.Market(key)
    day = dt.date(2023,1,7)  # Saturday
    r = m.score(dict(day=str(day),end=None))
    i = m.D.index(dt.date(2023,1,9))
    assert r["entry"] == m.D[i] and r["exit"] == m.D[i+4]
    assert r["ret"] == pytest.approx((m.C[i+4]/m.O[i]-1)*100)
    y = r["year"]
    ref = [(m.C[j+4]/m.O[j]-1)*100 for j,d in enumerate(m.D)
           if bm.nov_year(d)==y and abs(m.C[j+4]/m.O[j]-1)*100 >= bm.FLAT]
    assert m.base(y,5,day_rule=True) == pytest.approx(sum(x>0 for x in ref)/len(ref))
    assert (y,5,bm.P0,bm.P1,True) in m._base
    m.base(y,5)
    assert (y,5,bm.P0,bm.P1,False) in m._base
    m.C[i+5] *= 10
    assert m.score(dict(day=str(day),end=None)) == r


@pytest.mark.parametrize("market,holiday,expected", [
    ("spx","2024-07-04","2024-07-05"),
    ("sensex","2024-01-26","2024-01-29")])
def test_holiday(market,holiday,expected):
    m = bm.Market(market)
    assert str(m.score(dict(day=holiday,end=None))["entry"]) == expected


@pytest.mark.parametrize("market,close", [
    ("spx","2024-11-29T18:00+00:00"),
    ("spx","2024-07-08T20:00+00:00"),
    ("spx","2024-01-08T21:00+00:00"),
    ("sensex","2024-07-08T10:00+00:00")])
def test_session_boundary(market,close):
    m = bm.Market(market)
    t = dt.datetime.fromisoformat(close)
    assert m.session_day(t-dt.timedelta(seconds=1)) == t.date()
    assert m.session_day(t) == t.date()+dt.timedelta(days=1)


def test_performance_is_derived():
    row = dict(layers=["table"],walk_forward={"up5":{"all":dict(skill=-1.23,n=987)}})
    result = dict(validation="2013-01-01",start="2026-09-24",markets={"gold":row})
    assert "-1.23% skill (n=987)" in model.validation_text(result)
    row["layers"] = []
    assert "baseline only" in model.validation_text(result)


def test_baseline_ties_have_no_direction():
    import november_review as nr
    x = dict(signals={nr.NAME["sensex"]:[dict(sig="No signal")]},
             tally={"sensex":dict(bull=[],bear=[])}, calendar=[])
    p = dict(up1=52.1,up5=54.0)
    calls = nr.layer_calls(x,"sensex",dict(all=p,base=p,kept=dict(up1=None,up5=None)),{})
    assert all(a == b == 0 for _,a,b in calls)


def test_holiday_does_not_consume_an_index_session():
    import market_signal_table as table
    from forward_daybyday import CLOSED
    start = dt.date(2026,11,23)
    ny = table.sessions_from(start,closed=CLOSED["spx"])
    in_ = table.sessions_from(start,closed=CLOSED["sensex"])
    assert [d.day for d in ny] == [23,24,25,27,30]
    assert [d.day for d in in_] == [23,25,26,27,30]


def test_missing_open_fails_closed_and_timed_basis_stays_separate():
    m = bm.Market("spx")
    d = dt.date(2024,7,5)
    i = m.D.index(d)
    m.O[i] = None
    with pytest.raises(ValueError, match="Missing entry price"):
        m.score(dict(day=str(d),end=None))
    r = m.score(dict(day=None,start="2024-07-05T14:30:00+00:00",end=None))
    assert r["basis"] == "prior_close" and r["entry_price"] == m.C[i-1]


def test_display_delay_is_applied_once(monkeypatch):
    import backtest_gold as gold
    t = dt.datetime(2025,9,30,12,tzinfo=gold.ET)
    monkeypatch.setattr(gold,"collect",lambda _: [dict(rule_id=k,start=t) for k in gold.DELAYED])
    for e in gold.effective_events([]):
        assert e["ingress"] == t
        assert e["start"].date() == dt.date(2026,2,28)


def test_weekly_cutoff_excludes_immature_five_session_outcome():
    import week_deep_dive as week
    mk = week.T.markets()["spx"]
    mk.p1 = dt.date(2024, 11, 30)
    t = dt.datetime.fromisoformat("2024-11-27T10:30:00-05:00")
    stats = week.score_class([t], {"spx":mk})["spx"]
    assert stats["h1"]["n"] == 1
    assert stats["h5"]["n"] == 0 and stats["h5"]["mean"] is None


def test_postmortem_uses_early_close():
    import december_postmortem as pm
    dates = [dt.date(2026,12,24),dt.date(2026,12,28)]
    t = dt.datetime.fromisoformat("2026-12-24T13:01:00-05:00")
    assert pm.session_day("spx",t,dates)==1


def test_missing_five_session_rate_is_not_printed_as_a_percentage():
    import calendar_2026, deep_dive_render
    st = dict(h1=dict(up_pct=48,base=49,p2=.7), h5=dict(up_pct=None,base=None,p2=None),
              big=dict(pct=None))
    for renderer in (calendar_2026._dd_cell,deep_dive_render._cell):
        rendered = renderer(st)
        assert "None%" not in rendered and "no decisive outcomes" in rendered
