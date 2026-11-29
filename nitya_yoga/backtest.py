"""Directional accuracy, returns, statistical tests, regimes, simulated performance and comparison models.

Accuracy (documentation/METHODOLOGY.md section 5): for a bullish call the outcome is correct when the return exceeds the
threshold t, incorrect when it is below -t, neutral otherwise (for t = 0: only an exactly unchanged price); bearish calls
mirror this. accuracy = correct / (correct + incorrect); neutral outcomes and ineligible observations are reported, not
hidden. Neutral yogas make no call and are reported separately (their up share and mean return).
Chance: besides the 50% baseline of the specification, every accuracy is set against what calls with the same bullish /
bearish mix would score given how often the market rose in the same rows (the up share of all eligible observations of
the same session, horizon and period), because gold rose in most of 2015-2026 and a bullish-leaning list would beat 50%
for that reason alone.
Simulated performance is computed separately from accuracy, on non-overlapping trades, gross and under the configured
cost scenarios (assumptions, labelled as such); price-basis returns of last-trade or settlement data are not executable.
"""
from __future__ import annotations

import math

import numpy as np
import pandas as pd

from . import stats as S

SELECTED_GROUPS = ("ALL8", "BULLISH", "BEARISH")


def frame(records: list[dict]) -> pd.DataFrame:
    df = pd.DataFrame.from_records(records)
    if "raw_return_pct" not in df:
        df["raw_return_pct"] = np.nan
    return df


def outcome(r: np.ndarray, d: np.ndarray, tau: float) -> np.ndarray:
    """'correct' / 'incorrect' / 'neutral' for directional calls (d = +-1)."""
    x = r * d
    return np.where(x > tau, "correct", np.where(x < -tau, "incorrect", "neutral"))


def _up_share(r: np.ndarray, tau: float) -> float:
    up, dn = np.sum(r > tau), np.sum(r < -tau)
    return up / (up + dn) if up + dn else 0.5


def accuracy_row(sub: pd.DataFrame, pool: pd.DataFrame, tau: float, excluded: int) -> dict:
    """sub: eligible directional observations of one group; pool: all eligible observations (for the chance figure)."""
    r, d = sub["raw_return_pct"].to_numpy(float), sub["direction"].to_numpy(int)
    oc = outcome(r, d, tau)
    k, w, z = int(np.sum(oc == "correct")), int(np.sum(oc == "incorrect")), int(np.sum(oc == "neutral"))
    n = k + w
    u = _up_share(pool["raw_return_pct"].to_numpy(float), tau)
    probs = np.where(d[oc != "neutral"] > 0, u, 1 - u)
    lo, hi = S.wilson_ci(k, n)
    dr = sub["directional_return_pct"].to_numpy(float)
    row = dict(observations=int(len(sub)), correct=k, incorrect=w, neutral_outcomes=z, excluded=int(excluded),
               coverage_pct=round(len(sub) / (len(sub) + excluded) * 100, 2) if len(sub) + excluded else None,
               accuracy_pct=round(k / n * 100, 2) if n else None, accuracy_incl_neutral_pct=round(k / (n + z) * 100, 2) if n + z else None,
               wilson95_pct=[round(lo * 100, 2), round(hi * 100, 2)] if n else None,
               p_binom_gt50=S.binom_sf(k, n, 0.5) if n else None, p_binom_two_sided=S.binom_two(k, n, 0.5) if n else None,
               chance_same_mix_pct=round(float(probs.mean()) * 100, 2) if n else None,
               p_vs_chance_two_sided=S.poisson_binomial_p(k, probs) if n else None,
               bullish_calls=int(np.sum(d > 0)), bearish_calls=int(np.sum(d < 0)))
    if len(sub):
        row.update(mean_directional_return_pct=float(dr.mean()), median_directional_return_pct=float(np.median(dr)),
                   mean_raw_return_pct=float(r.mean()), median_raw_return_pct=float(np.median(r)), sd_raw_return_pct=float(r.std(ddof=1)) if len(r) > 1 else None,
                   positive_return_pct=round(float(np.mean(r > 0)) * 100, 2), negative_return_pct=round(float(np.mean(r < 0)) * 100, 2),
                   max_gain_pct=float(dr.max()), max_loss_pct=float(dr.min()),
                   mean_mfe_pct=float(sub["mfe_pct"].astype(float).mean()) if sub["mfe_pct"].notna().any() else None,
                   mean_mae_pct=float(sub["mae_pct"].astype(float).mean()) if sub["mae_pct"].notna().any() else None,
                   mean_holding_hours=float(sub["holding_hours"].mean()))
    return row


