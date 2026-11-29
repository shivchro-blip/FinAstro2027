"""Nitya Yoga statistics against known values."""
import math

import numpy as np

from nitya_yoga import stats as S


def test_wilson_known_values():
    lo, hi = S.wilson_ci(50, 100)
    assert abs(lo - 0.4038) < 1e-4 and abs(hi - 0.5962) < 1e-4
    lo, hi = S.wilson_ci(0, 10)
    assert lo == 0 and abs(hi - 0.2775) < 1e-4
    assert S.wilson_ci(0, 0) == (None, None)


def test_binomial_tails():
    assert abs(S.binom_sf(60, 100) - 0.028444) < 1e-5
    assert abs(S.binom_two(60, 100) - 0.056888) < 1e-5
    assert S.binom_sf(0, 5) == 1.0 and abs(S.binom_sf(5, 5) - 1 / 32) < 1e-12


def test_poisson_binomial_equals_binomial_for_equal_p():
    assert abs(S.poisson_binomial_p(60, [0.5] * 100) - S.binom_two(60, 100)) < 1e-9


def test_bh_and_holm():
    ps = [0.01, 0.04, 0.03, 0.5, None]
    assert [round(x, 4) for x in S.bh(ps)[:4]] == [0.04, 0.0533, 0.0533, 0.5] and S.bh(ps)[4] is None
    assert [round(x, 4) for x in S.holm(ps)[:4]] == [0.04, 0.09, 0.09, 0.5]


def test_newey_west_lag0_equals_iid():
    x = np.random.default_rng(3).normal(0.1, 1, 500)
    r = S.newey_west(x, 0)
    assert abs(r["se_hac"] - x.std(ddof=0) / math.sqrt(len(x))) < 1e-12
    pos = np.repeat(np.random.default_rng(4).normal(0, 1, 100), 5)          # strongly autocorrelated
    assert S.newey_west(pos, 10)["se_hac"] > S.newey_west(pos, 0)["se_hac"]


def test_cluster_bootstrap_reproducible_and_covers():
    rng = np.random.default_rng(5)
    c = rng.integers(0, 2, 400)
    cl = np.repeat(np.arange(100), 4)
    a, b = S.cluster_bootstrap(c, cl, 500, 9), S.cluster_bootstrap(c, cl, 500, 9)
    assert a == b and a["ci95"][0] <= c.mean() <= a["ci95"][1] and a["clusters"] == 100


def test_acf_and_mcnemar():
    assert abs(S.acf(np.array([1, -1] * 50), 1)[0] + 0.99) < 0.02
    m = S.mcnemar_exact(np.array([1, 1, 1, 0, 0, 1]), np.array([0, 0, 1, 0, 1, 1]))
    assert (m["a_only"], m["b_only"]) == (2, 1) and m["p_two_sided"] == 1.0
