"""Can the battery tell an additive learner from a conjunctive one, and after how many tests? (PI, 2026-12-14; plan: docs/CX2_IDENTIFIABILITY_PLAN.md)

    ./venv/bin/python scripts/cx2_classify.py [--diagonal] [--reps 200] [--workers 14] [--out figures/value_maps/cx2_classify]

A participant holds one of two beliefs of the belief family of `cx2_recovery`: the additive part of the map alone (lam = 0: the best f(shape) + g(colour)) or the true map (lam = 1), with no displacement and the true weights, and answers the battery with noise sigma (0.25 or 0.5 of the map's SD).
The classifier compares the likelihood of the responses of the first k occasions under the two beliefs (the noise level free, a grid of 14 values, the maximum taken for each belief) and names the more likely one: no calibration needed, since the two hypotheses are fixed and symmetric. The report gives, per map,
noise level, number of occasions k = 1 to 5 and the tests used (grid and pairs, the grid alone, the pairs alone), the share of additive participants called conjunctive, the share of conjunctive participants called additive, the balanced accuracy, and the smallest k with both errors under 10%.
`--diagonal` uses the picked diagonal maps (`cx2_maps.use_diagonal`). Writes `<out>.csv`, `<out>_summary.txt`, `<out>.png`. Exploratory: nothing is recorded in the results database.
"""

import os

for _v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ.setdefault(_v, "1")

import argparse
import csv
from multiprocessing import Pool
from pathlib import Path

import numpy as np

import cx2_maps
import cx2_pool as pool
import cx2_recovery as rec
import figure_paths

SIGMAS = (0.25, 0.5)
SIGMA_GRID = np.logspace(np.log10(0.04), np.log10(1.2), 14)
THETAS = np.array([[0.0, 0.0, 0.0, 0.0], [0.0, 0.0, 0.0, 1.0]])           # additive, conjunctive (the true map)
VARIANTS = {"both": {}, "grid only": {"pairs": False}, "pairs only": {"grid": False}}
NUISANCE_VARIANTS = {"both, nuisance fitted": {}}
MAPS = ("easy", "medium", "hard")


NUISANCE = (0.15, float(np.log(1.25)))          # the nuisance of a realistic participant: a region shifted by 0.15 in a random direction and the weights off by 1.25 either way


def one_nuisance(job):
    """A participant with the nuisance above; the classifier fits the shift and the weights freely under each hypothesis (lam fixed at 0 or 1) and names the likelier one (the same number of free parameters)."""
    map_name, sigma, cls, rep = job
    m = rec.model(map_name)
    rng = np.random.default_rng(pool.seed_of("classify_nuisance", map_name, sigma, cls, rep))
    angle, side = rng.uniform(0.0, 2.0 * np.pi), rng.choice([-1.0, 1.0])
    theta = np.array([NUISANCE[0] * np.cos(angle), NUISANCE[0] * np.sin(angle), side * NUISANCE[1], float(cls)])
    data = m.respond(theta, sigma, rng)
    rows = []
    for k in range(1, 6):
        ll = [m.fit(data, fixed={3: float(h)}, occasions=k)[2] for h in (0, 1)]
        rows.append({"map": map_name, "sigma": sigma, "cls": cls, "variant": "both, nuisance fitted", "k": k, "called": int(np.argmax(ll)), "rep": rep})
    return rows


def one(job):
    map_name, sigma, cls, rep = job
    m = rec.model(map_name)
    rng = np.random.default_rng(pool.seed_of("classify", map_name, sigma, cls, rep))
    data = m.respond(THETAS[cls], sigma, rng)
    rows = []
    for variant, kw in VARIANTS.items():
        for k in range(1, 6):
            ll = m.loglik(THETAS, SIGMA_GRID, data, occasions=k, **kw).max(axis=1)
            rows.append({"map": map_name, "sigma": sigma, "cls": cls, "variant": variant, "k": k, "called": int(np.argmax(ll)), "rep": rep})
    return rows


