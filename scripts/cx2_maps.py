"""CX2: the next candidate round of session value maps, one per level of complexity (PI, 2026-12-10), and the figure that shows them.

    ./venv/bin/python scripts/cx2_maps.py [--out figures/value_maps/cx2_maps.png]

Three maps over (canopy shape, fruit colour), each rescaled to 0 to 1 and described by its ANOVA across the map (`value_composition.composition`): the variance shares of the shape main effect, the
colour main effect and the shape x colour conjunction, w_shape + w_color + w_conjunction = 1.
    easy    two single-feature peaks added (a plus), shape counting twice colour: separable, w_conjunction = 0. Tests the relative weights of two independent features.
    medium  an equal-weight plus with a hole at its crossing: a feature learner forages at the crossing, where the conjunction takes the value away. Main effects plus a conjunction that matters most at the top. Its arms are equal, so the best bush is four-way tied, one on each side of the hole: (0.04, 0.70), (0.30, 0.44), (0.30, 0.96), (0.56, 0.70); two are within 0.04 of an edge (accepted by the PI: the goal is a region).
    hard    two bumps at opposite interior corners (a smooth XOR): each feature alone predicts almost nothing, so only the conjunction pays. The bumps are unequal: a tall narrow one (the best, harder to find)
            and a short wide one (70% of the best, easier to find), so there is a decoy and a gradient to follow.
The numbers are those chosen in the 2026-12-10 discussion (the hole's width and height were tuned for w_conjunction about 0.3). Numerical maps, not compiled to the game. Each map function scales by the minimum and maximum of the array it is given, so evaluate it on the whole unit-plane grid (`value_composition.S`, `C`), never on scattered points.
Writes `<out>.png`, `<out>.csv` (the shares, the peak and its distance to the nearest edge), `<out>_provenance.json` and `<out>_summary.txt`.
"""

import argparse
import json
import subprocess
from datetime import date
from pathlib import Path

import numpy as np

import figure_paths
import value_composition as vc
import value_maps

INK, MUTED = "#1f2933", "#52606d"
COLORS = ("#eef3fb", "#bcd3ee", "#7aa6d8", "#3f78b5", "#1c4f8a", "#0b2a52")            # the project's one-hue ramp (session_maps.py)


def bump(x, centre, width):
    return np.exp(-0.5 * ((x - centre) / width) ** 2)


def unit(r):
    return (r - r.min()) / (r.max() - r.min())


def easy(s, c):
    return unit(2.0 * bump(s, 0.3, 0.2) + bump(c, 0.7, 0.2))


def medium(s, c, hole_width=0.12, hole_height=0.8):
    plus = unit(bump(s, 0.3, 0.2) + bump(c, 0.7, 0.2))
    return unit(plus - hole_height * bump(s, 0.3, hole_width) * bump(c, 0.7, hole_width))


def hard(s, c, tall=(1.0, 0.16), short=(0.7, 0.26)):
    """Two bumps at opposite interior corners, unequal: a tall narrow one at (shape .2, colour .8) and a short wide one at (.8, .2). Each is (height, width)."""
    return unit(tall[0] * bump(s, 0.2, tall[1]) * bump(c, 0.8, tall[1]) + short[0] * bump(s, 0.8, short[1]) * bump(c, 0.2, short[1]))


MAPS = {"easy": easy, "medium": medium, "hard": hard}


def diagonal_function(p):
    """The numeric map of the diagonal family (PI, 2026-12-14; parameters as in `value_maps.DIAGONAL_PARAMS`): a Gaussian bump in shape and one in colour plus a ridge along a diagonal (a Gaussian across the line `shape - colour = offset` ('main') or
    `shape + colour = 1 + offset` ('anti'), tapered along it by a Gaussian of centre `t0` and width `w_t` and tilted by `grad`), scaled 0 to 1 over the grid it is given."""
    def f(s, c):
        additive = p["a_s"] * bump(s, p["s0"], p["w_s"]) + p["a_c"] * bump(c, p["c0"], p["w_c"])
        across, along = ((s - c), (s + c - 1.0)) if p["kind"] == "main" else ((s + c - 1.0), (s - c))
        across, along = (across - p["offset"]) / np.sqrt(2.0), along / np.sqrt(2.0)
        ridge = p["amp"] * bump(across, 0.0, p["w_d"]) * bump(along, p["t0"], p["w_t"]) * np.clip(1.0 + p["grad"] * (along - p["t0"]) / p["w_t"], 0.0, None)
        return unit(additive + ridge)
    return f


DIAGONAL_FUNCTIONS = {name: diagonal_function(p) for name, p in value_maps.DIAGONAL_PARAMS.items()}          # the picked maps, apart from MAPS (the three of the CX2 study as built)

BUILT_MAPS = dict(MAPS)


