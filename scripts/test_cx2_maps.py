"""scripts/cx2_maps.py: the three candidate maps have the ANOVA weights they were chosen for, run 0 to 1 and keep the best bush off the edges; the figure and its tables are written."""

import pytest

import cx2_maps
import value_composition as vc


def rows():
    return {r["map"]: r for r in cx2_maps.table()}


def test_each_map_runs_from_0_to_1():
    for name, fn in cx2_maps.MAPS.items():
        r = fn(vc.S, vc.C)
        assert r.min() == pytest.approx(0.0) and r.max() == pytest.approx(1.0), name


def test_the_weights_are_those_chosen_and_sum_to_one():
    t = rows()
    for r in t.values():
        assert r["w_shape"] + r["w_color"] + r["w_conjunction"] == pytest.approx(1.0)
    assert t["easy"]["w_conjunction"] == pytest.approx(0.0, abs=1e-9) and t["easy"]["w_shape"] == pytest.approx(4 * t["easy"]["w_color"], rel=0.05)
    assert t["medium"]["w_shape"] == pytest.approx(t["medium"]["w_color"], abs=0.01) and t["medium"]["w_conjunction"] == pytest.approx(0.29, abs=0.02)
    assert t["hard"]["w_conjunction"] > 0.9


def test_complexity_orders_the_conjunction_weight_and_no_best_bush_is_on_an_edge():
    t = rows()
    assert t["easy"]["w_conjunction"] < t["medium"]["w_conjunction"] < t["hard"]["w_conjunction"]
    assert t["easy"]["peak_edge_distance"] >= 0.1 and t["hard"]["peak_edge_distance"] >= 0.1


def test_the_best_bush_is_unique_on_easy_and_hard_and_medium_has_four_tied_ones_around_its_hole():
    t = rows()
    assert len(t["easy"]["best_bushes"]) == 1 and len(t["hard"]["best_bushes"]) == 1
    medium = sorted((round(s, 2), round(c, 2)) for s, c in t["medium"]["best_bushes"])
    assert medium == [(0.04, 0.70), (0.30, 0.44), (0.30, 0.96), (0.56, 0.70)]               # accepted (PI, 2026-12-10): the goal is a region; two of the four are near an edge
    assert t["medium"]["peak_edge_distance"] == pytest.approx(0.04, abs=0.005)


def test_the_hard_maps_second_peak_is_a_lower_decoy():
    r = cx2_maps.hard(vc.S, vc.C)
    i, j = abs(vc.AX - 0.8).argmin(), abs(vc.AX - 0.2).argmin()
    assert 0.6 < r[i, j] < 0.8 and rows()["hard"]["best_bushes"][0][0] == pytest.approx(0.2, abs=0.02)


def test_the_figure_and_its_tables_are_written(tmp_path):
    out = cx2_maps.write(tmp_path / "cx2.png")
    assert out.stat().st_size > 1000
    for suffix in (".csv", "_provenance.json", "_summary.txt"):
        assert (tmp_path / f"cx2{suffix}").exists()
