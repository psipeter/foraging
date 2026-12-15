"""scripts/learning_efficiency.py on small synthetic tables: the sliding window rates, the independent windows, the agents' lines, and the figure is drawn (no project data)."""

import numpy as np
import pandas as pd
import pytest

import learning_efficiency as le


def test_a_window_counts_the_rewards_taken_inside_it_over_its_length():
    centres, rate = le.window_rates([10.0, 20.0, 70.0], [3.0, 3.0, 6.0], window=60.0, step=30.0, duration=180.0)
    assert list(centres) == [30.0, 60.0, 90.0, 120.0, 150.0]
    assert rate == pytest.approx(np.array([6, 6, 6, 0, 0]) / 60)          # [0, 60): 10 s and 20 s; [30, 90) and [60, 120): 70 s; the rest none


def test_the_independent_windows_are_those_that_share_no_fruit():
    f = pd.DataFrame(dict(who="a", name="X_S1", slot=0, session_index=0, t=np.linspace(0, 299, 50), reward=1.0))
    t = le.rate_table(f)
    assert list(t[t["independent"] == 1]["t"]) == [30.0, 90.0, 150.0, 210.0, 270.0] and len(t) == 25


def test_an_agents_line_is_the_least_squares_line_through_its_window_rates():
    r = pd.DataFrame([dict(who="mvt", slot=0, t=t, value=2.0 + 0.01 * t) for t in (30.0, 90.0, 150.0)])
    a0, b0 = le.agent_lines(r)["mvt"][0]
    assert a0 == pytest.approx(2.0) and b0 == pytest.approx(0.01)


def test_the_figure_is_drawn_with_a_column_per_complexity():
    import matplotlib.pyplot as plt
    rng = np.random.default_rng(0)
    ids = ["a", "b"]
    f = pd.DataFrame([dict(who=w, name=f"X_S{s + 1}", slot=s, session_index=s, t=float(t), reward=float(rng.uniform(0, 6))) for w in ids for s in range(2) for t in rng.uniform(0, 299, 200)])
    ag = pd.DataFrame([dict(who=a, name=f"X_S{s + 1}", slot=s, session_index=s, t=float(t), reward=float(rng.uniform(0, 6))) for a in ("nearest", "mvt") for s in range(2) for t in rng.uniform(0, 299, 200)])
    fig, fits = le.draw_figure(le.rate_table(f), le.rate_table(ag), ids, {w: w for w in ids}, "XXX", "paper")
    assert fig.axes[0].get_title() == "XXX complexity 1" and set(fits["session"]) == {1, 2} and (fits["n"] == 5).all()                          # a session each: its five independent windows
    plt.close(fig)
