"""How much a selection tells about a participant's value map, against the number of picks k (PI, 2026-12-08; no participants, nothing recorded in the results database).

    ./venv/bin/python scripts/pick_information.py [--sessions PCX_S1 PCX_S2 PCX_S3] [--n 9] [--m 9] [--ks 1 2 3 5 7 10 15 20 30] [--sims 2000] [--out figures/fine_grid/pick_information]

The model of a participant (the Phase 1b model): the value they perceive at a bush at x is the true map evaluated at x + delta (the map shifted by their misplacement `delta`, a vector in feature units) plus independent normal noise of size `eps` (points
per fruit), redrawn at every selection; they take the k bushes they perceive best. `delta` is where they think the peak is; `eps` is how reliably they pick by it (how sharp or vague their belief is: a participant who knows the map less well has a larger
`eps`). A third parameter, the width of the perceived peak, cannot be estimated from picks at all: widening or narrowing the perceived map changes no ordering of the bushes, so the top k are the same (tried first, and left out).

The estimator sees only which nodes were picked in one selection (not their order) and the lattice: it maximises over a grid of candidate (delta, eps) a pseudo-likelihood in which a node is picked when its perceived value plus normal noise of size eps
exceeds a common threshold c (every node, picked or not, contributes; c is the best of a grid for each candidate: the k-th best value is not known). It is a surrogate for the exact likelihood of a top-k choice, so the numbers are what this estimator achieves, not a bound.
(A first version treated the picks as k independent draws from a softmax; that is wrong for many picks out of 81 nodes, and its error rose again from k = 10: an artefact, not information lost.) True parameters are drawn from `DELTA_RADII` (a radius, a uniform direction) and
`EPS_TRUTH`. Per session, true noise and k: `rmse_delta` (the distance of the estimate of delta from the truth, feature units), the same per axis, `eps_acc` (the right noise level), `eps_near` (within one level) and `explained` (one minus the squared error over the error of
always guessing the prior's mean delta). The lattice is the n x m of the PCX session (a node on the peak, `fine_grid.grid_options`, limits relaxed where a lattice needs it). Outputs: `<out>.csv`, `<out>_summary.txt`, `<out>.png`.

Not modelled: the order of the picks, a participant whose precision differs by axis, the time each pick costs (the PI judges that from playing: the table gives the error per k, to set against it). `scripts/test_pick_information.py` tests it on a synthetic map.
"""

import argparse
import itertools
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import norm

import fine_lattice
import figure_paths

ROOT = Path(__file__).resolve().parent.parent
THRESHOLDS = np.arange(-0.5, 6.51, 0.25)    # the estimator's grid of thresholds c (points per fruit)
KS = (1, 2, 3, 5, 7, 10, 15, 20, 30)
DELTA_RADII = (0.05, 0.10, 0.15, 0.20, 0.25)
EPS_TRUTH = (0.25, 0.5, 1.0, 2.0)               # the true noise levels (points per fruit) and the estimator's candidates
CANDIDATE_STEP = 0.03
CANDIDATE_RANGE = 0.30


def perceived(value_fn, cells, delta):
    """The values a participant with misplacement `delta` (shape (n, 2)) perceives at `cells` (nodes x 2), without noise: shape (n, nodes)."""
    delta = np.asarray(delta, float)
    pts = cells[None, :, :] + delta.reshape(-1, 1, 2)
    return np.asarray(value_fn(pts.reshape(-1, 2)), float).reshape(len(pts), len(cells))


def candidates(step=CANDIDATE_STEP, extent=CANDIDATE_RANGE, levels=EPS_TRUTH):
    """The grid of candidate parameters: (delta x, delta y) on a square grid and every noise level; arrays (n, 2) and (n,)."""
    axis = np.arange(-extent, extent + 1e-9, step)
    d = np.array([(x, y) for x in axis for y in axis])
    return np.repeat(d, len(levels), axis=0), np.tile(np.asarray(levels, float), len(d))


def likelihood_tables(value_fn, cells, delta, eps):
    """For every candidate (delta, eps) and threshold c the log probabilities that a node is picked (the perceived value plus noise exceeds c) and that it is not: two arrays (candidates * thresholds, nodes)."""
    u = perceived(value_fn, cells, delta)
    z = (u[:, None, :] - THRESHOLDS[None, :, None]) / np.asarray(eps, float)[:, None, None]
    return norm.logcdf(z).reshape(-1, u.shape[1]), norm.logcdf(-z).reshape(-1, u.shape[1])


