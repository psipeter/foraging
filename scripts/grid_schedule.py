"""A schedule-first planner for the dense 5x5 selection grids (PI, 2026-12-02). Replaces the count-driven solver of `dense_grid.py` for the five grids of a session; nothing here is read by the game
and the pools (`selection.py pool`) still use `dense_grid.plan_session` until this is wired in.

Why: the old solver chose each grid's spacing to make the number of points inside the high-value region rise (first 4 to 7, last 10 to 13 of 25), which forced a large and uneven shrink (the spacing
ends at 50 to 72% of the first; in a stretched session the shape spacing could even rise, because the colour:shape ratio was ramped), and chose the peak's column and row to differ every time, which made the
grid's window jump across the map (0.3 to 0.5 of the map between two selections). Three independent layers instead, solved in this order:

  1. **Zoom schedule, fixed.** Both axes shrink geometrically by the same factor, to `ZOOM` (0.75) of their first spacing at the last selection; the colour:shape spacing ratio is constant (the session's own,
     `dense_grid.load_world`: the map's stretch to the power 0.77, held to `RATIO_RANGE`, 0.7 to 1.4). Only the first shape spacing `s1` is chosen, per session: the largest one for which a peak path exists (size first, then the walk), with the colour step at the last
     selection at least `COLOUR_FLOOR` where the session allows it (a warning is returned where it does not: a map narrow in colour has a ratio below 1).
  2. **Peak walk.** The peak is one of the grid's 25 points, (i, j) with i along shape and j along colour. Between selections it moves one row and/or one column (a king's move), or stays (a cost, so it is used
     only where the geometry leaves no other choice: a peak at a map edge or corner fits one or two indices only). Hard: all 25 points inside the map margins (the peak on the edge excepted). Soft costs:
     staying, a cell visited before, a border coordinate of the index. The number of points inside the high-value region is no longer a constraint: it is reported.
  3. **Orientations.** Each selection flips the shape axis, the colour axis or both relative to the one before (never none), and the peak's cell on the stage differs from the one before's where possible; the four
     orientations are used as evenly as five selections allow, and ties are broken by a seed from the session's name (the same plan every run). `selection.grid_orientations` (the old seeded permutation) is not used by this.

    grid_schedule.py figure SESSIONS [--zoom 0.85] [--out file.png]      (default docs/pilots/pilot_selection_schedule_z<zoom>.png and .txt; the old figures are not touched)

Each grid: dict(cells, index, s, ratio, colour_step, values, top, inside, share, flip_shape, flip_color, stage_index, warnings), as `dense_grid.plan_session` plus the orientation and the stage cell.
"""

import argparse
import hashlib
import itertools
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

import dense_grid as d

N = d.N
TOP = d.TOP
MARGIN = d.MARGIN
REGION = d.REGION
ZOOM = 0.75                    # each axis's spacing at the last selection, as a share of its first (the default; `--zoom` and `plan_session(zoom=)` change it)
RATIO_RANGE = (0.7, 1.4)       # the constant colour:shape ratio is the map's stretch held to this range: a larger one makes the first grid small (the longer axis must fit the map), a smaller one the colour step
COLOUR_FLOOR = 0.12            # the least colour step the last grid should have (a smaller step is reported, not refused)
S1_MAX, S1_MIN, S1_STEP = 0.25, 0.06, 0.005
STAY, REVISIT, EDGE = 2.0, 3.0, 0.5            # the peak walk's costs: a stay, a cell visited before, a border coordinate of the index
BROAD_FIRST = 1000.0           # per unit of shape spacing below `S1_MAX` for the first grid: size first, the peak's walk second (15 weighed the walk above the size)
BEAM = 3000
DOCS = d.DOCS
HEAT = "plasma"                # the colour map of the figure's dots (the fruit ramp's own: dark purple low, yellow high)


def spacings(s1, selections=5, zoom=ZOOM):
    """The shape spacing of every selection: geometric from `s1` to `s1 * zoom`."""
    return [s1 * zoom ** (r / (selections - 1)) for r in range(selections)]


def fits(world, i, j, s, ratio):
    """Whether the 25 points of the grid with the peak as its (i, j)-th point lie inside the map's margins (the peak on the edge excepted)."""
    lo_x, hi_x = min(MARGIN, world.peak[0]), max(1.0 - MARGIN, world.peak[0])
    lo_y, hi_y = min(MARGIN, world.peak[1]), max(1.0 - MARGIN, world.peak[1])
    c = s * ratio
    return (world.peak[0] - i * s >= lo_x - 1e-9 and world.peak[0] + (N - 1 - i) * s <= hi_x + 1e-9
            and world.peak[1] - j * c >= lo_y - 1e-9 and world.peak[1] + (N - 1 - j) * c <= hi_y + 1e-9)


