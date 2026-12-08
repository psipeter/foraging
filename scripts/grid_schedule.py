"""A schedule-first planner for the dense 5x5 selection grids (PI, 2026-12-02). Replaces the count-driven solver of `dense_grid.py` for the five grids of a session; nothing here is read by the game
and the pools (`selection.py pool`) still use `dense_grid.plan_session` until this is wired in.

Why: the old solver chose each grid's spacing to make the number of points inside the high-value region rise (first 4 to 7, last 10 to 13 of 25), which forced a large and uneven shrink (the spacing
ends at 50 to 72% of the first; in a stretched session the shape spacing could even rise, because the colour:shape ratio was ramped), and chose the peak's column and row to differ every time, which made the
grid's window jump across the map (0.3 to 0.5 of the map between two selections). Three independent layers instead, solved in this order:

  1. **Zoom schedule, fixed.** Both axes shrink geometrically by the same factor, to `ZOOM` (0.75) of their first spacing at the last selection; the colour:shape spacing ratio is constant (the session's own,
     `dense_grid.load_world`: the map's stretch to the power 0.77, held to `RATIO_RANGE`, 0.7 to 1.4). Only the first shape spacing `s1` is chosen, per session: the largest one for which a peak path exists (size first, then the walk), with the colour step at the last
     selection at least `COLOUR_FLOOR` where the session allows it (a warning is returned where it does not: a map narrow in colour has a ratio below 1).
  2. **Peak walk.** The peak is one of the grid's 25 points, (i, j) with i along shape and j along colour. Between selections it moves one row and/or one column (a king's move), or stays (the fewest stays decide the first grid's size, before the size itself, since 2026-12-07: a peak at a map edge or corner fits one or two indices only and stays where the geometry leaves no other choice). Hard: all 25 points inside the map margins (the peak on the edge excepted). Soft costs:
     staying, a cell visited before, a border coordinate of the index. The number of points inside the high-value region is no longer a constraint: it is reported.
  3. **Orientations.** Each selection flips the shape axis, the colour axis or both relative to the one before (never none), and the peak's cell on the stage differs from the one before's where possible; the four
     orientations are used as evenly as five selections allow, and ties are broken by a seed from the session's name (the same plan every run). `selection.grid_orientations` (the old seeded permutation) is not used by this.

    grid_schedule.py figure SESSIONS [--zoom 0.85] [--out file.png]      (default figures/pilots/pilot_selection_schedule_z<zoom>.png and .txt; the old figures are not touched)

**Constant mode (PI, 2026-12-08; `plan_session(mode="constant")`, `figure --mode constant`):** one spacing for the whole session instead of the zoom (the zoom raises the grids' mean value with the selection, a confound for the raw score, and gives no resolution
a participant can use; DECISIONS "Grid zoom"). The peak still moves one row and/or column every selection (a king's move, no stay, no revisit) and the orientations still change, and the grids' mean value and headroom stay within `tolerance` (10%) of
each other. The spacing is the largest on the `S1_STEP` grid for which such a walk exists, which is smaller than the zoom plan's first one: a larger grid leaves the peak fewer cells where the whole window fits the map, and the walk can only keep the values
level over cells that cover the bump about equally. Where none exists (a peak at the map's corner: PCX S1 fits one cell) the grid repeats: the largest spacing with any walk, stays and revisits allowed, and a warning. Default `mode="zoom"` is unchanged.

Each grid: dict(cells, index, s, ratio, colour_step, values, top, inside, share, flip_shape, flip_color, stage_index, warnings), as `dense_grid.plan_session` plus the orientation and the stage cell.
"""

import argparse
import hashlib
import itertools
import re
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
STAY, REVISIT, EDGE = 20.0, 3.0, 0.5            # the peak walk's costs: a stay, a cell visited before, a border coordinate of the index
BROAD_SHARE = 0.9              # the first grid is at least this share of the broadest one for which a peak path exists (PI, 2026-12-07: a broad start, not the fewest stays at any size)
BROAD_FIRST = 1000.0           # per unit of shape spacing below `S1_MAX` for the first grid: size first, the peak's walk second (15 weighed the walk above the size)
BEAM = 3000
CONSTANT_TOL = 0.10            # constant mode: the most the mean value and the headroom (best five minus mean) of the grids may differ between selections, each as a share of its mean over the selections (PI, 2026-12-08)
BROAD_WINDOW = 0.40            # constant mode: a warning when the narrower axis of a grid (four spacings) spans less than this much of the feature range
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


