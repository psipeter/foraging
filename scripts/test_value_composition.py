"""scripts/value_composition.py: the decomposition of a map into main effects and a conjunction, on maps that state their own composition (no shipped session is named)."""

import numpy as np
import pytest

import value_composition as vc
import value_maps


def test_the_terms_add_up_and_the_variances_split_exactly():
    r = np.exp(-((vc.S - 0.3) ** 2 + (vc.C - 0.7) ** 2) / 0.05) + vc.S
    f, g, h, share = vc.decompose(r)
    assert r.mean() + f + g + h == pytest.approx(r)
    assert r.var() == pytest.approx(np.mean(f ** 2) + np.mean(g ** 2) + np.mean(h ** 2))
    assert share.sum() == pytest.approx(1.0)
    assert np.abs(h.mean(axis=0)).max() < 1e-12 and np.abs(h.mean(axis=1)).max() < 1e-12               # the conjunction has no main effect left in it


def test_an_additive_map_has_no_conjunction_and_its_weights_are_the_slopes():
    comp = vc.composition(2.0 * vc.S + vc.C)
    assert comp["share_h"] == pytest.approx(0.0, abs=1e-12) and comp["interaction"] == pytest.approx(0.0, abs=1e-12)
    assert comp["share_f"] == pytest.approx(0.8) and comp["share_g"] == pytest.approx(0.2)
    assert comp["omega"] == pytest.approx(0.8) and comp["amp_ratio"] == pytest.approx(2.0)


def test_a_saddle_is_all_conjunction():
    comp = vc.composition((vc.S - 0.5) * (vc.C - 0.5))
    assert comp["share_h"] == pytest.approx(1.0) and comp["share_f"] == pytest.approx(0.0, abs=1e-12)


def test_swapping_the_features_swaps_the_weighting():
    r = 3.0 * np.exp(-((vc.S - 0.3) ** 2) / 0.05) + np.exp(-((vc.C - 0.7) ** 2) / 0.05)
    a, b = vc.composition(r), vc.composition(r.T)
    assert a["omega"] == pytest.approx(1 - b["omega"]) and a["share_h"] == pytest.approx(b["share_h"])


def test_the_interaction_agrees_with_the_value_map_modules_descriptor_and_finds_the_peak():
    for m in (value_maps.gaussian(0.4, 0.6, 0.15, 2.0), value_maps.gaussian(0.5, 0.5, 0.3, 1.0)):
        r = m.evaluate(vc.S, vc.C)
        comp = vc.composition(r)
        assert comp["interaction"] == pytest.approx(value_maps.descriptors(vc.AX, r)["interaction"], abs=1e-9)
        assert comp["share_f"] + comp["share_g"] + comp["share_h"] == pytest.approx(1.0)
    assert vc.composition(value_maps.gaussian(0.4, 0.6, 0.15, 2.0).evaluate(vc.S, vc.C))["peak_shape"] == pytest.approx(0.4, abs=0.02)


def test_a_constant_map_has_no_shares_and_a_pure_main_effect_map_no_colour_share():
    comp = vc.composition(np.ones((vc.GRID, vc.GRID)))
    assert np.isnan(comp["share_f"]) and comp["omega"] == 0.5
    assert vc.composition(vc.S + 0.0 * vc.C)["share_g"] == pytest.approx(0.0, abs=1e-12)