def walk(world, shape_spacings, ratio):
    """The cheapest peak path over the selections, as ((i, j), ...) and its cost, or (None, inf) when no path keeps every grid in the map."""
    cells = [[(i, j) for i in range(N) for j in range(N) if fits(world, i, j, s, ratio)] for s in shape_spacings]
    if any(not c for c in cells):
        return None, np.inf
    border = lambda p: EDGE * ((p[0] in (0, N - 1)) + (p[1] in (0, N - 1)))
    paths = {(p,): border(p) for p in cells[0]}
    for r in range(1, len(shape_spacings)):
        allowed = set(cells[r])
        new = {}
        for path, cost in paths.items():
            i, j = path[-1]
            for a in range(max(0, i - 1), min(N, i + 2)):
                for b in range(max(0, j - 1), min(N, j + 2)):
                    if (a, b) not in allowed:
                        continue
                    step = STAY if (a, b) == (i, j) else REVISIT * path.count((a, b))
                    new[path + ((a, b),)] = cost + step + border((a, b))
        if not new:
            return None, np.inf
        paths = dict(sorted(new.items(), key=lambda kv: kv[1])[:BEAM])
    best = min(paths.items(), key=lambda kv: kv[1])
    return best[0], float(best[1])


def stage_cell(index, flip_shape, flip_color):
    """Where the peak stands on the stage: the index with the flipped axes reversed."""
    return (N - 1 - index[0] if flip_shape else index[0], N - 1 - index[1] if flip_color else index[1])


def orientations(session, path):
    """One orientation (flip_shape, flip_color) per selection: every one differs from the one before, the four are used as evenly as possible, and the peak's stage cell differs from the one before's
    where that can be arranged; among the equally good sequences one is drawn by a seed from the session's name."""
    states = [(False, False), (True, False), (False, True), (True, True)]
    best, best_score = [], None
    for seq in itertools.product(range(4), repeat=len(path)):
        if any(a == b for a, b in zip(seq, seq[1:])):
            continue
        cells = [stage_cell(path[r], *states[s]) for r, s in enumerate(seq)]
        same = sum(1 for a, b in zip(cells, cells[1:]) if a == b)
        use = np.bincount(seq, minlength=4)
        score = (same, int(use.max()), -len(set(seq)))                       # fewest repeated stage cells, then the most even use of the four orientations
        if best_score is None or score < best_score:
            best, best_score = [seq], score
        elif score == best_score:
            best.append(seq)
    seed = int(hashlib.sha256(session.encode()).hexdigest()[:8], 16)
    return [states[s] for s in best[seed % len(best)]]


def plan_session(session, selections=5, zoom=ZOOM, world=None, ratio=None):
    """The session's grids (see the module's docstring). The first shape spacing is the broadest for which a path exists and, where the session allows it, the last colour step reaches `COLOUR_FLOOR`."""
    if world is None:
        world, ratio = d.load_world(session)
        ratio = float(np.clip(ratio, *RATIO_RANGE))
    chosen = None
    for s1 in np.arange(S1_MAX, S1_MIN - 1e-9, -S1_STEP):
        shape = spacings(float(s1), selections, zoom)
        path, cost = walk(world, shape, ratio)
        if path is None:
            continue
        floor_ok = shape[-1] * ratio >= COLOUR_FLOOR - 1e-9
        key = (not floor_ok, cost + BROAD_FIRST * (S1_MAX - s1))
        if chosen is None or key < chosen[0]:
            chosen = (key, float(s1), path, shape)
    if chosen is None:
        raise ValueError(f"{session}: no grid size from {S1_MAX} to {S1_MIN} keeps every grid in the map")
    _, s1, path, shape = chosen
    flips = orientations(session, path)
    out = []
    for r, ((i, j), s, (fs, fc)) in enumerate(zip(path, shape, flips)):
        cells = d.grid_cells(world.peak, i, j, s, ratio)
        values = world.value(cells)
        n = int((values >= REGION * world.vmax).sum())
        warnings = []
        if s * ratio < COLOUR_FLOOR - 1e-9:
            warnings.append(f"colour step {s * ratio:.3f} below {COLOUR_FLOOR}")
        out.append({"cells": cells, "index": (i, j), "s": s, "ratio": ratio, "colour_step": s * ratio, "values": values, "top": np.argsort(values)[::-1][:TOP], "inside": n, "share": n / (N * N),
                    "flip_shape": fs, "flip_color": fc, "stage_index": stage_cell((i, j), fs, fc), "warnings": warnings})
    return out


