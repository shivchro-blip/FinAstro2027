"""Step 2 of the gold trading test: trade our daily gold calls through the Aurum engine, with costs and risk limits.

    build/gold_trading/venv/bin/python gold_trading/run_test.py      # after gold_trading/setup.sh and export_signals.py

Engine: Aurum (github.com/zero-was-here/tradingbot, MIT), installed by gold_trading/setup.sh at a fixed commit
in its own environment. Nothing of it is copied into FinAstro.

What is traded (from build/gold_trading/gold_calls.csv, 20 Nov 2013 to the last price):
  label   the calendar's gold label (walk-forward version): long when Bullish, short when Bearish, flat otherwise
  label_mh the same, Moderate and High labels only (Low labels are leans on the calendar)
  v1      gold model v1.0 (Brihat Samhita Ch.41 + Shadbala)
  karaka  the user's gold karaka rules as one net call
Compared with: holding gold all the time (same sizing and costs), and Aurum's own trend-following rule
(tsmom, 1-12 month momentum), which uses prices only.

How a call becomes a trade: each call is known before its session, so it is placed at the previous session's
close and filled at the session's open (Aurum fills at the next bar's open). Sizing: Aurum's volatility target
(10% a year for a full long or short, at most 2x leverage, smaller after a 10% / 15% drawdown). Risk: Aurum's
research risk manager (no new risk after a 3% loss day). Costs: spread 0.30 USD/oz (minimum 0.10), slippage
0.02 USD/oz + 2% of the session's high-low range per fill (Aurum's conservative default), commission per the
XAUUSD instrument. No financing charge: COMEX futures prices already include the cost of carry.

Chance: each strategy's own sequence of calls is slid along the calendar by a random offset (at least a year,
wrapping round at the ends) 300 times and traded the same way. That keeps everything about the calls (how many
longs, shorts and flat days, and how long each run lasts, so the same trading costs) and only breaks their link
to the sky's dates. "Beats chance" means the real result is better than 95% of the slid versions. (Shuffling
day by day would break the runs into daily flips that pay far more costs, which flatters any strategy.)

Writes build/pdfref/gold_trading_test_ET.json (read by the 2026 calendar's "Gold trading test" section).
"""
from __future__ import annotations

import datetime as dt
import json
import logging
import math
import pathlib
import subprocess
import sys

import numpy as np
import pandas as pd

ROOT = pathlib.Path(__file__).resolve().parent.parent
IN = ROOT / "build" / "gold_trading"
OUT = ROOT / "build" / "pdfref" / "gold_trading_test_ET.json"
PIN = (pathlib.Path(__file__).resolve().parent / "AURUM_COMMIT").read_text().strip()
START_EQUITY = 100_000.0
SPREAD = 0.30
SHUFFLES = 300
SEED = 20261213

from aurum.backtest.engine import run_backtest  # noqa: E402
from aurum.core.config import load_config  # noqa: E402
from aurum.core.types import MarketData  # noqa: E402
from aurum.data.loaders import load_csv  # noqa: E402
from aurum.research import stats as S  # noqa: E402
from aurum.strategies.base import get_strategy  # noqa: E402

CFG = load_config({
    "costs": {"min_spread": 0.10, "slippage_fixed": 0.02, "slippage_range_frac": 0.02, "financing": {"mode": "none"}},
    "sizing": {"method": "vol_target", "target_vol": 0.10, "max_leverage": 2.0, "rebalance_band": 0.10,
               "drawdown_derisk": [[0.10, 0.5], [0.15, 0.25]]},
})
NAMES = {
    "label": "Calendar gold label (every strength)",
    "label_mh": "Calendar gold label, Moderate and High only",
    "v1": "Gold model v1 (Brihat Samhita + Shadbala)",
    "karaka": "Your gold karaka rules (net)",
    "hold": "Just hold gold (always long)",
    "trend": "Price trend only (Aurum's tsmom, no astrology)",
}


def engine_version():
    try:
        from importlib.metadata import version
        return version("aurum")
    except Exception:  # noqa: BLE001
        return "?"


