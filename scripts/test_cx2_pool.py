"""scripts/cx2_pool.py: beliefs interpolate the map, the candidates of each goal are what the spec says, and the seeds are stable."""

import numpy as np
import pytest

import cx2_maps
import cx2_pool as pool
import value_composition as vc


def terms(name):
    return pool.Terms(cx2_maps.MAPS[name])


def test_a_belief_equals_its_grid_at_the_nodes_and_interpolates_between_them():
    b = pool.Belief(vc.S + 2 * vc.C)
    assert b(np.array([[0.3, 0.7]])) == pytest.approx([0.3 + 1.4])
    assert b(np.array([[0.123, 0.456]])) == pytest.approx([0.123 + 2 * 0.456])           # a plane is reproduced exactly by bilinear interpolation
    assert b(np.array([[1.5, -0.5]])) == pytest.approx([1.0])                           # outside the plane: edge values held


def test_the_terms_add_up_to_the_map_and_the_true_belief_is_the_map():
    t = terms("medium")
    pts = np.random.default_rng(0).random((50, 2))
    assert t.mu + t.f(pts) + t.g(pts) + t.h(pts) == pytest.approx(t.value(pts), abs=1e-9)
    assert t.value(np.stack([vc.S, vc.C], axis=-1)) == pytest.approx(t.r)                 # at the grid nodes the belief is the map


def test_each_goal_has_its_candidates_and_truth_is_the_map():
    t = terms("medium")
    assert set(pool.candidates(t, "region", 0.2)) == {"truth"} | {f"shift{k}" for k in range(8)}
    assert set(pool.candidates(t, "weights", 1.5)) == {"truth", "shape_heavy", "colour_heavy"}
    assert set(pool.candidates(t, "conjunction", 0.5)) == {"truth", "additive", "partial"}
    assert np.array_equal(pool.candidates(t, "weights", 1.5)["truth"].grid, t.r)
    with pytest.raises(ValueError):
        pool.candidates(t, "other", 1.0)


def test_the_candidates_are_the_beliefs_they_are_named_for():
    t = terms("medium")
    c = pool.candidates(t, "conjunction", 1.0)
    assert np.allclose(c["partial"].grid, c["truth"].grid)                              # lam = 1 is the truth
    assert not np.allclose(c["additive"].grid, c["truth"].grid)
    assert np.allclose(c["additive"].grid, t.mu + t.F + t.G)
    w = pool.candidates(t, "weights", 1.5)
    for name, raw in (("shape_heavy", t.combine(kf=1.5)), ("colour_heavy", t.combine(kg=1.5))):
        assert w[name].grid.std() == pytest.approx(t.sd) and w[name].grid.mean() == pytest.approx(t.mu)           # the heavy belief keeps the truth's spread about its mean ...
        assert np.corrcoef(w[name].grid.ravel(), raw.grid.ravel())[0, 1] == pytest.approx(1.0)                     # ... and is otherwise the reweighted map
    shifted = pool.candidates(t, "region", 0.2)["shift0"]
    assert shifted(np.array([[0.5, 0.5]])) == pytest.approx(t.value(np.array([[0.3, 0.5]])))            # the belief at p is the truth at p - d


def test_the_additive_map_has_nothing_for_the_conjunction_goal_to_tell_apart():
    t = terms("easy")
    c = pool.candidates(t, "conjunction", 0.5)
    assert np.allclose(c["additive"].grid, c["truth"].grid, atol=1e-9) and np.allclose(c["partial"].grid, c["truth"].grid, atol=1e-9)
    assert pool.is_null("easy", "conjunction") and not pool.applies("hard", "weights")


def test_seeds_are_stable_integers():
    assert pool.seed_of("a", 1, 0.25) == pool.seed_of("a", 1, 0.25) != pool.seed_of("a", 1, 0.5)
    assert isinstance(pool.seed_of("x"), int)
