"""look_input.py on hand-made trajectories and events."""

import json

import numpy as np
import pandas as pd
import pytest

import look_input as li


def traj(steps, dt=1 / 60):
    yaw = np.cumsum(np.r_[0.0, steps])
    return pd.DataFrame({"t": np.arange(len(yaw)) * dt, "yaw": yaw})


def test_a_smooth_turn_has_no_frame_over_the_cap_and_a_jump_is_counted_once_per_minute_of_play():
    smooth = traj(np.full(600, 5.0))                         # 300 degrees/s for 10 s
    assert li.over_cap_per_minute(smooth) == 0.0
    jumpy = traj(np.r_[np.full(299, 1.0), 40.0, np.full(300, 1.0)])      # one 40-degree frame (2,400 degrees/s) in 10 s
    assert li.over_cap_per_minute(jumpy) == pytest.approx(6.0, rel=0.02)


def test_a_wrap_at_360_is_not_a_jump_and_a_long_frame_is_not_look_input():
    wrapped = pd.DataFrame({"t": np.arange(5) / 60, "yaw": [358.0, 359.0, 0.0, 1.0, 2.0]})
    assert li.over_cap_per_minute(wrapped) == 0.0
    paused = pd.DataFrame({"t": [0.0, 0.0167, 5.0, 5.0167], "yaw": [0.0, 1.0, 90.0, 91.0]})      # 89 degrees across a 5 s gap
    assert li.over_cap_per_minute(paused) == 0.0


def test_sensitivity_timeline_and_spike_count():
    ev = pd.DataFrame({"type": ["look_sensitivity", "look_spike", "look_spike", "look_sensitivity", "look_spike_total"], "t": [0.0, 3.0, 4.0, 9.0, 170.0],
                       "payload": [json.dumps({"multiplier": 1.0, "source": "start"}), "", "", json.dumps({"multiplier": 1.25, "source": "key"}), json.dumps({"n": 412})]})
    assert li.sensitivity_timeline(ev) == [(0.0, 1.0, "start"), (9.0, 1.25, "key")]
    assert li.spike_count(ev) == 412                         # the total wins over the (throttled) single events
    assert li.spike_count(ev[ev["type"] != "look_spike_total"]) == 2