def estimate(tables, masks, chunk=100):
    """The index of the candidate maximising the pseudo-likelihood (over the best threshold) of each simulated selection: `masks` (selections, nodes) 1 for a picked node."""
    picked, unpicked = tables
    n_thr = len(THRESHOLDS)
    base, diff = unpicked.sum(axis=1), picked - unpicked
    best = np.empty(len(masks), dtype=int)
    for a in range(0, len(masks), chunk):
        ll = base[:, None] + diff @ masks[a:a + chunk].T.astype(float)
        best[a:a + chunk] = ll.reshape(-1, n_thr, ll.shape[1]).max(axis=1).argmax(axis=0)
    return best


def simulate_picks(value_fn, cells, delta, eps, k_max, rng):
    """The picks (selections, k_max) of participants with misplacement `delta` and noise `eps` (one per selection), best perceived first (the first k of them are the picks of a smaller k: the nested design makes the curves smooth)."""
    u = perceived(value_fn, cells, delta) + rng.normal(0.0, 1.0, (len(delta), len(cells))) * np.asarray(eps, float)[:, None]
    return np.argsort(-u, axis=1)[:, :k_max]


def draw_truth(n, rng):
    """True parameters: misplacements with a radius from `DELTA_RADII` and a uniform direction, noise levels from `EPS_TRUTH`; (delta (n, 2), eps (n,), level index (n,))."""
    radius = rng.choice(DELTA_RADII, n)
    angle = rng.uniform(0, 2 * np.pi, n)
    index = rng.integers(0, len(EPS_TRUTH), n)
    return np.stack([radius * np.cos(angle), radius * np.sin(angle)], axis=1), np.asarray(EPS_TRUTH)[index], index


def run_session(value_fn, cells, ks, sims, seed=0):
    """One row per true noise level and k for one lattice: the estimator's accuracy (see the module docstring), the standard error of the mean squared error (`sq_se`) and, against the previous k of the list, the share of the squared error removed
    per added pick (`gain_per_pick`) with its standard error from the paired difference of the same simulated participants (`gain_se`: the picks of a smaller k are the first of a larger one)."""
    rng = np.random.default_rng(seed)
    delta, eps, level = draw_truth(sims, rng)
    cand_delta, cand_eps = candidates()
    tables = likelihood_tables(value_fn, cells, cand_delta, cand_eps)
    picks = simulate_picks(value_fn, cells, delta, eps, max(ks), rng)
    rows, previous = [], {}
    for k in sorted(ks):
        masks = np.zeros((sims, len(cells)))
        np.put_along_axis(masks, picks[:, :k], 1.0, axis=1)
        best = estimate(tables, masks)
        err = cand_delta[best] - delta
        hat = np.searchsorted(EPS_TRUTH, cand_eps[best])
        sq_all = np.sum(err ** 2, axis=1)
        for lv, e in enumerate(EPS_TRUTH):
            sel = level == lv
            sq = sq_all[sel]
            prior_error = float(np.mean(np.sum((delta[sel] - delta[sel].mean(axis=0)) ** 2, axis=1)))
            row = {"k": k, "eps": e, "rmse_delta": float(np.sqrt(sq.mean())), "rmse_shape": float(np.sqrt(np.mean(err[sel, 0] ** 2))), "rmse_colour": float(np.sqrt(np.mean(err[sel, 1] ** 2))),
                   "eps_acc": float(np.mean(hat[sel] == lv)), "eps_near": float(np.mean(np.abs(hat[sel] - lv) <= 1)), "explained": 1.0 - float(sq.mean()) / prior_error, "n_sims": int(sel.sum()),
                   "sq_se": float(sq.std(ddof=1) / np.sqrt(sel.sum())), "gain_per_pick": float("nan"), "gain_se": float("nan")}
            if lv in previous:
                (pk, psq) = previous[lv]
                diff = psq - sq
                row["gain_per_pick"] = float(diff.mean() / psq.mean() / (k - pk))
                row["gain_se"] = float(diff.std(ddof=1) / np.sqrt(sel.sum()) / psq.mean() / (k - pk))
            previous[lv] = (k, sq)
            rows.append(row)
    return rows


def lattice_for(world, n, m):
    """The cells of the n x m lattice of `world` (a node on the peak), the first of `fine_lattice.LIMITS` that allows one; None where none does."""
    chosen = fine_lattice.choose_lattice(world, n, m)
    return None if chosen is None else chosen[3]


