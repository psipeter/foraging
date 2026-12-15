"""The square family of CX2 maps (PI, 2026-12-14): a square drawn inside the value map, four side ridges with their own gradients away from the ridge, and four corner summits with their own heights, and a search for a progression easy / medium / hard.

    ./venv/bin/python scripts/cx2_square_maps.py search [--n 20000] [--seed 0] [--workers 14] [--out figures/value_maps/cx2_square_maps]
    ./venv/bin/python scripts/cx2_square_maps.py show --out ...        (the figure and table from a written search)

The square has corners at (0.25, 0.25), (0.75, 0.25), (0.25, 0.75), (0.75, 0.75). Per side: an amplitude, a width inside the square and a width outside it (the gradient away from the ridge, which may differ on the two sides), and a gradient along the side (the ridge's height rises
toward one corner by that fraction). Per corner: a summit height (negative = a pit) and one common summit width. The map is the sum, scaled 0 to 1. `cx2_middle_candidates.measure` scores it (w_conj, add_r, add_score, add_best, basin, edge, ties).
The search draws parameter sets at random (it is a search over a *structured* family: every map is four ridges and four summits, nothing is placed at random) and keeps those that meet the target profile of a level. Exploratory: nothing is compiled to the game.
"""

import argparse
import csv
import json
from multiprocessing import Pool
from pathlib import Path

import numpy as np

import cx2_maps
import cx2_middle_candidates as mc
import figure_paths
import value_composition as vc

A1, A2, B1, B2 = 0.25, 0.75, 0.25, 0.75
SIDES = ("left", "right", "bottom", "top")
CORNERS = ((A1, B1), (A2, B1), (A1, B2), (A2, B2))


def sigmoid(x):
    return 1.0 / (1.0 + np.exp(-x))


def square(p, unit_scale=True):
    """The map function of parameters p: amp[4], w_in[4], w_out[4], grad[4], corner[4], w_corner."""
    amp, w_in, w_out, grad, corner, w_corner = (np.asarray(p[k], float) for k in ("amp", "w_in", "w_out", "grad", "corner", "w_corner"))

    def f(s, c):
        total = np.zeros(np.broadcast(s, c).shape)
        for k, side in enumerate(SIDES):
            if side in ("left", "right"):
                x0, across, along, lo, hi = (A1 if side == "left" else A2), s, c, B1, B2
                inside = (s - x0) > 0 if side == "left" else (s - x0) < 0
                d = s - x0
            else:
                x0, across, along, lo, hi = (B1 if side == "bottom" else B2), c, s, A1, A2
                inside = (c - x0) > 0 if side == "bottom" else (c - x0) < 0
                d = c - x0
            width = np.where(inside, w_in[k], w_out[k])
            band = np.exp(-0.5 * (d / width) ** 2)
            window = sigmoid((along - lo + 0.05) / 0.04) * sigmoid((hi + 0.05 - along) / 0.04)
            t = (along - lo) / (hi - lo)
            lift = np.clip(1.0 + grad[k] * (2.0 * t - 1.0), 0.0, None)
            total = total + amp[k] * band * window * lift
        for k, (cs, cc) in enumerate(CORNERS):
            total = total + corner[k] * np.exp(-0.5 * ((s - cs) ** 2 + (c - cc) ** 2) / w_corner ** 2)
        return cx2_maps.unit(total) if unit_scale else total
    return f


def ruled(targets, colour_to, shape_to, ring=0.3, width=0.08, grad=0.7, w_corner=0.1):
    """The rule-based square: a ring of equal ridges (amplitude `ring`, width `width` on both sides), gradients along the sides that point at one corner (the two vertical sides rise toward colour_to 'top' / 'bottom', the two horizontal sides toward shape_to 'left' / 'right'), and
    summits on the corners named in `targets` ({'TL': 1.0, 'TR': 0.6}; the corners are BL, BR, TL, TR) whose *total* height there (ring included) is the target. Gradients that point at the best corner convey it; ones that point at another corner deceive an additive learner."""
    vertical, horizontal = (1.0 if colour_to == "top" else -1.0) * grad, (1.0 if shape_to == "right" else -1.0) * grad
    base = {"amp": [ring] * 4, "w_in": [width] * 4, "w_out": [width] * 4, "grad": [vertical, vertical, horizontal, horizontal], "corner": [0.0] * 4, "w_corner": w_corner}
    ring_only = square(base, unit_scale=False)
    names = ("BL", "BR", "TL", "TR")
    corner = [float(targets[n]) - float(ring_only(*CORNERS[k])) if n in targets else 0.0 for k, n in enumerate(names)]
    return {**base, "corner": corner}


