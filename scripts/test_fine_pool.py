"""The fine selection design's pool (selection.generate_pool with selectionGridPlan 'fine': one 9x9 lattice at every selection, 10 picks) and its scoring."""
import numpy as np
import pytest

import selection

FINE = dict(selection_design="dense", selection_times=[45, 90, 135, 180], selection_grid_plan="fine", selection_picks=10)


def pool(name="PCX_S2", **extra):
    return selection.generate_pool(name, **{**FINE, **extra})[0]


def test_the_pool_has_one_81_bush_lattice_per_selection_with_ten_picks_and_a_node_on_the_peak():
    sc = pool()
    assert sc["n"] == 5 and sc["setSize"] == 81 and sc["layout"] == "grid" and sc["design"] == "dense" and sc["pickCount"] == 10
    assert (sc["gridN"], sc["gridShape"], sc["gridColour"], sc["gridPlan"]) == (9, 9, 9, "fine")
    pos = np.array(sc["treePos"]).reshape(-1, 2)
    assert pos.shape == (405, 2)
    for k in range(5):                                                                    # every set stands on the same lattice, in its own orientation
        lattice = pos[k * 81:(k + 1) * 81]
        assert np.allclose(lattice.mean(axis=0), [0.0, sc["bushDistance"]])
        assert sorted(map(tuple, np.round(lattice, 6))) == sorted(map(tuple, np.round(pos[:81], 6)))
    for s, st in enumerate(sc["sets"]):
        assert [b["id"] for b in st["bushes"]] == list(range(s * 81, s * 81 + 81)) and [b["slot"] for b in st["bushes"]] == list(range(81))
        assert all(0.0 <= b["shape"] <= 1.0 and 0.0 <= b["color"] <= 1.0 for b in st["bushes"])
        values = [b["value"] for b in st["bushes"]]
        assert values == [x["value"] for x in sc["sets"][0]["bushes"]]                    # the same bushes at every selection
        assert len(st["grid"]["best"]) == 10 and st["grid"]["best"][0] == pytest.approx(max(values)) and st["grid"]["randomExpected"] == pytest.approx(10 * np.mean(values))
        peak = st["grid"]["peakIndex"]
        assert st["bushes"][peak[0] * 9 + peak[1]]["value"] == pytest.approx(max(values))
        assert len(st["grid"]["stretch"]) == 2 and len(st["grid"]["cover"]) == 2 and len(st["grid"]["limit"]) == 2


def test_an_axis_flips_every_selection_and_each_bush_stands_where_its_orientation_puts_it():
    sc = pool()
    flips = [(st["grid"]["flipShape"], st["grid"]["flipColor"]) for st in sc["sets"]]
    assert all(a != b for a, b in zip(flips, flips[1:])) and len(set(flips)) >= 3
    pos = np.array(sc["treePos"]).reshape(-1, 2)
    for s, (fs, fc) in enumerate(flips):
        for slot in range(81):
            a, b = divmod(slot, 9)
            assert np.allclose(pos[s * 81 + slot], selection.grid_slot_position(a, b, sc["gridSpacing"], sc["bushDistance"], fs, fc, 9, 9))
    assert [(st["grid"]["flipShape"], st["grid"]["flipColor"]) for st in pool()["sets"]] == flips     # the same plan every run


def test_a_mirror_session_pool_is_the_base_pools_lattice_with_the_features_swapped():
    a, b = pool("PCX_S2"), pool("PCX_M2")
    for sa, sb in zip(a["sets"], b["sets"]):
        for slot in range(81):
            i, j = divmod(slot, 9)
            ba, bb = sa["bushes"][slot], sb["bushes"][j * 9 + i]
            assert (bb["shape"], bb["color"]) == pytest.approx((ba["color"], ba["shape"])) and bb["value"] == pytest.approx(ba["value"], abs=1e-6)


def test_the_top_ten_score_is_100_for_the_best_ten_about_0_for_random_picks_and_hits_count_the_best_ten():
    values = list(np.linspace(0, 10, 81))
    assert selection.top_k_score(sorted(values)[-10:], values, 10) == pytest.approx(100.0)
    assert selection.top_k_score(values[30:40], values, 10) == pytest.approx(0.0, abs=25)
    assert selection.top_k_score(sorted(values)[:10], values, 10) == 0.0
    assert selection.top_k_score(sorted(values)[-6:], values, 10) < 100.0                  # a selection that timed out with six picks
    assert selection.top_k_hits([80, 79, 71, 70, 0], {i: v for i, v in enumerate(values)}, 10) == 3                 # 80, 79 and 71 are among the best ten (ids 71 to 80)


def test_the_constant_plan_and_the_default_zoom_plan_are_still_5x5_pools_and_an_unknown_plan_is_refused():
    constant = pool("PCX_S3", selection_grid_plan="constant", selection_picks=5)
    assert constant["setSize"] == 25 and (constant["gridShape"], constant["gridColour"], constant["gridPlan"]) == (5, 5, "constant")
    zoom = selection.generate_pool("PCX_S3", selection_design="dense", selection_times=[45, 90, 135, 180], selection_grid_plan="zoom", selection_picks=5)[0]            # (the asset carries "fine" and 10 picks since 2026-12-08: the test says what it wants)
    assert zoom["setSize"] == 25 and zoom["gridPlan"] == "zoom" and zoom["gridN"] == 5
    with pytest.raises(ValueError, match="selectionGridPlan"):
        pool("PCX_S3", selection_grid_plan="other")


def test_hits_count_a_tie_at_the_kth_value_whichever_way_a_sort_orders_it():
    values = {0: 5.0, 1: 4.0, 2: 3.0, 3: 3.0, 4: 3.0, 5: 1.0}                          # k = 3: the third best value is shared by three bushes
    assert selection.top_k_hits([0, 1, 2], values, 3) == 3 and selection.top_k_hits([0, 1, 4], values, 3) == 3
    assert selection.top_k_hits([0, 1, 5], values, 3) == 2 and selection.top_k_hits([], values, 3) == 0
