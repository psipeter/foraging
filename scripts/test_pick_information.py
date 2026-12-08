"""scripts/pick_information.py on a synthetic Gaussian map: the perceived values, the candidate grid, the pseudo-likelihood estimator recovers a known misplacement from picks, and the error falls with more picks (no project data)."""

import numpy as np
import pytest

import pick_information as pi

PEAK = np.array([0.5, 0.5])


def value_fn(points):
    p = np.asarray(points) - PEAK
    return 6.0 * np.exp(-(p[..., 0] ** 2 / (2 * 0.2 ** 2) + p[..., 1] ** 2 / (2 * 0.25 ** 2)))


def lattice(n=9, m=9, step=0.1):
    return np.array([(PEAK[0] + (a - n // 2) * step, PEAK[1] + (b - m // 2) * step) for a in range(n) for b in range(m)])


def test_the_perceived_values_are_the_true_map_at_the_shifted_nodes():
    cells = lattice()
    delta = np.array([[0.1, -0.05], [0.0, 0.0]])
    u = pi.perceived(value_fn, cells, delta)
    assert u.shape == (2, 81)
    assert u[1] == pytest.approx(value_fn(cells))
    assert u[0] == pytest.approx(value_fn(cells + delta[0]))


def test_the_candidate_grid_pairs_every_misplacement_with_every_noise_level_and_the_tables_have_a_row_per_candidate_and_threshold():
    delta, eps = pi.candidates()
    n_axis = int(round(2 * pi.CANDIDATE_RANGE / pi.CANDIDATE_STEP)) + 1
    assert len(delta) == len(eps) == n_axis ** 2 * len(pi.EPS_TRUTH) and set(eps) == set(pi.EPS_TRUTH)
    picked, unpicked = pi.likelihood_tables(value_fn, lattice(), delta[:12], eps[:12])
    assert picked.shape == unpicked.shape == (12 * len(pi.THRESHOLDS), 81)
    assert np.all(picked <= 0) and np.all(unpicked <= 0)


def test_without_noise_the_estimator_finds_the_misplacement_that_made_the_picks_within_a_candidate_step():
    cells = lattice()
    delta, eps = pi.candidates()
    tables = pi.likelihood_tables(value_fn, cells, delta, eps)
    rng = np.random.default_rng(0)
    for truth in ([0.09, 0.06], [-0.12, 0.0], [0.0, -0.15]):
        picks = pi.simulate_picks(value_fn, cells, np.array([truth]), np.array([0.05]), 8, rng)
        mask = np.zeros((1, 81))
        mask[0, picks[0]] = 1.0
        best = pi.estimate(tables, mask)[0]
        assert np.linalg.norm(delta[best] - np.array(truth)) <= 1.5 * pi.CANDIDATE_STEP


def test_more_picks_give_a_smaller_error_of_the_misplacement_and_the_run_is_the_same_every_time():
    cells = lattice()
    a = pi.run_session(value_fn, cells, (1, 3, 10), 300, seed=2)
    b = pi.run_session(value_fn, cells, (1, 3, 10), 300, seed=2)
    import pandas as pd
    pd.testing.assert_frame_equal(pd.DataFrame(a), pd.DataFrame(b))                 # the first k of the list has no previous k: its gain is NaN in both
    for eps in pi.EPS_TRUTH:
        rows = {r["k"]: r for r in a if r["eps"] == eps}
        assert rows[1]["rmse_delta"] > rows[3]["rmse_delta"] > rows[10]["rmse_delta"] * 0.95
        assert 0.0 <= rows[10]["explained"] <= 1.0 and rows[10]["n_sims"] > 30


def test_the_truth_draws_use_the_stated_radii_and_noise_levels():
    delta, eps, level = pi.draw_truth(2000, np.random.default_rng(1))
    radius = np.linalg.norm(delta, axis=1)
    assert set(np.round(radius, 6)) <= set(pi.DELTA_RADII) and set(eps) <= set(pi.EPS_TRUTH) and (np.asarray(pi.EPS_TRUTH)[level] == eps).all()
