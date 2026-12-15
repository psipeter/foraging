"""The fixed item sets of the CX2 battery, one per map and test occasion, and a schematic of one test (PI, 2026-12-10; the battery is section 10 of docs/CX2_SENSITIVITY_SPEC.md).

    ./venv/bin/python scripts/cx2_items.py [--out figures/value_maps/cx2_items] [--occasion 1]

A session has `OCCASIONS` = 5 test occasions. Every occasion has the same size: a 9 x 9 top-k grid (pick the k = 8 bushes you think best) and 16 binary pairs (pick the better bush of each).
    easy    grid over the full plane; 16 weight trade-off pairs (shape favours one bush, colour the other, by similar amounts, the conjunction nearly the same)
    medium  grid over the centre of the plane; 8 weight trade-off pairs and 4 quartets (2 x 2 grids of bushes, each giving two pairs: the preference between two shapes at one colour and at the other)
    hard    grid over the full plane; 8 quartets
The grid is shifted by 0.025 of the feature range between occasions (so its nodes differ); the pairs are new every occasion and no two pairs of a session lie within 0.05 of each other at both ends. Which bush of a pair is on the left is random.
Everything is fixed by the map and the occasion (seeds): every participant sees the same items. The correct response is the true best: the k grid bushes of highest value, and the higher-valued bush of each pair.
Writes `<out>.json` (every item with its true values and correct responses; the points are (shape, colour) on the unit plane) and `<out>_<map>.png` (the schematic of one occasion of each map). Numerical items, not compiled to the game.
"""

import argparse
import json
from pathlib import Path

import numpy as np

import cx2_maps
import cx2_pool as pool
import cx2_tools as tools
import figure_paths

OCCASIONS = 5
GRID, K, PAIRS = 9, 8, 16
SHIFT = 0.025                                       # the grid's shift per occasion
WINDOWS = {"easy": (0.05, 0.95), "medium": (0.05, 0.95), "hard": (0.05, 0.95)}              # the grid's span on each feature, before the shift
MIX = {"easy": {"weights": 16, "conjunction": 0}, "medium": {"weights": 8, "conjunction": 8}, "hard": {"weights": 0, "conjunction": 16}}
INK, MUTED = cx2_maps.INK, cx2_maps.MUTED


def grid_nodes(map_name, occasion):
    lo, hi = WINDOWS[map_name]
    shift = (occasion % OCCASIONS - (OCCASIONS - 1) / 2) * SHIFT          # (a session has OCCASIONS occasions; a bank of more cycles the shift, so the first OCCASIONS of the bank are the session's)
    axis = np.linspace(lo + shift, hi + shift, GRID)
    s, c = np.meshgrid(axis, axis, indexing="ij")
    return np.stack([s.ravel(), c.ravel()], axis=1)


def _all_distinct(pairs, earlier):
    """True when no pair lies within `tools.MIN_SEPARATION` at both ends of another pair of the set or of the earlier occasions."""
    seen = [np.array(e) for e in earlier]
    for pair in pairs:
        if not tools.clear_of(pair[None, 0], pair[None, 1], np.array(seen) if seen else None)[0]:
            return False
        seen.append(pair)
    return True


def occasion_pairs(terms, map_name, occasion, earlier):
    """(PAIRS, 2, 2) pairs of one occasion and their kind ('weights' or 'conjunction'), distinct from the earlier pairs of the session."""
    for attempt in range(200):
        rng = np.random.default_rng(pool.seed_of(map_name, "battery", occasion, attempt))
        parts, kinds = [], []
        for family, n in MIX[map_name].items():
            if n:
                avoid = np.concatenate([np.array(earlier).reshape(-1, 2, 2)] + parts)
                parts.append(tools.binary_pairs(terms, family, n, rng, avoid))
                kinds += [family] * n
        pairs = np.concatenate(parts)
        if _all_distinct(pairs, earlier):
            flip = rng.random(len(pairs)) < 0.5
            pairs = np.where(flip[:, None, None], pairs[:, ::-1], pairs)
            return pairs, kinds
    raise RuntimeError("could not find pairs distinct from the earlier occasions")


