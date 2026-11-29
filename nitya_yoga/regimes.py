"""Market regimes and price-only baseline predictors, from daily settlements strictly before the entry instant.

trend      bull: last settlement > SMA200 and SMA50 > SMA200; bear: last < SMA200 and SMA50 < SMA200; else sideways.
volatility high when the 20-day realised volatility (sd of daily log returns) is above the median of its own values over
           the previous 252 days, else low.
momentum   strong when |20-day return| is above the median of |20-day return| over the previous 252 days, else weak.
Baselines (made at entry, from the same history): previous-session momentum (sign of the last settlement change), moving-
average trend (last settlement vs SMA50), trailing drift (mean of the last 60 daily log returns over its standard error:
call up above +1, down below -1, otherwise no call). Nothing after the entry instant is read (tested by perturbing the
future in tests/test_nitya_yoga_lookahead.py).
"""
from __future__ import annotations

import bisect
import math

import numpy as np


class DailyHistory:
    def __init__(self, times: np.ndarray, closes: np.ndarray, cfg: dict):
        o = np.argsort(times)
        self.t, self.c = np.asarray(times)[o].astype(np.int64), np.asarray(closes)[o].astype(float)
        self.cfg = cfg
        lr = np.diff(np.log(self.c))
        self.lr = np.concatenate([[np.nan], lr])
        w = cfg["vol_window"]
        self.vol = np.full(len(self.c), np.nan)
        for i in range(w, len(self.c)):
            self.vol[i] = np.std(self.lr[i - w + 1:i + 1], ddof=1)
        m = cfg["momentum_window"]
        self.mom = np.full(len(self.c), np.nan)
        self.mom[m:] = self.c[m:] / self.c[:-m] - 1
        cs = np.concatenate([[0.0], np.cumsum(self.c)])
        self.sma = {k: np.array([(cs[i + 1] - cs[i + 1 - k]) / k if i + 1 >= k else np.nan for i in range(len(self.c))]) for k in cfg["trend_sma"]}

    def index_before(self, t_entry: float) -> int:
        """Last settlement strictly before the entry instant (-1 if none)."""
        return bisect.bisect_left(self.t, int(t_entry)) - 1

    def regime(self, t_entry: float) -> dict:
        i = self.index_before(t_entry)
        f, s = self.cfg["trend_sma"]
        L = self.cfg["vol_lookback"]
        if i < max(s, L + self.cfg["vol_window"]):
            return dict(trend=None, volatility=None, momentum=None)
        last, a, b = self.c[i], self.sma[f][i], self.sma[s][i]
        trend = "bull" if last > b and a > b else "bear" if last < b and a < b else "sideways"
        vol = "high" if self.vol[i] > np.nanmedian(self.vol[i - L:i]) else "low"
        mom = "strong" if abs(self.mom[i]) > np.nanmedian(np.abs(self.mom[i - self.cfg["momentum_lookback"]:i])) else "weak"
        return dict(trend=trend, volatility=vol, momentum=mom)

    def baselines(self, t_entry: float) -> dict:
        i = self.index_before(t_entry)
        out = dict(prev_session=0, ma_trend=0, trailing_drift=0)
        if i >= 1:
            out["prev_session"] = int(np.sign(self.c[i] - self.c[i - 1]))
        f = self.cfg["trend_sma"][0]
        if i >= f:
            out["ma_trend"] = 1 if self.c[i] > self.sma[f][i] else -1
        if i >= 61:
            r = self.lr[i - 59:i + 1]
            se = np.std(r, ddof=1) / math.sqrt(len(r))
            z = r.mean() / se if se > 0 else 0
            out["trailing_drift"] = 1 if z > 1 else -1 if z < -1 else 0
        return out