def layered(target, pits, ring=0.6, width=0.14, grad=0.9, summit=0.5, w_summit=0.16, pit_width=0.1, shape_share=1.0, summits=None):
    """Two layers (PI, 2026-12-14): a positive square, wide ridges with one consistent gradient that rises toward the corner `target` ('BL', 'BR', 'TL', 'TR') where it ends in a broad summit (an additive learner finds this), minus a square of holes: Gaussian pits of width `pit_width` and depth
    `pits[corner]` (in units of the positive layer's height at its summit) on the corners named in `pits`. The holes remove the summit the gradient leads to (and any other corner named), so the best bush is a rim of the hole or another corner; scaled 0 to 1."""
    names = ("BL", "BR", "TL", "TR")
    colour_to = "top" if target in ("TL", "TR") else "bottom"
    shape_to = "right" if target in ("BR", "TR") else "left"
    vertical, horizontal = (1.0 if colour_to == "top" else -1.0) * grad, (1.0 if shape_to == "right" else -1.0) * grad * shape_share     # shape_share < 1: the shape gradient is weaker than the colour one, so the two corners next to the target are not tied
    positive = {"amp": [ring] * 4, "w_in": [width] * 4, "w_out": [width] * 4, "grad": [vertical, vertical, horizontal, horizontal], "corner": [(summits or {target: summit}).get(n, 0.0) for n in names], "w_corner": w_summit}
    plus = square(positive, unit_scale=False)
    top = float(plus(*CORNERS[names.index(target)]))

    def f(s, c):
        total = plus(s, c)
        for n, depth in pits.items():
            cs, cc = CORNERS[names.index(n)]
            total = total - depth * top * np.exp(-0.5 * ((s - cs) ** 2 + (c - cc) ** 2) / pit_width ** 2)
        return cx2_maps.unit(total)
    return f


RULES = {   # the best corner is top-left (low shape, high colour) in every level
    "easy: both gradients point at the best corner (TL 1.0)": dict(targets={"TL": 1.0}, colour_to="top", shape_to="left"),
    "medium: colour points at it, shape points away to TR (0.6)": dict(targets={"TL": 1.0, "TR": 0.6}, colour_to="top", shape_to="right"),
    "hard: both point away to BR (0.7)": dict(targets={"TL": 1.0, "BR": 0.7}, colour_to="bottom", shape_to="right"),
}


def draw(rng):
    return {"amp": rng.uniform(0.0, 1.0, 4).round(3).tolist(), "w_in": rng.uniform(0.05, 0.2, 4).round(3).tolist(), "w_out": rng.uniform(0.03, 0.2, 4).round(3).tolist(),
            "grad": rng.uniform(-1.0, 1.0, 4).round(3).tolist(), "corner": rng.uniform(-0.8, 1.4, 4).round(3).tolist(), "w_corner": float(rng.uniform(0.06, 0.18))}


# the target profile of each level: (w_conj range, add_score range, min add_r, min basin, min edge)
PROFILE = {"easy": ((0.0, 0.2), (0.85, 1.0), 0.85, 0.03, 0.10), "medium": ((0.2, 0.45), (0.3, 0.55), 0.55, 0.03, 0.10), "hard": ((0.5, 1.0), (0.0, 0.3), 0.40, 0.025, 0.10)}


def meets(m, level):
    (wlo, whi), (alo, ahi), rmin, bmin, emin = PROFILE[level]
    return wlo <= m["w"][2] <= whi and alo <= m["add_score"] <= ahi and m["add_r"] >= rmin and m["basin"] >= bmin and m["edge"] >= emin and m["ties"] == 1


def one(job):
    seed, i = job
    p = draw(np.random.default_rng([seed, i]))
    m = mc.measure(square(p))
    return {"params": p, "w": list(m["w"]), "add_r": m["add_r"], "add_score": m["add_score"], "add_best": m["add_best"], "basin": m["basin"], "edge": m["edge"], "ties": m["ties"]}


def search(n, seed, workers, out):
    with Pool(workers) as pool:
        rows = pool.map(one, [(seed, i) for i in range(n)], chunksize=50)
    Path(str(out) + "_search.json").write_text(json.dumps(rows))
    return rows


