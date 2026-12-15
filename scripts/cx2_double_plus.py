"""The double plus ('#') family of CX2 maps (PI, 2026-12-14): four ridges, two along shape (at s = 0.3 and 0.7) and two along colour (at c = 0.3 and 0.7), forming an internal square. Each arm has its own strength, width, direction and gradient, so difficulty is set by how clear the gradient of
the best arm is and how its height compares with the others.

    ./venv/bin/python scripts/cx2_double_plus.py [--out figures/value_maps/cx2_double_plus]

An arm is (axis, position, amplitude, width, direction, rise): a Gaussian band of the given width around `position` on the *other* feature, whose height along the arm grows by the fraction `rise` of its amplitude toward the end `direction` (+1 toward high values, -1 toward low) as a sigmoid
centred at the middle of the arm (so the arm saturates before the edge and its best bush is interior). The map is the sum of the arms, scaled 0 to 1. The columns are those of `cx2_middle_candidates.measure` (w_conj, add_r, add_score, add_best, basin, edge, ties). Exploratory: nothing is compiled to the game.
"""

import argparse
from pathlib import Path

import numpy as np

import cx2_maps
import cx2_middle_candidates as mc
import figure_paths
import value_composition as vc

b = cx2_maps.bump


def arm(axis, position, amp, width, direction, rise, soft=0.14, centre=0.5):
    """axis 'v' = a ridge at shape = position running along colour; 'h' = at colour = position running along shape."""
    def f(s, c):
        across, along = (s, c) if axis == "v" else (c, s)
        lift = (1.0 - rise) + rise / (1.0 + np.exp(-direction * (along - centre) / soft))
        return amp * b(across, position, width) * lift
    return f


def double_plus(arms):
    parts = [arm(*a) for a in arms]
    return lambda s, c: cx2_maps.unit(sum(p(s, c) for p in parts))


PRESETS = {
    # arms: (axis, position, amplitude, width, direction, rise); v = a ridge at fixed shape running along colour, h = at fixed colour running along shape
    "easy: one dominant arm, a second leads to it, two weak": [("v", 0.3, 1.0, 0.1, +1, 0.8), ("h", 0.7, 0.45, 0.1, -1, 0.5), ("v", 0.7, 0.1, 0.1, +1, 0.3), ("h", 0.3, 0.1, 0.1, -1, 0.3)],
    "medium: gentle plus, steeper and higher plus": [("v", 0.3, 0.6, 0.1, +1, 0.6), ("h", 0.7, 0.5, 0.1, -1, 0.5), ("v", 0.7, 1.0, 0.07, -1, 0.9), ("h", 0.3, 0.9, 0.07, +1, 0.9)],
    "hard: weaker gradients, heights closer": [("v", 0.3, 0.85, 0.1, +1, 0.4), ("h", 0.7, 0.7, 0.1, -1, 0.35), ("v", 0.7, 1.0, 0.08, -1, 0.45), ("h", 0.3, 0.9, 0.08, +1, 0.4)],
}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--out", default=str(figure_paths.figure_path("value_maps", "cx2_double_plus")))
    a = ap.parse_args(argv)
    lines = [f"{'preset':52s} {'w_shape/colour/conj':20s} add_r  add_score  add_best  basin  edge  ties  best bush"]
    maps = {}
    for name, arms in PRESETS.items():
        fn = double_plus(arms)
        maps[name] = fn
        m = mc.measure(fn)
        r = fn(vc.S, vc.C)
        pk = np.unravel_index(r.argmax(), r.shape)
        lines.append(f"{name:52s} {m['w'][0]:.2f}/{m['w'][1]:.2f}/{m['w'][2]:.2f}        {m['add_r']:.2f}   {m['add_score']:.2f}       {m['add_best']:.2f}     {m['basin']:.3f}  {m['edge']:.2f}  {m['ties']}     ({vc.AX[pk[0]]:.2f}, {vc.AX[pk[1]]:.2f})")
    text = "\n".join(lines)
    Path(str(a.out) + "_summary.txt").write_text(text + "\n")
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, axes = plt.subplots(1, 3, figsize=(12, 4.4))
    for ax, (name, fn) in zip(axes, maps.items()):
        r = fn(vc.S, vc.C)
        ax.imshow(r.T, origin="lower", extent=(0, 1, 0, 1), cmap="Blues", vmin=0, vmax=1)
        ax.contour(vc.AX, vc.AX, r.T, levels=[0.5, 0.9], colors="white", linewidths=0.8)
        pk = np.unravel_index(r.argmax(), r.shape)
        ax.plot(vc.AX[pk[0]], vc.AX[pk[1]], "o", color="#f2c200", markeredgecolor="white")
        ax.set_title(name, fontsize=8)
        ax.set_xlabel("shape")
        ax.set_ylabel("colour")
    fig.tight_layout()
    fig.savefig(str(a.out) + ".png", dpi=150)
    print(text)
    print(str(a.out) + ".png")


if __name__ == "__main__":
    main()
