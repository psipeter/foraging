"""scripts/cx2_curves.py: the returns table of a paired occasions curve, and the participants' configurations."""

import numpy as np

import cx2_curves as cv


def rows_for(errors_by_k):
    return [{"map": "medium", "check": "weights", "sigma": 0.25, "rep": float(r), "config": "occasions", "k": float(k), "pairs": 16.0, "error": e[k - 1]} for r, e in enumerate(errors_by_k) for k in range(1, 6)]


def test_a_flat_curve_has_returns_near_zero_and_a_steep_one_positive():
    steep = rows_for([[0.5, 0.4, 0.3, 0.2, 0.1] for _ in range(20)])
    flat = rows_for([[0.1, 0.1, 0.1, 0.1, 0.1] for _ in range(20)])
    assert all(lo > 0.05 for _, _, _, lo, _ in cv.returns(steep, "medium", "weights", 0.25))
    assert all(d == 0.0 and lo == 0.0 and hi == 0.0 for _, _, d, lo, hi in cv.returns(flat, "medium", "weights", 0.25))


def test_error_is_the_checks_own_parameter():
    theta0, hat = np.array([0.2, 0.0, 0.4, 0.5]), np.array([0.2, 0.1, 0.1, 0.9])
    assert cv.error_of("region", theta0, hat) == 0.1 and abs(cv.error_of("weights", theta0, hat) - 0.3) < 1e-12 and abs(cv.error_of("conjunction", theta0, hat) - 0.4) < 1e-12


def test_one_participant_gives_the_occasions_curve_the_pair_sweep_and_the_ablations():
    rows = cv.one(("medium", "region", 0.25, 0))
    configs = [(r["config"], int(r["k"]), int(r["pairs"])) for r in rows]
    assert configs == [("occasions", k, 16) for k in range(1, 6)] + [("pairs", 5, 4), ("pairs", 5, 8), ("grid_only", 5, 0), ("pairs_only", 5, 16)]
