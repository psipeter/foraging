"""scripts/learning_stats.py on small synthetic tables: the estimators recover a known trend and find none where there is none, participant offsets and grid difficulty do not count as learning, and the table is the same every time (no project data)."""

import numpy as np
import pandas as pd
import pytest

import learning_stats as ls

IDS = [f"id{i}" for i in range(5)]


def forage_groups(slope_per_100s, offsets, noise=0.3, n=40, seed=0):
    rng = np.random.default_rng(seed)
    out = []
    for w, off in zip(IDS, offsets):
        t = np.sort(rng.uniform(0, 1.8, n))
        out.append(ls.Group(w, t, off + slope_per_100s * t + rng.normal(0, noise, n)))
    return out


def test_a_known_trend_is_recovered_with_an_interval_around_it_and_a_small_permutation_p_whatever_the_participants_baselines():
    groups = forage_groups(0.4, offsets=[-3, -1, 0, 2, 4])               # large differences between participants
    r = ls.linear_test(groups, n_boot=300, n_perm=300, rng=np.random.default_rng(1))
    assert r["estimate"] == pytest.approx(0.4, abs=0.1)
    assert r["ci_low"] < 0.4 < r["ci_high"] and r["ci_low"] > 0
    assert r["p_perm"] < 0.02


def test_no_trend_gives_an_interval_around_zero_and_a_large_p():
    groups = forage_groups(0.0, offsets=[-3, -1, 0, 2, 4], seed=5)
    r = ls.linear_test(groups, n_boot=300, n_perm=300, rng=np.random.default_rng(1))
    assert r["ci_low"] < 0 < r["ci_high"] and r["p_perm"] > 0.05


def picks(time_effect, seed=2):
    """Five participants x four sets x five picks: the pick's gain follows the grid's best-five gain (which differs across the sets, the grids changing) plus `time_effect` per set."""
    rng = np.random.default_rng(seed)
    rows = []
    for w in IDS:
        for k in range(4):
            bestk = (1.6, 1.2, 1.5, 1.1)[k]                                   # not a straight line in the set: the adjusted slope is identifiable
            for o in range(5):
                rows.append(dict(who=w, session_index=0, slot=0, set=k, t=45.0 * (k + 1), order=o + 1, bestk=bestk, pick=0.8 * bestk + time_effect * k + rng.normal(0, 0.05)))
    return pd.DataFrame(rows)


def test_grid_difficulty_is_not_learning_the_unadjusted_slope_follows_the_grids_and_the_adjusted_one_does_not():
    rng = np.random.default_rng(3)
    none = picks(0.0)
    raw = ls.linear_test(ls.selection_groups(none)[0], 200, 200, rng)
    adj = ls.linear_test(ls.selection_groups(none, adjusted=True)[0], 200, 200, rng)
    assert raw["estimate"] == pytest.approx(-0.096, abs=0.03) and raw["ci_high"] < 0     # falls with the grids
    assert adj["estimate"] == pytest.approx(0.0, abs=0.05)
    some = ls.linear_test(ls.selection_groups(picks(0.1), adjusted=True)[0], 200, 200, rng)
    assert some["estimate"] == pytest.approx(0.1, abs=0.05) and some["ci_low"] > 0        # a real improvement beyond the grids is found


def test_the_sign_count_is_the_number_of_participant_sessions_with_a_positive_slope_and_an_exact_p():
    groups = forage_groups(0.5, [0, 0, 0, 0, 0]) + forage_groups(-0.5, [0, 0, 0, 0, 0], seed=9)[:2]
    k, n, p = ls.sign_count(groups)
    assert (k, n) == (5, 7)
    assert p == pytest.approx(0.453125)                                                  # binomtest(5, 7, 0.5)


def encounters(effect, seed=4, n=500):
    rng = np.random.default_rng(seed)
    out = {}
    for w in IDS:
        value = rng.uniform(0, 2, n)
        time = rng.uniform(0, 1.8, n)
        p = 1 / (1 + np.exp(-(-1.0 + effect * value * time)))
        out[w] = [pd.DataFrame({"value": value, "time": time, "took": (rng.random(n) < p).astype(float)})]
    return out


def test_selectivity_that_grows_with_time_is_found_and_constant_selectivity_is_not():
    rng = np.random.default_rng(6)
    grows = ls.logit_test(encounters(1.5), n_boot=60, n_perm=60, rng=rng)
    assert grows["estimate"] == pytest.approx(1.5, abs=0.5) and grows["ci_low"] > 0 and grows["p_perm"] < 0.1
    flat = ls.logit_test(encounters(0.0, seed=8), n_boot=60, n_perm=60, rng=rng)
    assert flat["ci_low"] < 0 < flat["ci_high"] and flat["p_perm"] > 0.05


def tables():
    rng = np.random.default_rng(7)
    rows = []
    for w in IDS:
        for s in range(2):
            for k in range(30):
                t = 6.0 * k
                rows.append(dict(code="XXX", who=w, session_index=s, slot=s, unit="harvest", unit_index=k, t=t, measure="gain_vs_nearest_rel", value=float(0.3 + 0.004 * t + rng.normal(0, 0.3))))
                value = float(rng.uniform(0, 2))
                for measure, v in (("enc_value_rel", value), ("enc_took_first", float(rng.random() < 0.3))):
                    rows.append(dict(code="XXX", who=w, session_index=s, slot=s, unit="encounter", unit_index=k, t=t, measure=measure, value=v))
    p = picks(0.05)
    p["session_index"] = p["who"].map(lambda w: 0)
    p["slot"] = 0
    p2 = p.assign(session_index=1, slot=1)
    return pd.DataFrame(rows), pd.concat([p, p2], ignore_index=True)


def test_the_table_has_a_row_per_statistic_and_session_and_is_the_same_every_time():
    table, pk = tables()
    a = ls.run_all(table, pk, "XXX", IDS, n_boot=40, n_perm=40, seed=0)
    b = ls.run_all(table, pk, "XXX", IDS, n_boot=40, n_perm=40, seed=0)
    pd.testing.assert_frame_equal(a, b)
    names = set(a["statistic"])
    assert {"foraging_gain_slope", "selectivity_value_x_time", "selection_gain_slope", "selection_gain_slope_grid_adjusted", "foraging_slopes_positive", "selection_slopes_positive"} <= names
    f = a[a["statistic"] == "foraging_gain_slope"].set_index("session")
    assert list(f.index) == ["1", "2", "all"] and (f["estimate"] > 0).all() and (f["n_participants"] == 5).all()
    assert a[a["statistic"] == "foraging_slopes_positive"]["unit"].iloc[0] == "10 of 10 participant-sessions"