def group_masks(df: pd.DataFrame, selected_yogas: list[str]) -> dict:
    g = {"ALL8": df["direction"] != 0, "BULLISH": df["classification"] == "BULLISH", "BEARISH": df["classification"] == "BEARISH"}
    for y in selected_yogas:
        g[y] = df["yoga_name"] == y
    return g


def accuracy_tables(df: pd.DataFrame, cfg: dict, selected_yogas: list[str]) -> list[dict]:
    taus = [cfg["threshold_pct"]] + [t for t in cfg.get("sensitivity_thresholds_pct", []) if t != cfg["threshold_pct"]]
    out = []
    for split in ("all", "train", "validation", "test"):
        ds = df if split == "all" else df[df["split"] == split]
        for (sess, hz), part in ds.groupby(["session", "horizon"], sort=False):
            el = part[part["eligible"] == 1]
            masks = group_masks(part, selected_yogas)
            for gname, m in masks.items():
                sub_all = part[m]
                sub = sub_all[sub_all["eligible"] == 1]
                excl = int((sub_all["eligible"] == 0).sum())
                for tau in taus:
                    out.append(dict(split=split, session=sess, horizon=hz, group=gname, threshold_pct=tau, **accuracy_row(sub, el, tau, excl)))
            neu = el[el["direction"] == 0]
            r = neu["raw_return_pct"].to_numpy(float)
            out.append(dict(split=split, session=sess, horizon=hz, group="NEUTRAL", threshold_pct=cfg["threshold_pct"], observations=int(len(neu)),
                            up_share_pct=round(float(np.mean(r > 0)) * 100, 2) if len(r) else None, mean_raw_return_pct=float(r.mean()) if len(r) else None,
                            median_raw_return_pct=float(np.median(r)) if len(r) else None))
    return out


def by_dimension(df: pd.DataFrame, cfg: dict, column: str) -> list[dict]:
    """Accuracy of ALL8 / BULLISH / BEARISH by a dimension (year, month, regime_*), at the configured threshold."""
    tau = cfg["threshold_pct"]
    out = []
    for (sess, hz, val), part in df[df[column].notna()].groupby(["session", "horizon", column], sort=True):
        el = part[part["eligible"] == 1]
        for gname, m in group_masks(part, []).items():
            sub = part[m & (part["eligible"] == 1)]
            row = accuracy_row(sub, el, tau, int((part[m]["eligible"] == 0).sum()))
            out.append(dict(session=sess, horizon=hz, dimension=column, value=str(val), group=gname, **row))
    return out


def adjust(rows: list[dict], key="p_binom_gt50"):
    fam = [r for r in rows if r.get("group") not in (None, "NEUTRAL") and (r.get("correct", 0) + r.get("incorrect", 0)) >= 10]
    ps = [r[key] for r in fam]
    for r, b, h in zip(fam, S.bh(ps), S.holm(ps)):
        r["p_bh"], r["p_holm"] = b, h
    return len(fam)


# ------------------------------------------------------------------ primary tests on ALL8
def _hist(x, bins=30):
    x = np.asarray(x, float)
    x = x[np.isfinite(x)]
    c, e = np.histogram(x, bins=bins)
    return dict(counts=c.tolist(), edges=[float(v) for v in e])


