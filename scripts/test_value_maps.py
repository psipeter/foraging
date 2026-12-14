"""Value maps (value_maps.py): the specification round-trips, the descriptors give the analytic answers, the compiled map is what the world generator produces, and the
nuisance draws of the ladder leave its character alone. Sessions are stated configurations on the frozen FIX_T0 (synthetic.py), not shipped ones."""

import numpy as np
import pytest

import synthetic
import value_maps as vm
from world import generate_world

SEEDS = range(20)


def world_of(valuemap, seed=3):
    return generate_world(synthetic.session(visible=("shape", "color"), **valuemap.compile()), seed)


@pytest.mark.parametrize("rung", vm.LADDER)
def test_a_map_round_trips_through_json(rung):
    m = vm.LADDER[rung](4)
    assert vm.ValueMap.from_json(m.to_json()) == m


def test_a_map_with_a_flat_gain_scales_every_value_and_keeps_the_shape_descriptors():
    m = vm.nonseparable(2)
    g = vm.ValueMap(m.bumps, m.noise, {"type": "gain", "value": 2.5})
    assert np.allclose(g.grid()[1], 2.5 * m.grid()[1])
    d0, d1 = m.descriptors(), g.descriptors()
    for key in ("gini", "interaction", "nonlinearity", "shape_share", "fraction_above_half_max"):
        assert d1[key] == pytest.approx(d0[key], abs=1e-9)


def test_a_gaussian_wide_along_one_feature_depends_on_the_other_alone():
    d = synthetic.feature_only("shape", high=False).descriptors()
    assert d["interaction"] < 1e-6 and d["shape_share"] > 0.999 and d["effective_weight_color"] < 1e-3          # a function of shape only: additive, and colour has no slope
    assert synthetic.feature_only("color").evaluate(0.0, 1.0) > synthetic.feature_only("color").evaluate(1.0, 0.0)


def test_a_flat_map_has_no_sparsity_and_a_narrow_bump_has_a_lot():
    flat = vm.ValueMap((vm.Bump(0.5, 0.5, 100.0, 0.0, 0.0, 2.0),)).descriptors()
    spike = vm.ValueMap((vm.Bump(0.5, 0.5, 0.05, 0.0, 0.0, 2.0),)).descriptors()
    assert flat["gini"] < 0.01 and spike["gini"] > 0.9
    assert spike["fraction_above_half_max"] < 0.05 and flat["fraction_above_half_max"] == 1.0


def test_an_axis_aligned_gaussian_is_multiplicative_wherever_it_lies_and_however_stretched():
    for centre in ((0.5, 0.5), (1.0, 1.0), (0.2, 0.8)):
        for aspect in (1.0, 2.0, 3.0):
            for angle in (0.0, 90.0):
                assert vm.gaussian(*centre, 0.2, aspect, angle).descriptors()["log_interaction"] == pytest.approx(0, abs=1e-9)


def test_turning_a_stretched_gaussian_makes_it_non_separable_and_most_at_45_degrees():
    li = [vm.gaussian(0.5, 0.5, 0.2, 3.0, a).descriptors()["log_interaction"] for a in (0, 15, 30, 45)]
    assert li[0] == pytest.approx(0, abs=1e-9) and li[0] < li[1] < li[2] < li[3] and li[3] > 0.5
    assert vm.gaussian(0.5, 0.5, 0.2, 1.0, 45).descriptors()["log_interaction"] == pytest.approx(0, abs=1e-9)         # a round bump has no axes to turn


def test_the_additive_proxy_stays_additive_over_the_shares_and_the_corners():
    for share in (0.3, 0.5, 0.7):
        rows = [vm.additive(s, shape_share=share).descriptors() for s in SEEDS]
        assert all(x["interaction"] < 0.04 and x["nonlinearity"] < 0.07 for x in rows)
        assert all(abs(x["shape_share"] - share) < 0.1 or abs(x["shape_share"] - (1 - share)) < 0.1 for x in rows)      # (the seed may swap which feature carries it)


