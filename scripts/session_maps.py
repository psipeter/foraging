"""The value map of every session of the study (TUT, PCX, PSC; PSP is hidden) with the selection grids drawn on it, and a table of what the sessions' independent and dependent variables are, to check them at a glance.

    ./venv/bin/python scripts/session_maps.py [--group S|M] [--out figures/value_maps/session_maps_S.png] [--no-world]

One panel per session: the map as a heat map over (canopy shape, fruit colour), white lines at 50% and 90% of its peak, the yellow dot its peak, and the selection grids (`<session>_seed<N>.ranking.json`) as numbered rectangles
(the bounding box of the bushes of the selection (81 on the 9x9 lattices, 25 on the older 5x5 grids), in the order they are played) with their bushes as dots. Under each title the map's descriptors (Gini, interaction, nonlinearity, the share of the slope on shape, the
share of the plane above half the peak). With `--no-world` the table leaves out what the built worlds measure (`factors.measure`: the Gini of the bush values, their mean and best, the reward noise actually drawn, the walk to the nearest bush).
Group S is the base session of each experiment slot, group M its mirror image (shape and colour swapped).
"""

import argparse
import json
import re
from pathlib import Path

import numpy as np

import factors
import value_maps
import world as worldmod
import figure_paths

ROOT = Path(__file__).resolve().parent.parent
STREAMING = ROOT / "Assets" / "StreamingAssets" / "Experiments"
INK, MUTED, GRID_COLOR = "#1f2430", "#5b6472", "#d9dde4"
SESSIONS = (("TUT", (1, 2)), ("PCX", (1, 2, 3)))          # PSC and PSP are held for the next pilot (PI, 2026-12-09), so they are not drawn


def pool_of(name):
    code = name.split("_")[0]
    paths = sorted((STREAMING / code).glob(f"{name}_seed*.ranking.json"))
    if not paths:
        return None, None
    return json.loads(paths[0].read_text()), int(re.search(r"_seed(\d+)", paths[0].name).group(1))


def describe(name, with_world):
    params = worldmod.load_session(name)
    axis = np.linspace(0.0, 1.0, value_maps.GRID)
    r = worldmod.bush_value(params.reward_function, axis[:, None], axis[None, :])
    d = value_maps.descriptors(axis, r)
    pool, seed = pool_of(name)
    n_sets = int(getattr(params, "selection_pool_sets", None) or 5)
    out = {"name": name, "params": params, "map": d, "pool": pool, "seed": seed, "n_sets": n_sets, "duration": float(params.session_duration), "noise": float(params.reward_std),
           "walk": (float(params.tile_radius) * 3 ** 0.5 - 2.0 * float(params.tile_cluster_radius)) / float(params.player_move_speed)}          # the travel time the design asks for: the gap between two neighbouring clusters at the player's speed (`factors.travel_time_settings`)
    if with_world and seed is not None:
        w = worldmod.make_world(name, seed)
        out["world"] = factors.measure(w)
    return out


def table(rows):
    head = f"{'session':8s} {'noise':>5s} {'dur':>4s} | {'map Gini':>8s} {'inter':>6s} {'nonlin':>6s} {'shape%':>6s} {'>half':>6s} {'peak':>5s} | {'world Gini':>10s} {'mean':>5s} {'best':>5s} {'walk':>5s} {'noise sd':>8s} {'bushes':>6s} | grids (set: shape range, colour range)"
    print(head)
    for r in rows:
        d, w = r["map"], r.get("world")
        grids = ""
        if r["pool"]:
            parts = []
            for k, s in enumerate(r["pool"]["sets"][:r["n_sets"]]):
                sh = [b["shape"] for b in s["bushes"]]
                co = [b["color"] for b in s["bushes"]]
                parts.append(f"{k + 1}: {min(sh):.2f}-{max(sh):.2f}, {min(co):.2f}-{max(co):.2f}")
            grids = " | ".join(parts)
        world = (f"{w['bush_gini']:10.3f} {w['mean_bush_value']:5.2f} {w['max_bush_value']:5.2f} {r['walk']:5.1f} {w['noise_sd']:8.2f} {w['n_bushes']:6.0f}") if w else " " * 10
        print(f"{r['name']:8s} {r['noise']:5.2f} {r['duration']:4.0f} | {d['gini']:8.3f} {d['interaction']:6.3f} {d['nonlinearity']:6.3f} {100 * d['shape_share']:6.0f} {100 * d['fraction_above_half_max']:6.0f} {d['max']:5.2f} | {world} | {grids}")


