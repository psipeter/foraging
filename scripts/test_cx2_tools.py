"""scripts/cx2_tools.py: the item sets (fixed, structured as described), the noise-free responses, and the likelihoods."""

import numpy as np
import pytest

import cx2_maps
import cx2_pool as pool
import cx2_tools as tools


def terms(name):
    return pool.Terms(cx2_maps.MAPS[name])


def design(tool, **kw):
    base = {"binary": {"tool": "binary", "family": "mixed", "n": 16}, "estimate": {"tool": "estimate", "family": "mixed", "n": 16},
            "topk": {"tool": "topk", "m": 9, "k": 5, "window": "full"}, "morph": {"tool": "morph", "dof": 1, "n": 4, "axis": "both", "values": "conditional"}}[tool]
    return {**base, **kw}


def test_item_sets_are_reproducible_and_depend_only_on_the_map_design_and_seed():
    t = terms("medium")
    for tool in tools.TOOLS:
        a, b = tools.make_items(t, design(tool), 3), tools.make_items(t, design(tool), 3)
        assert np.array_equal(a.points, b.points)
    assert not np.array_equal(tools.make_items(t, design("binary"), 3).points, tools.make_items(t, design("binary"), 4).points)


def test_weights_pairs_are_trade_offs_with_a_small_conjunction_and_hard_has_none():
    t = terms("easy")
    pairs = tools.binary_pairs(t, "weights", 16, np.random.default_rng(0))
    a, b = pairs[:, 0], pairs[:, 1]
    df, dg, dh = t.f(a) - t.f(b), t.g(a) - t.g(b), t.h(a) - t.h(b)
    assert (df * dg < 0).all() and (abs(dh) <= 0.25 * np.minimum(abs(df), abs(dg)) + 1e-12).all()
    with pytest.raises(tools.NotApplicable):
        tools.binary_pairs(terms("hard"), "weights", 8, np.random.default_rng(0))


@pytest.mark.parametrize("name", ["easy", "medium"])
def test_weights_pairs_split_the_shape_heavy_and_colour_heavy_beliefs_by_the_floor(name):
    t = terms(name)
    pairs = tools.binary_pairs(t, "weights", 8, np.random.default_rng(1))
    heavy = [t.rescaled(t.combine(**{k: tools.WEIGHT_CHECK_K})) for k in ("kf", "kg")]
    d = [h(pairs[:, 0]) - h(pairs[:, 1]) for h in heavy]
    assert (abs(d[0] - d[1]) >= tools.MIN_WEIGHT_SPLIT * t.sd - 1e-12).all()


def test_conjunction_quartets_have_a_larger_interaction_contrast_than_random_ones():
    t = terms("medium")
    q = tools._quartets(t, 6, np.random.default_rng(0))
    v = t.value(q)
    chosen = abs(v[:, 0] - v[:, 1] - v[:, 2] + v[:, 3])
    r = np.random.default_rng(1).random((6, 4, 2))
    rv = t.value(r)
    assert chosen.mean() > 1.5 * abs(rv[:, 0] - rv[:, 1] - rv[:, 2] + rv[:, 3]).mean()
    pairs = tools.binary_pairs(t, "conjunction", 6, np.random.default_rng(0))
    assert pairs.shape == (6, 2, 2) and np.allclose(pairs[0, 0, 1], pairs[0, 1, 1])             # a pair of a quartet differs in shape only (same colour)


def test_an_odd_number_of_quartet_pairs_is_refused_and_a_shortfall_is_not_silent(monkeypatch):
    t = terms("medium")
    with pytest.raises(ValueError):
        tools.binary_pairs(t, "conjunction", 5, np.random.default_rng(0))
    monkeypatch.setattr(tools, "clear_of", lambda a, b, avoid, separation=0.05: np.zeros(len(a), dtype=bool))            # every candidate pair is too close to an earlier one
    with pytest.raises(tools.NotApplicable):
        tools._pairs_random(t, 10, np.random.default_rng(0), avoid=[[[0, 0], [1, 1]]])


