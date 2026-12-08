"""How the selection grids' zoom affects what a selection score can show, with simulated pickers of fixed skill (PI, 2026-12-08; no participants, nothing recorded in the results database).

    ./venv/bin/python scripts/grid_sensitivity.py [--sessions PCX_S1 PCX_S2 PCX_S3] [--selections 4] [--draws 6000] [--out figures/fine_grid/grid_sensitivity_PCX]

The question: the dense selections zoom (both axes' spacing falls to 0.75 of its first over the session, `grid_schedule.py`), so a grid's mean value rises with the selection number. That is a confound for the raw score (the summed true
value of the five bushes picked), and the finer spacing is supposed to let a selection show finer knowledge of the value map. For each session's real grid plan (`grid_schedule.plan_session`: the peak's walk, the orientation, the spacings) three
spacing schedules are compared with the peak path held fixed: `zoom` (the plan), `coarse` (the first spacing at every selection) and `fine` (the last spacing at every selection). On each grid a picker of fixed skill takes the five
bushes it perceives to be best:

  L (location error): it perceives the value map shifted by a random offset, normal with standard deviation sigma (in the shape and colour axes' units, drawn once per selection), so its knowledge has a fixed precision in feature space,
      whatever the grid's spacing;
  V (value noise): it perceives each bush's value plus independent normal noise with standard deviation sigma (in points per fruit).

Per grid and sigma it records the mean and standard deviation (over `--draws` pickers) of the summed true value of the picks (`sum`) and of that as a share of the way from random picks (the grid's mean times five, 0) to the five
best bushes (1) (`frac`), and the grid's `random` and `best`. The same random numbers are used for every grid and sigma (common random numbers), seed 0. The summary (`<out>_summary.txt`) gives, per model and schedule:
(1) the drift: the change of the expected `sum` and `frac` from the first to the last selection at constant skill, which is the grid's own part of any rise a person shows; (2) the learning signal: the gain in `sum` and the d' of one
selection (gain over the pooled standard deviation) when skill improves from one sigma to a smaller one, by selection (the mean over the sessions). The rows are in `<out>.csv`, the arguments and inputs in `<out>_provenance.json`.

Assumptions to keep in mind: a constant-skill picker with one precision whatever the spacing (a real participant also has to see the finer grid, which is harder); the sessions' own peak walks (the walk changes the grid's
position as well as its spacing, so a constant-spacing plan still drifts a little); a selection scored alone (a session of four selections averages four independent ones). `scripts/test_grid_sensitivity.py` tests the
computations on synthetic grids.
"""

import argparse
import json
import subprocess
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import figure_paths

ROOT = Path(__file__).resolve().parent.parent
N_CELLS = 25
LEVELS = {"L": (0.0, 0.05, 0.10, 0.15, 0.20, 0.30), "V": (0.0, 0.5, 1.0, 1.5, 2.0, 3.0)}
DRIFT_SIGMAS = {"L": (0.10, 0.20), "V": (1.0, 2.0)}
IMPROVEMENTS = {"L": ((0.30, 0.20), (0.20, 0.10), (0.10, 0.05), (0.05, 0.0)), "V": ((3.0, 2.0), (2.0, 1.0), (1.0, 0.5), (0.5, 0.0))}
SCHEDULES = ("zoom", "coarse", "fine")
PICKS = 5


def draws(n, seed=0, cells=N_CELLS):
    """Standard normal numbers shared by every grid and sigma: the map offsets (n x 1 x 2) and the value noise (n x `cells`)."""
    rng = np.random.default_rng(seed)
    return rng.normal(0, 1, (n, 1, 2)), rng.normal(0, 1, (n, cells))


def simulate(value_fn, cells, sigma, model, delta, noise, picks=PICKS):
    """(sums, fracs, random, best) of the pickers of skill `sigma` on one grid taking `picks` bushes: `cells` (any number x 2) in feature space, `value_fn(points)` the true value of points (m x 2). `delta`, `noise`: `draws` (for this many cells)."""
    true = np.asarray(value_fn(cells), float)
    best, random = float(np.sort(true)[-picks:].sum()), float(picks * true.mean())
    if model == "L":
        perceived = np.asarray(value_fn((cells[None] + sigma * delta).reshape(-1, 2)), float).reshape(len(delta), len(cells))
    elif model == "V":
        perceived = true[None] + sigma * noise
    else:
        raise ValueError(f"unknown model {model!r}")
    top = np.argsort(-perceived, axis=1)[:, :picks]
    sums = true[top].sum(axis=1)
    return sums, (sums - random) / (best - random), random, best


def schedules_of(spacings):
    """{schedule: the shape spacing of each selection}: the plan's (`zoom`), its first at every selection (`coarse`) and its last (`fine`)."""
    return {"zoom": list(spacings), "coarse": [spacings[0]] * len(spacings), "fine": [spacings[-1]] * len(spacings)}


def sweep_grids(name, value_fn, make_cells, path_spacings, delta, noise, levels=LEVELS):
    """The rows of one session: for every schedule, selection, model and sigma. `make_cells(selection index, spacing)` gives the grid's cells; `path_spacings` the plan's shape spacings."""
    rows = []
    for schedule, spacings in schedules_of(path_spacings).items():
        for k, s in enumerate(spacings):
            cells = make_cells(k, s)
            for model, sigmas in levels.items():
                for sigma in sigmas:
                    sums, fracs, random, best = simulate(value_fn, cells, sigma, model, delta, noise)
                    rows.append({"session": name, "schedule": schedule, "set": k + 1, "spacing": s, "model": model, "sigma": sigma, "sum": sums.mean(), "sum_sd": sums.std(), "frac": fracs.mean(), "frac_sd": fracs.std(),
                                 "random": random, "best": best})
    return rows


