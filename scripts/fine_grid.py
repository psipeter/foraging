"""Phase 1 of the fine full-space selection grid (PI, 2026-12-08; no participants, nothing recorded in the results database): which n x m lattices over the whole feature space suit each session's map.

    ./venv/bin/python scripts/fine_grid.py sweep [--sessions PCX_S1 ...] [--ns 8 9 10 11 12 13 14 15] [--ks 5 10 15 20] [--draws 3000] [--out figures/fine_grid/pilots]

The design under test: one fixed lattice of n bushes along shape and m along colour covering the whole feature square (the same at every selection: no zoom, no peak walk; the orientation flips stay), the participant picks the best k.
Per session the lattice (`fine_lattice.py`) may be shifted and stretched slightly (at most `STRETCH` of the step, covering at least `COVER` of the feature range) so that one node is exactly the map's peak on both axes (the best bush is then in the grid and its
value is the map's maximum). The spacing is matched to the map's stretch: the colour step over the shape step is the map's own ratio (`grid_schedule`: the stretch of the Gaussian to the power 0.77, held to 0.7 to 1.4), so every axis has
about as many nodes per bump width; over the whole square this makes n and m differ (ratio 1.4 with m = 8 gives n = 11).

For every n and m in `--ns` and every lattice the shift and stretch allow (`grid_options`) it records: the steps and the stretch used, the mismatch of the lattice's step ratio with the map's (the natural log of their quotient), the nodes
inside the half-peak contour, and for each pick count k the gap between the k-th and (k+1)-th best values (a small one is a near tie at the cutoff, as in PCX S1 whose fifth and sixth differ by 0.02; reported, not required: the score is the
summed value, which a tie does not change) and the best one-feature rule's share of the way from random to perfect picks (the eight rules take the k nodes highest on an axis or a diagonal, ties broken at random: a lattice where a rule gets
most of the range cannot tell a rule from knowing the map). `shortlist` keeps the lattices whose step ratio matches the map's (within `RATIO_TOL`) and where no rule gets more than `RULE_MAX` of the range. On the shortlist, simulated fixed-skill
pickers (`grid_sensitivity.simulate`: the map known with a random offset of size sigma) give (`skill_resolution`) the expected share at several sigmas, the d' of one selection for sigma 0.2 -> 0.1 and the least change of sigma that a participant's
mean over two selections can show against two others at 80% power (a smaller number is a finer instrument; a four-point slope per participant has 2 degrees of freedom and needs t above 4.3, so it is not used), beside the same numbers for the
constant-spacing 5x5 plan (`grid_schedule.plan_session(mode="constant")`, 5 picks). Outputs: `<out>_lattices.csv` (every lattice), `<out>_sim.csv` (the shortlist), `<out>_summary.txt`, `<out>_provenance.json`.

Not modelled: legibility of dense bushes on the stage (Phase 2), the time it takes to click k bushes, memory of the earlier selections of an identical grid, a picker whose precision differs by axis. `scripts/test_fine_grid.py` tests the
computations on a synthetic map.
"""

import argparse
import itertools
import json
import subprocess
import sys
from pathlib import Path

import numpy as np
import pandas as pd

import grid_sensitivity as gsn
from fine_lattice import COVER, MARGIN, STRETCH, axis_options, feature_range, grid_options, lattice_cells        # (the lattice itself is production code: fine_lattice.py)
import figure_paths

