"""A 3 x 3 grid of CX2 maps, each column one base map and each row a level, made by turning one dial (PI, 2026-12-14): the amplitude of the diagonal ridge of `cx2_additive_diagonal`.

    ./venv/bin/python scripts/cx2_dial_grid.py [--n 60000] [--seed 0] [--workers 14] [--out figures/value_maps/cx2_dial_grid]

A base map is the draw of `cx2_additive_diagonal.draw` (two 1-D bumps and a diagonal ridge). For each base the ridge amplitude is solved, on a grid of 0 to 4 up to the first decline of the conjunction share (the additive-score checks below stop it from going into the range where the additive map starts to follow the ridge), for the
conjunction share of each level: easy 0.10, medium 0.40, hard 0.60. A base is kept when all three maps meet both sets of metrics:
    structural:   the ANOVA conjunction share and the log-interaction rise from easy to medium to hard; the additive correlation with the truth falls
    proxy:        the additive learner's top-8 score (`cx2_middle_candidates.measure`): easy at least 0.85, medium 0.30 to 0.55, hard at most 0.30, falling from level to level; the value at the additive best bush falls
    consistency:  one peak, at least 0.12 from the edge; the peak of medium and hard within 0.15 of each other (the dial must not move the peak); no competing region (the best value farther than 0.25 from the peak is at most 0.8 of the peak) in medium and hard; for medium and hard the additive
                  best bush is at least 0.25 from the true peak (deception) and for easy within 0.15; basin (share of the plane within 10% of the peak) at least 0.05 (medium, easy) or 0.03 (hard)
The kept bases are ranked by their smallest basin and three that differ (peak position, diagonal kind) are drawn. Writes `<out>.png`, `<out>_summary.txt`, `<out>_picked.json`. Exploratory: nothing is compiled to the game.
"""

import os

for _v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):          # one thread per worker
    os.environ.setdefault(_v, "1")

import argparse
import json
from collections import Counter
from multiprocessing import Pool
from pathlib import Path

import numpy as np

import cx2_additive_diagonal as ad
import cx2_middle_candidates as mc
import figure_paths
import value_composition as vc
import value_maps as vm

TARGETS = {"easy": 0.10, "medium": 0.40, "hard": 0.60}
AMPS = np.linspace(0.0, 4.0, 41)


def info(fn, with_log=False):
    """The structural and proxy metrics of one map (the log-interaction, a slow fit, only on request)."""
    r = fn(vc.S, vc.C)
    comp = vc.composition(r)
    m = mc.measure(fn)
    add = r.mean(1, keepdims=True) + r.mean(0, keepdims=True) - r.mean()
    ia, ja = np.unravel_index(add.argmax(), r.shape)
    ip, jp = np.unravel_index(r.argmax(), r.shape)
    far = np.hypot(vc.AX[:, None] - vc.AX[ip], vc.AX[None, :] - vc.AX[jp]) > 0.25
    return {"w_conj": comp["share_h"], "log_int": float(vm.log_interaction(r)) if with_log else None, "add_r": m["add_r"], "add_score": m["add_score"], "add_best": m["add_best"], "basin": m["basin"], "edge": m["edge"], "ties": m["ties"],
            "peak": (float(vc.AX[ip]), float(vc.AX[jp])), "add_dist": float(np.hypot(vc.AX[ia] - vc.AX[ip], vc.AX[ja] - vc.AX[jp])), "rival": float(r[far].max() / r.max())}


def levels_of(base):
    """The amplitudes of the three levels of a base (by interpolation of the conjunction share on the amplitude grid), or None."""
    share = [vc.composition(ad.build({**base, "amp": float(a)})(vc.S, vc.C))["share_h"] for a in AMPS]
    down = np.flatnonzero(np.diff(share) < -1e-6)
    top = int(down[0]) + 1 if len(down) else len(share)                        # use the amplitudes up to the first decline of the conjunction share
    share, grid = share[:top], AMPS[:top]
    amps = {}
    for level, target in TARGETS.items():
        if not share[0] <= target <= share[-1]:
            return None
        amps[level] = float(np.interp(target, share, grid))
    return amps


