"""Gold trading test (gold_trading/): the exported calls, the result file and the calendar section.

    python -m pytest -q tests/test_gold_trading.py

The engine itself (Aurum) runs in its own environment and is not imported here.
"""
import csv
import datetime as dt
import importlib.util
import json
import os
import pathlib

import pytest

ROOT = pathlib.Path(__file__).resolve().parent.parent
RES = ROOT / "build" / "pdfref" / "gold_trading_test_ET.json"
REPORTS = ROOT / ("build/pdfref" if os.environ.get("FINASTRO_TEST_BUILD") == "1" else "reports")
PAGE = REPORTS / "calendar_2026-11-24_to_2026-12-31_ET.html"


def _export():
    spec = importlib.util.spec_from_file_location("gt_export", ROOT / "gold_trading" / "export_signals.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def test_session_open_is_six_pm_new_york_the_evening_before():
    E = _export()
    assert E.open_time(dt.date(2026, 12, 14)).isoformat() == "2026-12-13T23:00:00+00:00"      # winter: ET = UTC-5
    assert E.open_time(dt.date(2026, 7, 15)).isoformat() == "2026-07-14T22:00:00+00:00"       # summer: ET = UTC-4
    assert (E.sign_of("Bullish"), E.sign_of("Bearish"), E.sign_of("No signal"), E.sign_of("Neutral / mixed")) == (1, -1, 0, 0)


def test_engine_is_pinned():
    c = (ROOT / "gold_trading" / "AURUM_COMMIT").read_text().strip()
    assert len(c) == 40 and all(ch in "0123456789abcdef" for ch in c)
    assert "gold_trading/AURUM_COMMIT" in (ROOT / "gold_trading" / "setup.sh").read_text()


def test_result_file():
    r = json.loads(RES.read_text())
    assert r["engine"]["commit"] == (ROOT / "gold_trading" / "AURUM_COMMIT").read_text().strip()
    st = r["strategies"]
    assert set(st) == {"label", "label_mh", "v1", "karaka", "hold", "trend"}
    for k in ("label", "label_mh", "v1", "karaka"):
        x = st[k]
        assert x["chance"]["share_beaten"] is not None and 0 <= x["chance"]["share_beaten"] <= 100
        assert x["verdict"] in ("promising: paper-trade it", "not stable: the gain came in one period only", "no better than luck")
        assert x["beats_chance"] == (x["chance"]["share_beaten"] >= 95)
        if x["verdict"].startswith("promising"):
            assert all(v > 0 for v in x["sharpe_by_period"].values())
        c = x["calls"]
        assert c["long"] + c["short"] + c["flat"] > 3000
    assert r["rules"]["shuffles"] >= 300 and r["sizing_now"]["oz_full_call"] > 0


def test_calendar_section():
    h = PAGE.read_text(encoding="utf-8")
    r = json.loads(RES.read_text())
    assert "id='goldtrade'" in h and "href='#goldtrade'" in h
    sec = h[h.index("id='goldtrade'"):h.index("id='ns'")]
    assert f"${r['strategies']['label_mh']['final']:,}" in sec and "How to use it" in sec
    assert "Gold trading test (our gold calls traded with costs, Aurum engine)" in h[h.index("id='all'"):h.index("id='read'")]


@pytest.mark.skipif(not (ROOT / "build" / "gold_trading" / "gold_calls.csv").exists(), reason="run gold_trading/export_signals.py first")
def test_exported_calls_are_complete():
    rows = list(csv.DictReader(open(ROOT / "build" / "gold_trading" / "gold_calls.csv")))
    assert rows[0]["session"] == "2013-11-20"
    for x in rows:
        assert x["label"] in ("-1", "0", "1") and x["v1"] in ("-1", "0", "1") and x["karaka"] in ("-1", "0", "1")
    assert any(x["has_price"] == "0" for x in rows)                      # the sessions ahead are there


def test_next_calls_helper(capsys):
    """The swing helper: size formula, today's call, and only Moderate/High windows listed to trade."""
    import importlib.util
    spec = importlib.util.spec_from_file_location("next_calls", ROOT / "gold_trading/next_calls.py")
    nc = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(nc)
    assert abs(nc.position_oz(100_000, 26.2, 3753.4) - 10.17) < 0.01
    rows = [{"frm": "2027-07-30", "to": "2027-08-13", "sig": "Bullish", "st": "High", "why": ["x"]},
            {"frm": "2027-08-14", "to": "2027-08-20", "sig": "Bearish", "st": "Low", "why": ["y"]}]
    import datetime as dt
    assert nc.call_on(rows, dt.date(2027, 8, 2))["st"] == "High"
    assert [r["st"] for r in nc.upcoming(rows, dt.date(2027, 8, 1))] == ["High"]
    if nc.SIGNALS.exists() and nc.TEST.exists():
        nc.main(["--date", "2027-08-02", "--account", "50000"])
        out = capsys.readouterr().out
        assert "TODAY: BUY" in out and "Size for a $50,000 account" in out
        assert "Low  " not in out.split("Next calls to trade")[1]


def test_miss_tracker():
    """Where the calls went wrong: every miss listed, every state on during a miss tested, BH applied, nothing added as a rule."""
    f = ROOT / "build/pdfref/miss_tracker_ET.json"
    if not f.exists():
        pytest.skip("run tools/miss_tracker.py")
    mt = json.loads(f.read_text())
    pm = json.loads((ROOT / "build/pdfref/december_postmortem_ET.json").read_text())
    scored = {(t["market"], t["date"]) for t in pm["table"] if t["market"] in ("gold", "silver") and t.get("result")}
    assert {(x["market"], x["date"]) for x in mt["days"]} == scored
    for m, recs in mt["candidates"].items():
        misses = {x["date"] for x in mt["days"] if x["market"] == m and x["result"].startswith("wrong")}
        for r in recs:
            assert r["misses"] and set(r["misses"]) <= misses
            assert 0 <= r["q"] <= 1 and r["q"] >= (r["all"]["p"] or 0) - 1e-9
            assert r["watch"] == bool(r.get("against_call") and r["q"] < 0.10 and r.get("both_halves"))
    import importlib.util
    spec = importlib.util.spec_from_file_location("mt", ROOT / "tools/miss_tracker.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    on = m.states(dt.date(2026, 12, 14))
    assert {"Jupiter retrograde", "Mars in Leo", "Saturn in Pisces", "Mars–Jupiter together", "Sun–Mercury together"} <= on
    assert m.bh([0.01, 0.04, 0.03]) == [0.03, 0.04, 0.04]
