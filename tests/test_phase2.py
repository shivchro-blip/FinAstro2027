"""Regression cases from e173a0d. Run tools/fetch_ephe.py before pytest."""
import datetime as dt
from pathlib import Path
import sys

import pytest
import swisseph as swe

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import combined_probability as cp
import backtest_gold as bt
from finastro.pdfref import engine as e, user_rules, catalogue


@pytest.mark.parametrize("cut", [cp.SELECT, cp.SPLIT, dt.date(2026, 9, 24)])
def test_purge(cut):
    days = [cut - dt.timedelta(days=i) for i in range(8, 0, -1)]
    rows = [dict(d=d, up5=True, up1=False, end5=d+dt.timedelta(days=4)) for d in days]
    assert len(cp.fold(rows, "up1", days[0], cut)) == 8
    assert cp.fold(rows, "up5", days[0], cut) == rows[:4]


def test_selection_is_blind_to_validation():
    rows = [dict(d=dt.date(y, 2, i), up1=i%2, st_wf={"table": i%2})
            for y in range(2007, 2020) for i in range(1, 15)]
    first = cp.select(rows, ["table"], "up1")
    assert first[1] == ["table"]
    for r in rows:
        if r["d"] >= cp.SPLIT:
            r["up1"] = not r["up1"]
    assert first == cp.select(rows, ["table"], "up1")
    with pytest.raises(ValueError):
        cp.check_history({"feature_cutoff_exclusive": "2013-11-20"})


@pytest.mark.parametrize("stamp,minutes", [
    ("2006-01-14T09", 17), ("2007-06-15T03", 28.5),
    ("2012-09-16T02", 42), ("2020-10-16T19", 23.5)])
def test_phase_contact(stamp, minutes):
    assert e.E.init() == "swisseph_files"
    t = dt.datetime.fromisoformat(stamp).replace(tzinfo=dt.timezone.utc)
    g = e.Grid(t, t + dt.timedelta(hours=1))
    p = user_rules._contacts((), True)
    assert not any(p(e.snapshot(d)) for d in g.times)
    w, = e.spans(g, p)
    assert abs((w.end-w.start).total_seconds()-minutes*60) <= 60
    # Direct longitudes, independent of Snapshot, tithi, aspect and window code.
    swe.set_sid_mode(swe.SIDM_LAHIRI)
    for i in range(120):
        d = t + dt.timedelta(seconds=30*i)
        if min(abs((d-edge).total_seconds()) for edge in (w.start,w.end)) <= 30:
            continue
        jd = d.timestamp()/86400+2440587.5
        sun, moon = [swe.calc_ut(jd,b,swe.FLG_SWIEPH|swe.FLG_SIDEREAL)[0][0]
                     for b in (swe.SUN,swe.MOON)]
        expected = (moon-sun)%360 < 180 and (moon//30-sun//30)%12 in (0,6)
        assert expected == (w.start <= d < w.end)


def test_b8():
    from types import SimpleNamespace
    class Sky(dict):
        def sign_dist(self, a, b):
            return (self[b].sign_i-self[a].sign_i)%12+1
    s = Sky({b: SimpleNamespace(sign_i=1, sign="Taurus") for b in catalogue.POOL})
    s["Jupiter"] = SimpleNamespace(sign_i=0, sign="Aries")
    assert catalogue._b8(s)
    s["Mars"] = s["Jupiter"]
    assert not catalogue._b8(s)
    s["Venus"] = s["Jupiter"]
    assert catalogue._b8(s)


@pytest.mark.parametrize("rule", sorted(bt.DELAYED))
def test_delay(rule):
    t = dt.datetime(2023,9,30,14,tzinfo=bt.ET)
    assert bt.onset(rule,t) == dt.datetime(2024,2,29,14,tzinfo=bt.ET)


@pytest.mark.parametrize("metal", ["gold","silver"])
def test_exact_base_and_unfinished(metal, monkeypatch):
    for name in ("METAL","D","CL","OP","I0","I1","PRICES","GOLD","YEARS","P0"):
        monkeypatch.setattr(bt,name,getattr(bt,name))
    monkeypatch.setattr(bt.M,"METAL",bt.M.METAL)
    bt.configure_metal(metal)
    bt.configure(26)
    monkeypatch.setattr(bt,"BASE_Y",{1:{}})
    rs = [bt.pct(i,i+13) for i in range(bt.I0,bt.I1-12) if bt.year_of(i+1)==1]
    assert bt.base_for(13,"Bullish",1) == sum(r>=.5 for r in rs)/sum(abs(r)>=.5 for r in rs)
    event = dict(rule_id="test",start=bt.P1-dt.timedelta(days=1),end=None,day=None,tone="Bullish")
    assert bt.score(event)["outcome"] == "NO DATA"


def test_market_split_and_directional_baseline():
    import backtest_market as bm
    market = bm.Market("spx")
    i = next(i for i,d in enumerate(market.D) if d >= bm.SPLIT)
    event = dict(end=None,day=market.D[i-2].isoformat(), tone="Bullish")
    row = market.score(event)
    assert row["entry"] < bm.SPLIT <= market.D[i+2]
    assert bm.aggregate([(event,row)],market,bm.P0,bm.SPLIT)["n"] == 0
    assert bm.aggregate([(event,row)],market,bm.SPLIT,bm.P1)["n"] == 0


def test_day_open_and_ordinary_delayed_event():
    bt.configure_metal("gold")
    bt.configure(26)
    t = dt.datetime(2006,10,27,12,tzinfo=bt.ET)
    row = dict(rule_id="ta_s34a05_jupiter_enters_scorpio",start=t,end=None,day=None,tone="Bullish")
    assert bt.score(row)["entry_date"] == "2007-03-26"
    day = bt.score(dict(rule_id="day",start=t,end=None,day=t.date(),tone="Bullish"))
    assert day["entry_close"] == bt.OP[bt.D.index(t.date())]
    assert day["entry_date"] == str(t.date())


def test_signal_episode_cannot_cross_holdout():
    import test_signal_table as table
    dates = [dt.date(2020,1,i) for i in range(1,15)]
    signal = dict(date=dates[6],sig="Bullish",st="High")
    assert table.FEATURE_END == cp.FIT_FROM
    assert table.evaluate([signal], dates, list(range(100,114)), dates[1],dates[10]) == []