def distributions(df: pd.DataFrame) -> list[dict]:
    """Histogram of directional returns of the eight yogas' eligible calls per session and horizon (all periods)."""
    out = []
    for (sess, hz), part in df[(df["eligible"] == 1) & (df["direction"] != 0)].groupby(["session", "horizon"], sort=False):
        x = part["directional_return_pct"].to_numpy(float)
        lim = float(np.percentile(np.abs(x), 99)) or 1.0
        c, e = np.histogram(np.clip(x, -lim, lim), bins=40, range=(-lim, lim))
        out.append(dict(session=sess, horizon=hz, n=int(len(x)), counts=c.tolist(), edges=[float(v) for v in e], clipped_at_pct=lim))
    return out


def non_overlapping(sub: pd.DataFrame) -> pd.DataFrame:
    keep, last_exit = [], -math.inf
    for i, r in sub.sort_values("entry_ts").iterrows():
        if r["entry_ts"] >= last_exit:
            keep.append(i)
            last_exit = r["exit_ts"]
    return sub.loc[keep]


def primary_tests(df: pd.DataFrame, intervals: list[dict], cfg: dict, classification: dict) -> list[dict]:
    st = cfg["statistics"]
    tau = cfg["threshold_pct"]
    reps, perms, seed = int(st["bootstrap_reps"]), int(st["permutations"]), int(st["seed"])
    yoga_of_interval = {iv["start_utc"]: iv["yoga_number"] for iv in intervals}
    order = {iv["start_utc"]: k for k, iv in enumerate(intervals)}
    n_bull = sum(1 for y in classification["yogas"].values() if y["direction"] > 0)
    n_bear = sum(1 for y in classification["yogas"].values() if y["direction"] < 0)
    dir_by_yoga = np.array([0] + [classification["yogas"][n]["direction"] for n in range(1, 28)])
    out = []
    for split in ("all", "test"):
        ds = df if split == "all" else df[df["split"] == split]
        for (sess, hz), part in ds.groupby(["session", "horizon"], sort=False):
            el = part[part["eligible"] == 1].copy()
            el = el[np.abs(el["raw_return_pct"]) > tau] if tau > 0 else el[el["raw_return_pct"] != 0]
            calls = el[el["direction"] != 0].sort_values("entry_ts")
            rec = dict(split=split, session=sess, horizon=hz, group="ALL8", threshold_pct=tau, decided=int(len(calls)))
            if len(calls) < 10:
                rec["note"] = "fewer than 10 decided calls"
                out.append(rec)
                continue
            corr = ((calls["raw_return_pct"] * calls["direction"]) > 0).to_numpy(int)
            k, n = int(corr.sum()), len(corr)
            rec.update(correct=k, accuracy_pct=round(k / n * 100, 2), p_binom_gt50=S.binom_sf(k, n))
            days = pd.to_datetime(calls["entry_utc"], utc=True).dt.tz_convert("America/New_York")
            rec["bootstrap_day"] = S.cluster_bootstrap(corr, days.dt.strftime("%Y-%m-%d").to_numpy(), reps, seed, calls["directional_return_pct"].to_numpy(float))
            iso = days.dt.isocalendar()
            rec["bootstrap_week"] = S.cluster_bootstrap(corr, (iso["year"].astype(str) + "-" + iso["week"].astype(str)).to_numpy(), reps, seed + 1)
            # permutation 1: random relabelling of which 3 yogas are bullish and which 5 bearish (time structure untouched)
            r_all = el["raw_return_pct"].to_numpy(float)
            yn = el["yoga_number"].to_numpy(int)
            up = np.bincount(yn, weights=(r_all > 0).astype(float), minlength=28)
            dn = np.bincount(yn, weights=(r_all < 0).astype(float), minlength=28)
            rng = np.random.default_rng(seed + 2)
            stat = np.empty(perms)
            for p in range(perms):
                pick = rng.permutation(np.arange(1, 28))
                b, br = pick[:n_bull], pick[n_bull:n_bull + n_bear]
                tot = up[b].sum() + dn[b].sum() + up[br].sum() + dn[br].sum()
                stat[p] = (up[b].sum() + dn[br].sum()) / tot if tot else np.nan
            obs_acc = k / n
            rec["permutation_label_mapping"] = dict(method=f"{perms} random choices of {n_bull} bullish and {n_bear} bearish yogas among 27; same observations",
                                                     p_one_sided=float((1 + np.sum(stat >= obs_acc)) / (perms + 1)),
                                                     null_mean_pct=float(np.nanmean(stat) * 100), null_p95_pct=float(np.nanpercentile(stat, 95) * 100),
                                                     histogram=_hist(stat))
            # permutation 2: circular shift of the whole yoga sequence against the price series (every shift)
            seq = np.array([yoga_of_interval[iv["start_utc"]] for iv in intervals])
            pos = el["interval_start_utc"].map(order).to_numpy(int)
            sgn = np.sign(r_all)
            N = len(seq)
            shifts = np.arange(1, N)
            acc_s = np.empty(len(shifts))
            for q, sft in enumerate(shifts):
                dd = dir_by_yoga[seq[(pos + sft) % N]]
                m = dd != 0
                acc_s[q] = np.mean(dd[m] == sgn[m]) if m.any() else np.nan
            rec["permutation_circular_shift"] = dict(method=f"all {len(shifts)} circular shifts of the yoga sequence relative to prices",
                                                      p_one_sided=float((1 + np.sum(acc_s >= obs_acc)) / (len(shifts) + 1)), null_mean_pct=float(np.nanmean(acc_s) * 100),
                                                      histogram=_hist(acc_s))
            dr = calls["directional_return_pct"].to_numpy(float)
            spacing = np.median(np.diff(calls["entry_ts"].to_numpy(float))) if n > 1 else 1
            hold = float(calls["holding_hours"].median()) * 3600
            lag = max(int(math.floor(4 * (n / 100) ** (2 / 9))), int(math.ceil(hold / spacing)) if spacing > 0 else 0)
            rec["hac_mean_directional_return"] = S.newey_west(dr, lag)
            rec["acf_directional_return"] = S.acf(dr, 5)
            no = non_overlapping(calls)
            kc = int(((no["raw_return_pct"] * no["direction"]) > 0).sum())
            rec["non_overlapping"] = dict(n=int(len(no)), correct=kc, accuracy_pct=round(kc / len(no) * 100, 2) if len(no) else None,
                                          p_binom_gt50=S.binom_sf(kc, len(no)) if len(no) else None)
            out.append(rec)
    ps = [r.get("p_binom_gt50") for r in out]
    for r, b, h in zip(out, S.bh(ps), S.holm(ps)):
        r["p_bh"], r["p_holm"] = b, h
    return out