def build(map_name, n=OCCASIONS):
    """The items of every occasion of a map: a list of dicts (`n` = OCCASIONS for a session; a larger bank has the session's occasions first, then new pairs and the same shifts again)."""
    terms = pool.Terms(cx2_maps.MAPS[map_name])
    additive = terms.combine(kh=0.0)
    occasions, earlier = [], []
    for t in range(n):
        nodes = grid_nodes(map_name, t)
        values = terms.value(nodes)
        best = np.argsort(-values, kind="stable")[:K]
        pairs, kinds = occasion_pairs(terms, map_name, t, earlier)
        earlier += [tuple(p) for p in pairs]
        left, right = terms.value(pairs[:, 0]), terms.value(pairs[:, 1])
        add_left, add_right = additive(pairs[:, 0]), additive(pairs[:, 1])
        occasions.append({
            "occasion": t,
            "grid": {"m": GRID, "k": K, "nodes": nodes.round(4).tolist(), "values": values.round(4).tolist(), "best_picks": [int(i) for i in best]},
            "pairs": [{"id": i, "kind": kinds[i], "left": pairs[i, 0].round(4).tolist(), "right": pairs[i, 1].round(4).tolist(), "left_value": round(float(left[i]), 4), "right_value": round(float(right[i]), 4),
                       "correct": "left" if left[i] > right[i] else "right", "additive_belief_disagrees": bool((add_left[i] > add_right[i]) != (left[i] > right[i]))} for i in range(PAIRS)]})
    return occasions


TUTORIAL_GAP = 0.15                                 # a tutorial pair's values differ by at least this share of the map's range: practice pairs have a clear answer


def tutorial_occasions(value_of, occasions=3, pairs=PAIRS, seed=0):
    """The items of the tutorial's tests (PI, 2026-12-11): per test a 9 x 9 grid over the full plane (shifted a little between tests) and `pairs` random pairs at least 0.3 apart whose true values differ by at least
    `TUTORIAL_GAP` of the map's range, new pairs each test. `value_of(shape, colour)` is the session's own map. Same dict layout as `build`'s occasions (kind "tutorial")."""
    axis = np.linspace(0.0, 1.0, 21)
    ss, cc = np.meshgrid(axis, axis, indexing="ij")
    probe = value_of(ss.ravel(), cc.ravel())
    least = TUTORIAL_GAP * float(probe.max() - probe.min())
    out, earlier = [], []
    for t in range(occasions):
        nodes = grid_nodes("easy", t)
        rng = np.random.default_rng([int(seed), 917, t])
        a, b = rng.random((6000, 2)), rng.random((6000, 2))
        ok = (np.hypot(*(a - b).T) >= 0.3) & (abs(value_of(a[:, 0], a[:, 1]) - value_of(b[:, 0], b[:, 1])) >= least) & tools.clear_of(a, b, np.array(earlier) if earlier else None)
        idx = np.flatnonzero(ok)
        if len(idx) < pairs:
            raise RuntimeError("too few tutorial pairs")
        chosen = []
        for i in rng.permutation(idx):
            pair = np.stack([a[i], b[i]])
            if tools.clear_of(pair[None, 0], pair[None, 1], np.array(earlier + chosen))[0] if (earlier or chosen) else True:
                chosen.append(pair)
            if len(chosen) == pairs:
                break
        if len(chosen) < pairs:
            raise RuntimeError("too few distinct tutorial pairs")
        earlier += chosen
        out.append({"occasion": t, "grid": {"m": GRID, "k": K, "nodes": nodes.round(4).tolist()},
                    "pairs": [{"id": i, "kind": "tutorial", "left": p[0].round(4).tolist(), "right": p[1].round(4).tolist()} for i, p in enumerate(chosen)]})
    return out


def occasion_items(occasion):
    """The two item sets of one occasion (an element of `build`'s list) as the harness's `Items`: the top-k grid and the binary pairs."""
    return [tools.Items("topk", np.array(occasion["grid"]["nodes"]), k=occasion["grid"]["k"]),
            tools.Items("binary", np.array([[p["left"], p["right"]] for p in occasion["pairs"]]))]


def build_all():
    return {name: build(name) for name in cx2_maps.MAPS}