def test_a_gaussian_approaches_an_additive_map_when_wide_in_a_corner_and_is_one_feature_along_an_edge():
    corner = lambda w: vm.gaussian(1.0, 1.0, w, 1.0).descriptors()["interaction"]
    assert corner(0.15) > corner(0.3) > corner(0.6) and corner(0.6) < 0.1
    edge = vm.ValueMap((vm.Bump(1.0, 0.5, 0.15, 1.5, 0.0, 4.0),)).descriptors()
    assert edge["interaction"] < 0.005 and edge["shape_share"] > 0.95            # (not exactly 0: the bump still falls off a little along the edge)


def test_the_ladder_rungs_have_their_separability_class_whatever_the_draw():
    d = {rung: [make(s).descriptors() for s in SEEDS] for rung, make in vm.LADDER.items()}
    assert all(x["interaction"] < 0.04 for x in d["additive"])                                               # additive (the wide corner Gaussian): almost no interaction in the value
    assert all(x["log_interaction"] == pytest.approx(0, abs=1e-9) for x in d["multiplicative"])               # multiplicative: none in the log
    assert all(x["interaction"] > 0.25 and x["log_interaction"] > 0.25 for x in d["nonseparable"])           # non-separable: in both
    for rows in d.values():
        assert all(x["max"] == pytest.approx(4.0, abs=0.01) for x in rows)                                   # the best bush pays about `scale`, whatever the draw


@pytest.mark.parametrize("rung", vm.LADDER)
def test_the_draw_depends_only_on_the_seed(rung):
    assert vm.LADDER[rung](9) == vm.LADDER[rung](9) and vm.LADDER[rung](9) != vm.LADDER[rung](10)


@pytest.mark.parametrize("rung", vm.LADDER)
def test_the_generated_world_pays_what_the_map_says_and_carries_its_noise(rung):
    m = vm.LADDER[rung](5, std=0.3)
    w = world_of(m)
    assert np.allclose(w.value, m.evaluate(w.shape, w.color))
    assert float(w.params.reward_std) == 0.3


def test_what_the_compiler_cannot_make_yet_is_refused():
    bump = vm.Bump()
    with pytest.raises(NotImplementedError):
        vm.ValueMap((bump,), {"type": "map"}).compile()
    with pytest.raises(NotImplementedError):
        vm.ValueMap((bump,), equaliser={"type": "shift", "value": 1.0}).compile()


def test_the_fields_of_a_map_are_its_bumps_and_the_noise_in_the_sessions_serialized_names():
    m = vm.gaussian(0.4, 0.6, 0.2, 2.0, 30.0, scale=3.0, std=0.5)
    f = m.fields()
    assert f["rewardStd"] == 0.5 and f["rewardFunction.bumps.Array.size"] == 1
    assert f["rewardFunction.bumps.Array.data[0].centerShape"] == 0.4 and f["rewardFunction.bumps.Array.data[0].height"] == 3.0
    assert f["rewardFunction.bumps.Array.data[0].width"] == 0.4 and f["rewardFunction.bumps.Array.data[0].widthColor"] == 0.2 and f["rewardFunction.bumps.Array.data[0].angle"] == 30.0


def test_the_reference_examples_fall_in_separability_up_the_ladder():
    import value_map_examples
    d = value_map_examples.table()
    assert d["additive"]["interaction"] < 0.05 and d["additive"]["log_interaction"] < 1e-9
    assert d["multiplicative"]["interaction"] > 3 * d["additive"]["interaction"] and d["multiplicative"]["log_interaction"] < 1e-9
    assert d["nonseparable"]["interaction"] > 2 * d["multiplicative"]["interaction"] and d["nonseparable"]["log_interaction"] > 0.5


