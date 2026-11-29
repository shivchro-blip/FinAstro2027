"""Price-to-Yoga alignment: entries, exits, delays and eligibility, with no look-ahead.

Timed prices: an intraday bar [ts_start, ts_end) gives two timed prices, its open at ts_start and its close at ts_end;
a daily settlement gives one, at 13:30 ET. A price is executable for a session when its instant lies inside an open
window of that session (inclusive). With bid/ask data the closes carry bid and ask: long entries pay the ask and exit at
the bid, shorts the reverse; otherwise every price is the source's basis (last trade or settlement) and is labelled so.

Rules (documentation/METHODOLOGY.md):
  entry          first executable price at or after the yoga start; the observation is ineligible if that price comes
                 at or after the yoga's end (the market was closed for the whole yoga).
  elapsed H      exit at the first executable price at or after entry + H hours.
  trading H      exit at the first executable price at or after the instant H open-session hours after entry.
  full yoga      exit at the last executable price strictly before the yoga ends (a retrospective interval measure).
  next session   exit at the last executable price at or before the close of the session after the entry's session.
The yoga classification is known at its start; nothing after the entry instant is used to decide the entry.
"""
from __future__ import annotations

import dataclasses
import datetime as dt
import math

import numpy as np

from .sessions import Schedule

UTC = dt.timezone.utc


def _ts(t: dt.datetime) -> float:
    return t.timestamp()


@dataclasses.dataclass
class PriceIndex:
    """Executable timed prices for one session, sorted by time (opens before closes at the same instant)."""
    t: np.ndarray
    price: np.ndarray
    bid: np.ndarray
    ask: np.ndarray
    basis: str

    @classmethod
    def build(cls, bars, schedule: Schedule, basis: str) -> "PriceIndex":
        ts, pr, bd, ak, kind = [], [], [], [], []
        has_quotes = not np.all(np.isnan(bars.bid))
        for i in range(len(bars)):
            if not bars.point_observations and not has_quotes and math.isfinite(bars.open[i]):
                ts.append(bars.ts_start[i]), pr.append(bars.open[i]), bd.append(np.nan), ak.append(np.nan), kind.append(0)
            ts.append(bars.ts_end[i]), pr.append(bars.close[i]), bd.append(bars.bid[i]), ak.append(bars.ask[i]), kind.append(1)
        ts, pr, bd, ak, kind = map(np.asarray, (ts, pr, bd, ak, kind))
        keep = np.array([schedule.is_open(dt.datetime.fromtimestamp(int(x), UTC)) for x in ts], dtype=bool) if len(ts) else np.zeros(0, bool)
        o = np.lexsort((kind[keep], ts[keep]))
        return cls(ts[keep][o].astype(float), pr[keep][o], bd[keep][o], ak[keep][o], "bid_ask" if has_quotes else basis)

    def first_at_or_after(self, t: float) -> int | None:
        i = int(np.searchsorted(self.t, t, side="left"))
        return i if i < len(self.t) else None

    def last_before(self, t: float, strict=True) -> int | None:
        i = int(np.searchsorted(self.t, t, side="left" if strict else "right")) - 1
        return i if i >= 0 else None


def excursions(bars, t0: float, t1: float, entry: float, direction: int):
    """MFE/MAE from bars lying fully inside [t0, t1]; None for timed point observations (no intraday path)."""
    if bars.point_observations or direction == 0:
        return None, None
    a, b = int(np.searchsorted(bars.ts_start, t0, "left")), int(np.searchsorted(bars.ts_start, t1, "right"))
    m = bars.ts_end[a:b] <= t1
    hi, lo = bars.high[a:b][m], bars.low[a:b][m]
    hi, lo = hi[np.isfinite(hi)], lo[np.isfinite(lo)]
    if not len(hi) or not len(lo):
        return None, None
    if direction > 0:
        return max(0.0, hi.max() - entry), min(0.0, lo.min() - entry)
    return max(0.0, entry - lo.min()), min(0.0, entry - hi.max())


def horizons(cfg: dict) -> list[tuple[str, str, float | None]]:
    h = cfg["horizons"]
    out = [(f"H{int(x) if float(x).is_integer() else x}", "elapsed", float(x)) for x in h["elapsed_hours"]]
    out += [(f"T{int(x) if float(x).is_integer() else x}", "trading", float(x)) for x in h["trading_hours"]]
    if h.get("full_yoga"):
        out.append(("FULL", "full_yoga", None))
    if h.get("next_session"):
        out.append(("NEXT", "next_session", None))
    return out