def schematic(map_name, items, occasion, out):
    """One occasion of one map: the grid with the best 8 bushes, and the 16 pairs with the correct bush of each marked."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib import patheffects
    from matplotlib.colors import LinearSegmentedColormap
    import value_composition as vc
    cmap = LinearSegmentedColormap.from_list("one_hue", cx2_maps.COLORS)
    r = cx2_maps.MAPS[map_name](vc.S, vc.C)
    occ = items[occasion]
    halo = [patheffects.withStroke(linewidth=3.2, foreground="white")]
    fig, axes = plt.subplots(1, 2, figsize=(12.2, 6.2), sharey=True, layout="constrained")
    for ax in axes:
        ax.imshow(r.T, origin="lower", extent=(0, 1, 0, 1), cmap=cmap, vmin=0, vmax=1, aspect="equal", interpolation="bilinear")
        ax.set_xlabel("shape", fontsize=10, color=INK)
        ax.tick_params(labelsize=9, colors=MUTED)
        for side in ("top", "right"):
            ax.spines[side].set_visible(False)
    axes[0].set_ylabel("colour", fontsize=10, color=INK)
    nodes = np.array(occ["grid"]["nodes"])
    best = occ["grid"]["best_picks"]
    axes[0].plot(nodes[:, 0], nodes[:, 1], ".", ms=3.5, color="#8a95a3", zorder=3)
    for rank, i in enumerate(best, start=1):
        axes[0].plot(*nodes[i], "o", ms=15, mfc="#f2c200", mec="white", mew=1.6, zorder=5)
        axes[0].text(*nodes[i], str(rank), ha="center", va="center", fontsize=8.5, fontweight="bold", color=INK, zorder=6)
    axes[0].set_title(f"Top-k grid: the {K} best of {GRID * GRID} bushes (numbered by true value)", fontsize=11, color=INK, loc="left", fontweight="bold")
    palette = {"weights": "#d4551f", "conjunction": "#1f8f7e"}
    for p in occ["pairs"]:
        a, b = np.array(p["left"]), np.array(p["right"])
        good, bad = (a, b) if p["correct"] == "left" else (b, a)
        color = palette[p["kind"]]
        axes[1].plot(*zip(a, b), lw=2.2 if p["additive_belief_disagrees"] else 1.1, color=color, ls="-" if p["additive_belief_disagrees"] else (0, (3, 2)), zorder=3, path_effects=halo)
        axes[1].plot(*good, "o", ms=10, mfc=color, mec="white", mew=1.4, zorder=5)
        axes[1].plot(*bad, "o", ms=10, mfc="white", mec=color, mew=1.8, zorder=5)
        mid = (a + b) / 2
        axes[1].text(*mid, str(p["id"] + 1), fontsize=7.5, color=INK, ha="center", va="center", zorder=6, path_effects=halo)
    axes[1].set_title(f"{PAIRS} binary pairs: filled = the correct bush of each pair", fontsize=11, color=INK, loc="left", fontweight="bold")
    from matplotlib.lines import Line2D
    kinds = sorted({p["kind"] for p in occ["pairs"]})
    handles = [Line2D([], [], color=palette[k], marker="o", ls="-", label={"weights": "weight trade-off pair", "conjunction": "quartet pair (conjunction)"}[k]) for k in kinds]
    handles += [Line2D([], [], color=MUTED, lw=2.2, label="thick: an additive learner picks the other bush"), Line2D([], [], color=MUTED, lw=1.1, ls=(0, (3, 2)), label="dashed: additive learner agrees")]
    axes[1].legend(handles=handles, fontsize=8, loc="upper center", bbox_to_anchor=(0.5, -0.1), ncol=2, frameon=False)
    fig.suptitle(f"CX2 {map_name} map, test occasion {occasion + 1} of {OCCASIONS}: the correct response to every item", fontsize=10, color=MUTED, x=0.01, ha="left")
    out = Path(out)
    out.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out, dpi=170, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    return out


def write(out, occasion=1):
    out = Path(out)
    items = build_all()
    out.parent.mkdir(parents=True, exist_ok=True)
    out.with_suffix(".json").write_text(json.dumps({"spec": "docs/CX2_SENSITIVITY_SPEC.md, section 10", "occasions": OCCASIONS, "grid": GRID, "k": K, "pairs_per_occasion": PAIRS, "maps": items}))
    paths = [schematic(name, items[name], occasion, out.with_name(f"{out.name}_{name}.png")) for name in items]
    return out.with_suffix(".json"), paths


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--out", default=str(figure_paths.figure_path("value_maps", "cx2_items")))
    ap.add_argument("--occasion", type=int, default=1, help="the occasion drawn in the schematic, 0 to 4")
    a = ap.parse_args(argv)
    path, figs = write(a.out, a.occasion)
    print(path)
    for f in figs:
        print(f)


if __name__ == "__main__":
    main()