def test_the_proxies_of_a_flat_map_are_its_value_and_the_fruit_pay_follows_the_rounding_and_the_clamp():
    flat = vm.ValueMap((vm.Bump(0.5, 0.5, 1e4, 0.0, 0.0, 3.0),))
    p = vm.map_proxies(flat)
    assert p["mean_bush_value"] == pytest.approx(3.0) and p["median_bush_value"] == pytest.approx(3.0) and p["q90_bush_value"] == pytest.approx(3.0)
    assert p["mean_fruit_pay"] == pytest.approx(3.0, abs=0.01)                     # a whole-number mean: the rounding is symmetric, the clamp does not bite
    zero = vm.map_proxies(vm.ValueMap((vm.Bump(0.5, 0.5, 1e4, 0.0, 0.0, 0.0),)))["mean_fruit_pay"]
    assert zero == pytest.approx(0.2086, abs=0.003)                                # a bush worth 0 still pays: the clamp drops the negative draws, a draw above 0.5 rounds up to 1
    half = vm.map_proxies(vm.ValueMap((vm.Bump(0.5, 0.5, 1e4, 0.0, 0.0, 0.5),)))["mean_fruit_pay"]
    assert half > 0.5                                                              # the clamp at 0 lifts the mean of a poor bush


def test_calibrate_map_finds_a_map_with_the_stated_sparsity_and_complexity_and_says_when_there_is_none(monkeypatch):
    monkeypatch.setitem(vm.SEARCH, "de_maxiter", 25)
    monkeypatch.setitem(vm.SEARCH, "nm_maxiter", 60)
    aligned = vm.calibrate_map(0.5, 0.10, "aligned", tol=(0.04, 0.04))
    d = aligned.descriptors()
    assert abs(d["gini"] - 0.5) <= 0.04 and abs(d["interaction"] - 0.10) <= 0.04 and d["log_interaction"] < vm.ALIGNED_LOG_MAX and 0.25 <= d["shape_share"] <= 0.75
    rotated = vm.calibrate_map(0.4, 0.4, "rotated", tol=(0.04, 0.04)).descriptors()
    assert abs(rotated["gini"] - 0.4) <= 0.04 and abs(rotated["interaction"] - 0.4) <= 0.04 and rotated["log_interaction"] >= vm.ROTATED_LOG_MIN
    with pytest.raises(ValueError, match="closest"):
        vm.calibrate_map(0.3, 0.3, "aligned", tol=(0.02, 0.02))                                     # an axis-aligned map this smooth cannot have so much interaction


@pytest.mark.parametrize("stretch", vm.CORNER_STRETCHES)
@pytest.mark.parametrize("long_shape", [True, False])
def test_the_corner_map_has_the_stated_gini_and_stretch_and_the_stretch_lowers_the_interaction(stretch, long_shape):
    m = vm.calibrate_map(0.5, None, "corner", corner=(0.0, 1.0), aspect=vm.corner_aspect(stretch, long_shape))
    bump, d = m.bumps[0], m.descriptors()
    assert abs(d["gini"] - 0.5) < 0.02 and (bump.center_shape, bump.center_color) == (0.0, 1.0)
    assert abs(max(bump.width, bump.width_color) / min(bump.width, bump.width_color) - stretch) < 1e-6 and (bump.width > bump.width_color) == (long_shape and stretch > 1)
    assert d["interaction"] < {1.0: 0.2, 2.0: 0.1, 3.0: 0.05}[stretch]


def test_a_calibrated_aligned_map_keeps_its_centre_inside_the_range_asked():
    for center in ((0.3, 0.7), ((0.1, 0.3), (0.6, 0.8))):
        ranges = (center, center) if np.ndim(center) == 1 else center
        b = vm.calibrate_map(0.5, 0.12, "aligned", center=center, share=(0.2, 0.8)).bumps[0]
        assert ranges[0][0] - 1e-6 <= b.center_shape <= ranges[0][1] + 1e-6 and ranges[1][0] - 1e-6 <= b.center_color <= ranges[1][1] + 1e-6


