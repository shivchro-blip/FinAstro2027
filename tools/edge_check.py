"""Edge check: the November review's day-by-day calls as trading returns, judged with quant-trading-math (qtmath).

    python tools/edge_check.py        # after tools/november_review.py has its inputs (about 3-5 min)

Source of the maths: third_party/qtmath, vendored from github.com/51bodila/quant-trading-math (MIT licence, commit in
third_party/qtmath/SOURCE.md). Its `check_strategy` gives the Sharpe ratio and its t-statistic, the Probabilistic
Sharpe Ratio (PSR), the Deflated Sharpe Ratio (DSR: what is left after counting how many strategies were tried), the
minimum track record, drawdown, VaR and a verdict ("edge looks real", "promising but unproven", "no evidence of edge").

What is checked: every day-by-day call list that tools/november_review.py scores with a one-session move (each table
rule as a daily call on S&P and Sensex, the table labels by strength, the walk-forward labels, the combined model's
calls, gold model v1, the 24 Sep - 27 Nov window). The lists are captured from the review itself, so the calls and
moves are exactly the ones its hit rates use. Five-session lists are left out (overlapping moves break the Sharpe's
standard error).

Each list becomes a strategy: on a call day, return = call (+1 up, -1 down) x that session's close-to-close move;
nothing on other days. Unlike the hit rate, every move counts, small ones included, and big moves weigh more.
Annualised with the list's own calls per year (its window from the review). No costs, no compounding of leverage.

Two checks against luck:
- chance with the same calls: the list's calls (same up/down mix) are put on randomly drawn sessions of its own window
  2,000 times, so a rule that only rides the market's drift scores like chance; p = share of draws at or above the real
  Sharpe. "Clean" marks lists whose rules, labels and weights were not chosen on the days scored: the walk-forward
  labels, the clean walk-forward model (S&P, Sensex), the gold and silver model calls (labels re-picked on 2000-2013,
  weights fitted on 2000-2012) and gold model v1 (a source rule, never fitted). The other S&P and Sensex model rows
  use labels from rules chosen on 2000-2026, so they are in sample.
- the DSR with n_trials = every list checked here and the measured spread of their Sharpes (qtmath's own method).
  The project has tried more ideas than this (hundreds of rules across studies), so this count is a floor.

Writes build/pdfref/edge_check_ET.json (shown in the 2026 calendar's All findings).
"""
from __future__ import annotations

import datetime as dt
import json
import math
import pathlib
import sys

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / "build" / "pdfref"
sys.path.insert(0, str(ROOT / "third_party"))
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT))

from qtmath.check import check_strategy  # noqa: E402

SHUFFLES = 2000
SEED = 20261212
MIN_CALLS = 60                      # qtmath never calls fewer than 60 observations real; shorter lists are skipped
TOP = 12                            # strategies shown on the page