ROOT = Path(__file__).resolve().parent.parent
REGION = 0.5                        # the high-value region: value at least this share of the peak
RATIO_TOL = 0.15                    # the shortlist's most mismatch of the lattice's step ratio with the map's (natural log of the quotient)
RULE_MAX = 0.85                     # the most a one-feature rule may get of the range from random to perfect picks
KS = (5, 10, 15, 20)
SIGMAS = (0.30, 0.20, 0.15, 0.10, 0.05)
R_LEVELS = (0.05, 0.10, 0.15, 0.20, 0.30)      # Phase 1b: the size of a participant's persistent misplacement of the map, in feature units
EPS_LEVELS = (0.5, 1.0)                        # Phase 1b: the independent noise on each bush's perceived value at every selection, in points per fruit
DIRECTIONS = 60                                # Phase 1b: misplacement directions (evenly spaced), each a simulated participant
NOISE_DRAWS = 200                              # Phase 1b: selections of one participant (the value noise redrawn, the misplacement kept)
SCREEN = (1100.0, 600.0)                       # Phase 1b: the pixels the lattice may use on a 1280 x 720 stage (an assumption; the layout is Phase 2)
RULES = ((1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (1, -1), (-1, 1), (-1, -1))       # the directions of the one-feature rules (shape, colour)
RULE_DRAWS = 200


def gap(values, k):
    """The k-th best value minus the (k+1)-th."""
    v = np.sort(np.asarray(values, float))[::-1]
    return float(v[k - 1] - v[k])


def rule_shares(values, cells, k, seed=0):
    """{direction: share of the way from random picks (the mean times k) to the best k} of each one-feature rule: the k nodes highest along the direction (the axes taken as shares of the lattice's extent), ties broken at random,
    the mean over `RULE_DRAWS` draws."""
    values = np.asarray(values, float)
    best, random = np.sort(values)[-k:].sum(), k * values.mean()
    unit = (cells - cells.min(axis=0)) / np.ptp(cells, axis=0)
    rng = np.random.default_rng(seed)
    out = {}
    for direction in RULES:
        score = unit @ np.asarray(direction, float)
        sums = np.empty(RULE_DRAWS)
        for t in range(RULE_DRAWS):
            order = np.lexsort((rng.random(len(score)), -score))
            sums[t] = values[order[:k]].sum()
        out[direction] = float((sums.mean() - random) / (best - random))
    return out


def lattice_row(world, ratio, n, m, so, co, cells, ks=KS):
    """One row of the lattice table for a lattice: its geometry, the nodes inside the half-peak contour and, for every k, the gap at the cutoff and the best one-feature rule's share."""
    values = np.asarray(world.value(cells), float)
    row = {"n": n, "m": m, "nodes": n * m, "step_shape": so["step"], "step_colour": co["step"], "stretch_shape": so["stretch"], "stretch_colour": co["stretch"], "index_shape": so["index"], "index_colour": co["index"],
           "ratio_map": ratio, "ratio_grid": co["step"] / so["step"], "mismatch": float(np.log((co["step"] / so["step"]) / ratio)), "inside": int((values >= REGION * world.vmax).sum()),
           "inside_share": float((values >= REGION * world.vmax).mean()), "mean": float(values.mean()), "peak_value": float(values.max())}
    for k in ks:
        shares = rule_shares(values, cells, k)
        best = max(shares, key=shares.get)
        row.update({f"gap_k{k}": gap(values, k) / world.vmax, f"rule_max_k{k}": shares[best], f"rule_best_k{k}": f"{best[0]:+d}{best[1]:+d}", f"headroom_k{k}": float((np.sort(values)[-k:].mean() - values.mean()) / world.vmax)})
    return row


def closest(rows):
    """Of a (n, m)'s lattices the one whose step ratio is closest to the map's, then with the least stretch."""
    return min(rows, key=lambda r: (abs(r["mismatch"]), abs(r["stretch_shape"]) + abs(r["stretch_colour"])))


def shortlist(table, ks=KS):
    """The lattices of the table (one per n and m, the closest to the map's ratio) whose mismatch is within `RATIO_TOL`, with, per k, `ok_k`: no near tie at the cutoff and no rule above `RULE_MAX`."""
    best = pd.DataFrame([closest(g.to_dict("records")) for _, g in table.groupby(["session", "n", "m"])])
    best = best[best["mismatch"].abs() <= RATIO_TOL].copy()
    for k in ks:
        best[f"ok_k{k}"] = best[f"rule_max_k{k}"] <= RULE_MAX                       # a near tie at the cutoff (`gap_k`) is reported, not required
    return best.sort_values(["session", "nodes", "n"]).reset_index(drop=True)


def skill_resolution(world, cells, k, draws=3000, seed=0):
    """What one selection on a fixed lattice says about a participant's skill (the map known with a random offset of size sigma): {share: {sigma: (mean share, sd of the share)} over `SIGMAS` and 0.2, 0.1; d_prime: of sigma 0.2 -> 0.1 (the
    gain in the summed value over the pooled standard deviation); slope: of the expected share against sigma between 0.2 and 0.1; min_dsigma: the least change of sigma a participant's mean over two selections can show against their mean
    over two others at 80% power (2.8 standard errors of the difference, which for means of two is one selection's standard deviation, over that slope)}. A smaller min_dsigma is a finer instrument."""
    delta, noise = gsn.draws(draws, seed, len(cells))
    share, total = {}, {}
    for sigma in sorted(set(SIGMAS) | {0.2, 0.1}):
        sums, fracs, _, _ = gsn.simulate(world.value, cells, sigma, "L", delta, noise, picks=k)
        share[sigma], total[sigma] = (float(fracs.mean()), float(fracs.std())), (float(sums.mean()), float(sums.std()))
    d_prime = (total[0.1][0] - total[0.2][0]) / np.sqrt((total[0.1][1] ** 2 + total[0.2][1] ** 2) / 2)
    slope = (share[0.1][0] - share[0.2][0]) / 0.1
    return {"share": share, "d_prime": float(d_prime), "slope": float(slope), "min_dsigma": float(2.8 * share[0.15][1] / abs(slope))}


def pitch_px(n, m, screen=SCREEN):
    """The largest square cell, in pixels, a lattice of n by m nodes can have in `screen` (width, height) with either axis horizontal: a proxy of how easy the bushes are to tell apart and to click."""
    return float(max(min(screen[0] / n, screen[1] / m), min(screen[0] / m, screen[1] / n)))


def bias_picks(value_fn, cells, ks, r, eps, directions=DIRECTIONS, draws=NOISE_DRAWS, seed=0):
    """Pickers whose map is persistently misplaced by `r` in feature units (a fixed direction per participant, `directions` of them evenly spaced) and whose perceived value of each bush has independent normal noise of size `eps`
    redrawn at every selection (`draws` of them per participant). Each takes the k bushes it perceives best. Returns {k: {"error": the distance (directions x draws) between the centre of the picks and the centre of the true best k,
    "frac": the share of the way from random to perfect picks, "recovered": the share of the misplacement the centre of the picks shows, 1 when it moves by exactly the misplacement the other way (the picker perceives the map at x + delta, so it takes the nodes at peak - delta)}}."""
    rng = np.random.default_rng(seed)
    theta = np.linspace(0.0, 2 * np.pi, directions, endpoint=False)
    deltas = r * np.stack([np.cos(theta), np.sin(theta)], axis=1)
    true = np.asarray(value_fn(cells), float)
    base = np.stack([np.asarray(value_fn(cells + d), float) for d in deltas])                        # directions x nodes
    perceived = base[:, None, :] + rng.normal(0.0, eps, (directions, draws, len(cells))) if eps > 0 else np.repeat(base[:, None, :], draws, axis=1)
    order = np.argsort(-perceived, axis=2)
    out = {}
    for k in ks:
        truth = np.argsort(-true)[:k]
        picked = order[:, :, :k]
        centre = cells[picked].mean(axis=2)                                                          # directions x draws x 2
        vector = centre - cells[truth].mean(axis=0)
        sums = true[picked].sum(axis=2)
        best, random = true[truth].sum(), k * true.mean()
        along = (vector * (deltas / max(r, 1e-12))[:, None, :]).sum(axis=2)
        out[k] = {"error": np.linalg.norm(vector, axis=2), "frac": (sums - random) / (best - random), "recovered": float(-along.mean() / r) if r > 0 else float("nan")}
    return out


def within_sd(x):
    """The standard deviation over the draws of each participant (axis 1), pooled over the participants."""
    return float(np.sqrt(np.mean(np.var(x, axis=1))))


def bias_resolution(value_fn, cells, ks, eps, seed=0):
    """What a selection on a fixed lattice says about a persistent misplacement `r` of the map: per k the mean centre error and the mean share at each `R_LEVELS`, their within-participant standard deviations, and for the centre error and for the share
    the least change of r between one selection and another (the same participant, the misplacement shrinking from 0.2 to 0.1: 2.8 standard errors of the difference of two single selections over the slope between 0.2 and 0.1) at 80% power,
    `min_dr_centre` and `min_dr_share`; with `recovered`, the share of the misplacement the centre shows at r = 0.1. {k: dict}."""
    runs = {r: bias_picks(value_fn, cells, ks, r, eps, seed=seed) for r in R_LEVELS}
    out = {}
    for k in ks:
        row = {}
        for name, key in (("centre", "error"), ("share", "frac")):
            mean = {r: float(runs[r][k][key].mean()) for r in R_LEVELS}
            sd = {r: within_sd(runs[r][k][key]) for r in R_LEVELS}
            slope = (mean[0.20] - mean[0.10]) / 0.10
            pooled = np.sqrt((sd[0.20] ** 2 + sd[0.10] ** 2) / 2)
            row[f"min_dr_{name}"] = float(2.8 * np.sqrt(2) * pooled / abs(slope)) if abs(slope) > 1e-9 else float("inf")
            row[f"mean_{name}"] = mean
            row[f"sd_{name}"] = sd
        row["recovered"] = runs[0.10][k]["recovered"]
        out[k] = row
    return out


def sweep_lattices(sessions, ns, ks=KS):
    """The lattice table (every lattice every n x m allows, every session) from the real maps."""
    import dense_grid as d
    import grid_schedule as gs
    rows = []
    for name in sessions:
        world, ratio = d.load_world(name)
        ratio = float(np.clip(ratio, *gs.RATIO_RANGE))
        for n, m in itertools.product(ns, ns):
            for so, co, cells in grid_options(world, n, m):
                rows.append({"session": name, **lattice_row(world, ratio, n, m, so, co, cells, ks)})
    return pd.DataFrame(rows)


def sim_row(name, n, m, k, baseline, r):
    return {"session": name, "n": n, "m": m, "nodes": n * m, "k": k, "baseline": baseline, "d_prime_02_01": r["d_prime"], "slope_share_per_sigma": r["slope"], "min_dsigma": r["min_dsigma"],
            **{f"share_{sg:.2f}": r["share"][sg][0] for sg in SIGMAS}, "sd_share_0.15": r["share"][0.15][1]}


def sweep_simulations(short, ks, draws):
    """Simulated pickers on the shortlist: per session, n, m and k what a selection says about skill (`skill_resolution`), beside the 5x5 constant-spacing plan's first grid with 5 picks (n = m = 5)."""
    import dense_grid as d
    import grid_schedule as gs
    rows = []
    for name, g in short.groupby("session"):
        world, _ = d.load_world(name)
        plan = gs.plan_session(name, 4, mode="constant")
        rows.append(sim_row(name, 5, 5, 5, True, skill_resolution(world, np.asarray(plan[0]["cells"], float), 5, draws)))
        for r in g.itertuples():
            so = {"index": r.index_shape, "step": r.step_shape, "low": world.peak[0] - r.index_shape * r.step_shape, "stretch": r.stretch_shape}
            co = {"index": r.index_colour, "step": r.step_colour, "low": world.peak[1] - r.index_colour * r.step_colour, "stretch": r.stretch_colour}
            cells = lattice_cells(so, co, r.n, r.m)
            for k in ks:
                rows.append(sim_row(name, r.n, r.m, k, False, skill_resolution(world, cells, k, draws)))
    return pd.DataFrame(rows)


def sweep_bias(sessions, ns, ks=KS, epss=EPS_LEVELS):
    """Phase 1b table for the real maps: one row per session, lattice (the closest to the map's ratio for each n and m, within `RATIO_TOL`), k and noise `eps`: the lattice's nodes, steps and `pitch_px`, `min_dr_centre`, `min_dr_share` and
    `recovered` (`bias_resolution`), beside the 5x5 constant-spacing plan's first grid with 5 picks (`baseline` True, n = m = 5)."""
    import dense_grid as d
    import grid_schedule as gs
    table = sweep_lattices(sessions, ns, ks)
    best = pd.DataFrame([closest(g.to_dict("records")) for _, g in table.groupby(["session", "n", "m"])])
    best = best[best["mismatch"].abs() <= RATIO_TOL]
    rows = []
    for name, g in best.groupby("session"):
        world, _ = d.load_world(name)
        base = np.asarray(gs.plan_session(name, 4, mode="constant")[0]["cells"], float)
        jobs = [(5, 5, base, True, None)]
        for r in g.itertuples():
            so = {"index": r.index_shape, "step": r.step_shape, "low": world.peak[0] - r.index_shape * r.step_shape, "stretch": r.stretch_shape}
            co = {"index": r.index_colour, "step": r.step_colour, "low": world.peak[1] - r.index_colour * r.step_colour, "stretch": r.stretch_colour}
            jobs.append((r.n, r.m, lattice_cells(so, co, r.n, r.m), False, r))
        for n, m, cells, baseline, r in jobs:
            for eps in epss:
                res = bias_resolution(world.value, cells, ks if not baseline else (5,), eps)
                for k, v in res.items():
                    rows.append({"session": name, "n": n, "m": m, "nodes": n * m, "pitch_px": pitch_px(n, m), "baseline": baseline, "k": k, "eps": eps, "step_shape": None if baseline else r.step_shape, "step_colour": None if baseline else r.step_colour,
                                 "min_dr_centre": v["min_dr_centre"], "min_dr_share": v["min_dr_share"], "recovered": v["recovered"], "sd_centre_0.10": v["sd_centre"][0.10], "sd_share_0.10": v["sd_share"][0.10]})
    return pd.DataFrame(rows)


def bias_summary(table, k=10, eps=1.0):
    """Text: per session the baseline and, by node count, the lattices' `min_dr_share` and `min_dr_centre` at k picks and noise eps with the cell pitch."""
    out = [f"Persistent misplacement of the map by r (feature units, a fixed direction per participant) and value noise {eps} (points per fruit) redrawn at every selection; k = {k} picks. min_dr: the least change of r between two single selections of one participant",
           "(0.2 -> 0.1) detectable at 80% power, from the share of the way from random to perfect picks (share) or from the distance of the picks' centre from the true best k's (centre); smaller is finer. pitch: the largest square cell (px) in 1100 x 600; recovered:",
           "the part of the misplacement the centre of the picks shows."]
    for name, g in table[(table["k"] == k) & (table["eps"] == eps)].groupby("session"):
        base = table[(table["session"] == name) & table["baseline"] & (table["eps"] == eps)].iloc[0]
        out += ["", f"=== {name}: 5x5 constant plan, 5 picks: min_dr share {base['min_dr_share']:.3f} centre {base['min_dr_centre']:.3f} pitch {base['pitch_px']:.0f} px recovered {base['recovered']:.2f}"]
        for r in g[~g["baseline"]].sort_values(["nodes", "n"]).itertuples():
            out.append(f"  {r.n:>2}x{r.m:<2} nodes {r.nodes:>3} pitch {r.pitch_px:>3.0f} px  steps {r.step_shape:.3f}/{r.step_colour:.3f}  min_dr share {r.min_dr_share:.3f} centre {r.min_dr_centre:.3f}  recovered {r.recovered:.2f}")
    return "\n".join(out)


def bias_figure(table, k=10, eps=1.0, skip=("PCX_S1",)):
    """The trade-off: x the cell pitch in pixels (display discriminability: to the left the bushes are smaller), y the least detectable change of the misplacement from the share of the range (circles) and from the centre of the picks (squares),
    a panel per session (not `skip`: PCX S1's corner peak fails every lattice and would set the scale), each lattice a point, the 5x5 constant plan with 5 picks a star."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    import plots
    cfg = plots._style("paper")
    names = [n for n in sorted(table["session"].unique()) if n not in skip]
    fig, axes = plt.subplots(1, len(names), figsize=(cfg["width"], cfg["panel_height"] * 1.05), sharey=True, squeeze=False, layout="constrained")
    for ax, name in zip(axes[0], names):
        f = table[(table["session"] == name) & (table["k"] == k) & (table["eps"] == eps) & ~table["baseline"]]
        b = table[(table["session"] == name) & table["baseline"] & (table["eps"] == eps)]
        ax.scatter(f["pitch_px"], f["min_dr_share"], s=f["nodes"] / 6, color=plots.SERIES[0], alpha=0.8, label=f"lattices, share of the range ({k} picks)")
        ax.scatter(f["pitch_px"], f["min_dr_centre"], s=f["nodes"] / 6, marker="s", color=plots.SERIES[1], alpha=0.8, label=f"lattices, centre of the picks ({k} picks)")
        ax.scatter(b["pitch_px"], b["min_dr_share"], marker="*", s=90, color=plots.SERIES[0], edgecolor="black", linewidth=0.5, label="5x5 plan, share (5 picks)")
        ax.scatter(b["pitch_px"], b["min_dr_centre"], marker="*", s=90, color=plots.SERIES[1], edgecolor="black", linewidth=0.5, label="5x5 plan, centre (5 picks)")
        ax.set_title(f"{name}, noise {eps} points")
        ax.set_xlabel("cell pitch (px; marker size = nodes)")
        plots.sns.despine(ax=ax)
    axes[0, 0].set_ylabel("least detectable change of the misplacement\n(feature units, 80% power)")
    axes[0, 0].legend(frameon=False, fontsize=6)
    return fig


def summary(short, sim, ks=KS):
    """The text of the summary: per session the shortlist with its checks and the simulated numbers beside the 5x5 baseline."""
    out = [f"Lattices over the whole feature square, spacing matched to the map's stretch (|ln(step ratio / map ratio)| <= {RATIO_TOL}), shift and stretch (<= {STRETCH:.0%}) so a node is the peak.",
           f"ok_k: no one-feature rule gets more than {RULE_MAX:.0%} of the way from random to perfect picks. gap: the k-th best minus the (k+1)-th, as a share of the peak (reported, not required). share_s: expected share of that range at skill sigma = s.",
           "d': one selection's separation of sigma 0.2 from 0.1. dsig: the least change of sigma a participant's mean over two selections can show against two others at 80% power (smaller is finer)."]
    for name, g in short.groupby("session"):
        out.append("")
        out.append(f"=== {name}: map ratio {g['ratio_map'].iloc[0]:.2f}")
        b = sim[(sim["session"] == name) & sim["baseline"]].iloc[0]
        out.append(f"  baseline 5x5 constant plan, 5 picks: share(0.20) {b['share_0.20']:.2f} share(0.10) {b['share_0.10']:.2f}  d' {b['d_prime_02_01']:.2f}  dsig {b['min_dsigma']:.3f}")
        for r in g.itertuples():
            ok = " ".join(f"k{k}{'+' if getattr(r, f'ok_k{k}') else '-'}" for k in ks)
            out.append(f"  {r.n:>2}x{r.m:<2} nodes {r.nodes:>3} mismatch {r.mismatch:+.2f} stretch {r.stretch_shape:+.2f}/{r.stretch_colour:+.2f} inside {r.inside:>2} ({r.inside_share:.0%})  {ok}")
            for k in ks:
                t = sim[(sim["session"] == name) & (sim["n"] == r.n) & (sim["m"] == r.m) & (sim["k"] == k) & ~sim["baseline"]]
                if len(t):
                    t = t.iloc[0]
                    out.append(f"        k={k:<2} gap {getattr(r, f'gap_k{k}'):.3f} rule {getattr(r, f'rule_max_k{k}'):+.2f} ({getattr(r, f'rule_best_k{k}')})  share(0.20) {t['share_0.20']:.2f} share(0.10) {t['share_0.10']:.2f}  d' {t['d_prime_02_01']:.2f}  dsig {t['min_dsigma']:.3f}")
    return "\n".join(out)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("command", choices=["sweep", "bias"])
    ap.add_argument("--sessions", nargs="+", default=["PCX_S1", "PCX_S2", "PCX_S3", "PSC_S1", "PSC_S2", "PSC_S3", "PSP_S1", "PSP_S2", "PSP_S3"], help="base sessions (an _M copy is the exact transpose)")
    ap.add_argument("--ns", nargs="+", type=int, default=list(range(8, 16)), help="the nodes per axis to try (n along shape, m along colour, each from this list)")
    ap.add_argument("--ks", nargs="+", type=int, default=list(KS), help="the picks per selection to evaluate")
    ap.add_argument("--draws", type=int, default=3000, help="simulated pickers per lattice and sigma")
    ap.add_argument("--out", default=None, help="path without extension (default figures/fine_grid/pilots; bias: figures/fine_grid/bias)")
    args = ap.parse_args(argv)
    if args.command == "bias":
        table = sweep_bias(args.sessions, args.ns, tuple(args.ks))
        out = Path(args.out) if args.out else figure_paths.figure_path("fine_grid", "bias")
        out.parent.mkdir(parents=True, exist_ok=True)
        table.to_csv(f"{out}.csv", index=False)
        text = "\n\n".join(bias_summary(table, k, e) for k in (10,) for e in EPS_LEVELS)
        Path(f"{out}_summary.txt").write_text(text + "\n")
        fig = bias_figure(table)
        fig.savefig(f"{out}.png", dpi=200, bbox_inches="tight")
        print(text)
        print(f"\nwrote {out}.csv, _summary.txt, .png")
        return
    table = sweep_lattices(args.sessions, args.ns, tuple(args.ks))
    short = shortlist(table, tuple(args.ks))
    sim = sweep_simulations(short, tuple(args.ks), args.draws)
    out = Path(args.out) if args.out else figure_paths.figure_path("fine_grid", "pilots")
    out.parent.mkdir(parents=True, exist_ok=True)
    table.to_csv(f"{out}_lattices.csv", index=False)
    sim.to_csv(f"{out}_sim.csv", index=False)
    text = summary(short, sim, tuple(args.ks))
    Path(f"{out}_summary.txt").write_text(text + "\n")
    git = lambda *a: subprocess.run(["git", "-C", str(ROOT), *a], capture_output=True, text=True).stdout.strip()
    prov = {"command": "fine_grid.py " + " ".join(argv if argv is not None else sys.argv[1:]), "commit": git("rev-parse", "--short", "HEAD"), "dirty": bool(git("status", "--porcelain", "--untracked-files=no")),
            "sessions": args.sessions, "ns": args.ns, "ks": args.ks, "draws": args.draws, "constants": {"STRETCH": STRETCH, "COVER": COVER, "RATIO_TOL": RATIO_TOL, "RULE_MAX": RULE_MAX, "SIGMAS": list(SIGMAS)}}
    Path(f"{out}_provenance.json").write_text(json.dumps(prov, indent=2) + "\n")
    print(text)
    print(f"\nwrote {out}_lattices.csv, _sim.csv, _summary.txt, _provenance.json")


if __name__ == "__main__":
    main()
