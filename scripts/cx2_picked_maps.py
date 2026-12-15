"""The picked CX2 maps (PI, 2026-12-14): the three maps chosen from `cx2_diag_grid` (easy row 1 column 2, medium row 2 column 1, hard row 3 column 2), drawn with their structural and test-sensitivity measures.

    ./venv/bin/python scripts/cx2_picked_maps.py [--reps 25] [--workers 14] [--out figures/value_maps/cx2_picked_maps]

The maps are registered in `cx2_maps.MAPS` for this process only, under the names easy / medium / hard, so that the item builder (`cx2_items`), the recovery model (`cx2_recovery`) and the returns curves (`cx2_curves`) run on them unchanged; nothing in the registry of the repository is edited.
Structural: the ANOVA shares of shape / colour / conjunction, the log-interaction, the correlation of the best additive map with the truth, the top-8 score of an additive learner that knows the additive map exactly and the true value of its best bush, the peak.
Test sensitivity (the shipped battery, 5 occasions of a 9 x 9 top-8 grid and 16 pairs; `cx2_curves`: a participant with an error of the middle size, region 0.2, weights x1.5, interaction 0.5, noise 0.25 or 0.5 of the map's SD, the median error of the recovered parameter): from 1 occasion and from 5; and the items: pairs an additive
belief gets wrong (of 16), the gap between the 8th and the 9th best bush of the grid in the map's range. Writes `<out>.png`, `<out>_summary.txt`, `<out>_params.json`. Exploratory: nothing is compiled to the game.
"""

import os

for _v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ.setdefault(_v, "1")

import argparse
import json
from pathlib import Path

import numpy as np

import cx2_additive_diagonal as ad
import cx2_curves
import cx2_dial_grid as dg
import cx2_items
import cx2_maps
import cx2_middle_candidates as mc
import cx2_recovery as rec
import figure_paths
import value_composition as vc

PICKS = {"easy": ("easy", 1), "medium": ("medium", 0), "hard": ("hard", 1)}          # level: (row of cx2_diag_grid_picked.json, index)


def load(grid_json):
    d = json.loads(Path(grid_json).read_text())
    return {level: d[row][i] for level, (row, i) in PICKS.items()}


def register(params):
    for level, p in params.items():
        cx2_maps.MAPS[level] = ad.build(p)


def structural(level, p):
    fn = ad.build(p)
    r = fn(vc.S, vc.C)
    comp = vc.composition(r)
    x = dg.info(fn, with_log=True)
    return {"w": (comp["share_f"], comp["share_g"], comp["share_h"]), "log_int": x["log_int"], "add_r": x["add_r"], "add_score": x["add_score"], "add_best": x["add_best"], "peak": x["peak"]}


def item_stats(level):
    occ = cx2_items.build(level)
    disagree = np.mean([sum(p["additive_belief_disagrees"] for p in o["pairs"]) for o in occ])
    gap = []
    for o in occ:
        v = np.sort(np.array(o["grid"]["values"]))[::-1]
        gap.append((v[7] - v[8]) / (v[0] - v.mean()))
    return {"additive_wrong": float(disagree), "gap_8_9": float(np.mean(gap))}


