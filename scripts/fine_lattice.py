"""The fine full-space selection lattice (PI, 2026-12-08): one n x m lattice of bushes over the whole feature square, the same at every selection (no zoom, no peak walk; only the orientation flips), the participant picks the best k.

Decisions and evidence: docs/DECISIONS.md, "Fine full-space selection grid" and the entries after it (`fine_grid.py` and `pick_information.py` are the exploratory analyses). The lattice may be shifted and stretched a little per session so that one
node is exactly the map's peak on both axes (`axis_options`: at most `STRETCH` of the step, spanning at least `COVER` of the feature range; where no lattice fits, the limits relax through `LIMITS`), so the best bush is in the grid and its value is the
map's maximum. A mirror session (`<code>_M<n>`) plays the exact transpose of its base session's lattice, a session whose map is an image of `grid_schedule.FAMILY_BASE`'s plays that session's lattice turned and reflected (as `grid_schedule.plan_session`).
`plan_fine` returns the grids in the form `selection.dense_pool` reads (cells in the slot order a * m + b with a along shape, `index` the peak's node, `s` and `colour_step` the steps, `flip_shape`/`flip_color` the orientation, ...).
"""

import numpy as np

import grid_schedule as gs

MARGIN = 0.02                       # dense_grid.MARGIN: the grids stay this far from the feature range's edges (a peak on the edge excepted)
STRETCH = 0.10                      # the most a step may differ from the nominal one (the range over the nodes less one)
COVER = 0.90                        # the least share of the feature range a lattice must span, per axis
LIMITS = ((STRETCH, COVER), (0.15, 0.85), (0.20, 0.80))       # tried in order until a lattice has a node on the peak
REGION = 0.5                        # the high-value region: value at least this share of the peak
DEFAULT_NODES = 9
TOP = 10                            # the grids' `top`: the indices of the best bushes, as many as this


def feature_range(peak):
    """(low, high) of the feature range an axis's nodes may use: the margins, widened to take in a peak on the edge."""
    return min(MARGIN, peak), max(1.0 - MARGIN, peak)


def axis_options(peak, n, stretch=STRETCH, cover=COVER):
    """The lattices of `n` nodes along one axis with the peak (this coordinate of it) as a node: for each index of the peak among the nodes the largest step that keeps every node in the feature range, at most `stretch` above the
    nominal step and at least `stretch` below it, spanning at least `cover` of the range. Each a dict (index, step, low, stretch: the step over the nominal one, less one)."""
    low, high = feature_range(peak)
    nominal = (high - low) / (n - 1)
    out = []
    for index in range(n):
        limits = []
        if index > 0:
            limits.append((peak - low) / index)
        if index < n - 1:
            limits.append((high - peak) / (n - 1 - index))
        step = min(min(limits), nominal * (1 + stretch))
        if step < nominal * (1 - stretch) - 1e-12 or (n - 1) * step < cover * (high - low) - 1e-12:
            continue
        out.append({"index": index, "step": step, "low": peak - index * step, "stretch": step / nominal - 1.0, "cover": (n - 1) * step / (high - low)})
    return out


def lattice_cells(shape_option, colour_option, n, m):
    """The n x m nodes (slot a * m + b: a along shape) of a lattice built from one option per axis, as an (n * m, 2) array of (shape, colour)."""
    a = shape_option["low"] + shape_option["step"] * np.arange(n)
    b = colour_option["low"] + colour_option["step"] * np.arange(m)
    return np.array([(x, y) for x in a for y in b])


def grid_options(world, n, m, stretch=STRETCH, cover=COVER):
    """Every lattice of n x m nodes over the feature square with the peak as a node: [(shape option, colour option, cells)]."""
    return [(so, co, lattice_cells(so, co, n, m)) for so in axis_options(world.peak[0], n, stretch, cover) for co in axis_options(world.peak[1], m, stretch, cover)]


def choose_lattice(world, n, m):
    """((stretch, cover) limits used, shape option, colour option, cells) of the n x m lattice of `world` with a node on the peak: the first of `LIMITS` that allows one, among its lattices the one that moves the steps least
    (ties: the lower peak indices, so the choice is the same every run); None where none does."""
    for stretch, cover in LIMITS:
        options = grid_options(world, n, m, stretch, cover)
        if options:
            so, co, cells = min(options, key=lambda o: (abs(o[0]["stretch"]) + abs(o[1]["stretch"]), o[0]["index"], o[1]["index"]))
            return (stretch, cover), so, co, cells
    return None


def lattice_grids(session, world, selections, n, m):
    """The grids of `session` on its own `world` (no mirror or family handling): the same lattice at every selection, the orientation changing (`grid_schedule.orientations`, a flip of one or both axes every selection)."""
    chosen = choose_lattice(world, n, m)
    if chosen is None:
        raise ValueError(f"{session}: no {n}x{m} lattice has a node on the peak even at {LIMITS[-1][0]:.0%} stretch and {LIMITS[-1][1]:.0%} coverage")
    limit, so, co, cells = chosen
    values = np.asarray(world.value(cells), float)
    index = (so["index"], co["index"])
    flips = gs.orientations(session, [index] * selections, size=(n, m))
    warnings = []
    if limit != LIMITS[0]:
        warnings.append(f"the limits had to relax to {limit[0]:.0%} stretch and {limit[1]:.0%} coverage")
    inside = int((values >= REGION * world.vmax).sum())
    out = []
    for fs, fc in flips:
        out.append({"cells": cells.copy(), "index": index, "s": so["step"], "colour_step": co["step"], "ratio": co["step"] / so["step"], "values": values.copy(), "top": np.argsort(values)[::-1][:TOP], "inside": inside,
                    "share": inside / (n * m), "flip_shape": fs, "flip_color": fc, "stage_index": gs.stage_cell(index, fs, fc, size=(n, m)), "warnings": list(warnings), "nodes": (n, m),
                    "stretch": (so["stretch"], co["stretch"]), "cover": (so["cover"], co["cover"]), "limit": limit})
    return out


def plan_fine(session, selections=4, n=DEFAULT_NODES, m=DEFAULT_NODES):
    """The session's grids (see the module's docstring): a mirror session's are its base session's transposed, a family session's the base's turned and reflected, any other session's planned on its own map."""
    import dense_grid as d
    twin = gs.twin_of(session)
    if twin is not None:
        return gs.mirror_plan(plan_fine(twin, selections, n, m), d.load_world(twin)[0], d.load_world(session)[0], size=(n, m))
    world, _ = d.load_world(session)
    move = gs.family_transform(world) if session != gs.FAMILY_BASE else None
    if move is not None:
        base = plan_fine(gs.FAMILY_BASE, selections, n, m)
        turned, fs, fc = move
        return gs.reflected(gs.transposed(base, size=(n, m)) if turned else base, fs, fc, world)
    return lattice_grids(session, world, selections, n, m)