def stage_cell(index, flip_shape, flip_color, size=(N, N)):
    """Where the peak stands on the stage: the index with the flipped axes reversed (`size`: the nodes along shape and along colour)."""
    return (size[0] - 1 - index[0] if flip_shape else index[0], size[1] - 1 - index[1] if flip_color else index[1])


def orientations(session, path, size=(N, N)):
    """One orientation (flip_shape, flip_color) per selection: every one differs from the one before, the four are used as evenly as possible, and the peak's stage cell differs from the one before's
    where that can be arranged; among the equally good sequences one is drawn by a seed from the session's name."""
    states = [(False, False), (True, False), (False, True), (True, True)]
    best, best_score = [], None
    for seq in itertools.product(range(4), repeat=len(path)):
        if any(a == b for a, b in zip(seq, seq[1:])):
            continue
        cells = [stage_cell(path[r], *states[s], size=size) for r, s in enumerate(seq)]
        same = sum(1 for a, b in zip(cells, cells[1:]) if a == b)
        use = np.bincount(seq, minlength=4)
        score = (same, int(use.max()), -len(set(seq)))                       # fewest repeated stage cells, then the most even use of the four orientations
        if best_score is None or score < best_score:
            best, best_score = [seq], score
        elif score == best_score:
            best.append(seq)
    seed = int(hashlib.sha256(session.encode()).hexdigest()[:8], 16)
    return [states[s] for s in best[seed % len(best)]]


MIRROR = re.compile(r"^(?P<code>.+)_M(?P<n>\d+)$")


def twin_of(session):
    """The base session `<code>_S<n>` of a mirror session `<code>_M<n>` (its map is the base map with shape and colour swapped: `ValueMap.transposed`), else None."""
    m = MIRROR.match(session)
    return f"{m.group('code')}_S{m.group('n')}" if m else None


def mirror_is_reflection(world):
    """True when the session's map equals its own transpose (a round Gaussian in the corner (1, 1)), so its mirror session's map is the base map reflected in colour (`ValueMap.mirror`), not transposed."""
    bumps = world.params.reward_function["bumps"]
    return all(abs(b.get("angle", 0.0)) < 1e-9 and abs(b["centerShape"] - b["centerColor"]) < 1e-6 and abs(b["width"] - (b.get("widthColor") or b["width"])) < 1e-6 for b in bumps)


def mirror_plan(base_plan, base_world, mirror_world, size=(N, N)):
    """The plan of a mirror session from its base session's: transposed (`transposed`), or for a base map that equals its transpose the base's plan reflected in colour, the values recomputed on the mirror's map."""
    if mirror_is_reflection(base_world):
        return reflected(base_plan, colour=True, world=mirror_world)
    return transposed(base_plan, size)


