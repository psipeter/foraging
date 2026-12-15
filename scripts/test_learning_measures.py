"""The learning measures (learning_measures.py) on small hand-made layouts: what each number should be."""

import numpy as np
import pytest

import learning_measures as lm


def layout():
    """Four bushes on a line in tile 0 (values 1, 5, 3, 2) and one far away in tile 1 (value 4); mean value 3."""
    pos = np.array([[0.0, 0.0], [12.0, 0.0], [25.0, 0.0], [40.0, 0.0], [200.0, 0.0]])
    return lm.Layout(pos=pos, value=np.array([1.0, 5.0, 3.0, 2.0, 4.0]), shape=np.zeros(5), color=np.zeros(5), moisture=np.zeros(5), reach=np.full(5, 3.0),
                     tile_of=np.array([0, 0, 0, 0, 1]), start=np.array([-10.0, 0.0]), duration=100.0)


def column(rows, measure):
    return {r["unit_index"]: r["value"] for r in rows if r["measure"] == measure}


def test_the_first_harvest_is_the_best_bush_of_its_tile_and_beats_the_bush_passed_on_the_way():
    harvest, _ = lm.foraging_rows(layout(), [1], [5.0])
    first = {r["measure"]: r["value"] for r in harvest}
    assert "value_rel" not in first
    assert first["patch_pct"] == 1.0 and first["best_in_patch"] == 1.0 and first["patch_regret_rel"] == 0.0
    assert first["gain_vs_nearest_rel"] == pytest.approx((5 - 1) / 3)       # the nearest bush to the start is bush 0, worth 1
    assert first["enc_n_new"] == 1.0 and first["enc_beat"] == 1.0           # bush 0 lies on the walk and is worth less
    assert first["gain_vs_patch_mean_rel"] == pytest.approx((5 - 11 / 4) / 3)


def test_a_later_harvest_is_ranked_among_the_bushes_left_and_a_new_tile_counts_a_visit():
    harvest, _ = lm.foraging_rows(layout(), [1, 2, 4], [5.0, 9.0, 20.0])
    pct = column([r for r in harvest if r["measure"] == "patch_pct"], "patch_pct")
    assert pct[1] == pytest.approx(1.0)             # left {0, 2, 3} with values 1, 3, 2: bush 2 is the best of them
    assert pct[0] == pytest.approx(1.0)
    visits = {r["unit_index"]: (r["visit"], r["first_in_visit"]) for r in harvest if r["measure"] == "patch_left"}
    assert visits[0] == (0, 1) and visits[1] == (0, 0) and visits[2] == (1, 1)
    assert 2 not in pct                              # the last bush of its tile: no rank


def test_an_encounter_is_taken_at_its_first_time_and_took_ever_follows_the_session():
    _, enc = lm.foraging_rows(layout(), [1, 0], [5.0, 9.0])
    by = {}
    for r in enc:
        by.setdefault(r["unit_index"], {})[r["measure"]] = r["value"]
    assert by[1]["enc_took_first"] == 1.0 and by[0]["enc_took_first"] == 0.0 and by[0]["enc_took_ever"] == 1.0
    assert len([r for r in enc if r["unit_index"] == 0 and r["measure"] == "enc_took_first"]) == 1    # a bush is an encounter once


def test_selection_gain_is_the_picked_mean_minus_the_grid_mean_and_hits_count_the_top_five():
    value = np.array([9.0, 8.0, 1.0, 1.0, 1.0, 1.0])
    m, _ = lm.set_rows(value, np.arange(6) / 5, np.zeros(6), [0, 2], k=2)
    assert m["pick_gain"] == pytest.approx(5.0 - 3.5)
    assert m["pick_frac"] == pytest.approx((5.0 - 3.5) / (8.5 - 3.5)) and m["hits"] == 1.0 and m["n_picked"] == 2.0
    perfect, _ = lm.set_rows(value, np.arange(6) / 5, np.zeros(6), [1, 0], k=2)
    assert perfect["pick_frac"] == pytest.approx(1.0) and perfect["hits"] == 2.0


def test_the_feature_rule_is_the_one_that_overlaps_the_picks_most():
    shape = np.array([0.0, 0.0, 0.5, 0.5, 1.0, 1.0])
    value = np.array([1.0, 2.0, 3.0, 4.0, 9.0, 8.0])
    m, note = lm.set_rows(value, shape, np.zeros(6), [4, 5], k=2)
    assert note == "shape_up" and m["rule_best_overlap"] == 2.0 and m["pick_w_shape"] > 0.8 and m["feature_align"] > 0.9
    _, note = lm.set_rows(value, shape, np.zeros(6), [0, 1], k=2)
    assert note == "shape_down"


def test_the_picks_are_the_highest_predictions_and_random_without_one():
    rng = np.random.default_rng(0)
    assert lm._pick_from(np.array([0.1, 0.9, 0.5, 0.7]), rng, 4, k=2) == [1, 3]
    picks = lm._pick_from(None, rng, 25, k=5)
    assert len(set(picks)) == 5 and all(0 <= i < 25 for i in picks)


def test_auc_is_one_half_when_value_does_not_decide_and_none_without_both_kinds():
    assert lm.auc([1, 2, 3, 4], [True, False, False, True]) == pytest.approx(0.5)
    assert lm.auc([5, 6, 1, 2], [True, True, False, False]) == 1.0
    assert lm.auc([1, 2], [True, True]) is None


def test_a_rank_sets_measures_are_the_share_of_each_designed_contrast_ranked_correctly():
    import pandas as pd
    pool_set = {"kind": "rank", "bushes": [{"id": 10 + i, "slot": i} for i in range(4)],
                "rank": {"probeKind": "peaks", "contrasts": [{"better": 10, "worse": 11, "measure": "peak order"}, {"better": 12, "worse": 13, "measure": "peak order"}, {"better": 10, "worse": 13, "measure": "decoy"}]}}
    g = pd.DataFrame({"slot": [0, 1, 2, 3], "rank": [1.0, 2.0, 4.0, 3.0]})                                          # the second contrast of "peak order" is reversed
    out = {m: x for m, x, _ in lm.rank_set_measures(g, pool_set)}
    assert out == {"rank_peak_order": 0.5, "rank_decoy": 1.0}
    g["rank"] = [1.0, np.nan, np.nan, np.nan]                                                                       # unranked bushes are never correct
    assert {m: x for m, x, _ in lm.rank_set_measures(g, pool_set)} == {"rank_peak_order": 0.0, "rank_decoy": 0.0}
    assert lm.rank_set_measures(g, None) == []