def sweep(sessions, n, m, ks, sims):
    import dense_grid as d
    rows = []
    for name in sessions:
        world, _ = d.load_world(name)
        cells = lattice_for(world, n, m)
        if cells is None:
            print(f"{name}: no {n}x{m} lattice has a node on the peak", file=sys.stderr)
            continue
        for r in run_session(world.value, cells, ks, sims):
            rows.append({"session": name, "n": n, "m": m, **r})
    return pd.DataFrame(rows)


def summary(table):
    out = ["Information a selection gives about a participant's map (misplacement delta, noise eps) against the picks k: an estimator that sees the picks of one selection.",
           "rmse_delta: error of the estimated misplacement (feature units; guessing the mean gives about 0.14). explained: share of the prior variance of delta removed. eps_acc: the noise level right (chance 0.25); eps_near: within one level."]
    for (session, eps), g in table.groupby(["session", "eps"]):
        out += ["", f"=== {session} {int(g['n'].iloc[0])}x{int(g['m'].iloc[0])}, true noise {eps} points"]
        for r in g.itertuples():
            out.append(f"  k={r.k:>2}  rmse_delta {r.rmse_delta:.3f} (shape {r.rmse_shape:.3f}, colour {r.rmse_colour:.3f})  explained {r.explained:.2f}  eps_acc {r.eps_acc:.2f} eps_near {r.eps_near:.2f}  gain/pick {'' if np.isnan(r.gain_per_pick) else f'{r.gain_per_pick:+.1%} (se {r.gain_se:.1%})'}")
    return "\n".join(out)


def figure(table, eps_shown=(0.5, 1.0, 2.0)):
    """Per session: the error of the estimated misplacement with its standard error, the share of the squared error each added pick removes (with its paired standard error), and the noise level read right (solid) or next to right (dashed)."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    import plots
    cfg = plots._style("paper")
    sessions = sorted(table["session"].unique())
    fig, axes = plt.subplots(3, len(sessions), figsize=(cfg["width"], cfg["panel_height"] * 2.6), sharex=True, squeeze=False, layout="constrained")
    for c, name in enumerate(sessions):
        for i, eps in enumerate(eps_shown):
            g = table[(table["session"] == name) & (table["eps"] == eps)]
            colour = plots.SERIES[i]
            se = g["sq_se"] / (2 * g["rmse_delta"])
            axes[0, c].errorbar(g["k"], g["rmse_delta"], yerr=se, marker="o", ms=3, lw=1, color=colour, label=f"true noise {eps}")
            axes[1, c].errorbar(g["k"], 100 * g["gain_per_pick"], yerr=100 * g["gain_se"], marker="o", ms=3, lw=1, color=colour)
            axes[2, c].plot(g["k"], g["eps_acc"], marker="o", ms=3, color=colour)
            axes[2, c].plot(g["k"], g["eps_near"], marker="o", ms=2, color=colour, ls=plots.STYLES[1], alpha=0.6)
        axes[1, c].axhline(0, color="#999999", lw=0.8)
        axes[0, c].set_title(name)
        axes[2, c].set_xlabel("picks k")
        for ax in axes[:, c]:
            plots.sns.despine(ax=ax)
    axes[0, 0].set_ylabel("error of the estimated\nmisplacement (feature units)")
    axes[1, 0].set_ylabel("squared error removed\nby one more pick (%)")
    axes[2, 0].set_ylabel("noise level right (solid)\nor next to right (dashed)")
    axes[0, 0].legend(frameon=False, fontsize=6)
    return fig


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--sessions", nargs="+", default=["PCX_S1", "PCX_S2", "PCX_S3"])
    ap.add_argument("--n", type=int, default=9, help="nodes along shape")
    ap.add_argument("--m", type=int, default=9, help="nodes along colour")
    ap.add_argument("--ks", nargs="+", type=int, default=list(KS))
    ap.add_argument("--sims", type=int, default=2000, help="simulated selections per session, noise and k")
    ap.add_argument("--out", default=None, help="path without extension (default figures/fine_grid/pick_information)")
    args = ap.parse_args(argv)
    table = sweep(args.sessions, args.n, args.m, tuple(args.ks), args.sims)
    out = Path(args.out) if args.out else figure_paths.figure_path("fine_grid", "pick_information")
    out.parent.mkdir(parents=True, exist_ok=True)
    table.to_csv(f"{out}.csv", index=False)
    text = summary(table)
    Path(f"{out}_summary.txt").write_text(text + "\n")
    figure(table).savefig(f"{out}.png", dpi=200, bbox_inches="tight")
    print(text)
    print(f"\nwrote {out}.csv, _summary.txt, .png")


if __name__ == "__main__":
    main()
