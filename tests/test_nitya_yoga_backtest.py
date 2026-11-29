"""Nitya Yoga alignment and backtest rules on hand-built bars (entries, exits, closures, horizons, bid/ask, costs)."""
import datetime as dt
from zoneinfo import ZoneInfo

import numpy as np
import pandas as pd
import pytest

from nitya_yoga import alignment as A, backtest as BT, config as C, market_data as MD
from nitya_yoga.sessions import Schedule

NY = ZoneInfo("America/New_York")
UTC = dt.timezone.utc


@pytest.fixture(scope="module")
def cfg():
    return C.load("research_v1_gcf_1h")


@pytest.fixture(scope="module")
def comex():
    return Schedule("comex_globex_v1", dt.date(2026, 2, 20), dt.date(2026, 3, 31))


def hourly(start: dt.datetime, hours: int, price=100.0, step=0.1, sch=None, bid_ask=False):
    rows, p, t = [], price, start
    for _ in range(hours):
        if sch is None or (sch.is_open(t) and sch.is_open(t + dt.timedelta(minutes=59))):
            c = p + step
            ts = int(t.timestamp())
            rows.append((ts, ts + 3600, p, max(p, c) + 0.05, min(p, c) - 0.05, c, c - 0.1 if bid_ask else None, c + 0.1 if bid_ask else None, None))
            p = c
        t += dt.timedelta(hours=1)
    return MD.from_rows(rows)


def iv(start: dt.datetime, end: dt.datetime, cls="BULLISH", n=2, name="Priti"):
    return dict(start_utc=start.astimezone(UTC).isoformat(), end_utc=end.astimezone(UTC).isoformat(), yoga_number=n, yoga_name=name,
                classification=cls, direction=C.DIRECTION[cls], date_ny=start.astimezone(NY).date().isoformat())


def rec(records, h):
    return next(r for r in records if r["horizon"] == h)


def test_entry_exactly_at_transition(cfg, comex):
    s = dt.datetime(2026, 3, 3, 10, tzinfo=NY)                    # a bar starts exactly at the yoga start
    bars = hourly(dt.datetime(2026, 3, 2, 0, tzinfo=NY), 96, sch=comex)
    r = rec(A.align([iv(s, s + dt.timedelta(hours=22))], bars, comex, cfg, "last_trade"), "H1")
    assert r["eligible"] and r["entry_delay_s"] == 0 and r["entry_utc"] == s.astimezone(UTC).isoformat()


def test_entry_between_bars_uses_next_price(cfg, comex):
    s = dt.datetime(2026, 3, 3, 10, 20, tzinfo=NY)
    bars = hourly(dt.datetime(2026, 3, 2, 0, tzinfo=NY), 96, sch=comex)
    r = rec(A.align([iv(s, s + dt.timedelta(hours=22))], bars, comex, cfg, "last_trade"), "H1")
    assert r["entry_delay_s"] == 40 * 60                          # the 11:00 price (close of the 10:00 bar / open of the next)


def test_yoga_wholly_inside_closure_is_ineligible(cfg, comex):
    s = dt.datetime(2026, 3, 7, 1, tzinfo=NY)                     # Saturday: no session until Sunday 18:00
    bars = hourly(dt.datetime(2026, 3, 5, 0, tzinfo=NY), 120, sch=comex)
    r = rec(A.align([iv(s, s + dt.timedelta(hours=20))], bars, comex, cfg, "last_trade"), "H1")
    assert not r["eligible"] and "market closed" in r["reason"]


def test_entry_during_closure_waits_for_reopen(cfg, comex):
    s = dt.datetime(2026, 3, 6, 23, tzinfo=NY)                    # Friday night; yoga runs past the Sunday 18:00 EDT reopen
    bars = hourly(dt.datetime(2026, 3, 5, 0, tzinfo=NY), 120, sch=comex)
    r = rec(A.align([iv(s, s + dt.timedelta(hours=46))], bars, comex, cfg, "last_trade"), "H1")
    assert r["eligible"] and dt.datetime.fromisoformat(r["entry_utc"]).astimezone(NY) == dt.datetime(2026, 3, 8, 18, tzinfo=NY)


def test_exit_during_closure_and_elapsed_vs_trading(cfg, comex):
    s = dt.datetime(2026, 3, 6, 15, tzinfo=NY)                    # Friday 15:00 EST
    bars = hourly(dt.datetime(2026, 3, 5, 0, tzinfo=NY), 120, sch=comex)
    recs = A.align([iv(s, s + dt.timedelta(hours=22))], bars, comex, cfg, "last_trade")
    h4, t4 = rec(recs, "H4"), rec(recs, "T4")
    assert h4["exit_delay_s"] > 0                                  # target 19:00 Friday falls in the weekend close
    assert dt.datetime.fromisoformat(h4["exit_utc"]).astimezone(NY) == dt.datetime(2026, 3, 8, 18, tzinfo=NY)
    assert dt.datetime.fromisoformat(t4["exit_utc"]).astimezone(NY) == dt.datetime(2026, 3, 8, 20, tzinfo=NY)   # 2 h Fri + 2 h Sun
    assert h4["horizon_kind"] == "elapsed" and t4["horizon_kind"] == "trading"


