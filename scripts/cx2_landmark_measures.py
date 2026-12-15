"""Landmark-level measures of value learning from the rank-4 probes, and what each separates (PI, 2026-12-15; plan: docs/RANK_PROBES_PLAN.md, R3). Exploratory: nothing is recorded in the results database.

    ./venv/bin/python scripts/cx2_landmark_measures.py [--reps 300] [--out figures/value_maps/cx2_landmark_measures]

Measures, each the share of designed contrasts (implied pairs of a probe, with the true order known) that a participant ranks correctly, pooled over the first n occasions of six probes (`cx2_rank_probes`):
  peak order   the pairs among the three regions of the peak sets (summit, additive peak, local peak, ridge crossing; not the low reference): which high region is better.
  decoy        the subset of those that involve the additive learner's peak: is the decoy ranked below the better region?
  gradient     all six pairs of the transects: is the order along a gradient (an arm, the diagonal, the ridge) known.
  interaction  the rectangles' decisive disagreements (a true gap of at least 0.12 of the range where the additive belief takes the opposite side by at least 0.05): does the participant side with the truth or with the additive belief. Not defined on a map with no such pair (easy).
  anchor       the pairs of a peak set with its low reference: easy pairs, a check on noise and lapses.
Simulated participants (belief + independent noise per bush, ranked by the result): the truth at noise 0.25, 0.5 and 1.0 of the map's SD; and at noise 0.25 an additive learner, a participant who knows the map blurred (a smoothed copy, sigma 0.12 of the axis), one whose best region is displaced by 0.2 (eight directions pooled), and one with no knowledge (every order equally likely).
Reported per map: each measure's mean (and SD across participants) per participant type after 5 occasions, and d' between the truth (noise 0.25) and each other type after 1, 2 and 5 occasions: the larger, the better the measure tells that participant from a well-informed one.
Writes `<out>.png` and `<out>_summary.txt`.
"""

import os

for _v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ.setdefault(_v, "1")

import argparse
import itertools
from pathlib import Path

import numpy as np
from scipy import ndimage

import cx2_maps
import cx2_pool as pool
import cx2_rank_power as rpow
import cx2_rank_probes as cr
import cx2_recovery as rec
import figure_paths
import value_composition as vc

MAPS = ("easy", "medium", "hard")
MEASURES = ("peak order", "decoy", "gradient", "interaction", "anchor")
PERMS = rpow.PERMS
POS = np.array([[p.index(i) for i in range(4)] for p in PERMS])                    # POS[perm, item] = rank position (0 = best)
BLUR = 0.12
SHIFT = 0.2


def contrasts(probes):
    """[(occasion probe index, better item, worse item, measure)] for every designed contrast (`cx2_rank_items.tagged_pairs`)."""
    return [(k, better, worse, m) for k, p in enumerate(probes) for better, worse, m in cr.rank_items.tagged_pairs(p)]


def participants(terms):
    """{name: (list of (belief function on points in the unit square), noise sd in map SDs)}; a function of no knowledge is None."""
    lo, span = float(terms.r.min()), float(terms.r.max() - terms.r.min())
    unit = lambda b: (lambda pts: (b(np.asarray(pts)) - lo) / span)
    blurred = ndimage.gaussian_filter(terms.r, BLUR * (vc.GRID - 1), mode="nearest")
    from cx2_pool import Belief
    shifts = [unit(terms.displaced(SHIFT, d)) for d in pool.DIRECTIONS]
    return {"truth, noise 0.25": ([unit(terms.value)], 0.25), "truth, noise 0.5": ([unit(terms.value)], 0.5), "truth, noise 1.0": ([unit(terms.value)], 1.0),
            "additive": ([unit(terms.combine(kh=0.0))], 0.25), "blurred map": ([unit(Belief(blurred))], 0.25), "region displaced": (shifts, 0.25), "no knowledge": ([None], 0.25)}


def study(name, reps, rng):
    cx2_maps.use_diagonal()
    terms = rec.model(name).terms
    span = float(terms.r.max() - terms.r.min())
    occasions = [cr.build(name, o)[1] for o in range(5)]
    tags = [contrasts(pr) for pr in occasions]
    totals = {m: np.array([sum(1 for t in tg if t[3] == m) for tg in tags]) for m in MEASURES}              # (5,) contrasts per occasion
    out = {}
    for label, (beliefs, sigma) in participants(terms).items():
        sd = sigma * terms.sd / span
        cor = {m: [] for m in MEASURES}
        for bi, b in enumerate(beliefs):
            n = reps // len(beliefs) if len(beliefs) > 1 else reps
            got = {m: np.zeros((n, 5)) for m in MEASURES}
            for o, pr in enumerate(occasions):
                for k, p in enumerate(pr):
                    probs = np.full(24, 1.0 / 24.0) if b is None else rpow.order_probs(b(p.items), sd, rng)
                    sample = rng.choice(24, size=n, p=probs / probs.sum())
                    for (kk, better, worse, m) in tags[o]:
                        if kk == k:
                            got[m][:, o] += POS[sample, better] < POS[sample, worse]
            for m in MEASURES:
                cor[m].append(got[m])
        out[label] = {m: np.vstack(cor[m]) for m in MEASURES}
    return out, totals