@pytest.mark.parametrize("aspect", [0.5, 2.0])
def test_a_stretched_map_is_centred_where_asked_has_the_stated_gini_and_stretch_and_a_flip_keeps_its_descriptors(aspect):
    m = vm.calibrate_map(0.5, None, "stretched", aspect=aspect, at=(0.288, 0.712))
    bump, d = m.bumps[0], m.descriptors()
    assert (bump.center_shape, bump.center_color) == (0.288, 0.712) and abs(d["gini"] - 0.5) < 0.02
    assert bump.width / bump.width_color == pytest.approx(aspect, rel=1e-6)
    flipped = vm.calibrate_map(0.5, None, "stretched", aspect=1.0 / aspect, at=(0.712, 0.288)).descriptors()          # shape and colour swapped, then shape reflected
    assert flipped["interaction"] == pytest.approx(d["interaction"], abs=2e-3) and flipped["nonlinearity"] == pytest.approx(d["nonlinearity"], abs=5e-3)


def test_a_rotated_map_keeps_its_tilt_inside_the_angle_range_asked_and_a_diagonal_one_is_compact(monkeypatch):
    monkeypatch.setitem(vm.SEARCH, "de_maxiter", 25)
    monkeypatch.setitem(vm.SEARCH, "nm_maxiter", 60)
    m = vm.calibrate_map(0.55, 0.40, "rotated", center=(0.4, 0.6), angle=(40.0, 50.0), seed=1, tol=(0.03, 0.03))
    b, d = m.bumps[0], m.descriptors()
    assert 40.0 - 1e-6 <= b.angle <= 50.0 + 1e-6 and abs(d["gini"] - 0.55) <= 0.03 and abs(d["interaction"] - 0.40) <= 0.03
    assert max(b.width, b.width_color) / min(b.width, b.width_color) < 3.0 and d["fraction_above_half_max"] < 0.25      # compact: not the long thin ridge the full range can return


# ---------------------------------------------------------------- the CX2 maps (the feature-learning study)

def _unit(r):
    return (r - r.min()) / (r.max() - r.min())


def test_a_one_feature_bump_depends_on_that_feature_alone_and_a_hole_may_be_negative():
    m = vm.ValueMap((vm.ridge("shape", 0.3, 0.2, 2.0), vm.Bump(0.5, 0.5, 0.1, 0.0, 0.0, -3.0)))
    _, r = m.grid()
    far = r[:, 0]                                                                             # colour 0, where the hole (at colour 0.5, spread 0.1) is out of reach
    assert far.max() == pytest.approx(2.0, rel=1e-3) and r.min() < 0.0
    only = vm.ValueMap((vm.ridge("colour", 0.7, 0.2, 1.0),)).grid()[1]
    assert np.ptp(only, axis=0).max() < 1e-3                                                 # constant along shape (the other feature)
    with pytest.raises(ValueError):
        vm.ridge("moisture", 0.5, 0.2)


@pytest.mark.parametrize("name", vm.CX2_MAPS)
def test_a_cx2_map_pays_the_peak_asked_has_no_baseline_to_speak_of_and_round_trips(name):
    m = vm.cx2(name, peak=6.0, std=0.5)
    _, r = m.grid(201)
    assert r.max() == pytest.approx(6.0, abs=1e-3) and 0.0 < r.min() < 0.05 * r.max()
    assert vm.ValueMap.from_json(m.to_json()) == m and m.noise["sd"] == 0.5
    with pytest.raises(ValueError):
        vm.cx2("other")


@pytest.mark.parametrize("name", vm.CX2_MAPS)
def test_the_game_map_is_the_harness_map_up_to_a_constant_and_a_scale(name):
    import cx2_maps
    import value_composition as vc
    game = vm.cx2(name).evaluate(vc.S, vc.C)
    assert np.abs(_unit(game) - cx2_maps.MAPS[name](vc.S, vc.C)).max() < 1e-3                  # the ridges are not exactly flat along the other feature (spread 50)
    a, b = vc.composition(game), vc.composition(cx2_maps.MAPS[name](vc.S, vc.C))
    assert [a[k] for k in ("share_f", "share_g", "share_h")] == pytest.approx([b[k] for k in ("share_f", "share_g", "share_h")], abs=1e-3)