def run(maps, reps, workers, out, nuisance=False):
    jobs = [(m, s, c, r) for m in maps for s in SIGMAS for c in (0, 1) for r in range(reps)]
    with Pool(workers) as p:
        rows = [r for batch in p.imap_unordered(one_nuisance if nuisance else one, jobs, chunksize=2) for r in batch]
    path = Path(out).with_suffix(".csv")
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    return path


def tables(rows):
    """{(map, sigma, variant, k): (additive called conjunctive, conjunctive called additive)}."""
    out = {}
    for key in sorted({(r["map"], float(r["sigma"]), r["variant"], int(r["k"])) for r in rows}):
        sel = [r for r in rows if (r["map"], float(r["sigma"]), r["variant"], int(r["k"])) == key]
        add = [int(r["called"]) for r in sel if int(r["cls"]) == 0]
        con = [int(r["called"]) for r in sel if int(r["cls"]) == 1]
        out[key] = (float(np.mean(np.array(add) == 1)), float(np.mean(np.array(con) == 0)))
    return out


def report(rows, out, variants=VARIANTS):
    t = tables(rows)
    maps = [m for m in MAPS if any(k[0] == m for k in t)]
    lines = ["Additive against conjunctive learner: share misclassified (additive called conjunctive / conjunctive called additive), by the number of occasions k", ""]
    for m in maps:
        for sigma in SIGMAS:
            lines.append(f"{m} noise {sigma}:")
            for variant in variants:
                cells = []
                for k in range(1, 6):
                    a, c = t[(m, sigma, variant, k)]
                    cells.append(f"k={k} {100 * a:3.0f}%/{100 * c:3.0f}%")
                need = next((k for k in range(1, 6) if max(t[(m, sigma, variant, k)]) <= 0.10), None)
                lines.append(f"   {variant:10s} " + "  ".join(cells) + f"   | both errors <= 10% from k = {need if need else 'not by 5'}")
        lines.append("")
    text = "\n".join(lines)
    Path(str(out) + "_summary.txt").write_text(text + "\n")
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, axes = plt.subplots(1, len(maps), figsize=(4.2 * len(maps), 3.8), squeeze=False, sharey=True)
    style = {"both": ("#1f2933", "-"), "grid only": ("#2a9d8f", "--"), "pairs only": ("#e76f51", ":"), "both, nuisance fitted": ("#6a4c93", "-")}
    for ax, m in zip(axes[0], maps):
        for sigma, alpha in zip(SIGMAS, (1.0, 0.45)):
            for variant, (colour, ls) in style.items():
                if variant not in variants:
                    continue
                err = [100 * 0.5 * sum(t[(m, sigma, variant, k)]) for k in range(1, 6)]
                ax.plot(range(1, 6), err, ls, color=colour, alpha=alpha, marker="o", markersize=3, label=f"{variant}, noise {sigma}" if m == maps[0] else None)
        ax.axhline(10, color="#9aa5b1", linewidth=0.8)
        ax.set_title(m)
        ax.set_xlabel("occasions used")
        ax.set_xticks(range(1, 6))
    axes[0, 0].set_ylabel("additive vs conjunctive: mean error (%)")
    axes[0, 0].legend(fontsize=6)
    fig.tight_layout()
    fig.savefig(str(out) + ".png", dpi=140)
    return text


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--diagonal", action="store_true")
    ap.add_argument("--maps", nargs="*", default=list(MAPS))
    ap.add_argument("--nuisance", action="store_true", help="participants carry a region shift and a weights error that the classifier fits freely (slower: use --reps 60)")
    ap.add_argument("--reps", type=int, default=200)
    ap.add_argument("--workers", type=int, default=14)
    ap.add_argument("--out", default=str(figure_paths.figure_path("value_maps", "cx2_classify")))
    a = ap.parse_args(argv)
    if a.diagonal:
        cx2_maps.use_diagonal()
    out = Path(a.out)
    path = run(a.maps, a.reps, a.workers, out, a.nuisance)
    with open(path) as f:
        rows = list(csv.DictReader(f))
    print(report(rows, out, NUISANCE_VARIANTS if a.nuisance else VARIANTS))
    print(str(out) + ".png")


if __name__ == "__main__":
    main()
