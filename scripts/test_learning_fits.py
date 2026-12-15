"""scripts/learning_fit.py, learning_foraging.py and learning_selection.py on small synthetic tables: the per-participant fits (r², p, slope), the realized values are the fruits' mean rewards, the selection sums, and both figures are drawn (no project data)."""

import numpy as np
import pandas as pd
import pytest

import learning_fit as fit
import learning_foraging as lfo
import learning_selection as lse

IDS = [f"id{i}" for i in range(5)]


def line_frame(slope, noise=0.1, seed=0):
    rng = np.random.default_rng(seed)
    rows = []
    for i, w in enumerate(IDS):
        for t in np.linspace(0, 180, 12):
            rows.append(dict(who=w, t=t, value=3.0 * i + slope * t / 100 + rng.normal(0, noise)))
    return pd.DataFrame(rows)


def test_each_participants_r2_p_and_slope_are_those_of_its_own_least_squares_line():
    table = fit.fits_table(line_frame(0.8, noise=0.05), IDS, {w: w.upper() for w in IDS}, session=1)
    assert list(table["who"]) == IDS and (table["session"] == 1).all() and list(table["label"])[0] == "ID0"
    assert table["slope"].between(0.7, 0.9).all() and (table["r2"] > 0.95).all() and (table["p"] < 0.001).all() and (table["n"] == 12).all()
    flat = fit.fits_table(line_frame(0.0, noise=1.0, seed=3), IDS, {w: w for w in IDS})
    assert (flat["r2"] < 0.6).all() and flat["p"].max() > 0.05


def test_a_participant_with_too_few_points_or_one_time_has_no_fit():
    frame = pd.DataFrame([dict(who="a", t=5.0, value=1.0), dict(who="a", t=5.0, value=2.0), dict(who="a", t=5.0, value=3.0), dict(who="b", t=1.0, value=1.0), dict(who="b", t=9.0, value=2.0)])
    assert fit.fit_of(frame[frame["who"] == "a"]) is None and fit.fit_of(frame[frame["who"] == "b"]) is None
    assert len(fit.fits_table(frame, ["a", "b", "c"], {"a": "a", "b": "b", "c": "c"})) == 0


def test_the_p_text_has_a_floor():
    assert fit.p_text(0.0004) == "p<0.001" and fit.p_text(0.0316) == "p=0.032"


def harvest(run, who, t, value, first, s=0, code="XXX", measure="value"):
    return dict(run=run, who=who, code=code, session_index=s, slot=s, unit="harvest", measure=measure, t=t, first_in_visit=first, value=value)


def test_harvest_values_keep_the_value_measure_of_the_ids_and_the_first_bush_flag():
    table = pd.DataFrame([harvest("r", "a", 9.0, 3.0, 0.0), harvest("r", "a", 2.0, 1.0, 1.0), harvest("r", "a", 5.0, 7.0, 0.0, measure="gain_vs_nearest_rel"), harvest("r", "c", 1.0, 4.0, 1.0)])
    out = lfo.harvest_values(table, "XXX", ["a"])
    assert list(out["t"]) == [2.0, 9.0] and list(out["first"]) == [1.0, 0.0] and list(out["value"]) == [1.0, 3.0]


def test_realized_values_are_the_mean_reward_of_the_fruits_taken_from_the_bush_matched_by_its_first_fruit_time():
    hv = pd.DataFrame([harvest("r", "a", 2.0, 9.0, 1.0), harvest("r", "a", 5.0, 9.0, 0.0), harvest("r", "a", 7.0, 9.0, 0.0)]).rename(columns={"first_in_visit": "first"})
    fruits = pd.DataFrame([dict(run_id="r", session_index=0, slot=0, t=t, tree_id=i, reward=x) for i, t, x in ((4, 2.0, 2.0), (4, 2.2, 4.0), (6, 5.0, 1.0), (6, 5.2, 1.0))])
    out = lfo.realized_values(hv, fruits)
    assert list(out["value"]) == [3.0, 1.0] and list(out["t"]) == [2.0, 5.0]                  # the harvest at 7 s has no fruit row


