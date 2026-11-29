"""Look-ahead protection: entries never precede the transition, nothing after entry decides it, regimes read only the past,
the test period cannot influence the frozen configuration or earlier results."""
import datetime as dt

import numpy as np
import pytest

from nitya_yoga import alignment as A, backtest as BT, config as C, regimes, runs
from nitya_yoga import market_data as MD
from tests.nitya_yoga_fixtures import make_config, make_db


@pytest.fixture(scope="module")
def run(tmp_path_factory):
    tmp = tmp_path_factory.mktemp("la")
    db = make_db(tmp)
    cfgp = make_config(tmp)
    out = runs.run(str(cfgp), db_path=db, with_independent=False, runs_dir=tmp / "runs", progress=lambda *a: None)
    return tmp, db, cfgp, runs.load_results(out["run_id"], tmp / "runs"), out


def _obs(tmp, out):
    import csv
    import gzip
    with gzip.open(tmp / "runs" / out["run_id"] / "observations.csv.gz", "rt") as fh:
        return list(csv.DictReader(fh))


def test_no_entry_before_transition_and_exit_after_entry(run):
    tmp, _, _, _, out = run
    obs = [o for o in _obs(tmp, out) if o["eligible"] == "1"]
    assert obs
    for o in obs:
        s, e, x = dt.datetime.fromisoformat(o["interval_start_utc"]), dt.datetime.fromisoformat(o["entry_utc"]), dt.datetime.fromisoformat(o["exit_utc"])
        assert e >= s and x > e and float(o["entry_delay_s"]) >= 0
        assert e < dt.datetime.fromisoformat(o["interval_end_utc"])


def test_entry_identical_for_every_horizon(run):
    tmp, _, _, _, out = run
    by = {}
    for o in _obs(tmp, out):
        if o["eligible"] == "1":
            by.setdefault((o["session"], o["interval_start_utc"]), set()).add(o["entry_utc"])
    assert all(len(v) == 1 for v in by.values())                    # the full-yoga horizon does not move the entry


def test_future_prices_do_not_change_entry_or_classification(run):
    _, db, cfgp, _, _ = run
    from nitya_yoga import database as DB, yoga_engine as Y, astronomy
    from nitya_yoga.sessions import Schedule
    cfg = C.load(str(cfgp))
    conn = DB.connect(db)
    bars, _ = MD.load_bars(conn, "synthetic_60m")
    ivs, _ = Y.intervals_for_period(astronomy.Ephemeris(), dt.date(2026, 2, 2), dt.date(2026, 2, 6), cfg["_classification"], "t", "t")
    sch = Schedule("comex_globex_v1", dt.date(2026, 1, 20), dt.date(2026, 2, 28))
    base = [r for r in A.align(ivs, bars, sch, cfg, "last_trade") if r["eligible"]]
    for r in base[:20]:
        cut = r["entry_ts"]
        fut = MD.Bars(*(getattr(bars, f).copy() for f in ("ts_start", "ts_end", "open", "high", "low", "close", "bid", "ask", "volume")))
        m = fut.ts_start > cut
        fut.open[m] *= 1.5
        fut.close[m] *= 1.5
        again = next(x for x in A.align([next(i for i in ivs if i["start_utc"] == r["interval_start_utc"])], fut, sch, cfg, "last_trade")
                     if x["horizon"] == r["horizon"])
        assert again["entry_price"] == r["entry_price"] and again["entry_utc"] == r["entry_utc"] and again["direction"] == r["direction"]


def test_regime_and_baselines_read_only_the_past():
    rng = np.random.default_rng(1)
    t = np.arange(800) * 86400 + 1_600_000_000
    c = 100 * np.cumprod(1 + rng.normal(0, 0.01, 800))
    cfg = C.load("research_v1")["regimes"]
    h = regimes.DailyHistory(t, c, cfg)
    entry = t[600] + 3600
    r0, b0 = h.regime(entry), h.baselines(entry)
    c2 = c.copy()
    c2[601:] *= 3                                                  # rewrite the future
    h2 = regimes.DailyHistory(t, c2, cfg)
    assert h2.regime(entry) == r0 and h2.baselines(entry) == b0
    assert h.index_before(t[600]) == 599                           # a settlement at the entry instant is not used


def test_test_period_cannot_change_earlier_results(run):
    tmp, _, cfgp, res, out = run
    import pandas as pd
    df = pd.read_csv(tmp / "runs" / out["run_id"] / "observations.csv.gz")
    df["entry_ts"] = 0.0
    df["exit_ts"] = 0.0
    df["holding_hours"] = 1.0
    df["executable_return_pct"] = df["raw_return_pct"]
    cfg = C.load(str(cfgp))
    sel = ["Priti", "Saubhagya", "Shiva", "Atiganda", "Dhriti", "Vyaghata", "Siddhi", "Shukla"]
    a = [r for r in BT.accuracy_tables(df, cfg, sel) if r["split"] == "train"]
    df2 = df.copy()
    m = df2["split"] == "test"
    df2.loc[m, "raw_return_pct"] = -df2.loc[m, "raw_return_pct"]
    df2.loc[m, "directional_return_pct"] = -df2.loc[m, "directional_return_pct"]
    b = [r for r in BT.accuracy_tables(df2, cfg, sel) if r["split"] == "train"]
    assert a == b


def test_configuration_has_no_fitted_parameters():
    cfg = C.load("research_v1")
    assert cfg["_classification"]["version"] == "finastrology11_v1" and C.load_classification("classification_finastrology11_v1.yaml")["hash"] == cfg["_classification"]["hash"]
    assert not any(k in cfg for k in ("fitted", "weights", "optimised"))