def jumps(grids):
    """The distance the grid's centre moves between consecutive selections, in map units."""
    centres = np.array([g["cells"].mean(0) for g in grids])
    return np.linalg.norm(np.diff(centres, axis=0), axis=1)


def figure(sessions, selections=5, zoom=ZOOM):
    """One row per session, one column per selection, as `dense_grid.figure` draws the old plans (the map's contour and the grid), but each dot is coloured by its value (a heat map: no best-5 highlight, no peak star), with each selection's orientation in its corner.
    Returns (figure, text)."""
    fig, axes = plt.subplots(len(sessions), selections, figsize=(2.15 * selections, 2.15 * len(sessions)), sharex=True, sharey=True, layout="constrained", squeeze=False)
    axis = np.linspace(0, 1, 101)
    lines = ["session / selection: shape spacing x colour spacing, points inside the high-value region (not a constraint), peak index (shape, colour), orientation (S = shape flipped, C = colour flipped), "
             "the peak's cell on the stage, best-5 sum as a share of 5 peaks"]
    for row, session in enumerate(sessions):
        world, ratio = d.load_world(session)
        ratio = float(np.clip(ratio, *RATIO_RANGE))
        grids = plan_session(session, selections, zoom, world=world, ratio=ratio)
        field = world.value(np.stack(np.meshgrid(axis, axis, indexing="ij"), axis=-1))
        lines.append(f"{d.label(session)} ({session}): constant colour:shape ratio {ratio:.2f}, window jumps {' '.join(f'{j:.2f}' for j in jumps(grids))}"
                     + ("; " + "; ".join(sorted({w for g in grids for w in g['warnings']})) if any(g["warnings"] for g in grids) else ""))
        for col, g in enumerate(grids):
            ax = axes[row, col]
            ax.imshow(field.T, origin="lower", extent=(0, 1, 0, 1), cmap="Greys", vmin=0, vmax=world.vmax * 1.05)
            ax.contour(axis, axis, field.T, levels=[REGION * world.vmax], colors="#d62728", linewidths=0.7)
            points = ax.scatter(*g["cells"].T, c=g["values"] / world.vmax, cmap=HEAT, vmin=0.0, vmax=1.0, s=24, edgecolors="black", linewidths=0.4, zorder=3)        # a dot's colour is its value
            ax.set_xlim(0, 1)
            ax.set_ylim(0, 1)
            ax.set_aspect("equal")
            flip = ("S" if g["flip_shape"] else "") + ("C" if g["flip_color"] else "") or "-"
            if row == 0:
                ax.set_title(f"selection {col + 1}", fontsize=9)
            ax.text(0.03, 0.96, flip, transform=ax.transAxes, fontsize=7, va="top", color="#222222", bbox={"facecolor": "white", "alpha": 0.7, "pad": 1, "lw": 0})
            lines.append(f"  {col + 1}: {g['s']:.3f} x {g['colour_step']:.3f}, {g['inside']}/{N * N}, peak {g['index']}, {flip}, stage {g['stage_index']}, {g['values'][g['top']].sum() / (TOP * world.vmax):.2f}")
        axes[row, 0].set_ylabel(f"{d.label(session)}\ncolour", fontsize=8)
    for ax in axes[-1]:
        ax.set_xlabel("shape", fontsize=8)
    fig.colorbar(points, ax=axes, shrink=0.4, aspect=30, pad=0.015, label="a bush's value as a share of the peak's")
    fig.suptitle(f"Schedule-first selection grids: dot colour = value, red line = half-peak contour,\nboth axes shrink to {zoom:.0%}, ratio held to {RATIO_RANGE[0]} to {RATIO_RANGE[1]}, largest first grid, the peak moves one row and/or column or stays, label = axes flipped (S shape, C colour)", fontsize=9)
    return fig, "\n".join(lines)


def main():
    ap = argparse.ArgumentParser(description="The schedule-first dense selection grids.")
    ap.add_argument("command", choices=["figure"])
    ap.add_argument("sessions", nargs="+")
    ap.add_argument("--zoom", type=float, default=ZOOM)
    ap.add_argument("--out", default=None)
    args = ap.parse_args()
    out = Path(args.out or DOCS / f"pilot_selection_schedule_z{round(args.zoom * 100)}.png")
    out.parent.mkdir(parents=True, exist_ok=True)
    fig, text = figure(args.sessions, zoom=args.zoom)
    fig.savefig(out, dpi=100)
    out.with_suffix(".txt").write_text(text + "\n")
    print(out)
    print(text)


if __name__ == "__main__":
    main()