def transposed(grids, size=(N, N)):
    """The plan of a mirror session: every grid of the base plan with the two features swapped (PI, 2026-12-04). A mirror session's map is the base map with shape and colour swapped, so planning it on its own
    (the search above, its per-session overrides in `dense_grid.SPEC`, the orientation drawn from its name) was only mirrored where those happened to be symmetric, and PCX S3 and M3, a tilted ridge with an
    override for S3 alone, were not. Mirrored exactly: the grid's cell in slot (a, b) is the base grid's cell in slot (b, a) with shape and colour swapped (the slot order is a * 5 + b with a along shape), the
    spacings and the ratio swap (the shape step is the base colour step), the peak's index swaps and so do the two flips (the feature reversed on the stage is the mirrored one). `size`: the nodes along shape and
    colour of the base grids (a lattice of n x m becomes one of m x n; the slot order is a * (nodes along colour) + b)."""
    n, m = size
    out = []
    for g in grids:
        order = [b * m + a for a in range(m) for b in range(n)]
        cells = g["cells"][order][:, ::-1].copy()
        values = g["values"][order]
        s, ratio = g["colour_step"], 1.0 / g["ratio"]
        index = (g["index"][1], g["index"][0])
        fs, fc = g["flip_color"], g["flip_shape"]
        warnings = [w for w in g["warnings"] if not w.startswith("colour step")] + ([f"colour step {s * ratio:.3f} below {COLOUR_FLOOR}"] if s * ratio < COLOUR_FLOOR - 1e-9 and "limit" not in g else [])      # (the colour floor is the zoom plans' rule, not a fine lattice's)
        grid = {"cells": cells, "index": index, "s": s, "ratio": ratio, "colour_step": s * ratio, "values": values, "top": np.argsort(values)[::-1][:len(g["top"])], "inside": g["inside"], "share": g["share"],
                "flip_shape": fs, "flip_color": fc, "stage_index": stage_cell(index, fs, fc, size=(m, n)), "warnings": warnings}
        for key in ("nodes", "stretch", "cover"):                          # a fine lattice's own fields swap with the axes
            if key in g:
                grid[key] = tuple(g[key])[::-1]
        if "limit" in g:
            grid["limit"] = g["limit"]
        out.append(grid)
    return out


FAMILY_BASE = "PSC_S1"          # the one map whose grid plan is designed (searched) once: an off-centre Gaussian stretched 2:1, in a corner of the square 0.288 to 0.712 (PI, 2026-12-07)
FAMILY_TOL = 2e-3


def reflected(grids, shape=False, colour=False, world=None):
    """The plan of a map that is `grids`' map reflected in shape (shape -> 1 - shape) and/or in colour: every cell reflected, the slots, the peak's index, the orientations and the stage cells as they were (so the
    values on the stage are the same in every slot: participants play the same grid, the features mirrored). The values are recomputed on the reflected map when its `world` is given."""
    out = []
    for g in grids:
        cells = np.array(g["cells"], dtype=float)
        if shape:
            cells[:, 0] = 1.0 - cells[:, 0]
        if colour:
            cells[:, 1] = 1.0 - cells[:, 1]
        values = g["values"] if world is None else world.value(cells)
        out.append({**g, "cells": cells, "values": values, "top": np.argsort(values)[::-1][:TOP]})
    return out


def family_transform(world):
    """(transposed, reflect shape, reflect colour) that turn the family's base map (`FAMILY_BASE`) into the map of `world`, or None when the map is not one of the eight images of it (a single axis-aligned Gaussian of
    the same widths and height, its centre in a corner of the square 0.288 to 0.712: four corners, two stretches each)."""
    base = d.ag.World(FAMILY_BASE).params.reward_function["bumps"]
    mine = world.params.reward_function["bumps"]
    if len(base) != 1 or len(mine) != 1 or abs(mine[0].get("angle", 0.0)) > 1e-9:
        return None
    b, m = base[0], mine[0]
    for t in (False, True):
        ws, wc = (b["widthColor"], b["width"]) if t else (b["width"], b["widthColor"])
        cs, cc = (b["centerColor"], b["centerShape"]) if t else (b["centerShape"], b["centerColor"])
        for fs in (False, True):
            for fc in (False, True):
                x, y = (1.0 - cs if fs else cs), (1.0 - cc if fc else cc)
                if (abs(m["centerShape"] - x) < FAMILY_TOL and abs(m["centerColor"] - y) < FAMILY_TOL and abs(m["width"] - ws) < FAMILY_TOL and abs(m["widthColor"] - wc) < FAMILY_TOL
                        and abs(m["height"] - b["height"]) < FAMILY_TOL):
                    return t, fs, fc
    return None


