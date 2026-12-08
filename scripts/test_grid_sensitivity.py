"""scripts/grid_sensitivity.py on synthetic grids and a synthetic Gaussian value map: the pickers, the three schedules, the drift and the learning-signal summaries (no project data)."""

import numpy as np
import pandas as pd
import pytest

import grid_sensitivity as gsn

PEAK = np.array([0.5, 0.5])


def value_fn(points):
    return 6.0 * np.exp(-np.sum((np.asarray(points) - PEAK) ** 2, axis=1) / (2 * 0.25 ** 2))


def lattice(spacing):
    axis = np.arange(5) - 2
    return np.array([(PEAK[0] + a * spacing, PEAK[1] + b * spacing) for a in axis for b in axis])


DELTA, NOISE = gsn.draws(2000, seed=1)


def test_a_picker_without_error_takes_the_five_best_and_random_is_five_times_the_mean_for_both_models():
    cells = lattice(0.15)
    true = np.sort(value_fn(cells))
    for model in "LV":
        sums, fracs, random, best = gsn.simulate(value_fn, cells, 0.0, model, DELTA, NOISE)
        assert best == pytest.approx(true[-5:].sum()) and random == pytest.approx(5 * true.mean())
        assert sums == pytest.approx(np.full(2000, best)) and fracs == pytest.approx(np.ones(2000))


def test_more_error_lowers_the_expected_share_for_both_models_and_a_picker_never_beats_the_best_five():
    cells = lattice(0.15)
    for model, sigmas in (("L", (0.0, 0.1, 0.2, 0.4)), ("V", (0.0, 1.0, 2.0, 4.0))):
        means = [gsn.simulate(value_fn, cells, s, model, DELTA, NOISE)[1].mean() for s in sigmas]
        assert means == sorted(means, reverse=True) and means[-1] < 0.8
        sums, _, _, best = gsn.simulate(value_fn, cells, sigmas[-1], model, DELTA, NOISE)
        assert sums.max() <= best + 1e-9


def test_the_draws_are_the_same_for_the_same_seed_and_the_unknown_model_is_refused():
    a, b = gsn.draws(10, 3), gsn.draws(10, 3)
    assert np.array_equal(a[0], b[0]) and np.array_equal(a[1], b[1]) and a[0].shape == (10, 1, 2) and a[1].shape == (10, 25)
    with pytest.raises(ValueError):
        gsn.simulate(value_fn, lattice(0.15), 0.1, "X", *a)


def test_the_schedules_are_the_plan_the_first_spacing_and_the_last():
    s = gsn.schedules_of([0.2, 0.15, 0.1])
    assert s == {"zoom": [0.2, 0.15, 0.1], "coarse": [0.2] * 3, "fine": [0.1] * 3}


def table():
    spacings = [0.25, 0.2, 0.15, 0.1]
    return pd.DataFrame(gsn.sweep_grids("XXX", value_fn, lambda k, s: lattice(s), spacings, DELTA, NOISE, levels={"L": (0.0, 0.1, 0.2), "V": (0.0, 1.0, 2.0)}))


def test_zooming_in_on_the_peak_raises_the_expected_sum_at_constant_skill_and_constant_spacing_does_not():
    df = table()
    assert set(df["schedule"]) == {"zoom", "coarse", "fine"} and len(df) == 3 * 4 * 6
    zoom_sum, zoom_frac = gsn.drift(df, "L", 0.2, "zoom")
    flat_sum, flat_frac = gsn.drift(df, "L", 0.2, "coarse")
    assert zoom_sum > 1.0 and abs(flat_sum) < 1e-9 and abs(flat_frac) < 1e-9          # identical grids give an identical expected score
    assert df[(df["schedule"] == "zoom") & (df["model"] == "L") & (df["sigma"] == 0.0)]["random"].is_monotonic_increasing


def test_the_improvement_summary_is_the_gain_in_the_sum_and_its_d_prime_by_selection():
    df = table()
    gain, dprime = gsn.improvement(df, "V", 2.0, 1.0, "coarse")
    assert len(gain) == 4 and (gain > 0).all() and (dprime > 0).all() and gain.iloc[0] == pytest.approx(gain.iloc[-1])           # constant grid: the same gain every selection
    a = df[(df["schedule"] == "coarse") & (df["model"] == "V") & (df["sigma"] == 2.0) & (df["set"] == 1)].iloc[0]
    b = df[(df["schedule"] == "coarse") & (df["model"] == "V") & (df["sigma"] == 1.0) & (df["set"] == 1)].iloc[0]
    assert dprime.iloc[0] == pytest.approx((b["sum"] - a["sum"]) / np.sqrt((a["sum_sd"] ** 2 + b["sum_sd"] ** 2) / 2))


def test_the_summary_text_names_the_drift_and_the_learning_signal_for_every_schedule():
    df = table()
    for model, pairs in gsn.IMPROVEMENTS.items():
        pass
    df = df[df["model"].isin(("L", "V"))]
    text = gsn.summary(df)
    assert "DRIFT" in text and "LEARNING SIGNAL" in text and "zoom" in text and "coarse" in text and "fine" in text