def _load_review():
    import importlib.util
    spec = importlib.util.spec_from_file_location("nr_edge", ROOT / "tools" / "november_review.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def capture():
    """Run the review's tuning section with judge() recording every call list; return (lists, data start per market)."""
    import gzip
    NR = _load_review()
    lists, starts, moves = [], {}, {}
    orig_judge, orig_load = NR.judge, NR.load

    def judge(items, overlap=1):
        res = orig_judge(items, overlap)
        if overlap == 1:
            res = dict(res, _k=len(lists))
            lists.append([(c, r) for c, r, u in items if c and r is not None])
        return res

    def load(path, name):
        mod = orig_load(path, name)
        if name == "cp_nr":
            b = mod.build

            def build(end):
                data = b(end)
                for mk, rs in data.items():
                    starts[mk] = min(r["d"] for r in rs)
                    moves[mk] = sorted((r["d"], r["r1"]) for r in rs if r["r1"] is not None)
                return data
            mod.build = build
        return mod
    NR.judge, NR.load = judge, load
    days = json.load(gzip.open(OUT / "backtest" / f"days_{NR.A}_to_{NR.B}.json.gz", "rt", encoding="utf-8"))["days"]
    act, _, MC = NR.actual_moves()
    for x in days:
        for mk, pr in x["prob"].items():
            a = act[mk].get(x["date"])
            if a:
                pr["actual"] = a
    out = NR.tune(days, act, MC)
    found = []

    def walk(o, path):
        if isinstance(o, dict):
            if "_k" in o:
                found.append((path, o["_k"]))
            for k, v in o.items():
                walk(v, path + [str(k)])
        elif isinstance(o, list):
            for i, v in enumerate(o):
                walk(v, path + [o[i].get("id", str(i)) + ":" + o[i].get("market", "") if isinstance(v, dict) and "id" in v else str(i)])
    walk(out, [])
    named = {"/".join(p): lists[k] for p, k in found}
    return NR, named, starts, moves, out


def window(NR, path, starts):
    """Start and end of the period a call list covers (the review's own windows)."""
    p = path.split("/")
    end = NR.HIST_END
    if p[0] == "rules_per_day":
        return {"day": (dt.date(2000, 11, 20), end), "first_half": (dt.date(2000, 11, 20), NR.HALF - dt.timedelta(days=1)),
                "second_half": (NR.HALF, end)}[p[2]]
    if p[0] == "labels":
        mk = p[1]
        if p[2] == "walk_forward":
            return NR.WF_LABELS, end
        if "2013-2026" in p[-1]:
            return NR.HALF, end
        return (dt.date(2000, 11, 20), end) if mk in ("spx", "sensex") else (NR.WF_LABELS, end)
    if p[0] == "model":
        return (NR.WF_LABELS if "clean walk-forward" in p[-1] else dt.date(2013, 1, 1)), end
    if p[0] == "model_v1":
        lo = starts.get("gold", dt.date(2000, 11, 20))
        return {"a": (lo, NR.HALF - dt.timedelta(days=1)), "b": (NR.HALF, end)}.get(p[1], (lo, end))
    if p[0] == "window":
        return dt.date(2026, 9, 24), NR.LAST
    raise KeyError(path)


def label(path, rules):
    p = path.split("/")
    mk_name = {"spx": "S&P 500", "sensex": "Sensex", "gold": "Gold", "silver": "Silver"}
    if p[0] == "rules_per_day":
        rid, mk = p[1].split(":")
        part = {"day": "", "first_half": ", 2000-2012", "second_half": ", 2013-2026"}[p[2]]
        return f"Rule {rules.get(p[1], rid)} ({mk_name[mk]}{part})", "rule", mk
    if p[0] == "labels":
        nm = p[-1].replace("|d1", "")
        wf = " walk-forward" if p[2] == "walk_forward" else ""
        return f"Table label{wf}, {nm} ({mk_name[p[1]]})", "label", p[1]
    if p[0] == "model":
        return f"{p[-1]} ({mk_name[p[1]]})", "model", p[1]
    if p[0] == "model_v1":
        part = {"all": "", "a": ", 2000-2012", "b": ", 2013-2026", "bull": ", bullish calls", "bear": ", bearish calls"}[p[1]]
        return f"Gold model v1{part}", "model", "gold"
    if p[0] == "window":
        return f"{p[-1]}, 24 Sep - 27 Nov 2026 ({mk_name[p[1]]})", "window", p[1]
    return path, "other", ""


def chance_p(calls, pool, sr, rng):
    """The same calls (same up/down mix) on randomly drawn sessions of the same window, SHUFFLES times: share of draws
    whose Sharpe reaches the real one, and their mean Sharpe (per period). A one-direction rule is thus set against
    the market's drift over its whole window, not over its own days."""
    c = np.asarray(calls, float)
    pool = np.asarray(pool, float)
    idx = np.array([rng.choice(len(pool), size=len(c), replace=len(c) > len(pool)) for _ in range(SHUFFLES)])
    perm = c * pool[idx]
    sd = perm.std(axis=1, ddof=1)
    srs = np.where(sd > 0, perm.mean(axis=1) / np.where(sd > 0, sd, 1), 0)
    return float((np.sum(srs >= sr - 1e-12) + 1) / (SHUFFLES + 1)), float(srs.mean())


def main():
    NR, named, starts, moves, out = capture()
    rules = {f"{r['id']}:{r['market']}": r["rule"] for r in out["rules_per_day"]}
    rng = np.random.default_rng(SEED)
    rows, skipped = [], 0
    for path, its in named.items():
        name, kind, mk = label(path, rules)
        p = path.split("/")
        lo, hi = window(NR, path, starts)
        years = ((hi - lo).days + 1) / 365.25
        if len(its) < MIN_CALLS or kind == "window":
            skipped += 1
            continue
        calls = [1 if c > 0 else -1 for c, r in its]
        ret = [c * r / 100 for c, (_, r) in zip(calls, its)]
        if np.ptp(ret) == 0:
            skipped += 1
            continue
        ppy = len(ret) / years
        sr_p = float(np.mean(ret) / np.std(ret, ddof=1))
        pool = [r / 100 for d, r in moves[mk] if lo <= d <= hi]
        p_shuf, sr_chance = chance_p(calls, pool, sr_p, rng)
        clean = (p[0] == "labels" and (p[2] == "walk_forward" or mk in ("gold", "silver"))) or p[0] == "model_v1" or \
            (p[0] == "model" and "kept layers" not in p[-1] and (mk in ("gold", "silver") or "clean walk-forward" in p[-1]))
        rows.append(dict(key=path, name=name, kind=kind, market=mk, clean=clean, start=str(lo), end=str(hi), calls=len(ret),
                         up_calls=sum(c > 0 for c in calls), per_year=round(ppy, 1), ret=ret, ppy=ppy, sr_p=sr_p,
                         sr_chance_p=sr_chance, p_shuffle=round(p_shuf, 4)))
    n_trials = len(rows)
    sr_ann = np.array([r["sr_p"] * math.sqrt(r["ppy"]) for r in rows])
    trials_std = float(sr_ann.std(ddof=1))
    for r in rows:
        res = check_strategy(r.pop("ret"), periods_per_year=r["ppy"], n_trials=n_trials, trials_sharpe_std=trials_std)
        r.update(sharpe=round(res["sharpe"], 3), sharpe_chance=round(r.pop("sr_chance_p") * math.sqrt(r["ppy"]), 3),
                 t=round(res["sharpe_t"], 2), p_two=round(res["sharpe_p"], 4), psr=round(res["psr"], 4),
                 dsr=None if res["dsr"] is None else round(res["dsr"], 4),
                 min_track=None if res["min_track_record"] is None else round(res["min_track_record"]),
                 max_dd=round(res["max_drawdown"], 4), ann_return=round(res["ann_return"], 4), ann_vol=round(res["ann_vol"], 4),
                 verdict=res["verdict"])
        r.pop("sr_p")
        r.pop("ppy")
    # Benjamini-Hochberg on the shuffle p-values
    order = sorted(range(len(rows)), key=lambda i: rows[i]["p_shuffle"])
    q, prev = [0.0] * len(rows), 1.0
    for rank, i in reversed(list(enumerate(order, 1))):
        prev = min(prev, rows[i]["p_shuffle"] * len(rows) / rank)
        q[i] = prev
    for r, v in zip(rows, q):
        r["q_shuffle"] = round(v, 4)
    rows.sort(key=lambda r: (r["p_shuffle"], -r["sharpe"]))
    count = {v: sum(r["verdict"] == v for r in rows) for v in ("edge looks real", "promising but unproven", "no evidence of edge")}
    from statistics import NormalDist
    emax = float(NormalDist().inv_cdf(1 - 1 / n_trials)) if n_trials > 1 else 0.0
    res = dict(
        source="third_party/qtmath (github.com/51bodila/quant-trading-math, MIT) check_strategy, on the November review's day-by-day call lists",
        method=("call day return = call x close-to-close move; annualised with the list's calls per year; DSR with n_trials = lists checked "
                f"and their measured Sharpe spread; chance = the same calls on randomly drawn sessions of the same window, {SHUFFLES} draws"),
        n_trials=n_trials, skipped_small=skipped, trials_sharpe_std=round(trials_std, 3),
        luck_sharpe=round(trials_std * emax, 2),
        verdicts=count,
        beat_chance_p05=sum(r["p_shuffle"] < 0.05 for r in rows), beat_chance_expected=round(0.05 * n_trials, 1),
        beat_chance_q10=sum(r["q_shuffle"] < 0.10 for r in rows),
        clean=dict(n=sum(r["clean"] for r in rows), p05=sum(r["clean"] and r["p_shuffle"] < 0.05 for r in rows),
                   expected=round(0.05 * sum(r["clean"] for r in rows), 1), q10=sum(r["clean"] and r["q_shuffle"] < 0.10 for r in rows),
                   positive=sum(r["clean"] and r["sharpe"] > r["sharpe_chance"] for r in rows)),
        headline={k: next((r for r in rows if r["key"] == v), None) for k, v in (
            ("spx_model_clean", "model/spx/rows/Model call, clean walk-forward (labels from rules picked on 2000-2013; fitted on 2000-2013)"),
            ("sensex_model_clean", "model/sensex/rows/Model call, clean walk-forward (labels from rules picked on 2000-2013; fitted on 2000-2013)"),
            ("gold_model", "model/gold/rows/Model call (2+ points from normal), all layers"),
            ("silver_model", "model/silver/rows/Model call (2+ points from normal), all layers"),
            ("gold_v1", "model_v1/all"))},
        rows=rows)
    (OUT / "edge_check_ET.json").write_text(json.dumps(res, indent=1))
    print(f"lists checked {n_trials} (skipped {skipped} with < {MIN_CALLS} calls); Sharpe spread {trials_std:.2f}, "
          f"luckiest expected {res['luck_sharpe']}")
    print("verdicts after deflation:", count)
    print(f"beat chance p<0.05: {res['beat_chance_p05']} (expected {res['beat_chance_expected']}), q<0.10: {res['beat_chance_q10']}")
    print("clean lists:", res["clean"])
    for r in rows[:TOP]:
        print(f"  {'C' if r['clean'] else ' '} {r['name'][:76]:76} n={r['calls']:5} SR={r['sharpe']:+.2f} (chance {r['sharpe_chance']:+.2f}) "
              f"p_shuf={r['p_shuffle']:.3f} PSR={r['psr']:.2f} DSR={r['dsr']} {r['verdict']}")
    for k, r in res["headline"].items():
        if r:
            print(f"  {k}: SR {r['sharpe']:+.2f} chance {r['sharpe_chance']:+.2f} p_shuf {r['p_shuffle']} PSR {r['psr']} DSR {r['dsr']} -> {r['verdict']}")


if __name__ == "__main__":
    main()