def plan_session(session, selections=5, zoom=ZOOM, world=None, ratio=None, mode="zoom", tolerance=CONSTANT_TOL, interior=False):
    """The session's grids (see the module's docstring). The first shape spacing is the broadest for which a path exists and, where the session allows it, the last colour step reaches `COLOUR_FLOOR`.
    A mirror session (`<code>_M<n>`) has its base session's plan transposed (`transposed`), so the two are exact mirror images. `mode` "constant": one spacing (`plan_constant`), `zoom` unused, `tolerance` the largest difference of the grids' mean value and headroom, `interior` (constant mode) keeps the peak off the border of the 5x5 grid where a level walk exists that way."""
    if mode not in ("zoom", "constant"):
        raise ValueError(f"mode must be 'zoom' or 'constant', not {mode!r}")
    twin = twin_of(session)
    if twin is not None and world is None:
        return mirror_plan(plan_session(twin, selections, zoom, mode=mode, tolerance=tolerance, interior=interior), d.load_world(twin)[0], d.load_world(session)[0])
    if world is None:
        world, ratio = d.load_world(session)
        ratio = float(np.clip(ratio, *RATIO_RANGE))
        move = family_transform(world) if session != FAMILY_BASE else None
        if move is not None:
            # a session whose map is one of the eight images of the base map plays the base map's plan, turned (transposed) and reflected to match: designed once, the same peak walk and zoom everywhere
            base = plan_session(FAMILY_BASE, selections, zoom, mode=mode, tolerance=tolerance, interior=interior)
            turned, fs, fc = move
            return reflected(transposed(base) if turned else base, fs, fc, world)
    if mode == "constant":
        spacing, path, notes = plan_constant(world, ratio, selections, tolerance, interior)
        return build_grids(session, world, ratio, path, [spacing] * selections, notes)
    found = []
    for s1 in np.arange(S1_MAX, S1_MIN - 1e-9, -S1_STEP):
        shape = spacings(float(s1), selections, zoom)
        path, cost = walk(world, shape, ratio)
        if path is not None:
            found.append((float(s1), path, cost, shape, shape[-1] * ratio >= COLOUR_FLOOR - 1e-9, sum(1 for x, y in zip(path, path[1:]) if x == y)))
    if not found:
        raise ValueError(f"{session}: no grid size from {S1_MAX} to {S1_MIN} keeps every grid in the map")
    best_floor = any(f[4] for f in found)
    cap = max(f[0] for f in found if f[4] == best_floor)                 # the broadest first grid for which any path exists
    eligible = [f for f in found if f[4] == best_floor and f[0] >= BROAD_SHARE * cap - 1e-9]          # a broad start: within BROAD_SHARE of it
    chosen = min(eligible, key=lambda f: (f[5], -f[0], f[2]))             # among those, the fewest stays (the peak moves, in one axis where the other has no room), then the broadest, then the walk
    _, path, _, shape = chosen[0], chosen[1], chosen[2], chosen[3]
    return build_grids(session, world, ratio, path, shape, [])


def build_grids(session, world, ratio, path, shape_spacings, notes):
    """The grids (see the module's docstring) of a peak path and a shape spacing per selection; `notes` are warnings every grid carries."""
    flips = orientations(session, path)
    out = []
    for r, ((i, j), s, (fs, fc)) in enumerate(zip(path, shape_spacings, flips)):
        cells = d.grid_cells(world.peak, i, j, s, ratio)
        values = world.value(cells)
        n = int((values >= REGION * world.vmax).sum())
        warnings = list(notes)
        if s * ratio < COLOUR_FLOOR - 1e-9:
            warnings.append(f"colour step {s * ratio:.3f} below {COLOUR_FLOOR}")
        out.append({"cells": cells, "index": (i, j), "s": s, "ratio": ratio, "colour_step": s * ratio, "values": values, "top": np.argsort(values)[::-1][:TOP], "inside": n, "share": n / (N * N),
                    "flip_shape": fs, "flip_color": fc, "stage_index": stage_cell((i, j), fs, fc), "warnings": warnings})
    return out


KING = [(a, b) for a in (-1, 0, 1) for b in (-1, 0, 1) if (a, b) != (0, 0)]


def spread(values):
    """The difference between the largest and the smallest value as a share of their mean."""
    values = np.asarray(values, float)
    return float((values.max() - values.min()) / values.mean())


