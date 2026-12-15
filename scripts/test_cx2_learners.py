"""scripts/cx2_learners.py and cx2_learner_analysis.py: the roster and jobs, the adapter that makes a learner answer the battery, the labels, and the helpers of the analysis."""

import numpy as np
import pytest

import cx2_learner_analysis as la
import cx2_learners as cl


def fake_run(lattice_shift=0.0, seed=0):
    """A run whose critic predicts the items' true values plus a constant (so every answer is right when sigma is 0)."""
    rng = np.random.default_rng(seed)
    node_values, left_values, right_values = rng.random((5, 81)), rng.random((5, 16)), rng.random((5, 16))
    return {"lattice": rng.random((39, cl.LATTICE_N ** 2)) + lattice_shift, "nodes": node_values + 1.0, "left": left_values + 1.0, "right": right_values + 1.0,
            "node_values": node_values, "left_values": left_values, "right_values": right_values, "windows": np.zeros(20), "meta": {"learner": "delta", "map": "medium"}}


def test_the_roster_has_the_four_learners_and_two_are_separable():
    assert set(cl.roster()) == set(cl.LEARNERS) and cl.SEPARABLE == ("delta", "gp_add")


def test_the_jobs_are_every_learner_session_world_and_repetition():
    todo = cl.jobs(3, 2, 300.0)
    assert len(todo) == 4 * 3 * 3 * 2 and {j[0] for j in todo} == set(cl.LEARNERS) and sum(cl.EXTRA_SEEDS <= j[2] < cl.EXTRA_SEEDS + 100 for j in todo) == 4 * 3 * 2 * 2


def test_a_noise_free_learner_that_predicts_the_values_answers_everything_right():
    data, grid_points, pair_points = la.answer(fake_run(), 0.0, np.random.default_rng(0))
    assert data[0].sum(axis=1).tolist() == [la.K] * 5 and data[1].shape == (5, 16)
    assert np.allclose(grid_points, la.GRID_POINTS) and np.allclose(pair_points, la.CAP)                    # 16 pairs x 10 = 160, capped at 150


def test_a_learner_that_knows_nothing_answers_at_chance():
    run = fake_run()
    run["nodes"], run["left"], run["right"] = np.zeros((5, 81)), np.zeros((5, 16)), np.zeros((5, 16))
    totals = [la.answer(run, 0.0, np.random.default_rng(s))[2].mean() for s in range(40)]
    assert 40.0 < np.mean(totals) < 110.0                                                                  # about half of 16 pairs right, minus the 150 cap's effect


def test_the_labels_separate_still_learning_from_converged_wrong_and_converged_right():
    def curve(r270, r_inf):
        c = np.full(39, r_inf)
        c[la.SESSION_INDEX[-1]] = r270
        return c
    assert la.labels(curve(0.80, 0.99))[2:] == (True, False)                      # still improving
    assert la.labels(curve(0.80, 0.82))[2:] == (False, True)                      # stopped short of the truth
    assert la.labels(curve(0.98, 0.99))[2:] == (False, False)                     # got there


def test_auc_is_one_for_a_perfect_score_half_for_ties_and_nan_without_a_class():
    assert la.auc([3, 4, 1, 2], [True, True, False, False]) == 1.0
    assert la.auc([1, 1, 1, 1], [True, True, False, False]) == 0.5
    assert np.isnan(la.auc([1, 2], [True, True]))


def test_the_split_half_rule_scores_a_separating_feature_high_and_needs_both_classes():
    rows = [{"seed": s, "x": float(label) + 0.01 * s, "y": float(label)} for s in range(8) for label in (0, 1)]
    assert la.split_rule(rows, "x", "y") == pytest.approx(1.0)
    assert np.isnan(la.split_rule([dict(r, y=0.0) for r in rows], "x", "y"))


def test_a_scripted_learner_gains_lam_with_time_and_a_slow_one_is_still_learning():
    fast, slow = la.scripted("medium", 60.0, 0.1, 0), la.scripted("medium", 1000.0, 0.1, 0)
    assert fast["critic_lam_4"] > 0.98 and fast["still"] == 0.0 and slow["critic_lam_4"] < 0.3 and slow["still"] == 1.0
    assert slow["lam_4"] > slow["lam_0"] - 0.3                                   # the fitted lam does not fall while the true one rises


def test_the_lattice_runs_from_zero_to_one_on_both_features_and_the_prefix_names_are_in_session_order():
    pts = cl.lattice_points()
    assert pts.shape == (cl.LATTICE_N ** 2, 2) and pts.min() == 0.0 and pts.max() == 1.0 and la.SESSION_INDEX == [0, 2, 4, 6, 8]


def test_the_auc_gain_is_positive_for_a_better_feature_and_zero_for_the_same_one():
    rows = [{"a": float(y) * 0.2 + 0.5 * (i % 3), "b": float(y) * 1.0 + 0.1 * (i % 3), "sep": 1 - y, "seed": i} for i in range(60) for y in (0, 1)]
    a, b, d, lo, hi = la.auc_gain(rows, "a", "b", "sep", 0)
    assert b > a and d > 0 and lo > 0
    assert la.auc_gain(rows, "b", "b", "sep", 0)[2] == 0.0
