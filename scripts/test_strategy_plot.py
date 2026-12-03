"""scripts/strategy_plot.py on small synthetic tables: the per-session values, the ticks, and a whole figure written to a temporary folder (no project data)."""

import numpy as np
import pandas as pd
import pytest

import strategy_plot as sp


def harvests(who, name, run, visits, gains, source="human", same_world=1):
    """Harvest rows of one session as `learning_measures.py` writes them: `visits` is the number of harvests in each tile visit, `gains` the gain over the nearest bush of each harvest."""
    rows, k = [], 0
    for v, n in enumerate(visits):
        for _ in range(n):
            for measure, value in (("patch_left", float(n)), ("gain_vs_nearest_rel", float(gains[k]))):
                rows.append(dict(source=source, who=who, code="XXX", name=name, run=run, unit="harvest", unit_index=k, visit=v, measure=measure, value=value, same_world=same_world))
            k += 1
    return rows


def test_a_sessions_values_are_harvests_per_visit_and_the_mean_gain():
    rows = pd.DataFrame(harvests("a", "XXX_S1", "r1", [3, 5], [0.0, 0.5, 1.0, 0.0, 0.5, 1.0, 0.5, 0.5]) + harvests("a", "XXX_S2", "r2", [2], [1.0, 3.0]))
    v = sp.session_values(rows).set_index("name")
    assert v.loc["XXX_S1", "per_visit"] == pytest.approx(4.0)          # 8 harvests in 2 visits
    assert v.loc["XXX_S1", "gain"] == pytest.approx(0.5)
    assert v.loc["XXX_S2", "per_visit"] == pytest.approx(2.0) and v.loc["XXX_S2", "gain"] == pytest.approx(2.0)


def test_other_rows_do_not_change_the_values():
    rows = pd.DataFrame(harvests("a", "XXX_S1", "r1", [2, 2], [0.1, 0.2, 0.3, 0.4]))
    extra = pd.DataFrame([dict(source="human", who="a", code="XXX", name="XXX_S1", run="r1", unit="set", unit_index=0, visit=np.nan, measure="hits", value=3.0, same_world=1)])
    pd.testing.assert_frame_equal(sp.session_values(rows), sp.session_values(pd.concat([rows, extra], ignore_index=True)))


def test_ticks_are_round_numbers_that_pad_beyond_the_data_and_a_count_starts_at_its_low_end():
    t = sp.nice_ticks(-0.45, 2.02, n=9)
    assert t[0] < -0.45 and t[-1] > 2.02 and np.allclose(np.diff(t), np.diff(t)[0])
    assert sp.nice_ticks(0, 9.0, pad_low=False)[0] == 0 and sp.nice_ticks(0, 9.0, pad_low=False)[-1] >= 9.0


def test_labels_are_anonymous_by_default_and_stable_in_id_order():
    assert sp.labels_for(["b" * 24, "a" * 24]) == {"a" * 24: "P1", "b" * 24: "P2"}
    assert sp.labels_for(["a" * 24], "id")["a" * 24] == "aaaaaa…aaa"


def test_the_figure_is_written_as_vector_files(tmp_path):
    rng = np.random.default_rng(0)
    rows = []
    for who in ("p" * 24, "q" * 24):
        for s in range(4):
            rows += harvests(who, f"XXX_S{s}", f"{who[0]}{s}", [int(rng.integers(2, 8)) for _ in range(4)], rng.normal(0.3, 0.3, 40))
    for name, n in (("learner", 6), ("mvt", 4)):
        for s in range(n):
            rows += harvests(name, "XXX_S1", f"{name}{s}", [int(rng.integers(2, 8)) for _ in range(4)], rng.normal(0.8, 0.3, 40), source="agent")
    h, a = tmp_path / "h.csv", tmp_path / "a.csv"
    pd.DataFrame([r for r in rows if r["source"] == "human"]).to_csv(h, index=False)
    pd.DataFrame([r for r in rows if r["source"] == "agent"]).to_csv(a, index=False)
    out = tmp_path / "fig"
    sp.main(["--mode", "paper", "--out", str(out), "--humans", str(h), "--agents", str(a)])
    assert (tmp_path / "fig.svg").stat().st_size > 1000 and (tmp_path / "fig.pdf").stat().st_size > 1000
    assert not (tmp_path / "fig.png").exists()


def test_a_mode_is_required():
    with pytest.raises(SystemExit):
        sp.main([])