def test_full_yoga_and_next_session(cfg, comex):
    s = dt.datetime(2026, 3, 3, 10, tzinfo=NY)
    e = s + dt.timedelta(hours=22, minutes=30)
    bars = hourly(dt.datetime(2026, 3, 2, 0, tzinfo=NY), 96, sch=comex)
    recs = A.align([iv(s, e)], bars, comex, cfg, "last_trade")
    full, nxt = rec(recs, "FULL"), rec(recs, "NEXT")
    assert dt.datetime.fromisoformat(full["exit_utc"]) < e.astimezone(UTC)
    assert dt.datetime.fromisoformat(full["exit_utc"]).astimezone(NY) == dt.datetime(2026, 3, 4, 8, tzinfo=NY)
    assert dt.datetime.fromisoformat(nxt["exit_utc"]).astimezone(NY) == dt.datetime(2026, 3, 4, 17, tzinfo=NY)


def test_end_of_data_and_returns(cfg, comex):
    s = dt.datetime(2026, 3, 3, 10, tzinfo=NY)
    bars = hourly(dt.datetime(2026, 3, 2, 0, tzinfo=NY), 36, sch=comex)        # data stops on 3 Mar 12:00
    recs = A.align([iv(s, s + dt.timedelta(hours=22))], bars, comex, cfg, "last_trade")
    assert rec(recs, "H24")["reason"] == "no exit price (end of data)"
    h1 = rec(recs, "H1")
    assert abs(h1["raw_return_pct"] - (h1["exit_price"] / h1["entry_price"] - 1) * 100) < 1e-12
    assert abs(h1["log_return"] - np.log(h1["exit_price"] / h1["entry_price"])) < 1e-12
    assert h1["directional_return_pct"] == h1["raw_return_pct"] and h1["mfe_usd"] >= 0 >= h1["mae_usd"]


def test_bearish_direction_and_excursions(cfg, comex):
    s = dt.datetime(2026, 3, 3, 10, tzinfo=NY)
    bars = hourly(dt.datetime(2026, 3, 2, 0, tzinfo=NY), 96, sch=comex)       # rising prices
    r = rec(A.align([iv(s, s + dt.timedelta(hours=22), "BEARISH", 6, "Atiganda")], bars, comex, cfg, "last_trade"), "H4")
    assert r["raw_return_pct"] > 0 and r["directional_return_pct"] < 0
    assert r["mae_usd"] < 0 and r["mfe_usd"] >= 0


def test_bid_ask_execution(cfg, comex):
    s = dt.datetime(2026, 3, 3, 10, tzinfo=NY)
    bars = hourly(dt.datetime(2026, 3, 2, 0, tzinfo=NY), 96, sch=comex, bid_ask=True)
    long_ = rec(A.align([iv(s, s + dt.timedelta(hours=22))], bars, comex, cfg, "last_trade"), "H4")
    short = rec(A.align([iv(s, s + dt.timedelta(hours=22), "BEARISH", 6, "Atiganda")], bars, comex, cfg, "last_trade"), "H4")
    assert long_["price_basis"] == "bid_ask"
    assert long_["executable_return_pct"] < long_["raw_return_pct"]            # pays the ask, sells the bid
    assert -short["executable_return_pct"] < -short["raw_return_pct"] + 1e-12 or short["executable_return_pct"] > short["raw_return_pct"]


def test_outcomes_with_threshold():
    r = np.array([0.3, -0.2, 0.0, 0.05, -0.04])
    d = np.array([1, 1, 1, -1, -1])
    assert list(BT.outcome(r, d, 0.0)) == ["correct", "incorrect", "neutral", "incorrect", "correct"]
    assert list(BT.outcome(r, d, 0.1)) == ["correct", "incorrect", "neutral", "neutral", "neutral"]


def _df(rows):
    base = dict(session="s", horizon="H1", eligible=1, split="test", yoga_number=2, yoga_name="Priti", classification="BULLISH", direction=1,
                mfe_pct=None, mae_pct=None, holding_hours=1.0, price_basis="last_trade", entry_price=100.0)
    out = []
    for k, r in enumerate(rows):
        x = dict(base, **r)
        x.setdefault("raw_return_pct", 0.1)
        x["directional_return_pct"] = x["raw_return_pct"] * x["direction"]
        x.setdefault("executable_return_pct", x["raw_return_pct"])
        x.setdefault("entry_ts", k * 10.0)
        x.setdefault("exit_ts", x["entry_ts"] + 5)
        out.append(x)
    return pd.DataFrame(out)


def test_accuracy_row_counts_neutral_and_excluded():
    df = _df([dict(raw_return_pct=0.2), dict(raw_return_pct=-0.1), dict(raw_return_pct=0.0), dict(raw_return_pct=0.3, direction=-1, classification="BEARISH")])
    row = BT.accuracy_row(df, df, 0.0, excluded=3)
    assert (row["correct"], row["incorrect"], row["neutral_outcomes"], row["excluded"]) == (1, 2, 1, 3)
    assert row["accuracy_pct"] == round(1 / 3 * 100, 2) and row["coverage_pct"] == round(4 / 7 * 100, 2)


def test_non_overlapping_and_costs(cfg):
    df = _df([dict(entry_ts=0, exit_ts=10, raw_return_pct=1.0), dict(entry_ts=5, exit_ts=15, raw_return_pct=1.0), dict(entry_ts=12, exit_ts=20, raw_return_pct=-0.5)])
    assert list(BT.non_overlapping(df)["entry_ts"]) == [0, 12]
    perf = {p["cost_scenario"]: p for p in BT.performance(df, cfg)}
    assert perf["none"]["trades"] == 2 and abs(perf["none"]["gross_return_pct"] - ((1.01 * 0.995) - 1) * 100) < 1e-9
    c = cfg["costs"]["scenarios"][1]
    cost = (c["spread"] + c["slippage"]) / 100 * 100
    assert abs(perf["assumed_typical"]["expectancy_pct"] - (perf["none"]["expectancy_pct"] - cost)) < 1e-9
    assert perf["none"]["executable"] is False
