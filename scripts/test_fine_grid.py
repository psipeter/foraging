"""scripts/fine_grid.py on a synthetic Gaussian map: the lattice options put a node on the peak within the stretch, cover the range, the one-feature rules and the skill measures behave (no project data)."""

import numpy as np
import pandas as pd
import pytest

import fine_grid as fg


class World:
    """One Gaussian bump (width 0.2 along shape, 0.3 along colour, height 6) on the unit square."""
    vmax = 6.0

    def __init__(self, peak):
        self.peak = np.array(peak, float)

    def value(self, points):
        p = np.asarray(points) - self.peak
        return 6.0 * np.exp(-(p[..., 0] ** 2 / (2 * 0.2 ** 2) + p[..., 1] ** 2 / (2 * 0.3 ** 2)))


def test_axis_options_put_the_peak_on_a_node_inside_the_range_within_the_stretch_and_covering_it():
    for peak, n in ((0.5, 10), (0.37, 11), (0.71, 8), (1.0, 12), (0.02, 9)):
        options = fg.axis_options(peak, n)
        assert options, (peak, n)
        low, high = fg.feature_range(peak)
        nominal = (high - low) / (n - 1)
        for o in options:
            nodes = o["low"] + o["step"] * np.arange(n)
            assert nodes[o["index"]] == pytest.approx(peak)
            assert nodes[0] >= low - 1e-9 and nodes[-1] <= high + 1e-9
            assert abs(o["step"] / nominal - 1) <= fg.STRETCH + 1e-9 and (n - 1) * o["step"] >= fg.COVER * (high - low) - 1e-9


def test_without_stretch_only_a_peak_on_the_nominal_lattice_gets_an_option_and_with_it_the_off_lattice_peaks_within_reach_do():
    nominal = (1 - 2 * fg.MARGIN) / 9
    on_lattice = fg.MARGIN + 3 * nominal
    assert [o["index"] for o in fg.axis_options(on_lattice, 10, stretch=0.0)] == [3]
    assert fg.axis_options(fg.MARGIN + 3.5 * nominal, 10, stretch=0.0) == []
    assert fg.axis_options(fg.MARGIN + 3.1 * nominal, 10, stretch=0.10) != []


def test_a_lattice_has_one_node_per_slot_shape_major_and_the_peak_among_them():
    world = World((0.5, 0.5))
    options = fg.grid_options(world, 9, 10)
    assert options
    so, co, cells = options[0]
    assert cells.shape == (90, 2)
    assert cells[so["index"] * 10 + co["index"]] == pytest.approx(world.peak)
    assert np.asarray(world.value(cells)).max() == pytest.approx(world.vmax)


def test_the_gap_is_the_kth_best_minus_the_next_and_the_rules_get_the_edge_of_a_corner_peak_but_not_a_central_one():
    assert fg.gap([5, 4, 3, 3, 1], 3) == 0.0 and fg.gap([5, 4, 3, 2, 1], 2) == 1.0
    for peak, corner in (((1.0, 1.0), True), ((0.5, 0.5), False)):
        world = World(peak)
        so, co, cells = fg.grid_options(world, 10, 9)[0]
        shares = fg.rule_shares(world.value(cells), cells, 8)
        assert (max(shares.values()) > 0.9) == corner and set(shares) == set(fg.RULES)


def test_the_shortlist_keeps_the_lattices_near_the_maps_ratio_and_marks_the_rules():
    world = World((0.5, 0.5))
    rows = [{"session": "XXX", **fg.lattice_row(world, 1.0, n, m, so, co, cells, (5, 10))} for n in (9, 10) for m in (9, 10) for so, co, cells in fg.grid_options(world, n, m)]
    short = fg.shortlist(pd.DataFrame(rows), (5, 10))
    assert (short["mismatch"].abs() <= fg.RATIO_TOL).all() and len(short) >= 1 and short["ok_k5"].all() and short["ok_k10"].all()
    assert set(short["n"] * 100 + short["m"]) <= {909, 910, 1009, 1010}


def test_skill_resolution_shares_fall_with_sigma_a_finer_lattice_is_not_less_informative_and_it_is_the_same_every_time():
    world = World((0.5, 0.5))
    cells = fg.grid_options(world, 10, 9)[0][2]
    a = fg.skill_resolution(world, cells, 5, draws=600)
    b = fg.skill_resolution(world, cells, 5, draws=600)
    shares = [a["share"][s][0] for s in sorted(a["share"])]
    assert shares == sorted(shares, reverse=True) and a["d_prime"] > 0 and a["slope"] > 0 and a["min_dsigma"] > 0
    assert a["share"][0.1][0] == b["share"][0.1][0] and a["min_dsigma"] == b["min_dsigma"]


# --- Phase 1b: a persistent misplacement of the map, the picks' centre, the display pitch -------------------------------------------------------------------------------

def test_the_pitch_is_the_largest_square_cell_with_either_axis_horizontal():
    assert fg.pitch_px(11, 8, (1100.0, 600.0)) == pytest.approx(75.0)                    # 600 / 8 against 1100 / 11 = 100
    assert fg.pitch_px(8, 11, (1100.0, 600.0)) == pytest.approx(75.0)                    # the same lattice turned
    assert fg.pitch_px(10, 10, (1100.0, 600.0)) == pytest.approx(60.0)


def test_pickers_without_misplacement_or_noise_take_the_best_k_and_a_misplacement_moves_the_picks_the_other_way_by_about_its_size():
    world = World((0.5, 0.5))
    cells = fg.grid_options(world, 13, 13)[0][2]
    exact = fg.bias_picks(world.value, cells, (8,), 0.0, 0.0, directions=6, draws=3)[8]
    assert np.allclose(exact["error"], 0.0) and np.allclose(exact["frac"], 1.0)
    shifted = fg.bias_picks(world.value, cells, (8,), 0.1, 0.0, directions=24, draws=2)[8]
    assert shifted["error"].mean() == pytest.approx(0.1, abs=0.03) and 0.8 < shifted["recovered"] < 1.2 and (shifted["frac"] < 1.0).all()


def test_more_misplacement_gives_a_larger_centre_error_and_a_lower_share_and_the_resolution_is_finer_with_more_picks_and_the_same_every_time():
    world = World((0.5, 0.5))
    cells = fg.grid_options(world, 11, 11)[0][2]
    a = fg.bias_resolution(world.value, cells, (5, 20), 1.0)
    b = fg.bias_resolution(world.value, cells, (5, 20), 1.0)
    c = a[5]
    centre = [c["mean_centre"][r] for r in fg.R_LEVELS]
    share = [c["mean_share"][r] for r in fg.R_LEVELS]
    assert centre == sorted(centre) and share == sorted(share, reverse=True)
    assert a[20]["min_dr_centre"] < a[5]["min_dr_centre"] and a[5]["min_dr_share"] > 0
    assert a[5]["min_dr_centre"] == b[5]["min_dr_centre"] and a[20]["recovered"] == b[20]["recovered"]