# ------------------------------------------------------------------ simulated performance
def performance(df: pd.DataFrame, cfg: dict) -> list[dict]:
    rf = float(cfg.get("risk_free_rate_annual", 0.0))
    out = []
    for split in ("all", "test"):
        ds = df if split == "all" else df[df["split"] == split]
        for (sess, hz), part in ds.groupby(["session", "horizon"], sort=False):
            calls = part[(part["eligible"] == 1) & (part["direction"] != 0)]
            trades = non_overlapping(calls)
            if len(trades) < 2:
                continue
            years = max((trades["exit_ts"].max() - trades["entry_ts"].min()) / (365.25 * 86400), 1e-9)
            for sc in cfg["costs"]["scenarios"]:
                basis = trades["price_basis"].iloc[0]
                cost_usd = (0.0 if basis == "bid_ask" else float(sc["spread"])) + float(sc["slippage"]) + float(sc["commission"])
                gross = (trades["executable_return_pct"] * trades["direction"]).to_numpy(float)
                net = gross - cost_usd / trades["entry_price"].to_numpy(float) * 100
                eq = np.cumprod(1 + net / 100)
                long_net = trades["executable_return_pct"].to_numpy(float) - cost_usd / trades["entry_price"].to_numpy(float) * 100
                dd = 1 - eq / np.maximum.accumulate(eq)
                wins, losses = net[net > 0], net[net < 0]
                hold_years = float(trades["holding_hours"].mean()) / (24 * 365.25)
                excess = net / 100 - rf * hold_years
                tpy = len(trades) / years
                sd = excess.std(ddof=1)
                down = excess[excess < 0]
                dsd = math.sqrt(np.mean(down ** 2)) if len(down) else 0.0
                out.append(dict(split=split, session=sess, horizon=hz, cost_scenario=sc["name"], cost_usd_round_trip=cost_usd, price_basis=basis,
                                executable=basis == "bid_ask", trades=int(len(trades)), winning=int(len(wins)), losing=int(len(losses)),
                                gross_return_pct=float((np.prod(1 + gross / 100) - 1) * 100), net_return_pct=float((eq[-1] - 1) * 100),
                                average_win_pct=float(wins.mean()) if len(wins) else None, average_loss_pct=float(losses.mean()) if len(losses) else None,
                                profit_factor=float(wins.sum() / -losses.sum()) if len(losses) and losses.sum() < 0 else None,
                                expectancy_pct=float(net.mean()), max_drawdown_pct=float(dd.max() * 100),
                                sharpe=float(excess.mean() / sd * math.sqrt(tpy)) if sd > 0 else None,
                                sortino=float(excess.mean() / dsd * math.sqrt(tpy)) if dsd > 0 else None,
                                trades_per_year=tpy, risk_free_rate_annual=rf,
                                same_trades_always_long_net_return_pct=float((np.prod(1 + long_net / 100) - 1) * 100),
                                equity_curve=[[float(t), float(e)] for t, e in zip(trades["exit_ts"].to_numpy()[:: max(1, len(trades) // 400)],
                                                                                   eq[:: max(1, len(trades) // 400)])]))
    return out


# ------------------------------------------------------------------ comparison models
def benchmarks(df: pd.DataFrame, cfg: dict) -> list[dict]:
    seed = int(cfg["statistics"]["seed"]) + 7
    out = []
    for split in ("all", "test"):
        ds = df if split == "all" else df[df["split"] == split]
        for (sess, hz), part in ds.groupby(["session", "horizon"], sort=False):
            el = part[(part["eligible"] == 1) & (part["raw_return_pct"] != 0)]
            calls = el[el["direction"] != 0]
            if len(calls) < 10:
                continue
            sign = np.sign(calls["raw_return_pct"].to_numpy(float))
            yoga_ok = calls["direction"].to_numpy(int) == sign
            rng = np.random.default_rng(seed)
            preds = {"Random 50/50 (seeded)": rng.choice([-1, 1], size=len(calls)), "Always up (unconditional direction)": np.ones(len(calls), int),
                     "Bullish-only (every call up)": np.ones(len(calls), int), "Bearish-only (every call down)": -np.ones(len(calls), int),
                     "Previous-session momentum": calls["base_prev_session"].to_numpy(int), "Moving-average trend (SMA50)": calls["base_ma_trend"].to_numpy(int),
                     "Trailing 60-day drift (|t| > 1)": calls["base_trailing_drift"].to_numpy(int)}
            rows = []
            for name, p in preds.items():
                m = p != 0
                ok = p[m] == sign[m]
                mc = S.mcnemar_exact(yoga_ok[m], ok)
                rows.append(dict(model=name, n=int(m.sum()), accuracy_pct=round(float(ok.mean()) * 100, 2) if m.any() else None,
                                 yoga_accuracy_same_obs_pct=round(float(yoga_ok[m].mean()) * 100, 2) if m.any() else None,
                                 difference_pct=round(float(yoga_ok[m].mean() - ok.mean()) * 100, 2) if m.any() else None, mcnemar_p=mc["p_two_sided"]))
            neu = el[el["direction"] == 0]
            rows.append(dict(model="Neutral-yoga periods (up share)", n=int(len(neu)),
                             accuracy_pct=round(float(np.mean(neu["raw_return_pct"] > 0)) * 100, 2) if len(neu) else None,
                             yoga_accuracy_same_obs_pct=None, difference_pct=None, mcnemar_p=None))
            out.append(dict(split=split, session=sess, horizon=hz, yoga_n=int(len(calls)), yoga_accuracy_pct=round(float(yoga_ok.mean()) * 100, 2), models=rows))
    return out
