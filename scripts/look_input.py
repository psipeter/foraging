"""Mouse input quality and look speed per session, from a downloaded log (human_data.py).

    ./venv/bin/python scripts/look_input.py [--exclude petertest] [--root ForagingData]

For every participant session: the minutes of play, the mouse movements the game rejected as impossible (`look_spike` events, with the session's total in
`look_spike_total`; builds from 2026-12-02 on, `MouseFilter`), the frames per minute whose yaw rate in the trajectory exceeds the cap (`over_cap_per_minute`: for an older log this
is how many spikes the filter would have rejected; for a newer one the filtered log has none left), and the participant's look-speed multiplier (`look_sensitivity` events: at the session
start and at every change). The cap is `SessionConfig.mouseMaxDegreesPerSecond`.
"""

import argparse
import json

import numpy as np
import pandas as pd

import human_data

CAP_DEG_PER_S = 1200.0
LONGEST_FRAME = 0.2            # a longer frame is a pause or a break, not look input


def over_cap_per_minute(traj, cap=CAP_DEG_PER_S):
    """Frames per minute of play whose yaw changed faster than `cap` degrees per second. `traj` has columns t and yaw (degrees; an angle that wraps at 360 is handled)."""
    t = np.asarray(traj["t"], dtype=float)
    yaw = np.asarray(traj["yaw"], dtype=float)
    dt = np.diff(t)
    step = np.abs((np.diff(yaw) + 180.0) % 360.0 - 180.0)
    ok = (dt > 0.005) & (dt < LONGEST_FRAME)
    minutes = dt[ok].sum() / 60.0
    return float((step[ok] / dt[ok] > cap).sum() / minutes) if minutes > 0 else 0.0


def sensitivity_timeline(events):
    """[(session time, multiplier, source)] from a session's `look_sensitivity` events."""
    out = []
    for row in events[events["type"] == "look_sensitivity"].itertuples():
        payload = json.loads(row.payload) if isinstance(row.payload, str) and row.payload else {}
        out.append((float(row.t), float(payload.get("multiplier", np.nan)), payload.get("source", "")))
    return out


def spike_count(events):
    """The session's rejected mouse movements: the logged total, else the single events (the first 300 are logged one by one)."""
    total = events[events["type"] == "look_spike_total"]
    if len(total):
        return int(json.loads(total.iloc[-1]["payload"])["n"])
    return int((events["type"] == "look_spike").sum())


def summary(humans):
    rows = []
    for s in humans.sessions.merge(humans.participants[["run_id", "participant", "experiment"]], on="run_id", suffixes=("", "_p")).itertuples():
        try:
            traj = humans.trajectory(s.run_id, int(s.session_index))
        except Exception:
            continue
        ev = humans.events[(humans.events["run_id"] == s.run_id) & (humans.events["session_index"] == s.session_index)]
        timeline = sensitivity_timeline(ev)
        t = traj["t"].values
        dt = np.diff(t)
        minutes = dt[(dt > 0.005) & (dt < LONGEST_FRAME)].sum() / 60.0
        rows.append(dict(participant=s.participant, experiment=s.experiment, session=int(s.session_index), minutes=round(minutes, 2), spikes=spike_count(ev),
                         over_cap_per_minute=round(over_cap_per_minute(traj), 2), look_speed_start=timeline[0][1] if timeline else np.nan,
                         look_speed_changes=sum(1 for x in timeline if x[2] == "key")))
    return pd.DataFrame(rows)


def main():
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    p.add_argument("--root", default=str(human_data.DATA_DIR))
    p.add_argument("--exclude", nargs="*", default=["petertest"])
    a = p.parse_args()
    table = summary(human_data.load(a.root, exclude=tuple(a.exclude)))
    pd.set_option("display.width", 200)
    print(table.to_string(index=False))


if __name__ == "__main__":
    main()