def figure(rows, out):
    """One panel per session on a seaborn FacetGrid (a row per experiment, a column per session, axes shared): the map, the contours at 50% and 90% of its peak, and the selection grids."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    import pandas as pd
    import seaborn as sns
    from matplotlib import patheffects
    from matplotlib.colors import LinearSegmentedColormap
    cmap = LinearSegmentedColormap.from_list("one_hue", ["#eef3fb", "#bcd3ee", "#7aa6d8", "#3f78b5", "#1c4f8a", "#0b2a52"])
    warm = LinearSegmentedColormap.from_list("order", ["#f6d34a", "#f29a2e", "#d4551f", "#8f2410"])
    by_name = {r["name"]: r for r in rows}
    frame = pd.DataFrame([{"code": r["name"].split("_")[0], "n": int(r["name"][-1]), "name": r["name"]} for r in rows])
    frame = frame.sort_values(["code", "n"], key=lambda c: c.map({k: i for i, (k, _) in enumerate(SESSIONS)}) if c.name == "code" else c)
    sns.set_theme(style="ticks", font_scale=0.8, rc={"axes.edgecolor": GRID_COLOR, "axes.labelcolor": MUTED, "xtick.color": MUTED, "ytick.color": MUTED})
    grid = sns.FacetGrid(frame, row="code", col="n", row_order=[c for c, _ in SESSIONS], col_order=[1, 2, 3], sharex=True, sharey=True, height=4.6, aspect=1.0, despine=False, margin_titles=False,
                         gridspec_kws={"hspace": 0.34, "wspace": 0.12})
    axis = np.linspace(0.0, 1.0, 241)
    mesh = {}

    def draw(data, **_):
        ax = plt.gca()
        r = by_name[data["name"].iloc[0]]
        R = worldmod.bush_value(r["params"].reward_function, axis[:, None], axis[None, :])
        mesh["im"] = ax.imshow(R.T, origin="lower", extent=[0, 1, 0, 1], cmap=cmap, vmin=0, vmax=6.0, aspect="equal", interpolation="bilinear")
        ax.contour(axis, axis, R.T, levels=[0.5 * R.max(), 0.9 * R.max()], colors="white", linewidths=[0.8, 1.5], alpha=0.9)
        i, j = np.unravel_index(R.argmax(), R.shape)
        ax.plot(axis[i], axis[j], "o", ms=8, mfc="#f2c200", mec="white", mew=1.8, clip_on=False, zorder=6)
        if r["pool"]:
            sets = r["pool"]["sets"][:r["n_sets"]]
            for k, st in enumerate(sets):
                color = warm(k / max(len(sets) - 1, 1))
                sh = np.array([b["shape"] for b in st["bushes"]])
                co = np.array([b["color"] for b in st["bushes"]])
                ax.add_patch(plt.Rectangle((sh.min(), co.min()), sh.max() - sh.min(), co.max() - co.min(), fill=False, ec=color, lw=1.6, zorder=4))
                ax.scatter(sh, co, s=5, color=color, zorder=5, clip_on=False)
                ax.text(sh.min() + 0.012, co.max() - 0.012, str(k + 1), color=color, fontsize=9, fontweight="bold", va="top", ha="left", zorder=7,
                        path_effects=[patheffects.withStroke(linewidth=2.2, foreground="white")])
        d, w = r["map"], r.get("world")
        ax.text(0, 1.115, r["name"], transform=ax.transAxes, fontsize=12, color=INK, fontweight="bold", va="bottom")
        note = f"Gini {d['gini']:.2f} · nonlinearity {d['nonlinearity']:.2f}"
        note2 = f"walk {r['walk']:.1f} s · " + f"{r['duration']:.0f} s"
        ax.text(0, 1.012, note, transform=ax.transAxes, fontsize=8.6, color=MUTED, va="bottom")
        ax.text(0, 1.062, note2, transform=ax.transAxes, fontsize=8.6, color=MUTED, va="bottom")

    grid.map_dataframe(draw)
    grid.set_titles("")
    grid.set(xticks=[0, 0.5, 1], yticks=[0, 0.5, 1], xlim=(0, 1), ylim=(0, 1))
    grid.set_axis_labels("canopy shape (0 wide, 1 narrow)", "fruit color (0 blue-purple, 1 yellow)")
    legend = grid.axes[0, 2]
    legend.set_axis_off()
    cbar = grid.figure.colorbar(mesh["im"], ax=legend, fraction=0.5, pad=0.0, location="top", shrink=0.9)
    cbar.set_label("expected points per fruit (one scale for all panels)", color=MUTED, fontsize=9)
    cbar.outline.set_edgecolor(GRID_COLOR)
    cbar.ax.tick_params(colors=MUTED, labelsize=8)
    legend.text(0, 0.66, "White lines: 50% and 90% of each map's peak.\nYellow dot: the peak.\nNumbered rectangles: the selection grids in the order they are played\n(bounding box of the selection's bushes, dots are the bushes; a lattice that is the same at every selection shows only its last number).\n"
                "Gini and nonlinearity are of the map over the unit square;\nwalk is the travel time between patches the design asks for.\nPSC and PSP are held and not drawn.", transform=legend.transAxes, fontsize=8.6, color=INK, va="top", linespacing=1.5)
    Path(out).parent.mkdir(parents=True, exist_ok=True)
    grid.figure.savefig(out, bbox_inches="tight", facecolor="white", dpi=140)


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--group", choices=["S", "M"], default="S")
    ap.add_argument("--out", type=Path, default=None)
    ap.add_argument("--no-world", action="store_true")
    args = ap.parse_args()
    rows = [describe(f"{code}_{args.group}{n}", not args.no_world) for code, ns in SESSIONS for n in ns]
    table(rows)
    out = args.out or figure_paths.figure_path("value_maps", f"session_maps_{args.group}.png")
    figure(rows, out)
    print("saved", out)


if __name__ == "__main__":
    main()