def load():
    bars = load_csv(IN / "gold_bars_D1.csv", "D1", default_spread=SPREAD)
    calls = pd.read_csv(IN / "gold_calls.csv")
    calls["t"] = pd.to_datetime(calls["bar_open_utc"], utc=True)
    calls = calls.set_index("t")
    return MarketData(bars=bars), calls


def session_calls(calls, bars_index):
    """Per-session calls (+1/-1/0) indexed by the session's bar; plus the calls for sessions not yet traded."""
    have = calls[calls["has_price"] == 1]
    out = {
        "label": have["label"],
        "label_mh": have["label"].where(have["label_strength"].isin(["Moderate", "High"]), 0),
        "v1": have["v1"],
        "karaka": have["karaka"],
    }
    out = {k: v.reindex(bars_index).fillna(0.0).astype(float) for k, v in out.items()}
    return out, calls[calls["has_price"] == 0]


def to_forecast(per_session):
    """A call for session d is placed at the close of the bar before d (filled at d's open)."""
    return per_session.shift(-1).fillna(0.0)


def run(md, fc, start):
    sizer = CFG.sizing.build()
    risk = CFG.risk.build("research")
    fc = fc.copy()
    fc[fc.index < start] = 0.0
    return run_backtest(md, fc, sizer=sizer, risk=risk, costs=CFG.costs.build(), initial_equity=START_EQUITY,
                        start=start, compute_metrics=True)


def summary(res, start):
    eq = res.equity[res.equity.index >= start]
    r = eq.pct_change().dropna()
    years = (eq.index[-1] - eq.index[0]).days / 365.25
    final = float(eq.iloc[-1])
    peak = eq.cummax()
    dd = float(((eq - peak) / peak).min())
    sr = float(r.mean() / r.std(ddof=1) * math.sqrt(252)) if r.std(ddof=1) > 0 else 0.0
    by_year = {}
    for y, g in eq.groupby(eq.index.year):
        prev = eq[eq.index < g.index[0]]
        base = float(prev.iloc[-1]) if len(prev) else float(g.iloc[0])
        by_year[int(y)] = round((float(g.iloc[-1]) / base - 1) * 100, 1)
    c = res.costs
    cost = float(c[[k for k in ("spread", "slippage", "commission") if k in c.columns]].to_numpy().sum())
    trades = int(len(res.fills)) if res.fills is not None else 0
    halves = {}
    for nm, lo, hi in (("2013-2019", "2013-01-01", "2019-12-31"), ("2020-2026", "2020-01-01", "2026-12-31")):
        x = r[(r.index >= pd.Timestamp(lo, tz="UTC")) & (r.index <= pd.Timestamp(hi + " 23:59", tz="UTC"))]
        halves[nm] = round(float(x.mean() / x.std(ddof=1) * math.sqrt(252)), 2) if len(x) > 2 and x.std(ddof=1) > 0 else None
    return dict(final=round(final), sharpe_by_period=halves, gain_pct=round((final / START_EQUITY - 1) * 100, 1),
                per_year_pct=round(((final / START_EQUITY) ** (1 / years) - 1) * 100, 2) if final > 0 else None,
                worst_drop_pct=round(dd * 100, 1), sharpe=round(sr, 2), costs_usd=round(cost), fills=trades,
                years=round(years, 1), by_year=by_year, returns=r)


def chance(md, per_session, start, rng):
    idx = per_session.index[(per_session.index >= start)]
    vals = per_session.loc[idx].to_numpy()
    finals, sharpes = [], []
    for _ in range(SHUFFLES):
        sh = pd.Series(0.0, index=per_session.index)
        sh.loc[idx] = np.roll(vals, int(rng.integers(250, len(vals) - 250)))
        s = summary(run(md, to_forecast(sh), start), start)
        finals.append(s["final"])
        sharpes.append(s["sharpe"])
    return np.array(finals), np.array(sharpes)