def sensitivity(out, reps, workers, reuse=False):
    path = Path(out).with_suffix(".csv") if reuse and Path(out).with_suffix(".csv").exists() else cx2_curves.run(list(PICKS), reps, workers, out)
    rows = cx2_curves.read(path)
    table = {}
    for level in PICKS:
        for check in cx2_curves.CHECKS:
            if not rec.applicable(level, check) or (level, check) == ("easy", "conjunction"):          # (easy has no interaction to recover: that row is the harness's null check)
                continue
            for sigma in cx2_curves.SIGMAS:
                e = lambda k: float(np.median([r["error"] for r in rows if (r["map"], r["check"], r["sigma"], r["config"], r["k"]) == (level, check, sigma, "occasions", k)]))
                table[(level, check, sigma)] = (e(1), e(5))
    return table


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--reps", type=int, default=25)
    ap.add_argument("--workers", type=int, default=14)
    ap.add_argument("--reuse", action="store_true", help="redraw from the saved curves instead of rerunning them")
    ap.add_argument("--grid", default=str(figure_paths.figure_path("value_maps", "cx2_diag_grid_picked.json")))
    ap.add_argument("--out", default=str(figure_paths.figure_path("value_maps", "cx2_picked_maps")))
    a = ap.parse_args(argv)
    params = load(a.grid)
    register(params)
    Path(a.out + "_params.json").write_text(json.dumps(params, indent=1))
    stru = {lv: structural(lv, p) for lv, p in params.items()}
    items = {lv: item_stats(lv) for lv in params}
    sens = sensitivity(a.out + "_curves", a.reps, a.workers, a.reuse)
    lines = ["CX2 picked maps: structural and test-sensitivity measures", "", "structural (w = ANOVA share of shape / colour / conjunction; additive score = top-8 score of an additive learner that knows the additive map; peak = best bush)"]
    for lv, s in stru.items():
        lines.append(f"  {lv:6s} w {s['w'][0]:.2f} / {s['w'][1]:.2f} / {s['w'][2]:.2f}   log-interaction {s['log_int']:.2f}   additive correlation with truth {s['add_r']:.2f}   additive score {s['add_score']:.2f}   value at additive best {s['add_best']:.2f}   peak ({s['peak'][0]:.2f}, {s['peak'][1]:.2f})")
    lines += ["", "test sensitivity: median error of the recovered parameter (middle error size) from 1 occasion -> 5 occasions, at noise 0.25 and 0.5; region = shift length (feature units), weights = |rho| error, conjunction = |lam| error"]
    for lv in params:
        for check in cx2_curves.CHECKS:
            if (lv, check, 0.25) in sens:
                a1, a5 = sens[(lv, check, 0.25)]
                b1, b5 = sens[(lv, check, 0.5)]
                lines.append(f"  {lv:6s} {check:11s} noise 0.25: {a1:.3f} -> {a5:.3f}    noise 0.5: {b1:.3f} -> {b5:.3f}")
    lines += ["", "items (mean over the 5 occasions): pairs an additive belief gets wrong (of 16); gap between the 8th and 9th best bush of the grid as a share of (best - grid mean)"]
    for lv, it in items.items():
        lines.append(f"  {lv:6s} additive wrong {it['additive_wrong']:.1f} of 16   gap 8th-9th {it['gap_8_9']:.3f}")
    text = "\n".join(lines)
    Path(a.out + "_summary.txt").write_text(text + "\n")

    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, axes = plt.subplots(1, 3, figsize=(15, 6.0))
    for ax, (lv, p) in zip(axes, params.items()):
        r = ad.build(p)(vc.S, vc.C)
        ax.imshow(r.T, origin="lower", extent=(0, 1, 0, 1), cmap="Blues", vmin=0, vmax=1)
        ax.contour(vc.AX, vc.AX, r.T, levels=[0.5, 0.9], colors="white", linewidths=1.0)
        nodes = np.array(cx2_items.build(lv)[2]["grid"]["nodes"])
        ax.plot(nodes[:, 0], nodes[:, 1], ".", color="#7b8794", markersize=2.5)
        s = stru[lv]
        ax.plot(*s["peak"], "o", color="#f2c200", markeredgecolor="white", markersize=9)
        ax.set_title(f"Complexity: {lv}", fontsize=13, fontweight="bold", loc="left")
        ax.set_xlabel("shape")
        ax.set_ylabel("colour")
        cells = [f"ANOVA: shape {s['w'][0]:.2f}, colour {s['w'][1]:.2f}, conjunction {s['w'][2]:.2f}", f"log-interaction {s['log_int']:.2f}; additive corr. {s['add_r']:.2f}", f"additive learner: top-8 score {s['add_score']:.2f}, best bush at {s['add_best']:.2f} of peak"]
        ax.text(0.0, -0.14, "\n".join(cells), transform=ax.transAxes, fontsize=8, va="top")
    fig.suptitle("CX2 picked maps (white lines at 50% and 90% of the peak, yellow dot the best bush, grey dots the 9 x 9 grid of occasion 3)", fontsize=10, y=0.99)
    fig.subplots_adjust(left=0.04, right=0.99, top=0.9, bottom=0.2, wspace=0.18)
    fig.savefig(a.out + ".png", dpi=150, bbox_inches="tight")
    print(text)
    print(a.out + ".png")


if __name__ == "__main__":
    main()