def test_item_counts_and_shapes():
    t = terms("medium")
    assert tools.make_items(t, design("estimate", n=8, family="random"), 0).points.shape == (8, 2)
    assert tools.make_items(t, design("estimate", n=8, family="conjunction"), 0).points.shape == (8, 2)
    assert tools.make_items(t, design("binary", n=8, family="mixed"), 0).points.shape == (8, 2, 2)
    grid = tools.make_items(t, design("topk", m=7, k=3, window="centre"), 0)
    assert grid.points.shape == (49, 2) and grid.points.min() >= 0.25 and grid.points.max() <= 0.75 and grid.k == 3


def test_morphs_freeze_one_feature_or_none():
    t = terms("hard")
    one = tools.make_items(t, design("morph", axis="shape", values="spread", n=3), 0).points
    assert one.shape == (3, 11, 2) and all(np.unique(m[:, 0]).size == 1 for m in one) and sorted(float(m[0, 0]) for m in one) == [0.2, 0.5, 0.8]
    two = tools.make_items(t, design("morph", dof=2, n=2, axis="both", values="none"), 0).points
    assert two.shape == (2, 121, 2)
    cond = tools.make_items(t, design("morph", axis="colour", values="conditional", n=2), 0).points
    best = [m[np.argmax(t.value(m)), 0] for m in cond]                                         # the best shape at each frozen colour: the XOR flips it
    assert abs(best[0] - best[1]) >= 0.5


def test_without_noise_the_responses_follow_the_belief(monkeypatch):
    monkeypatch.setattr(tools, "ESTIMATE_RESPONSE_SD", 0.0)            # the slider's own noise is also off
    t = terms("easy")                                                                       # a map whose best bushes and positions are not tied
    belief = t.value
    for tool in ("binary", "estimate", "topk", "morph"):
        items = tools.make_items(t, design(tool), 0)
        r = tools.respond(items, belief, 1e-12, np.random.default_rng(0), 3)
        assert np.allclose(r, r[0], atol=1e-9), tool
    items = tools.make_items(t, design("binary"), 0)
    assert (tools.respond(items, belief, 1e-12, np.random.default_rng(0), 1)[0] == (belief(items.points[:, 0]) > belief(items.points[:, 1]))).all()
    items = tools.make_items(t, design("topk"), 0)
    x = tools.respond(items, belief, 1e-12, np.random.default_rng(0), 1)[0]
    assert x.sum() == items.k and set(np.flatnonzero(x)) == set(np.argsort(-belief(items.points))[:items.k])
    items = tools.make_items(t, design("morph"), 0)
    idx = tools.respond(items, belief, 1e-12, np.random.default_rng(0), 1)[0]
    assert (idx == belief(items.points).argmax(axis=1)).all()


def test_the_truth_is_the_likelier_belief_for_its_own_responses_with_every_tool():
    t = terms("medium")
    wrong = t.combine(kh=0.0)
    grid = tools.SIGMA_GRID * t.sd
    for tool in tools.TOOLS:
        d = design(tool, n=32) if tool in ("binary", "estimate") else design(tool)
        items = tools.make_items(t, d, 0)
        resp = tools.respond(items, t.value, 0.1 * t.sd, np.random.default_rng(1), 30)
        ll = tools.loglik(items, [t.value, wrong], resp, grid)
        assert ll.shape == (30, 2, len(grid))
        best = ll.max(axis=2)
        assert (best[:, 0] > best[:, 1]).mean() > 0.8, tool


def test_identical_beliefs_have_identical_likelihoods():
    t = terms("easy")
    same = [t.value, t.combine(kh=0.0)]                    # the easy map has no conjunction
    grid = tools.SIGMA_GRID * t.sd
    for tool in tools.TOOLS:
        items = tools.make_items(t, design(tool), 0)
        resp = tools.respond(items, t.value, 0.25 * t.sd, np.random.default_rng(1), 5)
        ll = tools.loglik(items, same, resp, grid)
        assert np.allclose(ll[:, 0], ll[:, 1], atol=1e-6)


def test_clear_of_excludes_pairs_near_an_earlier_pair_either_way_round():
    earlier = np.array([[[0.3, 0.3], [0.6, 0.6]]])
    a = np.array([[0.31, 0.3], [0.6, 0.61], [0.9, 0.9]])
    b = np.array([[0.6, 0.59], [0.3, 0.3], [0.1, 0.1]])
    assert tools.clear_of(a, b, earlier).tolist() == [False, False, True]
    assert tools.clear_of(a, b, None).all()