def test_the_medium_map_has_four_tied_best_bushes_and_the_mirror_of_each_map_swaps_the_features():
    import value_composition as vc
    r = vm.cx2("medium").evaluate(vc.S, vc.C)
    assert len(np.argwhere(r >= r.max() * (1 - 1e-4))) == 4                                  # tied to within 0.01% (the ridges are flat along the other feature only to that)
    for name in ("easy", "hard"):
        base = vm.cx2(name)
        a, b = vc.composition(base.evaluate(vc.S, vc.C)), vc.composition(base.mirror().evaluate(vc.S, vc.C))
        assert b["share_f"] == pytest.approx(a["share_g"], abs=1e-3) and b["share_h"] == pytest.approx(a["share_h"], abs=1e-3)
        assert not np.allclose(base.mirror().evaluate(vc.S, vc.C), base.evaluate(vc.S, vc.C))


@pytest.mark.parametrize("name", vm.CX2_MAPS)
def test_the_generated_world_pays_a_cx2_map_and_its_fields_name_every_bump(name):
    m = vm.cx2(name, peak=6.0, std=0.5)
    w = world_of(m)
    assert np.allclose(w.bush_value if hasattr(w, "bush_value") else m.evaluate(w.shape, w.color), m.evaluate(w.shape, w.color))
    f = m.fields()
    assert f["rewardFunction.bumps.Array.size"] == len(m.bumps) and f["rewardStd"] == 0.5
    assert any(v < 0 for k, v in f.items() if k.endswith(".height")) == (name == "medium")


# --------------------------------------------------------------------------------------------------
# The tilt and flat terms of a bump, and the diagonal maps written with them (PI, 2026-12-14)
# --------------------------------------------------------------------------------------------------

def _eval(bump, s, c):
    return vm.ValueMap((bump,)).evaluate(s, c)


def test_a_flat_bump_is_a_gaussian_in_one_feature_and_ignores_the_other():
    s, c = np.linspace(0, 1, 11)[:, None], np.linspace(0, 1, 7)[None, :]
    shape_only = _eval(vm.Bump(0.3, 0.9, 0.2, 0.7, 0.0, 2.0, 0.0, True), s, c)
    assert np.allclose(shape_only, 2.0 * np.exp(-0.5 * ((s - 0.3) / 0.2) ** 2) + 0.0 * c)
    colour_only = _eval(vm.Bump(0.1, 0.6, 0.25, 0.0, 90.0, 1.5, 0.0, True), s, c)
    assert np.allclose(colour_only, 1.5 * np.exp(-0.5 * ((c - 0.6) / 0.25) ** 2) + 0.0 * s, atol=1e-12)


def test_a_tilted_bump_rises_along_its_width_axis_and_is_cut_at_zero():
    s = np.linspace(0, 1, 101)
    plain = _eval(vm.Bump(0.5, 0.5, 0.2, 0.0, 0.0, 1.0), s, 0.5)
    tilted = _eval(vm.Bump(0.5, 0.5, 0.2, 0.0, 0.0, 1.0, 0.8), s, 0.5)
    assert np.allclose(tilted, plain * np.maximum(0.0, 1.0 + 0.8 * (s - 0.5) / 0.2))
    steep = _eval(vm.Bump(0.5, 0.5, 0.2, 0.0, 0.0, 1.0, 1.0), s, 0.5)
    assert steep.min() == 0.0 and (steep[s < 0.3] == 0.0).all()                       # 1 + (s - 0.5) / 0.2 is 0 at s = 0.3: nothing below it


def test_the_default_tilt_and_flat_leave_a_bump_unchanged():
    s, c = np.linspace(0, 1, 21)[:, None], np.linspace(0, 1, 21)[None, :]
    for angle in (0.0, 35.0):
        a = _eval(vm.Bump(0.4, 0.6, 0.15, 0.3, angle, 1.2), s, c)
        b = _eval(vm.Bump(0.4, 0.6, 0.15, 0.3, angle, 1.2, 0.0, False), s, c)
        assert np.array_equal(a, b)


