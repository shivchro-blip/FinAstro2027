"""Edge check (tools/edge_check.py) and the vendored quant-trading-math package (third_party/qtmath).

    python -m pytest -q tests/test_edge_check.py
"""
import json
import pathlib
import sys

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "third_party"))
EC = ROOT / "build" / "pdfref" / "edge_check_ET.json"
PAGE = ROOT / "reports" / "calendar_2026-11-24_to_2026-12-31_ET.html"

import qtmath as qm  # noqa: E402
from qtmath.check import check_strategy  # noqa: E402


def test_vendored_qtmath_matches_its_published_numbers():
    assert round(qm.kelly_fraction(p=0.55, b=1.0), 2) == 0.10
    assert round(qm.black_scholes_call(S=100, K=100, r=0.05, sigma=0.2, T=1), 2) == 10.45
    assert round(qm.prob_at_least_one_false_win(20), 2) == 0.64
    assert round(qm.research.expected_max_sharpe(50, 0.5), 2) == 1.14
    src = (ROOT / "third_party" / "qtmath" / "SOURCE.md").read_text()
    assert "19e52378e8ac499bd833d51c35bb6efbadf4315c" in src and (ROOT / "third_party" / "qtmath" / "LICENSE").exists()


def test_check_strategy_deflation_takes_away_a_lucky_sharpe():
    r = np.random.default_rng(8).normal(0.0007, 0.01, 504)
    one, many = check_strategy(r), check_strategy(r, n_trials=50)
    assert many["dsr"] < one["psr"]
    assert many["verdict"] == "no evidence of edge"


def test_edge_check_json():
    e = json.loads(EC.read_text())
    assert e["n_trials"] == len(e["rows"]) >= 100
    keys = {r["key"] for r in e["rows"]}
    assert len(keys) == len(e["rows"])
    for r in e["rows"]:
        assert r["calls"] >= 60 and 0 < r["p_shuffle"] <= 1 and 0 <= r["q_shuffle"] <= 1
        assert r["verdict"] in ("edge looks real", "promising but unproven", "no evidence of edge")
        assert r["kind"] != "window"
    c = e["clean"]
    assert c["n"] == sum(r["clean"] for r in e["rows"]) and c["q10"] <= c["p05"] <= c["n"]
    # the clean walk-forward model rows are clean; the in-sample S&P / Sensex rows are not
    for r in e["rows"]:
        if r["kind"] == "model" and r["market"] in ("spx", "sensex"):
            assert r["clean"] == ("clean walk-forward" in r["key"])
        if r["kind"] == "rule":
            assert not r["clean"]
    for k in ("spx_model_clean", "sensex_model_clean", "gold_model", "silver_model", "gold_v1"):
        assert e["headline"][k] and e["headline"][k]["clean"]


def test_page_shows_the_edge_check():
    h = PAGE.read_text(encoding="utf-8")
    e = json.loads(EC.read_text())
    assert "id='edge'" in h and "href='#edge'" in h
    sec = h[h.index("id='edge'"):h.index("id='ns'")]
    assert f"{e['n_trials']} lists" in sec and "quant-trading-math" in sec
    assert "Edge check: our calls as trades (Sharpe, deflated Sharpe)" in h[h.index("id='all'"):h.index("id='read'")]