def cell_stats(world, ratio, s):
    """{(i, j): (mean value, headroom)} of the grid with spacing `s` and the peak as its (i, j)-th point, for every index whose 25 points fit the map; the headroom is the mean of the best five minus the mean."""
    out = {}
    for i in range(N):
        for j in range(N):
            if fits(world, i, j, s, ratio):
                v = np.asarray(world.value(d.grid_cells(world.peak, i, j, s, ratio)), float)
                out[(i, j)] = (float(v.mean()), float(np.sort(v)[-TOP:].mean() - v.mean()))
    return out


def level_walks(stats, selections, tolerance):
    """Every king's-move walk of `selections` different cells of `stats` (no stay, no revisit) whose mean value and headroom each differ by at most `tolerance` of their mean, as (cost, path, mean spread, headroom spread) sorted by
    cost: the two spreads added, then the border coordinates of the path, then the path itself (so the order is the same every run)."""
    found = []

    def extend(path):
        m = [stats[c][0] for c in path]
        h = [stats[c][1] for c in path]
        if max(m) - min(m) > tolerance * max(m) + 1e-12 or max(h) - min(h) > tolerance * max(h) + 1e-12:          # the spread over the mean is at least this large over the maximum: nothing longer can recover
            return
        if len(path) == selections:
            sm, sh = spread(m), spread(h)
            if sm <= tolerance + 1e-12 and sh <= tolerance + 1e-12:
                border = sum((c[0] in (0, N - 1)) + (c[1] in (0, N - 1)) for c in path)
                found.append((sm + sh, border, path, sm, sh))
            return
        i, j = path[-1]
        for a, b in KING:
            nxt = (i + a, j + b)
            if nxt in stats and nxt not in path:
                extend(path + (nxt,))

    for c in stats:
        extend((c,))
    found.sort(key=lambda f: (f[0], f[1], f[2]))
    return [(f[0], f[2], f[3], f[4]) for f in found]


def plan_constant(world, ratio, selections, tolerance=CONSTANT_TOL, interior=False):
    """(shape spacing, peak path, warnings) of the constant mode: the largest spacing on the `S1_STEP` grid for which a king's-move walk without stay or revisit keeps the grids' mean value and headroom within `tolerance`
    (the walk with the smallest spreads among them); where there is none, the largest spacing with any walk (`walk`: stays and revisits allowed, the grid repeats) and a warning. With `interior` the peak stays off the
    border of the 5x5 grid (indices 1 to 3) if a level walk exists that way at some spacing; where none does the border is allowed again and a warning says so. A peak that is always on the grid's border is a cue the map
    does not give (the best row is the edge row at every selection)."""
    for only_inside in ([True, False] if interior else [False]):
        for s in np.arange(S1_MAX, S1_MIN - 1e-9, -S1_STEP):
            s = float(s)
            stats = cell_stats(world, ratio, s)
            if only_inside:
                stats = {c: v for c, v in stats.items() if 0 < c[0] < N - 1 and 0 < c[1] < N - 1}
            if len(stats) < selections:
                continue
            walks = level_walks(stats, selections, tolerance)
            if walks:
                break
        else:
            continue
        _, path, sm, sh = walks[0]
        notes = [f"mean value differs by {sm:.1%} and headroom by {sh:.1%} between selections"]
        if interior and not only_inside:
            notes.append("no level walk keeps the peak off the grid's border: it is on the border")
        border = sum(1 for c in path if c[0] in (0, N - 1) or c[1] in (0, N - 1))
        if border == len(path):
            notes.append("the peak is on the border of the grid at every selection")
        narrow = 4 * s * min(1.0, ratio)
        if narrow < BROAD_WINDOW - 1e-9:
            notes.append(f"the narrower axis of the grid spans {narrow:.2f} of the feature range, less than {BROAD_WINDOW}")
        return s, path, notes
    for s in np.arange(S1_MAX, S1_MIN - 1e-9, -S1_STEP):
        path, _ = walk(world, [float(s)] * selections, ratio)
        if path is not None:
            stats = cell_stats(world, ratio, float(s))
            sm, sh = spread([stats[c][0] for c in path]), spread([stats[c][1] for c in path])
            return float(s), path, [f"no walk of {selections} different cells keeps mean value and headroom within {tolerance:.0%}: stays and revisits allowed, mean value differs by {sm:.1%} and headroom by {sh:.1%}"]
    raise ValueError(f"no grid size from {S1_MAX} to {S1_MIN} keeps a grid in the map")


