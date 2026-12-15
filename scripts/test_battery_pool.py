"""The CX2 battery's pool (selection.battery_pool, selectionGridPlan "items"): per occasion a 9 x 9 grid set and its 16 choice sets, the choices' correct sides, the values at the game's scale."""

import json

import numpy as np
import pytest

import cx2_items
import selection
import value_maps


def pool(map_name="medium", knob=None, **extra):
    valuemap = value_maps.cx2(map_name, peak=6.0, std=0.5)
    return selection.generate_pool("FOR_S1", selection_design="dense", selection_grid_plan="items", selection_picks=8, design_json=json.dumps({"knobs": {"map": knob or map_name}}), **valuemap.compile(), **extra)[0]


def test_each_occasion_is_a_grid_set_then_sixteen_choice_sets():
    sc = pool()
    kinds = [s["kind"] for s in sc["sets"]]
    assert kinds == (["grid"] + ["choice"] * 16) * 5 and sc["n"] == 85 and sc["setSize"] == 81 and sc["pickCount"] == 8 and sc["layout"] == "grid" and sc["gridPlan"] == "items"
    ids = [b["id"] for s in sc["sets"] for b in s["bushes"]]
    assert ids == list(range(len(ids))) == list(range(len(sc["shape"]))) and len(sc["treePos"]) == 2 * len(ids) and len(sc["fruitRewards"]) == len(ids) * sc["fruitCount"]
    assert all(len(s["bushes"]) == (81 if s["kind"] == "grid" else 2) and s["pickCount"] == (8 if s["kind"] == "grid" else 1) for s in sc["sets"])


def test_a_choice_is_two_bushes_side_by_side_at_one_distance_and_the_correct_slot_is_the_higher_value():
    sc = pool(selection_choice_distance=11.0, selection_choice_spacing=9.0)
    pos = np.array(sc["treePos"]).reshape(-1, 2)
    for s in sc["sets"]:
        if s["kind"] != "choice":
            continue
        left, right = s["bushes"]
        assert np.allclose(pos[left["id"]], [-4.5, 11.0]) and np.allclose(pos[right["id"]], [4.5, 11.0]) and (left["slot"], right["slot"]) == (0, 1)
        assert s["choice"]["correctSlot"] == (0 if left["value"] > right["value"] else 1) and left["value"] != right["value"]
        assert s["trueOrder"][0] == (left, right)[s["choice"]["correctSlot"]]["id"]


def test_the_values_are_the_sessions_map_at_the_games_scale_and_the_choices_are_the_items_pairs():
    sc = pool("hard")
    valuemap = value_maps.cx2("hard", peak=6.0, std=0.5)
    shape, color, value = np.array(sc["shape"]), np.array(sc["color"]), np.array(sc["value"])
    assert value == pytest.approx(valuemap.evaluate(shape, color)) and value.max() <= 6.0 + 1e-6
    items = {o["occasion"]: {p["id"]: p for p in o["pairs"]} for o in cx2_items.build("hard")}
    for s in sc["sets"]:
        if s["kind"] == "choice":
            p = items[s["choice"]["occasion"]][s["choice"]["item"]]
            left, right = s["bushes"]
            assert [left["shape"], left["color"]] == pytest.approx(p["left"]) and [right["shape"], right["color"]] == pytest.approx(p["right"])
            assert ("left", "right")[s["choice"]["correctSlot"]] == p["correct"]


def test_the_order_of_the_choices_is_shuffled_once_the_same_for_everyone_and_both_sides_are_correct_equally_often():
    a, b = pool(), pool()
    assert [s["choice"]["item"] for s in a["sets"] if s["kind"] == "choice"] == [s["choice"]["item"] for s in b["sets"] if s["kind"] == "choice"]
    first = [s["choice"]["item"] for s in a["sets"][1:17]]
    assert first != sorted(first) and sorted(first) == list(range(16))
    left = np.mean([s["choice"]["correctSlot"] == 0 for s in a["sets"] if s["kind"] == "choice"])
    assert 0.3 < left < 0.7


def test_an_old_dense_pool_has_no_kinds():
    sc = selection.generate_pool("PSC_S1", selection_design="dense", selection_times=[45, 90, 135, 180])[0]
    assert all("kind" not in s for s in sc["sets"])