def use_diagonal(on=True):
    """Make this process's registry the picked diagonal maps under the names easy / medium / hard (True), or the built ones (False): the item builder, the recovery model and the learners look maps up by those names. Call it before a worker pool is created (workers inherit it)."""
    MAPS.update({level: DIAGONAL_FUNCTIONS[f"diag_{level}"] if on else BUILT_MAPS[level] for level in BUILT_MAPS})


def describe(name):
    """The ANOVA shares of a map over the unit plane and its best bushes (every grid node tied at the maximum: medium has four, one per side of its hole)."""
    r = MAPS[name](vc.S, vc.C)
    comp = vc.composition(r)
    best = [(float(vc.AX[i]), float(vc.AX[j])) for i, j in np.argwhere(r >= r.max() - 1e-9)]
    return {"map": name, "w_shape": comp["share_f"], "w_color": comp["share_g"], "w_conjunction": comp["share_h"], "best_bushes": best,
            "peak_edge_distance": min(min(s, 1 - s, c, 1 - c) for s, c in best)}


def table():
    return [describe(name) for name in MAPS]


def figure(out):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.colors import LinearSegmentedColormap
    cmap = LinearSegmentedColormap.from_list("one_hue", COLORS)
    fig, axes = plt.subplots(1, len(MAPS), figsize=(11.4, 5.2), sharey=True, layout="constrained")
    for ax, row in zip(axes, table()):
        r = MAPS[row["map"]](vc.S, vc.C)
        image = ax.imshow(r.T, origin="lower", extent=(0, 1, 0, 1), cmap=cmap, vmin=0, vmax=1, aspect="equal", interpolation="bilinear")
        ax.contour(vc.AX, vc.AX, r.T, levels=[0.5, 0.9], colors="white", linewidths=[0.8, 1.5], alpha=0.9)
        for s, c in row["best_bushes"]:
            ax.plot(s, c, "o", ms=8, mfc="#f2c200", mec="white", mew=1.8, clip_on=False, zorder=6)
        ax.set_title(f"Complexity: {row['map']}", fontsize=12, color=INK, loc="left", fontweight="bold")
        ax.set_xlabel("shape", fontsize=10, color=INK)
        ax.tick_params(labelsize=9, colors=MUTED)
        for side in ("top", "right"):
            ax.spines[side].set_visible(False)
        ax.text(0.0, -0.2, f"ANOVA across map\nw_shape = {row['w_shape']:.2f}\nw_color = {row['w_color']:.2f}\nw_conjunction = {row['w_conjunction']:.2f}",
                transform=ax.transAxes, ha="left", va="top", fontsize=9.5, color=INK, linespacing=1.5)
    axes[0].set_ylabel("colour", fontsize=10, color=INK)
    cbar = fig.colorbar(image, ax=axes, shrink=0.7, pad=0.02)
    cbar.set_label("relative value (0 = worst bush, 1 = best)", fontsize=9, color=INK)
    cbar.ax.tick_params(labelsize=9, colors=MUTED)
    fig.suptitle("CX2 candidate maps (white lines at 50% and 90% of the peak, yellow dots the best bushes)", fontsize=10, color=MUTED, x=0.01, ha="left")
    out = Path(out)
    out.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out, dpi=200, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    return out


def _commit():
    try:
        return subprocess.run(["git", "rev-parse", "--short", "HEAD"], capture_output=True, text=True, cwd=figure_paths.ROOT).stdout.strip()
    except OSError:
        return ""


def write(out):
    import csv
    out = Path(out)
    figure(out)
    rows = table()
    text = [{**r, "best_bushes": " ".join(f"({s:.2f},{c:.2f})" for s, c in r["best_bushes"])} for r in rows]
    with open(out.with_suffix(".csv"), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(text[0]))
        w.writeheader()
        w.writerows(text)
    out.with_name(out.stem + "_provenance.json").write_text(json.dumps({"script": "scripts/cx2_maps.py", "date": date.today().isoformat(), "commit": _commit(), "maps": list(MAPS)}, indent=2))
    out.with_name(out.stem + "_summary.txt").write_text("\n".join(
        f"{r['map']:7s} w_shape {r['w_shape']:.2f}  w_color {r['w_color']:.2f}  w_conjunction {r['w_conjunction']:.2f}  best bushes {' '.join(f'({s:.2f},{c:.2f})' for s, c in r['best_bushes'])}  nearest an edge {r['peak_edge_distance']:.2f}" for r in rows) + "\n")
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--out", default=str(figure_paths.figure_path("value_maps", "cx2_maps.png")))
    a = ap.parse_args(argv)
    print(write(a.out))
    print((Path(a.out).with_name(Path(a.out).stem + "_summary.txt")).read_text(), end="")


if __name__ == "__main__":
    main()