def check(rows):
    """None if the three maps (easy, medium, hard) meet both sets of metrics, else the failed requirement."""
    e, m, h = rows["easy"], rows["medium"], rows["hard"]
    if not (e["add_score"] >= 0.85 and 0.30 <= m["add_score"] <= 0.55 and h["add_score"] <= 0.30):
        return "additive score"
    if not (e["w_conj"] < m["w_conj"] < h["w_conj"] and e["add_r"] > m["add_r"] > h["add_r"] and e["add_best"] > m["add_best"] > h["add_best"]):
        return "monotone"
    if any(x["ties"] != 1 or x["edge"] < 0.12 for x in rows.values()):
        return "peak"
    if np.hypot(m["peak"][0] - h["peak"][0], m["peak"][1] - h["peak"][1]) > 0.15:
        return "peak moves"
    if m["rival"] > 0.8 or h["rival"] > 0.8:
        return "rival region"
    if m["add_dist"] < 0.25 or h["add_dist"] < 0.25 or e["add_dist"] > 0.15:
        return "deception"
    if e["basin"] < 0.05 or m["basin"] < 0.05 or h["basin"] < 0.03:
        return "basin"
    return None


def one(job):
    seed, i = job
    base = ad.draw(np.random.default_rng([seed, i]))
    amps = levels_of(base)
    if amps is None:
        return ("fail", "amplitude range")
    rows = {level: info(ad.build({**base, "amp": amp})) for level, amp in amps.items()}
    why = check(rows)
    if why is not None:
        return ("fail", why)
    rows = {level: info(ad.build({**base, "amp": amp}), with_log=True) for level, amp in amps.items()}
    if not rows["easy"]["log_int"] < rows["medium"]["log_int"] < rows["hard"]["log_int"]:
        return ("fail", "log-interaction")
    return {"base": base, "amps": amps, "rows": rows}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--n", type=int, default=60000)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--workers", type=int, default=14)
    ap.add_argument("--out", default=str(figure_paths.figure_path("value_maps", "cx2_dial_grid")))
    a = ap.parse_args(argv)
    with Pool(a.workers) as pool:
        results = pool.map(one, [(a.seed, i) for i in range(a.n)], chunksize=100)
    kept = [r for r in results if isinstance(r, dict)]
    print("bases that fail, by the first failed requirement:", dict(Counter(r[1] for r in results if isinstance(r, tuple))))
    kept.sort(key=lambda r: -min(x["basin"] for x in r["rows"].values()))
    picked = []
    for r in kept:                                   # greedy: three bases that differ in where the peak is
        pk = r["rows"]["hard"]["peak"]
        if all(np.hypot(pk[0] - q["rows"]["hard"]["peak"][0], pk[1] - q["rows"]["hard"]["peak"][1]) > 0.25 for q in picked):
            picked.append(r)
        if len(picked) == 3:
            break
    lines = [f"{a.n} bases drawn, {len(kept)} meet both sets of metrics at all three levels; the three drawn differ in the position of the peak", "",
             f"{'col':3s} {'level':7s} {'amp':5s} {'w_conj':6s} {'log_int':7s} {'add_r':5s} {'add_score':9s} {'add_best':8s} {'basin':6s} {'edge':5s} {'add_dist':8s} {'rival':5s} peak"]
    for k, r in enumerate(picked):
        for level in TARGETS:
            x = r["rows"][level]
            lines.append(f"{k + 1:3d} {level:7s} {r['amps'][level]:.2f}  {x['w_conj']:.2f}   {x['log_int']:.2f}    {x['add_r']:.2f}  {x['add_score']:.2f}      {x['add_best']:.2f}     {x['basin']:.3f}  {x['edge']:.2f}  {x['add_dist']:.2f}     {x['rival']:.2f}  ({x['peak'][0]:.2f}, {x['peak'][1]:.2f})")
    text = "\n".join(lines)
    Path(str(a.out) + "_summary.txt").write_text(text + "\n")
    Path(str(a.out) + "_picked.json").write_text(json.dumps(picked, indent=1))
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, axes = plt.subplots(3, 3, figsize=(10.5, 10.5))
    for j, r in enumerate(picked):
        for i, level in enumerate(TARGETS):
            ax = axes[i, j]
            m = ad.build({**r["base"], "amp": r["amps"][level]})(vc.S, vc.C)
            x = r["rows"][level]
            ax.imshow(m.T, origin="lower", extent=(0, 1, 0, 1), cmap="Blues", vmin=0, vmax=1)
            ax.contour(vc.AX, vc.AX, m.T, levels=[0.5, 0.9], colors="white", linewidths=0.8)
            ax.plot(*x["peak"], "o", color="#f2c200", markeredgecolor="white")
            ax.set_title(f"{level}: conj {x['w_conj']:.2f}, additive score {x['add_score']:.2f}, basin {x['basin']:.2f}", fontsize=8)
    fig.tight_layout()
    fig.savefig(str(a.out) + ".png", dpi=130)
    print(text)
    print(str(a.out) + ".png")


if __name__ == "__main__":
    main()
