"""scripts/cx2_sensitivity.py: the harness's own checks (chance on a null, accuracy 1 without noise, monotone in noise and in items), reproducibility, the dynamics, and the files."""

import numpy as np
import pytest

import cx2_maps
import cx2_pool as pool
import cx2_sensitivity as cs
import cx2_tools as tools


def terms(name):
    return pool.Terms(cx2_maps.MAPS[name])


def rows_of(name, design, goal, size, reps=20, sigmas=pool.SIGMAS, seed=1):
    t = terms(name)
    return cs.evaluate(t, tools.make_items(t, design, seed), goal, size, seed, reps, sigmas)


EST = {"tool": "estimate", "family": "mixed", "n": 16}


def test_auc_of_separated_tied_and_reversed_scores():
    assert cs.auc(np.array([2.0, 3.0]), np.array([0.0, 1.0])) == 1.0
    assert cs.auc(np.array([0.0, 1.0]), np.array([2.0, 3.0])) == 0.0
    assert cs.auc(np.zeros(4), np.zeros(5)) == pytest.approx(0.5)


def test_with_almost_no_noise_distinct_beliefs_are_always_recovered(monkeypatch):
    monkeypatch.setattr(tools, "ESTIMATE_RESPONSE_SD", 0.0)
    for goal, size in (("conjunction", 0.5), ("weights", 1.5), ("region", 0.2)):
        r = rows_of("medium", EST, goal, size, sigmas=(0.02,))[0]
        assert r["acc"] > 0.97 and r["auc_truth"] > 0.97, goal


def test_a_map_with_nothing_to_tell_apart_sits_at_chance():
    accs, truth_accs = [], []
    for tool_design in (EST, {"tool": "binary", "family": "mixed", "n": 16}, {"tool": "topk", "m": 9, "k": 5, "window": "full"}, {"tool": "morph", "dof": 1, "n": 4, "axis": "both", "values": "spread"}):
        for r in rows_of("easy", tool_design, "conjunction", 0.5, reps=60):
            accs.append(r["acc"])
            truth_accs.append(r["acc_truth"])
            assert abs(r["auc_truth"] - 0.5) < 0.2
    assert np.mean(accs) == pytest.approx(1 / 3, abs=0.06)
    assert np.mean(truth_accs) == pytest.approx(1 / 3, abs=0.06)                  # a classifier that always said "truth" would pass the balanced accuracy and fail this


def test_accuracy_falls_with_noise_and_rises_with_more_items():
    low, _, high = rows_of("medium", {"tool": "binary", "family": "weights", "n": 32}, "weights", 1.25, reps=40)
    assert low["acc"] > high["acc"] + 0.1
    few = rows_of("medium", {"tool": "binary", "family": "weights", "n": 4}, "weights", 1.25, reps=40, sigmas=(0.5,))[0]["acc"]
    many = rows_of("medium", {"tool": "binary", "family": "weights", "n": 32}, "weights", 1.25, reps=40, sigmas=(0.5,))[0]["acc"]
    assert many > few + 0.05


def test_evaluate_is_reproducible_and_reports_its_columns():
    a = rows_of("medium", EST, "conjunction", 0.5)
    b = rows_of("medium", EST, "conjunction", 0.5)
    assert a == b
    assert {"sigma", "acc", "se", "detect", "auc_truth", "chance", "participants", "acc_truth"} <= set(a[0]) and a[0]["chance"] == pytest.approx(1 / 3) and a[0]["participants"] == 60
    assert rows_of("medium", EST, "region", 0.2)[0]["chance"] == pytest.approx(1 / 9)


def test_without_noise_the_best_bush_of_a_plus_does_not_move_with_the_weights_so_a_morph_cannot_tell_them_but_top_k_can():
    morph = {"tool": "morph", "dof": 2, "n": 8, "axis": "both", "values": "none"}
    topk = {"tool": "topk", "m": 11, "k": 10, "window": "full"}
    m = rows_of("easy", morph, "weights", 1.5, reps=40, sigmas=(0.02,))[0]["acc"]
    k = rows_of("easy", topk, "weights", 1.5, reps=40, sigmas=(0.02,))[0]["acc"]
    assert m == pytest.approx(1 / 3, abs=0.12) and k > m + 0.2


def test_with_noise_the_scatter_of_a_morphs_endpoints_carries_the_weights():
    morph = {"tool": "morph", "dof": 2, "n": 8, "axis": "both", "values": "none"}            # the heavier feature's endpoint scatters less: an effect of the noise model (spec, decision 1)
    assert rows_of("easy", morph, "weights", 1.5, reps=40, sigmas=(0.1,))[0]["acc"] > 0.4


def test_the_onset_of_a_step_is_recovered_on_a_map_with_a_conjunction_and_not_on_a_null():
    def forms(name, design):
        t = terms(name)
        return t, [tools.make_items(t, design, pool.seed_of(name, t_)) for t_ in range(cs.OCCASIONS)]
    t, f = forms("medium", {"tool": "estimate", "family": "conjunction", "n": 8})
    exact, near = cs.recover_onset(t, f, 0.1, 20, "k")
    assert exact > 0.6 and near > 0.9
    t, f = forms("easy", {"tool": "estimate", "family": "conjunction", "n": 8})
    exact, _ = cs.recover_onset(t, f, 0.1, 40, "k")
    assert exact == pytest.approx(1 / (cs.OCCASIONS + 1), abs=0.12)


def test_item_draws_are_averaged_and_the_se_is_across_them():
    a = {"sigma": 0.1, "acc": 0.6, "se": 0.05, "detect": 0.7, "auc_truth": 0.8, "chance": 1 / 3, "participants": 60, "acc_truth": 0.5}
    b = {**a, "acc": 0.8, "acc_truth": 0.7}
    row = cs.mean_rows([[a], [b]])[0]
    assert row["acc"] == pytest.approx(0.7) and row["acc_truth"] == pytest.approx(0.6) and row["participants"] == 120 and row["item_draws"] == 2
    assert row["se"] == pytest.approx(np.std([0.6, 0.8], ddof=1) / np.sqrt(2))
    assert cs.mean_rows([[a]])[0]["se"] == 0.05                                  # a single draw keeps the binomial one


def test_the_battery_scores_the_shipped_sets_per_occasion_and_pooled():
    table = cs.battery(("medium",), reps=8, log=lambda *_: None)
    assert {r["goal"] for r in table} == set(pool.GOALS) and {r["scope"] for r in table if r["goal"] == "weights"} == {"occasion", "pooled"}
    assert all(r["scope"] == "occasion" for r in table if r["goal"] != "weights")
    pooled = [r["acc"] for r in table if r["scope"] == "pooled" and r["sigma"] == 0.25][0]
    each = [r["acc"] for r in table if r["scope"] == "occasion" and r["goal"] == "weights" and r["sigma"] == 0.25][0]
    assert pooled > each - 0.05                                                  # five occasions of pairs are not worse than one


def test_a_small_sweep_writes_its_table_and_figures(tmp_path):
    table = cs.sweep(("medium",), ("estimate",), reps=4, log=lambda *_: None)
    assert table and {r["goal"] for r in table} == set(pool.GOALS)
    path = cs.write_table(table, tmp_path / "t.csv")
    back = cs.read_table(path)
    assert len(back) == len(table) and back[0]["acc"] == pytest.approx(table[0]["acc"]) and back[0]["null"] is False
    paths = cs.figures(back, tmp_path / "cx2")
    assert len(paths) == 1 + len(pool.GOALS) and all(p.stat().st_size > 1000 for p in paths)
    assert "medium" in cs.best_summary(back)
