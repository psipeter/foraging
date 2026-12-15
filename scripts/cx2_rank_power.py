"""How well do the drawn rank-4 probes name a participant's belief, against the shipped binary pairs? (PI, 2026-12-15; plan: docs/RANK_PROBES_PLAN.md, phase R1/R3 lite). Exploratory: nothing is recorded in the results database.

    ./venv/bin/python scripts/cx2_rank_power.py [--reps 400] [--out figures/value_maps/cx2_rank_power]

A simulated participant holds one belief of the harness (`cx2_pool.candidates`: for each goal the truth against its alternatives at the middle error size: region shifted in eight directions, weights 1.5 times off, additive or half-interaction) and answers with noise sigma (0.25 or 0.5 of the map's SD, independent per bush).
  rank-4: each occasion is a freshly drawn set of the six probes of `cx2_rank_probes` (seed = occasion); the answer is the order of belief plus noise (Thurstone); the probability of each of the 24 orders under each belief is estimated by 20000 draws.
  pairs:  the 16 shipped pairs of `cx2_items` per occasion, answered by probit (Phi of the belief difference over sigma sqrt 2).
The participant is named by the likelihood among the goal's candidates (the noise level known, no lapse). Reported: the share named correctly after 1 to 5 occasions, per map and goal, with the two formats side by side, and the occasion time at which the formats tie if a pair takes one unit.
Writes `<out>.png` and `<out>_summary.txt`.
"""

import os

for _v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ.setdefault(_v, "1")

import argparse
import itertools
from pathlib import Path

import numpy as np
from scipy.special import ndtr

import cx2_items
import cx2_maps
import cx2_pool as pool
import cx2_rank_probes as cr
import cx2_recovery as rec
import figure_paths

MAPS = ("easy", "medium", "hard")
SIGMAS = (0.25, 0.5)
PERMS = list(itertools.permutations(range(4)))
LOOKUP = np.zeros(256, dtype=int)
for _i, _p in enumerate(PERMS):
    LOOKUP[_p[0] * 64 + _p[1] * 16 + _p[2] * 4 + _p[3]] = _i
FLOOR = 1e-6


def order_probs(values, sd, rng, draws=20000):
    """(24,) probability of each descending order of four items whose beliefs are `values`, each with independent noise of sd `sd`."""
    x = values + sd * rng.normal(size=(draws, 4))
    o = np.argsort(-x, axis=1)
    codes = LOOKUP[o[:, 0] * 64 + o[:, 1] * 16 + o[:, 2] * 4 + o[:, 3]]
    p = np.bincount(codes, minlength=24) / draws
    return np.maximum(p, FLOOR)


def study(name, reps, rng):
    cx2_maps.use_diagonal()
    terms = rec.model(name).terms
    lo, rng_ = float(terms.r.min()), float(terms.r.max() - terms.r.min())
    unit = lambda b, pts: (b(np.asarray(pts)) - lo) / rng_
    probes = [cr.build(name, o)[1] for o in range(5)]                                 # five occasions of six probes
    items = cx2_items.build(name)
    pair_pts = [np.array([[p["left"], p["right"]] for p in occ["pairs"]]) for occ in items]       # (16, 2, 2) per occasion
    out = {}
    for goal in pool.GOALS:
        if not pool.applies(name, goal):
            continue
        cands = pool.candidates(terms, goal, pool.MIDDLE[goal])
        names = list(cands)
        for sigma in SIGMAS:
            sd = sigma * terms.sd / rng_
            # probability tables
            rank_tab = [[np.array([order_probs(unit(cands[h], p.items), sd, rng) for h in names]) for p in occ] for occ in probes]     # [occasion][probe] (H, 24)
            pair_tab = []
            for pts in pair_pts:
                d = np.array([unit(cands[h], pts[:, 0]) - unit(cands[h], pts[:, 1]) for h in names])                      # (H, 16)
                pair_tab.append(np.clip(ndtr(d / (sd * np.sqrt(2.0))), FLOOR, 1 - FLOOR))
            for fmt in ("rank-4", "pairs"):
                correct = np.zeros((len(names), 5))
                for ti in range(len(names)):
                    ll = np.zeros((reps, len(names)))
                    for o in range(5):
                        if fmt == "rank-4":
                            for tab in rank_tab[o]:
                                r = rng.choice(24, size=reps, p=tab[ti] / tab[ti].sum())
                                ll += np.log(tab[:, r].T)
                        else:
                            p_true = pair_tab[o][ti]
                            ans = rng.random((reps, len(p_true))) < p_true
                            ll += np.where(ans[:, None, :], np.log(pair_tab[o])[None], np.log1p(-pair_tab[o])[None]).sum(axis=2)
                        correct[ti, o] = float((ll.argmax(axis=1) == ti).mean())
                out[(goal, sigma, fmt)] = correct.mean(axis=0)
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--reps", type=int, default=400)
    ap.add_argument("--out", default=str(figure_paths.figure_path("value_maps", "cx2_rank_power")))
    a = ap.parse_args(argv)
    rng = np.random.default_rng(0)
    results = {m: study(m, a.reps, rng) for m in MAPS}
    lines = ["Share of simulated participants named correctly by likelihood after 1..5 occasions (rank-4: 6 probes per occasion; pairs: 16 pairs per occasion). Chance: 1/3 (region 1/9, weights 1/3, conjunction 1/3).",
             "Occasion time tie: rank-4 takes as long as the pair block when a set takes 16/6 = 2.7 times a pair.", ""]
    for m in MAPS:
        for (goal, sigma, fmt), acc in sorted(results[m].items(), key=lambda kv: (kv[0][0], kv[0][1], kv[0][2])):
            lines.append(f"{m:6s} {goal:12s} noise {sigma}  {fmt:7s} " + "  ".join(f"{100 * v:3.0f}%" for v in acc))
        lines.append("")
    text = "\n".join(lines)
    Path(a.out + "_summary.txt").write_text(text + "\n")
    print(text)
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, axes = plt.subplots(3, 3, figsize=(12, 9), sharey=True)
    for i, m in enumerate(MAPS):
        for j, goal in enumerate(pool.GOALS):
            ax = axes[i, j]
            for sigma, alpha in zip(SIGMAS, (1.0, 0.45)):
                for fmt, colour, ls in (("rank-4", "#e63946", "-"), ("pairs", "#1f2933", "--")):
                    if (goal, sigma, fmt) in results[m]:
                        ax.plot(range(1, 6), 100 * results[m][(goal, sigma, fmt)], ls, color=colour, alpha=alpha, marker="o", markersize=3, label=f"{fmt}, noise {sigma}" if i == 0 and j == 0 else None)
            ax.set_title(f"{m}: {goal}", fontsize=9)
            ax.set_xticks(range(1, 6))
            if i == 2:
                ax.set_xlabel("occasions")
            if j == 0:
                ax.set_ylabel("named correctly (%)")
    axes[0, 0].legend(fontsize=7)
    fig.tight_layout()
    fig.savefig(a.out + ".png", dpi=120)
    print(a.out + ".png")


if __name__ == "__main__":
    main()
