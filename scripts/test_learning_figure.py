"""scripts/learning_figure.py on small synthetic tables: the foraging bins, the per-pick values, the MVT reference, and a whole figure drawn twice (the same pixels) and written to a temporary folder (no project data)."""

import numpy as np
import pandas as pd
import pytest

import learning_figure as lf
import plots


def harvest_rows(who, session_index, times, gains, code="XXX"):
    return [dict(who=who, code=code, session_index=session_index, slot=session_index, unit="harvest", measure="gain_vs_nearest_rel", t=t, value=g) for t, g in zip(times, gains)]


def test_foraging_bins_are_the_mean_gain_per_participant_session_and_30_second_bin_and_the_last_bin_takes_the_end():
    table = pd.DataFrame(harvest_rows("a", 0, [5, 25, 31, 179.9, 185], [1.0, 3.0, 5.0, 7.0, 9.0]) + harvest_rows("b", 0, [10], [2.0]) + harvest_rows("a", 1, [40], [4.0]) + harvest_rows("c", 0, [1], [99.0]))
    out = lf.foraging_bins(table, "XXX", ["a", "b"], duration=180.0).set_index(["who", "slot", "bin"])
    assert out.loc[("a", 0, 0), "gain"] == pytest.approx(2.0) and out.loc[("a", 0, 0), "t"] == pytest.approx(15.0)       # 5 s and 25 s
    assert out.loc[("a", 0, 1), "gain"] == pytest.approx(5.0)
    assert out.loc[("a", 0, 5), "gain"] == pytest.approx(8.0) and out.loc[("a", 0, 5), "t"] == pytest.approx(165.0)      # 179.9 s and 185 s share the last bin
    assert out.loc[("b", 0, 0), "gain"] == pytest.approx(2.0) and ("a", 1, 1) in out.index
    assert "c" not in set(out.reset_index()["who"])                                                                       # not among the ids


def test_other_rows_and_codes_do_not_change_the_bins():
    rows = harvest_rows("a", 0, [5], [1.0]) + harvest_rows("a", 0, [5], [50.0], code="YYY") + [dict(who="a", code="XXX", session_index=0, slot=0, unit="set", measure="pick_gain", t=5.0, value=9.0)]
    out = lf.foraging_bins(pd.DataFrame(rows), "XXX", ["a"])
    assert list(out["gain"]) == [1.0]


def test_a_picks_value_is_its_distance_above_the_grids_mean_over_the_world_mean_and_the_best_five_gain_is_the_same_for_the_five_best():
    grid = np.arange(10.0)                                            # mean 4.5; best five 5 to 9, mean 7
    gains, bestk = lf.pick_values(grid, [9.0, 8.0, 0.0], world_mean=2.0, k=5)
    assert gains == pytest.approx([2.25, 1.75, -2.25])
    assert bestk == pytest.approx((7.0 - 4.5) / 2.0)


def test_the_mvt_reference_is_its_mean_gain_on_the_sessions_own_world_and_belongs_to_the_session_of_the_same_position(tmp_path):
    rows = []
    for who, name, same, value in (("mvt", "XXX_S1", 1, 1.0), ("mvt", "XXX_S1", 1, 2.0), ("mvt", "XXX_S1", 0, 50.0), ("mvt", "XXX_S2", 1, 3.0), ("learner", "XXX_S1", 1, 99.0)):
        rows.append(dict(who=who, name=name, same_world=same, measure="gain_vs_nearest_rel", value=value))
        rows.append(dict(who=who, name=name, same_world=same, measure="patch_left", value=7.0))
    path = tmp_path / "agents.csv"
    pd.DataFrame(rows).to_csv(path, index=False)
    ref = lf.mvt_gain(path)
    assert ref == {"XXX_S1": pytest.approx(1.5), "XXX_S2": pytest.approx(3.0)}
    assert lf.reference_for(ref, 0) == pytest.approx(1.5) and lf.reference_for(ref, 1) == pytest.approx(3.0) and lf.reference_for(ref, 2) is None
    assert lf.mvt_gain(tmp_path / "missing.csv") == {}


def synthetic(n_people=5, n_slots=3):
    ids = [f"id{i}" for i in range(n_people)]
    rng = np.random.default_rng(3)
    fb = pd.DataFrame([dict(who=w, session_index=s, slot=s, bin=b, t=(b + 0.5) * 30, gain=float(rng.normal(0.2 * b, 0.3))) for w in ids for s in range(n_slots) for b in range(6)])
    pk = pd.DataFrame([dict(who=w, session_index=s, slot=s, name=f"XXX_S{s + 1}", set=k, t=lf.SELECTION_TIMES[k], order=o, pick=float(rng.normal(1.0, 0.4)), bestk=1.4 - 0.05 * k)
                       for w in ids for s in range(n_slots) for k in range(4) for o in range(1, 6)])
    return fb, pk, {"XXX_S1": 1.5, "XXX_S2": 1.7, "XXX_S3": 1.2}, ids


def test_the_figure_has_a_column_per_complexity_and_two_rows_and_is_the_same_every_time(tmp_path):
    import matplotlib.pyplot as plt
    fb, pk, ref, ids = synthetic()
    labels = {w: f"P{i + 1}" for i, w in enumerate(ids)}
    pixels = []
    for _ in range(2):
        fig = lf.draw_figure(fb, pk, ref, ids, labels, "XXX", "paper")
        assert len(fig.axes) >= 6
        assert fig.axes[0].get_title() == "XXX complexity 1" and fig.axes[2].get_title() == "XXX complexity 3"
        assert list(fig.axes[3].get_xticks()) == [0, *lf.SELECTION_TIMES]
        fig.canvas.draw()
        pixels.append(np.asarray(fig.canvas.buffer_rgba()).copy())
        fig.savefig(tmp_path / "f.svg")
        plt.close(fig)
    assert np.array_equal(pixels[0], pixels[1])                                   # seeded bootstrap, no randomness elsewhere
    assert (tmp_path / "f.svg").stat().st_size > 1000


def test_a_figure_uses_the_projects_colours_in_the_order_of_the_sorted_ids():
    fb, pk, ref, ids = synthetic(n_people=3, n_slots=1)
    fig = lf.draw_figure(fb, pk, ref, ids, {w: w for w in ids}, "XXX", "paper")
    colours = [matplotlib_color(line.get_color()) for line in fig.axes[0].lines if line.get_marker() not in ("", "None", None)]
    assert colours[:3] == [matplotlib_color(c) for c in plots.SERIES[:3]]


def matplotlib_color(c):
    import matplotlib.colors as mc
    return mc.to_hex(c)


def test_the_two_sessions_of_a_complexity_share_a_slot_and_a_bin_averages_them():
    import learning_measures as lm
    assert [lm.slot_of(n) for n in ("PCX_S1", "PCX_M1", "PCX_S3", "PCX_M3")] == [0, 0, 2, 2]
    rows = harvest_rows("a", 4, [5], [1.0]) + harvest_rows("a", 1, [10], [3.0])                          # the S session played fifth, the M session second: one complexity
    for r in rows:
        r["slot"] = 0
    out = lf.foraging_bins(pd.DataFrame(rows), "XXX", ["a"], duration=180.0)
    assert len(out) == 1 and out["gain"].iloc[0] == pytest.approx(2.0) and out["slot"].iloc[0] == 0
