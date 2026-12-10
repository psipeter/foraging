"""scripts/cx2_items.py: the fixed item sets have the structure the battery asks for, their correct responses are the true ones, and the files are written."""

import json

import numpy as np
import pytest

import cx2_items as ci
import cx2_maps
import cx2_pool as pool
import cx2_tools as tools


@pytest.fixture(scope="module")
def items():
    return ci.build_all()


def test_every_occasion_has_the_same_size_and_the_mix_of_its_map(items):
    expected = {"easy": {"weights": 16}, "medium": {"weights": 8, "conjunction": 8}, "hard": {"conjunction": 16}}
    for name, occasions in items.items():
        assert len(occasions) == ci.OCCASIONS
        for occ in occasions:
            assert len(occ["grid"]["nodes"]) == 81 and len(occ["grid"]["best_picks"]) == ci.K and len(occ["pairs"]) == ci.PAIRS
            kinds = [p["kind"] for p in occ["pairs"]]
            assert {k: kinds.count(k) for k in set(kinds)} == expected[name]


def test_the_correct_responses_are_the_true_best(items):
    for name, occasions in items.items():
        terms = pool.Terms(cx2_maps.MAPS[name])
        for occ in occasions:
            nodes = np.array(occ["grid"]["nodes"])
            values = terms.value(nodes)
            assert set(occ["grid"]["best_picks"]) == set(np.argsort(-values, kind="stable")[:ci.K])
            for p in occ["pairs"]:
                left, right = terms.value(np.array([p["left"]]))[0], terms.value(np.array([p["right"]]))[0]
                assert (p["correct"] == "left") == (left > right) and p["left_value"] == pytest.approx(left, abs=1e-3)


def test_the_additive_flag_marks_the_pairs_an_additive_learner_gets_wrong(items):
    terms = pool.Terms(cx2_maps.MAPS["medium"])
    add = terms.combine(kh=0.0)
    flags = []
    for occ in items["medium"]:
        for p in occ["pairs"]:
            wrong = (add(np.array([p["left"]]))[0] > add(np.array([p["right"]]))[0]) != (p["correct"] == "left")
            assert p["additive_belief_disagrees"] == wrong
            flags.append((p["kind"], wrong))
    assert sum(w for k, w in flags if k == "conjunction") > sum(w for k, w in flags if k == "weights")            # the quartets are what separate an additive learner


def test_the_grid_moves_between_occasions_and_the_pairs_never_repeat_within_a_session(items):
    for name, occasions in items.items():
        grids = [np.array(o["grid"]["nodes"]) for o in occasions]
        assert all(not np.allclose(grids[i], grids[j]) for i in range(len(grids)) for j in range(i))
        assert all(g.min() >= 0.0 and g.max() <= 1.0 for g in grids)
        pairs = np.array([[p["left"], p["right"]] for o in occasions for p in o["pairs"]])
        assert pairs.min() >= 0.0 and pairs.max() <= 1.0
        for i in range(len(pairs)):
            assert tools.clear_of(pairs[i:i + 1, 0], pairs[i:i + 1, 1], np.delete(pairs, i, axis=0), tools.MIN_SEPARATION - 1e-3)[0], (name, i)


def test_left_and_right_are_balanced_and_the_sets_are_reproducible(items):
    correct = [p["correct"] == "left" for occ in items.values() for o in occ for p in o["pairs"]]
    assert 0.35 < np.mean(correct) < 0.65
    assert ci.build("medium") == items["medium"]


def test_an_occasion_becomes_the_harness_items(items):
    grid, pairs = ci.occasion_items(items["medium"][0])
    assert grid.tool == "topk" and grid.points.shape == (81, 2) and grid.k == ci.K
    assert pairs.tool == "binary" and pairs.points.shape == (ci.PAIRS, 2, 2)


def test_the_files_are_written(tmp_path):
    path, figs = ci.write(tmp_path / "items", occasion=1)
    data = json.loads(path.read_text())
    assert set(data["maps"]) == set(cx2_maps.MAPS) and len(data["maps"]["hard"]) == ci.OCCASIONS
    assert len(figs) == 3 and all(f.stat().st_size > 1000 for f in figs)