def sweep(sessions, selections, n_draws, seed=0):
    """The table for the real sessions: the plan of each from `grid_schedule.plan_session`, the world's value map."""
    import dense_grid as d
    import grid_schedule as gs
    delta, noise = draws(n_draws, seed)
    rows = []
    for name in sessions:
        world, _ = d.load_world(name)
        plan = gs.plan_session(name, selections=selections, zoom=gs.ZOOM)
        index, ratio = [g["index"] for g in plan], plan[0]["ratio"]
        rows += sweep_grids(name, world.value, lambda k, s, w=world, ix=index, r=ratio: d.grid_cells(w.peak, ix[k][0], ix[k][1], s, r), [g["s"] for g in plan], delta, noise)
    return pd.DataFrame(rows)


def drift(df, model, sigma, schedule):
    """(the change of the expected sum, of the expected frac) from the first to the last selection, the mean over the sessions."""
    t = df[(df["schedule"] == schedule) & (df["model"] == model) & (df["sigma"] == sigma)].groupby("set")[["sum", "frac"]].mean()
    return float(t["sum"].iloc[-1] - t["sum"].iloc[0]), float(t["frac"].iloc[-1] - t["frac"].iloc[0])


def improvement(df, model, worse, better, schedule):
    """By selection, the mean over the sessions of the gain in the expected sum when skill improves from sigma `worse` to `better`, and of the d' of one selection (the gain over the pooled standard deviation)."""
    a = df[(df["schedule"] == schedule) & (df["model"] == model) & (df["sigma"] == worse)].set_index(["session", "set"])
    b = df[(df["schedule"] == schedule) & (df["model"] == model) & (df["sigma"] == better)].set_index(["session", "set"])
    gain = b["sum"] - a["sum"]
    dprime = gain / np.sqrt((a["sum_sd"] ** 2 + b["sum_sd"] ** 2) / 2)
    return gain.groupby("set").mean(), dprime.groupby("set").mean()


def summary(df):
    """The text of the two summaries: the drift at constant skill and the learning signal, per model and schedule."""
    out = ["(1) DRIFT at constant skill: the change from the first to the last selection (the mean over the sessions)"]
    for model in DRIFT_SIGMAS:
        for sigma in DRIFT_SIGMAS[model]:
            for schedule in SCHEDULES:
                s, f = drift(df, model, sigma, schedule)
                out.append(f"  model {model} sigma {sigma:<4}  {schedule:6s} sum {s:+.2f}  frac {f:+.2f}")
    out.append("")
    out.append("(2) LEARNING SIGNAL: skill improves from sigma a to b; by selection, the gain in the sum and the d' of one selection (the mean over the sessions)")
    for model, pairs in IMPROVEMENTS.items():
        for a, b in pairs:
            for schedule in SCHEDULES:
                g, d = improvement(df, model, a, b, schedule)
                out.append(f"  model {model} {a}->{b}  {schedule:6s} gain {np.round(g.to_numpy(), 2).tolist()}  d' {np.round(d.to_numpy(), 2).tolist()}")
    spacing = df[(df["schedule"] == "zoom") & (df["model"] == "L") & (df["sigma"] == 0.0)].pivot_table(index="session", columns="set", values="spacing")
    out += ["", "The plan's shape spacing by selection (feature units):", spacing.round(3).to_string()]
    return "\n".join(out)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--sessions", nargs="+", default=["PCX_S1", "PCX_S2", "PCX_S3"], help="base sessions (an _M copy is the exact transpose)")
    ap.add_argument("--selections", type=int, default=4, help="selections per session (the pilots: 4)")
    ap.add_argument("--draws", type=int, default=6000, help="simulated pickers per grid and sigma")
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--out", default=None, help="path without extension (default results/grid_sensitivity/<code of the first session>)")
    args = ap.parse_args(argv)
    df = sweep(args.sessions, args.selections, args.draws, args.seed)
    out = Path(args.out) if args.out else figure_paths.figure_path("fine_grid", "grid_sensitivity_" + args.sessions[0].split("_")[0])
    out.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(f"{out}.csv", index=False)
    text = summary(df)
    Path(f"{out}_summary.txt").write_text(text + "\n")
    git = lambda *a: subprocess.run(["git", "-C", str(ROOT), *a], capture_output=True, text=True).stdout.strip()
    prov = {"command": "grid_sensitivity.py " + " ".join(argv if argv is not None else sys.argv[1:]), "commit": git("rev-parse", "--short", "HEAD"), "dirty": bool(git("status", "--porcelain", "--untracked-files=no")),
            "sessions": args.sessions, "selections": args.selections, "draws": args.draws, "seed": args.seed, "levels": {k: list(v) for k, v in LEVELS.items()}}
    Path(f"{out}_provenance.json").write_text(json.dumps(prov, indent=2) + "\n")
    print(text)
    print(f"\nwrote {out}.csv, _summary.txt, _provenance.json")


if __name__ == "__main__":
    main()