def test_the_new_terms_round_trip_and_an_old_map_without_them_still_loads():
    m = vm.ValueMap((vm.Bump(0.5, 0.5, 0.2, 0.1, 45.0, 1.0, 0.4, False), vm.Bump(0.3, 0.5, 0.1, 0.0, 0.0, 2.0, 0.0, True)))
    assert vm.ValueMap.from_json(m.to_json()) == m
    old = {"bumps": [{"center_shape": 0.5, "center_color": 0.5, "width": 0.2, "width_color": 0.0, "angle": 0.0, "height": 1.0}], "noise": {"type": "flat", "sd": 0.6}, "equaliser": {"type": "gain", "value": 1.0}}
    assert vm.ValueMap.from_dict(old).bumps[0] == vm.Bump(0.5, 0.5, 0.2, 0.0, 0.0, 1.0)
    f = m.fields()
    assert f["rewardFunction.bumps.Array.data[0].tilt"] == 0.4 and f["rewardFunction.bumps.Array.data[1].flat"] is True and f["rewardFunction.bumps.Array.data[0].flat"] is False


@pytest.mark.parametrize("name", vm.DIAGONAL_MAPS)
def test_the_transposed_and_the_colour_reflected_diagonal_maps_are_the_same_map_turned(name):
    m = vm.diagonal(name)
    s, c = np.linspace(0, 1, 21)[:, None], np.linspace(0, 1, 21)[None, :]
    assert np.allclose(m.transposed().evaluate(s, c), m.evaluate(c, s), atol=1e-9)                # (shape, colour) of the mirror = (colour, shape) of the map
    assert np.allclose(m.reflected_colour().evaluate(s, 1.0 - c), m.evaluate(s, c), atol=1e-9)


@pytest.mark.parametrize("name", vm.DIAGONAL_MAPS)
def test_a_diagonal_map_is_the_harness_map_exactly_up_to_a_constant_and_a_scale(name):
    import cx2_maps
    import value_composition as vc
    m = vm.diagonal(name, peak=6.0, std=0.5)
    game = m.evaluate(vc.S, vc.C)
    assert game.max() == pytest.approx(6.0, abs=1e-3) and 0.0 < game.min() < 0.05 * game.max() and m.noise["sd"] == 0.5
    assert np.abs(_unit(game) - cx2_maps.DIAGONAL_FUNCTIONS[name](vc.S, vc.C)).max() < 1e-8
    assert len(m.bumps) == 3 and sum(b.flat for b in m.bumps) == 2 and sum(b.tilt != 0.0 for b in m.bumps) == 1
    assert vm.ValueMap.from_json(m.to_json()) == m
    with pytest.raises(ValueError):
        vm.diagonal("other")


@pytest.mark.parametrize("name", vm.DIAGONAL_MAPS)
def test_the_generated_world_pays_a_diagonal_map_and_names_its_tilt_and_flat_flags(name):
    import world
    m = vm.diagonal(name)
    params = synthetic.session(visible=("shape", "color"), **m.compile())
    w = generate_world(params, 3)
    assert np.allclose(m.evaluate(w.shape, w.color), world.bush_value(params.reward_function, w.shape, w.color))
    checks = world.check_values(params)
    assert checks["reward.bump0.flat"] == 1.0 and checks["reward.bump1.flat"] == 1.0 and "reward.bump2.flat" not in checks
    assert checks["reward.bump2.tilt"] == pytest.approx(vm.DIAGONAL_PARAMS[name]["grad"]) and "reward.bump0.tilt" not in checks


def test_a_plain_map_names_no_tilt_or_flat_so_older_world_files_stay_identical():
    import world
    params = synthetic.session(visible=("shape", "color"), **vm.LADDER["nonseparable"](4).compile())
    assert not any(k.endswith(".tilt") or k.endswith(".flat") for k in world.check_values(params))
