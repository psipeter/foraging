"""A 3 x 3 grid of CX2 maps (three per level) from the search of `cx2_additive_diagonal` (PI, 2026-12-14), picked on both sets of metrics.

    ./venv/bin/python scripts/cx2_diag_grid.py [--out figures/value_maps/cx2_diag_grid]        (needs `cx2_additive_diagonal.py search` to have been run)

Each level has a band on the structural and the proxy metrics, chosen so that the levels are clearly apart and the additive score follows the conjunction share (it stops doing so once the ridge dominates):
    easy     conjunction share <= 0.15, additive top-8 score >= 0.90, both features carry at least 0.2 of the variance, a compact peak (basin 0.04 to 0.12; the 90% region spans at most 0.5 along either feature), so the best region is well defined (PI, 2026-12-14: a whole high band is not)
    medium   conjunction share 0.33 to 0.47, additive score 0.35 to 0.55
    hard     conjunction share 0.55 to 0.70, additive score <= 0.25
and on all: one peak at least 0.12 from the edge, one region above 80% of the peak (a long ridge is one region; a second summit is a rival), for medium and hard the additive best bush at least 0.25 from the true peak (deception), basin (share of the plane within 10% of the peak)
at least 0.05 (easy, medium) or 0.04 (hard). The structural metrics reported are the ANOVA shares, the log-interaction and the additive correlation with the truth; the proxy ones are the additive top-8 score and the value at the additive best bush. Three per level are drawn, the largest basins first, no
two within 0.2 of each other's peak. Writes `<out>.png`, `<out>_summary.txt`, `<out>_picked.json`. Exploratory: nothing is compiled to the game.
"""

import os

for _v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ.setdefault(_v, "1")

import argparse
import json
from pathlib import Path

import numpy as np
from scipy import ndimage

import cx2_additive_diagonal as ad
import cx2_dial_grid as dg
import figure_paths
import value_composition as vc

BANDS = {"easy": {"w": (0.0, 0.15), "score": (0.90, 1.0), "basin": 0.04, "basin_max": 0.12, "feature_min": 0.2, "extent_max": 0.5}, "medium": {"w": (0.33, 0.47), "score": (0.35, 0.55), "basin": 0.05}, "hard": {"w": (0.55, 0.70), "score": (0.0, 0.25), "basin": 0.04}}


def extent(params, level=0.9):
    """The widest span, along either feature, of the region within 10% of the peak: how compact the peak is."""
    r = ad.build(params)(vc.S, vc.C)
    i, j = np.nonzero(r >= level * r.max())
    return float(max(np.ptp(vc.AX[i]), np.ptp(vc.AX[j])))


def regions(params, level=0.8):
    """The number of separate regions above `level` of the peak (a long ridge is one region; a rival summit is another)."""
    r = ad.build(params)(vc.S, vc.C)
    return int(ndimage.label(r >= level * r.max())[1])


def in_band(r, level):
    b = BANDS[level]
    if r["basin"] > b.get("basin_max", 1.0) or min(r["w"][0], r["w"][1]) < b.get("feature_min", 0.0):
        return False
    return b["w"][0] <= r["w"][2] <= b["w"][1] and b["score"][0] <= r["add_score"] <= b["score"][1] and r["basin"] >= b["basin"] and r["edge"] >= 0.12 and r["ties"] == 1


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--out", default=str(figure_paths.figure_path("value_maps", "cx2_diag_grid")))
    ap.add_argument("--search", default=str(figure_paths.figure_path("value_maps", "cx2_additive_diagonal_search.json")))
    a = ap.parse_args(argv)
    rows = json.loads(Path(a.search).read_text())
    picked, lines = {}, []
    for level in BANDS:
        cands = sorted((r for r in rows if in_band(r, level)), key=lambda r: -r["basin"])
        n_band, kept = len(cands), []
        for r in cands[:400]:                                              # the full metrics (rival region, deception, log-interaction) only on the best-basin candidates
            x = dg.info(ad.build(r["params"]), with_log=True)
            if regions(r["params"]) != 1 or extent(r["params"]) > BANDS[level].get("extent_max", 9.0) or (level != "easy" and x["add_dist"] < 0.25):
                continue
            if all(np.hypot(x["peak"][0] - k["x"]["peak"][0], x["peak"][1] - k["x"]["peak"][1]) > 0.2 for k in kept):
                kept.append({"params": r["params"], "x": x})
            if len(kept) == 3:
                break
        picked[level] = kept
        lines.append(f"{level}: {n_band} of {len(rows)} searched maps in the band, {len(kept)} drawn")
    lines += ["", f"{'level':7s} {'w_shape/colour/conj':20s} {'log_int':7s} {'add_r':5s} {'add_score':9s} {'add_best':8s} {'basin':6s} {'edge':5s} {'add_dist':8s} {'rival':5s} peak"]
    for level, ks in picked.items():
        for k in ks:
            x = k["x"]
            comp = vc.composition(ad.build(k["params"])(vc.S, vc.C))
            lines.append(f"{level:7s} {comp['share_f']:.2f}/{comp['share_g']:.2f}/{comp['share_h']:.2f}        {x['log_int']:.2f}    {x['add_r']:.2f}  {x['add_score']:.2f}      {x['add_best']:.2f}     {x['basin']:.3f}  {x['edge']:.2f}  {x['add_dist']:.2f}     {x['rival']:.2f}  ({x['peak'][0]:.2f}, {x['peak'][1]:.2f})")
    text = "\n".join(lines)
    Path(a.out + "_summary.txt").write_text(text + "\n")
    Path(a.out + "_picked.json").write_text(json.dumps({lv: [k["params"] for k in ks] for lv, ks in picked.items()}, indent=1))
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, axes = plt.subplots(3, 3, figsize=(10.5, 10.5))
    for i, (level, ks) in enumerate(picked.items()):
        for j in range(3):
            ax = axes[i, j]
            if j >= len(ks):
                ax.set_axis_off()
                continue
            x = ks[j]["x"]
            m = ad.build(ks[j]["params"])(vc.S, vc.C)
            ax.imshow(m.T, origin="lower", extent=(0, 1, 0, 1), cmap="Blues", vmin=0, vmax=1)
            ax.contour(vc.AX, vc.AX, m.T, levels=[0.5, 0.9], colors="white", linewidths=0.8)
            ax.plot(*x["peak"], "o", color="#f2c200", markeredgecolor="white")
            ax.set_title(f"{level}: conj {x['w_conj']:.2f}, log-int {x['log_int']:.2f}, add. score {x['add_score']:.2f}, basin {x['basin']:.2f}", fontsize=7.5)
    fig.tight_layout()
    fig.savefig(a.out + ".png", dpi=130)
    print(text)
    print(a.out + ".png")


if __name__ == "__main__":
    main()