def test_agent_points_use_the_own_world_and_the_line_is_the_least_squares_one(tmp_path):
    path = tmp_path / "a.csv"
    rows = [dict(who="mvt", same_world=1, unit="harvest", measure="value", run="s", slot=0, visit=v, t=t, first_in_visit=f, value=2.0 + 0.01 * t) for v, t, f in ((0, 10.0, 1), (0, 20.0, 0), (1, 30.0, 1), (1, 40.0, 0))]
    rows.append(dict(who="mvt", same_world=0, unit="harvest", measure="value", run="s", slot=0, visit=0, t=50.0, first_in_visit=1, value=99.0))
    pd.DataFrame(rows).to_csv(path, index=False)
    assert len(lfo.agent_points(path, "mvt")) == 4 and len(lfo.agent_points(path, "mvt", "first")) == 2 and len(lfo.agent_points(path, "mvt", "patch", min_bushes=1)) == 2 and len(lfo.agent_points(path, "mvt", "patch")) == 0
    a0, b0 = lfo.agent_lines(lfo.agent_points(path, "mvt"))[0]
    assert a0 == pytest.approx(2.0) and b0 == pytest.approx(0.01)
    assert lfo.agent_lines(lfo.agent_points(path, "mvt", "first")) == {} and len(lfo.agent_points(tmp_path / "none.csv", "mvt")) == 0         # two points are no line


def picks_frame():
    rng = np.random.default_rng(2)
    return pd.DataFrame([dict(who=w, session_index=s, slot=s, set=k, t=45.0 * (k + 1), order=o, value=float(rng.uniform(3, 6)), grid_mean=2.0, bestk_value=5.0, k=5)
                         for w in IDS for s in range(2) for k in range(4) for o in range(1, 6)] + [dict(who="id0", session_index=0, slot=0, set=0, t=45.0, order=6, value=1.0, grid_mean=2.0, bestk_value=5.0, k=5)][:0])


def test_the_selection_sum_is_the_five_values_added_and_the_references_are_five_times_the_grid_means():
    pk = picks_frame()
    s = lse.set_sums(pk)
    assert len(s) == 5 * 2 * 4
    first = pk[(pk["who"] == "id0") & (pk["session_index"] == 0) & (pk["set"] == 0)]["value"].sum()
    assert s[(s["who"] == "id0") & (s["session_index"] == 0) & (s["set"] == 0)]["value"].iloc[0] == pytest.approx(first)
    assert lse.references(s)[(1, 2)] == (10.0, 25.0)
    assert len(lse.set_sums(pk.iloc[1:])) == 5 * 2 * 4 - 1                                   # a set with four picks is not a selection of five


def test_both_figures_are_drawn_with_a_column_per_complexity():
    import matplotlib.pyplot as plt
    rng = np.random.default_rng(1)
    hv = pd.DataFrame([dict(run="r" + w, who=w, session_index=s, slot=s, t=float(t), visit=i // 3, value=float(rng.uniform(0, 6)), first=float(i % 3 == 0)) for w in IDS for s in range(2) for i, t in enumerate(np.sort(rng.uniform(0, 180, 30)))])
    refs = {k: {"nearest": {0: (1.8, 0.0), 1: (2.0, 0.001)}, "mvt": {0: (4.0, 0.0), 1: (4.2, -0.001)}} for k in ("all", "first", "top", "patch")}
    tops = hv[hv["first"] == 1].assign(value=lambda d: 4.5 + d["value"] / 10)
    fig, fits = lfo.draw_figure(hv, tops, refs, IDS, {w: w for w in IDS}, "XXX", "paper", rows=("all", "first", "top", "patch"))
    assert fig.axes[0].get_title() == "XXX complexity 1" and fig.axes[1].get_title() == "XXX complexity 2"
    assert set(fits["row"]) == {"all", "first", "top", "patch"} and set(fits["session"]) == {1, 2}
    plt.close(fig)
    fig, fits = lfo.draw_figure(hv, tops, refs, IDS, {w: w for w in IDS}, "XXX", "paper")                     # the default: the harvests and the patch visits
    assert set(fits["row"]) == {"all", "patch"} and len(fig.axes) == 4
    plt.close(fig)
    fig, fits = lse.draw_figure(lse.set_sums(picks_frame()), IDS, {w: w for w in IDS}, "XXX", "paper")
    assert fig.axes[1].get_title() == "XXX complexity 2" and len(fits) == 10 and (fits["n"] == 4).all()
    plt.close(fig)


def test_a_patch_visit_is_one_point_at_its_first_harvest_with_the_mean_or_median_of_its_bushes():
    hv = pd.DataFrame([dict(run="r", who="a", session_index=0, slot=0, visit=v, t=t, value=x) for v, t, x in ((0, 3.0, 1.0), (0, 1.0, 2.0), (0, 2.0, 9.0), (1, 7.0, 4.0))])
    m, d = lfo.patch_values(hv, min_bushes=1), lfo.patch_values(hv, "median", min_bushes=1)
    assert list(m["t"]) == [1.0, 7.0] and list(m["n"]) == [3, 1] and list(m["value"]) == [4.0, 4.0] and list(d["value"]) == [2.0, 4.0]
    assert list(lfo.patch_values(hv)["n"]) == [3]                                   # by default a visit of fewer than three bushes (the session's end cut it) is left out