def scores(cor, totals, m, n):
    """(participants,) share correct on measure m over the first n occasions (NaN if the map has none)."""
    t = totals[m][:n].sum()
    return cor[m][:, :n].sum(axis=1) / t if t else np.full(len(cor[m]), np.nan)


def dprime(a, b):
    sd = np.sqrt(0.5 * (np.nanvar(a) + np.nanvar(b)))
    return float((np.nanmean(a) - np.nanmean(b)) / sd) if sd > 1e-9 else float("nan")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--reps", type=int, default=300)
    ap.add_argument("--out", default=str(figure_paths.figure_path("value_maps", "cx2_landmark_measures")))
    a = ap.parse_args(argv)
    rng = np.random.default_rng(0)
    res = {m: study(m, a.reps, rng) for m in MAPS}
    lines = ["Landmark-level measures from the six rank-4 probes per occasion (share of designed contrasts ranked correctly; mean (SD across participants) after 5 occasions)", ""]
    for m in MAPS:
        cor_all, totals = res[m]
        lines.append(f"{m}: contrasts per occasion " + ", ".join(f"{k} {int(v.mean())}" if v.sum() else f"{k} none" for k, v in totals.items()))
        lines.append(f"   {'participant':20s} " + "  ".join(f"{k:>16s}" for k in MEASURES))
        for label, cor in cor_all.items():
            cells = []
            for k in MEASURES:
                s = scores(cor, totals, k, 5)
                cells.append(f"{np.nanmean(s):5.2f} ({np.nanstd(s):4.2f})" if not np.isnan(s).all() else "      n/a      ")
            lines.append(f"   {label:20s} " + "  ".join(f"{c:>16s}" for c in cells))
        lines.append(f"   d' of each participant type against the truth at noise 0.25 (n = 1 | 2 | 5 occasions); negative = scores lower than the truth:")
        for label, cor in cor_all.items():
            if label == "truth, noise 0.25":
                continue
            cells = []
            for k in MEASURES:
                if totals[k].sum() == 0:
                    cells.append("      n/a      ")
                    continue
                d = [dprime(scores(cor_all["truth, noise 0.25"], totals, k, n), scores(cor, totals, k, n)) for n in (1, 2, 5)]
                cells.append("/".join(f"{x:4.1f}" if np.isfinite(x) else " n/a" for x in d))
            lines.append(f"   {label:20s} " + "  ".join(f"{c:>16s}" for c in cells))
        lines.append("")
    text = "\n".join(lines)
    Path(a.out + "_summary.txt").write_text(text + "\n")
    print(text)
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    types = [k for k in res["medium"][0] if k != "truth, noise 0.25"]
    fig, axes = plt.subplots(1, 3, figsize=(15, 4.4), sharey=True)
    for ax, m in zip(axes, MAPS):
        cor_all, totals = res[m]
        grid = np.full((len(types), len(MEASURES)), np.nan)
        for i, label in enumerate(types):
            for j, k in enumerate(MEASURES):
                if totals[k].sum():
                    grid[i, j] = dprime(scores(cor_all["truth, noise 0.25"], totals, k, 5), scores(cor_all[label], totals, k, 5))
        im = ax.imshow(grid, cmap="Reds", vmin=0, vmax=4, aspect="auto")
        for i in range(grid.shape[0]):
            for j in range(grid.shape[1]):
                ax.text(j, i, "n/a" if np.isnan(grid[i, j]) else f"{grid[i, j]:.1f}", ha="center", va="center", fontsize=9, color="k")
        ax.set_xticks(range(len(MEASURES)))
        ax.set_xticklabels(MEASURES, rotation=30, ha="right", fontsize=8)
        ax.set_yticks(range(len(types)))
        ax.set_yticklabels(types, fontsize=8)
        ax.set_title(f"{m}: d' against the well-informed participant, 5 occasions", fontsize=9)
    fig.tight_layout()
    fig.savefig(a.out + ".png", dpi=120)
    print(a.out + ".png")


if __name__ == "__main__":
    main()
