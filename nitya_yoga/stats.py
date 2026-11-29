"""Statistics for the Nitya Yoga engine (numpy only; every routine is unit-tested against known values).

wilson_ci            Wilson score interval for a proportion.
binom_sf / binom_two Exact binomial tail (P[X >= k]) and two-sided p (sum of outcomes no more likely than the observed).
poisson_binomial_p   Two-sided p when each call has its own success probability (chance for the same up/down mix).
cluster_bootstrap    Resample whole clusters (trading days or ISO weeks) with replacement: percentile CI and a p-value
                     for "accuracy > 50%" from the bootstrap distribution shifted to the null.
newey_west           Mean with a Newey-West (Bartlett kernel) HAC standard error; lag from the overlap or the
                     Newey-West rule floor(4 (n/100)^(2/9)).
acf                  Sample autocorrelation.
mcnemar_exact        Paired comparison of two predictors on the same observations (exact binomial on discordant pairs).
bh / holm            Benjamini-Hochberg false discovery rate and Holm family-wise adjusted p-values.
"""
from __future__ import annotations

import math

import numpy as np


def wilson_ci(k: int, n: int, z: float = 1.959963984540054) -> tuple[float, float] | tuple[None, None]:
    if n <= 0:
        return (None, None)
    p = k / n
    den = 1 + z * z / n
    centre = (p + z * z / (2 * n)) / den
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / den
    return (max(0.0, centre - half), min(1.0, centre + half))


def _logpmf(i, n, p):
    if p <= 0:
        return 0.0 if i == 0 else -math.inf
    if p >= 1:
        return 0.0 if i == n else -math.inf
    return math.lgamma(n + 1) - math.lgamma(i + 1) - math.lgamma(n - i + 1) + i * math.log(p) + (n - i) * math.log(1 - p)


def binom_sf(k: int, n: int, p: float = 0.5) -> float | None:
    """P[X >= k] for X ~ Binomial(n, p)."""
    if n <= 0:
        return None
    return min(1.0, sum(math.exp(_logpmf(i, n, p)) for i in range(max(k, 0), n + 1)))


def binom_two(k: int, n: int, p: float = 0.5) -> float | None:
    if n <= 0:
        return None
    pk = _logpmf(k, n, p)
    return min(1.0, sum(math.exp(lp) for lp in (_logpmf(i, n, p) for i in range(n + 1)) if lp <= pk + 1e-9))


def poisson_binomial_p(k: int, probs) -> float | None:
    probs = np.asarray(probs, dtype=float)
    n = len(probs)
    if not n:
        return None
    if n <= 2000:
        dist = np.zeros(n + 1)
        dist[0] = 1.0
        for q in probs:
            dist[1:] = dist[1:] * (1 - q) + dist[:-1] * q
            dist[0] *= (1 - q)
        return float(min(1.0, dist[dist <= dist[k] * (1 + 1e-9)].sum()))
    mu, var = probs.sum(), (probs * (1 - probs)).sum()
    return float(math.erfc(abs(k - mu) / math.sqrt(var) / math.sqrt(2))) if var > 0 else None


def norm_two_sided(z: float) -> float:
    return math.erfc(abs(z) / math.sqrt(2))


def cluster_bootstrap(correct: np.ndarray, clusters: np.ndarray, reps: int, seed: int, values: np.ndarray | None = None) -> dict:
    """correct: 1/0 per decided observation; clusters: cluster label per observation; values: optional directional returns."""
    correct = np.asarray(correct, dtype=float)
    if len(correct) == 0:
        return dict(reps=0)
    labels, inv = np.unique(np.asarray(clusters), return_inverse=True)
    m = len(labels)
    s_corr = np.bincount(inv, weights=correct, minlength=m)
    s_n = np.bincount(inv, minlength=m).astype(float)
    s_val = np.bincount(inv, weights=np.asarray(values, dtype=float), minlength=m) if values is not None else None
    rng = np.random.default_rng(seed)
    acc = np.empty(reps)
    mean = np.empty(reps) if s_val is not None else None
    chunk = max(1, min(reps, int(2e7 // max(m, 1))))
    for a in range(0, reps, chunk):
        b = min(reps, a + chunk)
        idx = rng.integers(0, m, size=(b - a, m))
        c, n = s_corr[idx].sum(1), s_n[idx].sum(1)
        acc[a:b] = c / n
        if s_val is not None:
            mean[a:b] = s_val[idx].sum(1) / n
    obs = correct.mean()
    lo, hi = np.percentile(acc, [2.5, 97.5])
    p = float((1 + np.sum(acc - obs >= obs - 0.5)) / (reps + 1))          # bootstrap distribution shifted to the 50% null
    out = dict(reps=reps, seed=seed, clusters=m, accuracy=float(obs), ci95=[float(lo), float(hi)], p_one_sided_gt_50=p)
    cnt, edges = np.histogram(acc, bins=30)
    out["histogram"] = dict(counts=cnt.tolist(), edges=[float(e) for e in edges])
    if s_val is not None:
        ml, mh = np.percentile(mean, [2.5, 97.5])
        out["mean_directional_return_ci95"] = [float(ml), float(mh)]
    return out


def newey_west(x: np.ndarray, lag: int | None = None) -> dict:
    x = np.asarray(x, dtype=float)
    n = len(x)
    if n < 3:
        return dict(n=n)
    if lag is None:
        lag = int(math.floor(4 * (n / 100) ** (2 / 9)))
    lag = max(0, min(lag, n - 1))
    e = x - x.mean()
    s = e @ e / n
    for j in range(1, lag + 1):
        s += 2 * (1 - j / (lag + 1)) * (e[j:] @ e[:-j]) / n
    se = math.sqrt(max(s, 0) / n)
    t = x.mean() / se if se > 0 else float("nan")
    return dict(n=n, mean=float(x.mean()), se_hac=se, se_iid=float(x.std(ddof=1) / math.sqrt(n)), lag=lag, t=t,
                p_two_sided=norm_two_sided(t) if se > 0 else None)


def acf(x: np.ndarray, nlags: int = 10) -> list[float]:
    x = np.asarray(x, dtype=float)
    e = x - x.mean()
    d = e @ e
    return [float(e[k:] @ e[:-k] / d) if d > 0 and k < len(x) else float("nan") for k in range(1, nlags + 1)]


def mcnemar_exact(a_correct: np.ndarray, b_correct: np.ndarray) -> dict:
    a, b = np.asarray(a_correct, bool), np.asarray(b_correct, bool)
    n01, n10 = int(np.sum(~a & b)), int(np.sum(a & ~b))
    n = n01 + n10
    return dict(a_only=n10, b_only=n01, p_two_sided=binom_two(min(n01, n10), n, 0.5) if n else 1.0)


def bh(ps: list) -> list:
    idx = [i for i, p in enumerate(ps) if p is not None]
    m = len(idx)
    out = [None] * len(ps)
    order = sorted(idx, key=lambda i: ps[i])
    prev = 1.0
    for rank in range(m, 0, -1):
        i = order[rank - 1]
        prev = min(prev, ps[i] * m / rank)
        out[i] = prev
    return out


def holm(ps: list) -> list:
    idx = [i for i, p in enumerate(ps) if p is not None]
    m = len(idx)
    out = [None] * len(ps)
    order = sorted(idx, key=lambda i: ps[i])
    run = 0.0
    for rank, i in enumerate(order):
        run = max(run, min(1.0, ps[i] * (m - rank)))
        out[i] = run
    return out
