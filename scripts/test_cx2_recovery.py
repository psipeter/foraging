"""scripts/cx2_recovery.py: the belief family contains the true map, the fit recovers clear parameters and the likelihood prefers the true belief."""

import numpy as np
import pytest

import cx2_recovery as rec


@pytest.fixture(scope="module")
def medium():
    return rec.model("medium")


def test_the_family_at_the_true_parameters_is_the_true_map(medium):
    pts = medium.nodes[0]
    assert np.allclose(medium.values(np.array([[0.0, 0.0, 0.0, 1.0]]), pts)[0], medium.terms.value(pts))


def test_a_shift_moves_the_map_and_lam_zero_drops_the_interaction(medium):
    p = np.array([[0.5, 0.5], [0.6, 0.7]])
    shifted = medium.values(np.array([[0.1, 0.0, 0.0, 1.0]]), p)[0]
    assert np.allclose(shifted, medium.terms.value(p - [0.1, 0.0]))
    additive = medium.values(np.array([[0.0, 0.0, 0.0, 0.0]]), p)[0]
    assert not np.allclose(additive, medium.terms.value(p))


def test_the_true_belief_is_more_likely_than_a_distant_one(medium):
    rng = np.random.default_rng(0)
    data = medium.respond(np.array([0.0, 0.0, 0.0, 1.0]), 0.1, rng)
    ll = medium.loglik(np.array([[0.0, 0.0, 0.0, 1.0], [0.3, 0.3, 0.0, 1.0]]), [0.1], data)[:, 0]
    assert ll[0] > ll[1]


def test_a_clear_participant_is_recovered(medium):
    rng = np.random.default_rng(1)
    theta = np.array([0.15, -0.1, 0.4, 1.0])
    hat, sigma, _ = medium.fit(medium.respond(theta, 0.1, rng))
    assert abs(hat[0] - 0.15) < 0.1 and abs(hat[1] + 0.1) < 0.1 and abs(hat[2] - 0.4) < 0.3 and 0.05 < sigma < 0.3


def test_a_fixed_parameter_is_held_and_cannot_improve_the_fit(medium):
    rng = np.random.default_rng(2)
    data = medium.respond(np.array([0.2, 0.0, 0.0, 1.0]), 0.1, rng)
    free = medium.fit(data)
    held = medium.fit(data, fixed={0: 0.0, 1: 0.0})
    assert held[0][0] == 0.0 and held[0][1] == 0.0 and held[2] <= free[2] + 1e-6


def test_easy_has_no_interaction_to_estimate():
    easy = rec.model("easy")
    assert easy.var[2] == pytest.approx(0.0, abs=1e-12)
    assert not rec.applicable("hard", "weights") and rec.applicable("easy", "conjunction")


def test_a_listed_occasion_and_a_pair_subset_select_the_same_data_as_a_slice(medium):
    rng = np.random.default_rng(3)
    data = medium.respond(np.array([0.0, 0.0, 0.0, 1.0]), 0.25, rng)
    th = np.array([[0.0, 0.0, 0.0, 1.0]])
    assert np.allclose(medium.loglik(th, [0.25], data, occ=[2]), medium.loglik(th, [0.25], data, occasions=1, start=2))
    assert np.allclose(medium.loglik(th, [0.25], data, occ=[0, 1, 2]), medium.loglik(th, [0.25], data, occasions=3))
    few = medium.loglik(th, [0.25], data, grid=False, pair_idx=[0, 1, 2, 3])
    assert few[0, 0] > medium.loglik(th, [0.25], data, grid=False)[0, 0]                      # fewer pairs: fewer log-probabilities to add, so a higher (less negative) total