def jumps(grids):
    """The distance the grid's centre moves between consecutive selections, in map units."""
    centres = np.array([g["cells"].mean(0) for g in grids])
    return np.linalg.norm(np.diff(centres, axis=0), axis=1)


def figure(sessions, selections=5, zoom=ZOOM, mode="zoom", tolerance=CONSTANT_TOL, interior=False):
    """One row per session, one column per selection, as `dense_grid.figure` draws the old plans (the map's contour and the grid), but each dot is coloured by its value (a heat map: no best-5 highlight, no peak star), with each selection's orientation in its corner.
    Returns (figure, text)."""
    fig, axes = plt.subplots(len(sessions), selections, figsize=(2.15 * selections, 2.15 * len(sessions)), sharex=True, sharey=True, layout="constrained", squeeze=False)
    axis = np.linspace(0, 1, 101)
    lines = ["session / selection: shape spacing x colour spacing, points inside the high-value region (not a constraint), peak index (shape, colour), orientation (S = shape flipped, C = colour flipped), "
             "the peak's cell on the stage, best-5 sum as a share of 5 peaks"]
    for row, session in enumerate(sessions):
        world, ratio = d.load_world(session)
        ratio = float(np.clip(ratio, *RATIO_RANGE))
        grids = plan_session(session, selections, zoom, mode=mode, tolerance=tolerance, interior=interior)          # as the pools call it (a mirror or family session plays its base plan, turned or reflected), not planned afresh on its own map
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
    if mode == "constant":
        title = (f"Constant-spacing selection grids: dot colour = value, red line = half-peak contour,\none spacing per session, ratio held to {RATIO_RANGE[0]} to {RATIO_RANGE[1]}, the peak moves one row and/or column every selection,\n"
                 f"mean value and headroom within {tolerance:.0%}{', peak off the border where possible' if interior else ''}, label = axes flipped (S shape, C colour)")
    else:
        title = f"Schedule-first selection grids: dot colour = value, red line = half-peak contour,\nboth axes shrink to {zoom:.0%}, ratio held to {RATIO_RANGE[0]} to {RATIO_RANGE[1]}, largest first grid,\nthe peak moves one row and/or column or stays, label = axes flipped (S shape, C colour)"
    fig.suptitle(title, fontsize=8)
    return fig, "\n".join(lines)


def main():
    ap = argparse.ArgumentParser(description="The schedule-first dense selection grids.")
    ap.add_argument("command", choices=["figure"])
    ap.add_argument("sessions", nargs="+")
    ap.add_argument("--zoom", type=float, default=ZOOM)
    ap.add_argument("--mode", choices=["zoom", "constant"], default="zoom", help="the zoom schedule (default) or one spacing per session (constant mode)")
    ap.add_argument("--tolerance", type=float, default=CONSTANT_TOL, help="constant mode: the most the grids' mean value and headroom may differ")
    ap.add_argument("--interior", action="store_true", help="constant mode: keep the peak off the border of the 5x5 grid where a level walk exists that way")
    ap.add_argument("--selections", type=int, default=5)
    ap.add_argument("--out", default=None)
    args = ap.parse_args()
    out = Path(args.out or DOCS / (f"pilot_selection_schedule_constant_t{round(args.tolerance * 100)}{'_interior' if args.interior else ''}.png" if args.mode == "constant" else f"pilot_selection_schedule_z{round(args.zoom * 100)}.png"))
    out.parent.mkdir(parents=True, exist_ok=True)
    fig, text = figure(args.sessions, args.selections, args.zoom, args.mode, args.tolerance, args.interior)
    fig.savefig(out, dpi=100)
    out.with_suffix(".txt").write_text(text + "\n")
    print(out)
    print(text)


if __name__ == "__main__":
    main()
