"""CX2 maps as two 1-D primitives plus a diagonal (PI, 2026-12-14): f(shape) + g(colour) + a ridge along a diagonal of the (shape, colour) plane.

    ./venv/bin/python scripts/cx2_additive_diagonal.py search [--n 100000] [--seed 0] [--workers 14] [--out figures/value_maps/cx2_additive_diagonal]
    ./venv/bin/python scripts/cx2_additive_diagonal.py show --out ...

f and g are the additive part (a Gaussian bump on one feature: centre, width, amplitude); the diagonal is a Gaussian band across the line s - c = offset (`main`) or s + c = 1 + offset (`anti`), of a width and amplitude, tapered along its length by a Gaussian (centre, width) and with a
gradient along it. A diagonal ridge has flat marginals on both features, so an additive learner cannot see it: it is the conjunctive part, and its amplitude, position and gradient are the difficulty dial. The map is scaled 0 to 1 and scored by `cx2_middle_candidates.measure`; the targets of a level are
`cx2_square_maps.PROFILE`. Exploratory: nothing is compiled to the game.
"""

import argparse
import json
from multiprocessing import Pool
from pathlib import Path

import numpy as np

import cx2_maps
import cx2_middle_candidates as mc
import cx2_square_maps as sq
import figure_paths
import value_composition as vc

b = cx2_maps.bump


def build(p):
    """The map function of parameters p (see `draw`): `cx2_maps.diagonal_function`."""
    return cx2_maps.diagonal_function(p)


def draw(rng):
    return {"a_s": float(rng.uniform(0.0, 1.0)), "s0": float(rng.uniform(0.15, 0.85)), "w_s": float(rng.uniform(0.1, 0.3)), "a_c": float(rng.uniform(0.0, 1.0)), "c0": float(rng.uniform(0.15, 0.85)), "w_c": float(rng.uniform(0.1, 0.3)),
            "kind": "main" if rng.random() < 0.5 else "anti", "offset": float(rng.uniform(-0.3, 0.3)), "w_d": float(rng.uniform(0.05, 0.15)), "amp": float(rng.uniform(0.0, 1.5)), "t0": float(rng.uniform(-0.3, 0.3)), "w_t": float(rng.uniform(0.15, 0.45)),
            "grad": float(rng.uniform(-0.8, 0.8))}


def one(job):
    seed, i = job
    p = draw(np.random.default_rng([seed, i]))
    m = mc.measure(build(p))
    return {"params": p, "w": list(m["w"]), "add_r": m["add_r"], "add_score": m["add_score"], "add_best": m["add_best"], "basin": m["basin"], "edge": m["edge"], "ties": m["ties"]}


def show(rows, out):
    lines = [f"{len(rows)} maps drawn; how many meet each level's profile {sq.PROFILE}"]
    picked = {}
    for level in sq.PROFILE:
        ok = [r for r in rows if sq.meets({**r, "w": tuple(r["w"])}, level)]
        ok.sort(key=lambda r: -r["basin"])
        picked[level] = ok[:3]
        lines.append(f"  {level:7s} {len(ok)}")
    lines += ["", f"{'level':7s} {'w_shape/colour/conj':20s} add_r  add_score  basin  edge   a_s  a_c  diag: kind amp offset w_d grad"]
    for level, rs in picked.items():
        for r in rs:
            q = r["params"]
            lines.append(f"{level:7s} {r['w'][0]:.2f}/{r['w'][1]:.2f}/{r['w'][2]:.2f}        {r['add_r']:.2f}   {r['add_score']:.2f}       {r['basin']:.3f}  {r['edge']:.2f}   {q['a_s']:.2f} {q['a_c']:.2f}   {q['kind']} {q['amp']:.2f} {q['offset']:+.2f} {q['w_d']:.2f} {q['grad']:+.2f}")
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
                r = build(rs[j]["params"])(vc.S, vc.C)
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


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("command", choices=["search", "show"])
    ap.add_argument("--n", type=int, default=100000)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--workers", type=int, default=14)
    ap.add_argument("--out", default=str(figure_paths.figure_path("value_maps", "cx2_additive_diagonal")))
    a = ap.parse_args(argv)
    if a.command == "search":
        with Pool(a.workers) as pool:
            rows = pool.map(one, [(a.seed, i) for i in range(a.n)], chunksize=50)
        Path(str(a.out) + "_search.json").write_text(json.dumps(rows))
    else:
        rows = json.loads(Path(str(a.out) + "_search.json").read_text())
    print(show(rows, a.out))


if __name__ == "__main__":
    main()