def align(intervals: list[dict], bars, schedule: Schedule, cfg: dict, basis: str) -> list[dict]:
    """One record per (interval, horizon) for this session, eligible or not, with the reason."""
    px = PriceIndex.build(bars, schedule, basis)
    first_t, last_t = (px.t[0], px.t[-1]) if len(px.t) else (math.inf, -math.inf)
    out = []
    for iv in intervals:
        s = dt.datetime.fromisoformat(iv["start_utc"]).timestamp()
        e = dt.datetime.fromisoformat(iv["end_utc"]).timestamp()
        base = dict(session=schedule.version, interval_start_utc=iv["start_utc"], interval_end_utc=iv["end_utc"], yoga_number=iv["yoga_number"],
                    yoga_name=iv["yoga_name"], classification=iv["classification"], direction=iv["direction"], price_basis=px.basis,
                    date_ny=iv["date_ny"])
        i = px.first_at_or_after(s) if s >= first_t else None
        for name, kind, hours in horizons(cfg):
            rec = dict(base, horizon=name, horizon_kind=kind, eligible=0, reason="")
            out.append(rec)
            if s < first_t or s > last_t:
                rec["reason"] = "outside data coverage"
                continue
            if i is None:
                rec["reason"] = "no executable price at or after the yoga start"
                continue
            te = px.t[i]
            if te >= e:
                rec["reason"] = "no executable price during the yoga (market closed)"
                continue
            rec.update(entry_utc=dt.datetime.fromtimestamp(te, UTC).isoformat(), entry_delay_s=float(te - s))
            entry_dt = dt.datetime.fromtimestamp(te, UTC)
            if kind == "elapsed":
                target = te + hours * 3600
                j = px.first_at_or_after(target)
            elif kind == "trading":
                tt = schedule.add_trading_hours(entry_dt, hours)
                target = tt.timestamp() if tt else math.inf
                j = px.first_at_or_after(target) if tt else None
            elif kind == "full_yoga":
                target = e
                j = px.last_before(e, strict=True)
            else:
                nc = schedule.next_session_close(entry_dt)
                target = nc.timestamp() if nc else math.inf
                j = px.last_before(target, strict=False) if nc else None
                if target > last_t:
                    j = None
            if j is None or (kind in ("elapsed", "trading") and target > last_t):
                rec["reason"] = "no exit price (end of data)"
                continue
            if j <= i or px.t[j] <= te:
                rec["reason"] = "exit not after entry (horizon below the data's resolution)"
                continue
            d = iv["direction"]
            if px.basis == "bid_ask":
                pe = px.ask[i] if d >= 0 else px.bid[i]
                pxit = px.bid[j] if d >= 0 else px.ask[j]
                mid_e, mid_x = (px.bid[i] + px.ask[i]) / 2, (px.bid[j] + px.ask[j]) / 2
            else:
                pe, pxit = px.price[i], px.price[j]
                mid_e, mid_x = pe, pxit
            raw = (mid_x / mid_e - 1) * 100
            exe = (pxit / pe - 1) * 100
            mfe, mae = excursions(bars, te, px.t[j], mid_e, d)
            rec.update(eligible=1, reason="ok", target_utc=dt.datetime.fromtimestamp(target, UTC).isoformat() if math.isfinite(target) else None,
                       exit_utc=dt.datetime.fromtimestamp(px.t[j], UTC).isoformat(), exit_delay_s=float(px.t[j] - target) if kind in ("elapsed", "trading") else 0.0,
                       entry_price=float(mid_e), exit_price=float(mid_x), raw_return_pct=raw, log_return=math.log(mid_x / mid_e),
                       executable_return_pct=exe, directional_return_pct=raw * d, holding_hours=(px.t[j] - te) / 3600,
                       mfe_usd=mfe, mae_usd=mae, mfe_pct=None if mfe is None else mfe / mid_e * 100, mae_pct=None if mae is None else mae / mid_e * 100,
                       entry_ts=float(te), exit_ts=float(px.t[j]))
    return out