def test_a_choice_is_correct_when_the_pick_is_worth_at_least_the_other_less_the_tie_and_a_miss_never_is():
    assert selection.choice_correct(4.0, 2.0) and not selection.choice_correct(2.0, 4.0)
    assert selection.choice_correct(3.97, 4.0) and not selection.choice_correct(3.9, 4.0)             # within the tie (0.05) either bush is correct
    assert not selection.choice_correct(None, 4.0)


def test_the_vantage_is_near_a_tile_centre_near_the_middle_of_the_world_where_both_bushes_stand_on_one_flat_plateau():
    import world
    for name in ("easy", "hard"):
        sc = pool(name)
        vx, vz = sc["vantage"]
        valuemap = value_maps.cx2(name, peak=6.0, std=0.5)
        params = world.load_session("FOR_S1", **valuemap.compile())
        assert sc["vantageYaw"] == 0.0 and np.hypot(vx, vz) <= params.tile_radius + 6.0            # a tile centre is a circumradius (the tile radius) from the middle, the camera 5.5 back from it
        terrain = world.generate_world(params, sc["seed"]).terrain
        x = vx + np.linspace(-10.5, 10.5, 15)[None, :]
        z = vz + np.linspace(-2.0, 17.0, 15)[:, None]
        assert np.ptp(terrain.elevation(x, z)) < 0.05 and np.ptp(terrain.moisture(x, z)) < 0.005            # one plateau under the camera and both bushes


def test_the_tutorials_breaks_are_a_grid_then_the_pairs_then_both_and_its_pairs_have_a_clear_answer():
    sc = pool("easy", knob="tutorial", selection_break_sets="1,16,17")
    kinds = [s["kind"] for s in sc["sets"]]
    assert kinds == ["grid"] + ["choice"] * 16 + ["grid"] + ["choice"] * 16 and sc["n"] == 34
    values = [b["value"] for s in sc["sets"] for b in s["bushes"]]
    least = 0.15 * (max(values) - min(values)) * 0.5                                          # (the gap is a share of the map's range over the plane, which the grids' bushes only sample)
    assert all(s["valueSpan"] >= least for s in sc["sets"] if s["kind"] == "choice")


def rank_pool(map_name="medium", **extra):
    valuemap = value_maps.diagonal("diag_" + map_name, peak=6.0, std=0.5)
    return selection.generate_pool("FOR_S1", selection_design="dense", selection_grid_plan="items", selection_picks=8, design_json=json.dumps({"knobs": {"map": map_name, "family": "diagonal"}}), **valuemap.compile(), **extra)[0]


def test_a_diagonal_map_occasion_is_a_grid_set_then_six_rank_sets_of_four_bushes_in_a_row():
    import cx2_maps
    before = dict(cx2_maps.MAPS)
    sc = rank_pool(selection_rank_spacing=6.5, selection_rank_distance=12.0)
    assert dict(cx2_maps.MAPS) == before                                            # the registry is restored
    kinds = [s["kind"] for s in sc["sets"]]
    assert kinds == (["grid"] + ["rank"] * 6) * 5 and sc["n"] == 35
    pos = np.array(sc["treePos"]).reshape(-1, 2)
    for s in sc["sets"]:
        if s["kind"] != "rank":
            continue
        assert s["pickCount"] == 4 and [b["slot"] for b in s["bushes"]] == [0, 1, 2, 3]
        assert np.allclose([pos[b["id"]] for b in s["bushes"]], [[x, 12.0] for x in (-9.75, -3.25, 3.25, 9.75)])
        values = {b["id"]: b["value"] for b in s["bushes"]}
        assert [values[i] for i in s["trueOrder"]] == sorted(values.values(), reverse=True)
        for c in s["rank"]["contrasts"]:
            assert c["better"] in values and c["worse"] in values and values[c["better"]] > values[c["worse"]]


def test_the_slots_of_a_rank_set_are_shuffled_once_and_the_same_for_everyone():
    a, b = rank_pool(), rank_pool()
    slots = lambda sc: [[x["id"] for x in s["bushes"]] for s in sc["sets"] if s["kind"] == "rank"]
    assert slots(a) == slots(b)
    orders = [tuple(np.argsort([-x["value"] for x in s["bushes"]])) for s in a["sets"] if s["kind"] == "rank"]
    assert len(set(orders)) > 3