def main():
    logging.disable(logging.WARNING)                 # the risk manager logs each daily-loss halt; they are counted in the results
    md, calls = load()
    per, ahead = session_calls(calls, md.bars.index)
    first = calls[calls["has_price"] == 1].index.min()
    start = md.bars.index[md.bars.index.get_indexer([first])[0] - 1]          # the close the first call is placed at
    rng = np.random.default_rng(SEED)
    out = {}
    hold = pd.Series(1.0, index=md.bars.index)
    trend = get_strategy("tsmom", horizons=[21, 63, 126, 252], vol_halflife=30, vol_min_periods=20).generate(md)
    plans = {**{k: to_forecast(v) for k, v in per.items()}, "hold": hold, "trend": trend}
    for k, fc in plans.items():
        res = run(md, fc, start)
        s = summary(res, start)
        row = dict(name=NAMES[k], **{x: s[x] for x in s if x != "returns"})
        row["stats"] = {x: (round(v, 4) if isinstance(v, float) and math.isfinite(v) else None)
                        for x, v in S.sharpe_summary(s["returns"].to_numpy(), 252, n_trials=len(plans), bootstrap=True, n_boot=500).items()
                        if x in ("sharpe", "psr", "dsr", "ci_lower", "ci_upper", "min_trl_years")}
        if k in per:
            f, shp = chance(md, per[k], start, rng)
            row["chance"] = dict(median_final=round(float(np.median(f))), p5=round(float(np.percentile(f, 5))),
                                 p95=round(float(np.percentile(f, 95))), share_beaten=round(float((f < s["final"]).mean()) * 100, 1),
                                 median_sharpe=round(float(np.median(shp)), 2))
            row["beats_chance"] = row["chance"]["share_beaten"] >= 95
            hp = [v for v in s["sharpe_by_period"].values() if v is not None]
            row["verdict"] = ("promising: paper-trade it" if row["beats_chance"] and hp and min(hp) > 0 else
                              "not stable: the gain came in one period only" if row["beats_chance"] else "no better than luck")
            row["calls"] = dict(long=int((per[k][per[k].index >= start] > 0).sum()), short=int((per[k][per[k].index >= start] < 0).sum()),
                                flat=int((per[k][per[k].index >= start] == 0).sum()))
        out[k] = row
        print(f"{NAMES[k]:48} $100k -> ${s['final']:>9,}  {s['per_year_pct']:>6}%/yr  worst drop {s['worst_drop_pct']}%  Sharpe {s['sharpe']}"
              + (f"  better than {row['chance']['share_beaten']}% of look-alikes: {row['verdict']}" if k in per else ""))
    # what each strategy would hold next
    vol = None
    try:
        from aurum.models.volatility import ewma_volatility
        vol = float(ewma_volatility(md.bars["close"]).iloc[-1])
    except Exception:  # noqa: BLE001
        r = np.log(md.bars["close"]).diff().tail(60)
        vol = float(r.std() * math.sqrt(252))
    px = float(md.bars["close"].iloc[-1])
    oz_full = START_EQUITY * 0.10 / vol / px          # ounces for a full call at the 10% target
    nxt = []
    for t, x in ahead.iterrows():
        row = dict(session=str(x["session"]), label=int(x["label"]), strength=x["label_strength"] if isinstance(x["label_strength"], str) else "",
                   v1=int(x["v1"]), karaka=int(x["karaka"]))
        nxt.append(row)
    res = dict(
        made=dt.datetime.now(dt.timezone.utc).isoformat(timespec="minutes"),
        engine=dict(name="Aurum (zero-was-here/tradingbot)", licence="MIT", commit=PIN, version=engine_version()),
        prices=dict(source="COMEX gold futures GC=F, Yahoo daily", first_session=str(first.date() + dt.timedelta(days=1)),
                    last_session=str((md.bars.index[-1] + pd.Timedelta(hours=23)).date()), last_close=px),
        rules=dict(start_equity=START_EQUITY, target_vol=0.10, max_leverage=2.0, spread=SPREAD, slippage="0.02 USD/oz + 2% of the session range",
                   financing="none (futures prices include carry)", shuffles=SHUFFLES),
        strategies=out,
        sizing_now=dict(gold_vol_pct=round(vol * 100, 1), price=round(px, 1), oz_full_call=round(oz_full, 1),
                        note="ounces for a full long or short on $100,000 at a 10% yearly volatility target"),
        next_sessions=nxt,
    )
    OUT.write_text(json.dumps(res, indent=1, default=str))
    print("wrote", OUT.relative_to(ROOT))


if __name__ == "__main__":
    main()