def show(rows, out):
    lines = [f"{len(rows)} maps drawn; how many meet each level's profile (w_conj, additive score, add_r, basin, edge, one peak):"]
    picked = {}
    for level in PROFILE:
        ok = [r for r in rows if meets({**r, "w": tuple(r["w"])}, level)]
        lines.append(f"  {level:7s} {len(ok)}   profile {PROFILE[level]}")
        ok.sort(key=lambda r: -r["basin"])
        picked[level] = ok[:3]
    lines.append("")
    lines.append(f"{'level':7s} {'w_shape/colour/conj':20s} add_r  add_score  add_best  basin  edge")
    for level, rs in picked.items():
        for r in rs:
            lines.append(f"{level:7s} {r['w'][0]:.2f}/{r['w'][1]:.2f}/{r['w'][2]:.2f}        {r['add_r']:.2f}   {r['add_score']:.2f}       {r['add_best']:.2f}     {r['basin']:.3f}  {r['edge']:.2f}")
    Path(str(out) + "_summary.txt").write_text("\n".join(lines) + "\n")
    Path(str(out) + "_picked.json").write_text(json.dumps({k: [r["params"] for r in v] for k, v in picked.items()}, indent=1))
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, axes = plt.subplots(3, 3, figsize=(10, 10))
    for i, (level, rs) in enumerate(picked.items()):
        for j in range(3):
            ax = axes[i, j]
            if j < len(rs):
                r = square(rs[j]["params"])(vc.S, vc.C)
                ax.imshow(r.T, origin="lower", extent=(0, 1, 0, 1), cmap="Blues", vmin=0, vmax=1)
                ax.contour(vc.AX, vc.AX, r.T, levels=[0.5, 0.9], colors="white", linewidths=0.8)
                pk = np.unravel_index(r.argmax(), r.shape)
                ax.plot(vc.AX[pk[0]], vc.AX[pk[1]], "o", color="#f2c200", markeredgecolor="white")
                q = rs[j]
                ax.set_title(f"{level}: conj {q['w'][2]:.2f}, additive score {q['add_score']:.2f}, basin {q['basin']:.2f}", fontsize=8)
            else:
                ax.set_axis_off()
    fig.tight_layout()
    fig.savefig(str(out) + ".png", dpi=130)
    return "\n".join(lines)


def rules_report(out, **override):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    lines = [f"{'level':70s} {'w_shape/colour/conj':20s} add_r  add_score  add_best  basin  edge  ties"]
    fig, axes = plt.subplots(1, 3, figsize=(12, 4.4))
    for ax, (name, rule) in zip(axes, RULES.items()):
        params = ruled(**{**rule, **override})
        fn = square(params)
        m = mc.measure(fn)
        lines.append(f"{name:70s} {m['w'][0]:.2f}/{m['w'][1]:.2f}/{m['w'][2]:.2f}        {m['add_r']:.2f}   {m['add_score']:.2f}       {m['add_best']:.2f}     {m['basin']:.3f}  {m['edge']:.2f}  {m['ties']}")
        r = fn(vc.S, vc.C)
        ax.imshow(r.T, origin="lower", extent=(0, 1, 0, 1), cmap="Blues", vmin=0, vmax=1)
        ax.contour(vc.AX, vc.AX, r.T, levels=[0.5, 0.9], colors="white", linewidths=0.8)
        pk = np.unravel_index(r.argmax(), r.shape)
        ax.plot(vc.AX[pk[0]], vc.AX[pk[1]], "o", color="#f2c200", markeredgecolor="white")
        ax.set_title(name, fontsize=7)
    fig.tight_layout()
    fig.savefig(str(out) + "_rules.png", dpi=140)
    text = "\n".join(lines)
    Path(str(out) + "_rules_summary.txt").write_text(text + "\n")
    return text


def scan_layers(out):
    rows = []
    sets = {"TL": ("TL",), "TL+TR": ("TL", "TR"), "TL+BL": ("TL", "BL"), "TL+TR+BL": ("TL", "TR", "BL")}
    for ring, grad in ((0.6, 0.9), (0.6, 0.5), (0.9, 0.9)):
        for ps, corners in sets.items():
            for depth in (0.5, 0.8, 1.1, 1.4):
                for pw in (0.08, 0.1, 0.13):
                    fn = layered("TL", {c: depth for c in corners}, ring=ring, grad=grad, pit_width=pw)
                    m = mc.measure(fn)
                    rows.append((ring, grad, ps, depth, pw, m))
    print("target TL; the profile of a level: w_conj, additive score, basin >= 0.03, edge >= 0.1, one peak")
    for level in PROFILE:
        ok = [r for r in rows if meets({**r[5], "w": tuple(r[5]["w"])}, level)]
        ok.sort(key=lambda r: -r[5]["basin"])
        print(f"== {level}: {len(ok)} of {len(rows)}")
        for ring, grad, ps, depth, pw, m in ok[:4]:
            print(f"   ring {ring} grad {grad} pits {ps:9s} depth {depth} width {pw}: w_conj {m['w'][2]:.2f} add_r {m['add_r']:.2f} add_score {m['add_score']:.2f} basin {m['basin']:.3f} edge {m['edge']:.2f}")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("command", choices=["search", "show", "rules", "layers"])
    ap.add_argument("--n", type=int, default=20000)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--workers", type=int, default=14)
    ap.add_argument("--out", default=str(figure_paths.figure_path("value_maps", "cx2_square_maps")))
    a = ap.parse_args(argv)
    if a.command == "layers":
        scan_layers(a.out)
        return
    if a.command == "rules":
        print(rules_report(a.out))
        return
    if a.command == "search":
        rows = search(a.n, a.seed, a.workers, a.out)
    else:
        rows = json.loads(Path(str(a.out) + "_search.json").read_text())
    print(show(rows, a.out))


if __name__ == "__main__":
    main()
