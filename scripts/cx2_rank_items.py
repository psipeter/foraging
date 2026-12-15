"""The rank-4 items of the CX2 battery, one set per map and test occasion (PI, 2026-12-15; plan: docs/RANK_PROBES_PLAN.md, B1). The library behind `cx2_rank_probes.py` (the figure) and `selection.battery_pool` (the pool file).

An occasion has the 9 x 9 top-k grid of `cx2_items` (the nodes, shifted a little per occasion) and the probes of `PLAN[map]`: four-bush sets to rank (peak sets, transects, rectangles; `rank_probes`), seeded by (map, occasion) so every
participant sees the same bushes. The maps are the picked diagonal maps (`cx2_maps.use_diagonal`); a caller that wants them calls it first. `tagged_pairs` lists the designed contrasts of a probe (the measures of `cx2_landmark_measures.py`).
"""

import contextlib

import numpy as np

import cx2_items
import cx2_maps
import cx2_pool as pool
import cx2_recovery as rec
import rank_probes as rp
from landmarks import Landmarks

OCCASIONS = cx2_items.OCCASIONS
PLAN = {                                  # grouped by type: peak sets, then transects, then rectangles
    "easy": [("peaks", {}), ("peaks", {"away": True}), ("transect", {"which": 0}), ("transect", {"which": 1}), ("transect", {"which": 2}), ("rectangle", {})],
    "medium": [("peaks", {}), ("peaks", {"roles": ["summit", "additive peak (decoy)", "ridge crossing"], "low_near": (0.88, 0.5)}), ("transect", {"which": 2}), ("transect", {"which": "ridge"}), ("rectangle", {}), ("rectangle", {})],
    "hard": [("peaks", {}), ("peaks", {"roles": ["local peak", "additive peak (decoy)", "ridge crossing"]}), ("transect", {"which": 2}), ("transect", {"which": "ridge"}), ("rectangle", {}), ("rectangle", {})],
}
MAKERS = {"peaks": rp.peak_set, "transect": rp.transect, "flank": rp.flank, "rectangle": rp.rectangle}
PROBES = 6                                # per occasion (every map's plan)
DECISIVE_GAP, DECISIVE_ADDITIVE = 0.12, 0.05          # a rectangle pair is a decisive disagreement when the truth's gap and the additive belief's opposite gap are at least this (shares of the range)


def build(name, seed, tries=20):
    """One occasion of probes (`PLAN[name]`); a draw that leaves a probe with no valid placement (the separation of earlier points can block one) is redrawn from the next random stream. Returns (landmarks, [Probe])."""
    L = Landmarks(rec.model(name).terms.r)
    for attempt in range(tries):
        rng = np.random.default_rng(pool.seed_of("rank_probes", name, seed, attempt))
        probes, rects = [], []
        placed = np.empty((0, L.n))
        try:
            for kind, kw in PLAN[name]:
                kw = dict(kw, avoid=placed)
                if kw.pop("away", False):
                    kw["away_from"] = next(p for p in probes if p.kind == "peaks")
                if kind == "rectangle":
                    kw["other_rects"] = rects
                probe = MAKERS[kind](L, rng, **kw)
                if kind == "rectangle":
                    rects.append(probe.items)
                placed = np.vstack([placed, probe.items])
                probes.append(probe)
            return L, probes
        except RuntimeError:
            continue
    raise RuntimeError(f"no occasion of probes found for {name} (seed {seed})")


def tagged_pairs(p):
    """[(better item, worse item, measure)] of the designed contrasts of probe `p` (ties left out), the truth known:
    peaks: 'anchor' (a pair with the low reference), else 'peak order' and, if the pair involves the additive learner's peak, also 'decoy'; transect: 'gradient'; rectangle: 'interaction' for a decisive disagreement of the truth and the additive belief."""
    out = []
    for i, j, gap, agree, tie in p.implied():
        if tie:
            continue
        better, worse = (i, j) if gap > 0 else (j, i)
        roles = (p.roles[i], p.roles[j])
        if p.kind == "peaks":
            if "low reference" in roles:
                out.append((better, worse, "anchor"))
            else:
                out.append((better, worse, "peak order"))
                if any("decoy" in r for r in roles):
                    out.append((better, worse, "decoy"))
        elif p.kind == "transect":
            out.append((better, worse, "gradient"))
        elif p.kind == "rectangle" and (not agree) and abs(gap) >= DECISIVE_GAP and abs(p.additive[i] - p.additive[j]) >= DECISIVE_ADDITIVE:
            out.append((better, worse, "interaction"))
    return out


def occasion(name, t):
    """One occasion of a map as a dict: the grid (`cx2_items` layout) and `probes`, each {kind, purpose, items (4, 2) in the unit plane, roles, true (normalised), additive, ties, contrasts [(better, worse, measure)]}."""
    nodes = cx2_items.grid_nodes(name, t)
    terms = rec.model(name).terms
    values = terms.value(nodes)
    best = np.argsort(-values, kind="stable")[:cx2_items.K]
    _, probes = build(name, t)
    return {"occasion": t,
            "grid": {"m": cx2_items.GRID, "k": cx2_items.K, "nodes": nodes.round(4).tolist(), "values": values.round(4).tolist(), "best_picks": [int(i) for i in best]},
            "probes": [{"kind": p.kind, "purpose": p.purpose, "items": np.asarray(p.items).round(4).tolist(), "roles": list(p.roles), "true": np.asarray(p.true).round(4).tolist(),
                        "additive": np.asarray(p.additive).round(4).tolist(), "ties": [list(t_) for t_ in p.ties], "contrasts": [list(c) for c in tagged_pairs(p)]} for p in probes]}


@contextlib.contextmanager
def diagonal_maps():
    """The picked diagonal maps under the names easy / medium / hard for the block, the registry as it was afterwards (`rec.model` caches by name, so it is cleared on both sides)."""
    saved = dict(cx2_maps.MAPS)
    cx2_maps.use_diagonal()
    rec.model.cache_clear()
    try:
        yield
    finally:
        cx2_maps.MAPS.update(saved)
        rec.model.cache_clear()


def build_map(name, n=OCCASIONS):
    """The occasions of a map on the picked diagonal maps."""
    with diagonal_maps():
        return [occasion(name, t) for t in range(n)]
