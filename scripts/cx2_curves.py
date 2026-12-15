"""Returns to more tests and more samples: how the recovery of the CX2 battery improves with the number of occasions, the pairs per occasion and the grid (PI, 2026-12-11; plan: docs/CX2_IDENTIFIABILITY_PLAN.md).

    ./venv/bin/python scripts/cx2_curves.py run [--maps easy medium hard] [--reps 25] [--workers 14] [--out figures/value_maps/cx2_curves]
    ./venv/bin/python scripts/cx2_curves.py report --out ...

A participant holds one error of the middle size of `cx2_recovery` (region shifted by 0.2, weights off by a factor 1.5, interaction 0.5), with noise 0.25 or 0.5 of the map's SD, and answers the shipped battery as in part 1. The same responses are fitted using
    k = 1 to 5 occasions (the first k of a random order of the participant's occasions, so a step adds one occasion to the same participant: a paired comparison),
    5 occasions with the first m = 4, 8, 16 pairs of a random order of each occasion's pairs (grid always used),
    5 occasions with the grid only and with the pairs only.
The error is that of the check's parameter (the shift length, |rho| or |lam| error). The report gives the median and 90th percentile of the error per configuration and, for each step from k to k + 1 occasions, the mean decrease in the error with a 95% bootstrap interval over
participants (`returns`): a step whose interval still excludes zero by a margin is worth taking; one whose interval includes zero has flattened. The error of an unbiased estimate falls as 1 / sqrt(n), so the report also gives the ratio of the error at k to the one expected from k = 1 (a fit that
falls faster than that is still gaining from the structure of the items). Writes `<out>.csv`, `<out>_summary.txt`, `<out>.png`. Exploratory: nothing is recorded in the results database.
"""

import argparse
import csv
from multiprocessing import Pool
from pathlib import Path

import numpy as np

import cx2_pool as pool
import cx2_recovery as rec
import figure_paths

SIGMAS = (0.25, 0.5)
CHECKS = ("region", "weights", "conjunction")
PAIR_COUNTS = (4, 8, 16)
BOOTSTRAP = 400


def error_of(check, theta0, hat):
    if check == "region":
        return float(np.hypot(hat[0] - theta0[0], hat[1] - theta0[1]))
    return abs(float(hat[2] - theta0[2])) if check == "weights" else abs(float(hat[3] - theta0[3]))


def one(job):
    map_name, check, sigma, rep = job
    m = rec.model(map_name)
    rng = np.random.default_rng(pool.seed_of("curves", map_name, check, sigma, rep))
    theta0 = rec.truth(check, rec.MIDDLE[check], rng)
    data = m.respond(theta0, sigma, rng)
    order = [int(i) for i in rng.permutation(5)]
    pair_order = [int(i) for i in rng.permutation(16)]
    rows = []

    def add(config, k, pairs_n, **subset):
        hat, _, _ = m.fit(data, **subset)
        rows.append({"map": map_name, "check": check, "sigma": sigma, "rep": rep, "config": config, "k": k, "pairs": pairs_n, "error": error_of(check, theta0, hat)})

    for k in range(1, 6):
        add("occasions", k, 16, occ=order[:k])
    for n in (4, 8):
        add("pairs", 5, n, pair_idx=sorted(pair_order[:n]))
    add("grid_only", 5, 0, pairs=False)
    add("pairs_only", 5, 16, grid=False)
    return rows


def run(maps, reps, workers, out):
    jobs = [(m, check, sigma, r) for m in maps for check in CHECKS if rec.applicable(m, check) for sigma in SIGMAS for r in range(reps)]
    print(f"{len(jobs)} participants", flush=True)
    with Pool(workers) as p:
        rows = [row for batch in p.imap_unordered(one, jobs, chunksize=2) for row in batch]
    path = Path(out).with_suffix(".csv")
    path.parent.mkdir(parents=True, exist_ok=True)
    rows.sort(key=lambda r: (r["map"], r["check"], r["sigma"], r["config"], r["k"], r["pairs"], r["rep"]))
    with open(path, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    return path


def read(path):
    with open(path) as f:
        return [{k: (v if k in ("map", "check", "config") else float(v)) for k, v in r.items()} for r in csv.DictReader(f)]


def returns(rows, map_name, check, sigma, seed=0):
    """[(k, mean error at k, decrease to k + 1, its 95% bootstrap interval)] for the occasions curve: paired over participants."""
    by = {}
    for r in rows:
        if (r["map"], r["check"], r["sigma"], r["config"]) == (map_name, check, sigma, "occasions"):
            by.setdefault(r["rep"], {})[int(r["k"])] = r["error"]
    reps = sorted(by)
    rng = np.random.default_rng(seed)
    out = []
    for k in range(1, 5):
        a = np.array([by[r][k] for r in reps])
        d = a - np.array([by[r][k + 1] for r in reps])
        boots = [d[rng.integers(0, len(d), len(d))].mean() for _ in range(BOOTSTRAP)]
        out.append((k, float(a.mean()), float(d.mean()), float(np.quantile(boots, 0.025)), float(np.quantile(boots, 0.975))))
    return out


def write_report(rows, out):
    out = Path(out)
    maps = [m for m in ("easy", "medium", "hard") if any(r["map"] == m for r in rows)]
    lines = ["CX2 returns to tests and samples: the error of the recovered parameter (median, 90th percentile) at the middle error size, noise 0.25 and 0.5.", "  region = shift length; weights = |rho| error; conjunction = |lam| error", ""]
    for check in CHECKS:
        for m in maps:
            if not rec.applicable(m, check):
                continue
            for sigma in SIGMAS:
                sel = lambda config, k=None, pairs=None: [r["error"] for r in rows if (r["map"], r["check"], r["sigma"], r["config"]) == (m, check, sigma, config) and (k is None or r["k"] == k) and (pairs is None or r["pairs"] == pairs)]
                cells = []
                for k in range(1, 6):
                    e = sel("occasions", k)
                    cells.append(f"k={k} {np.median(e):.3f} ({np.quantile(e, 0.9):.3f})")
                lines.append(f"{check:11s} {m:6s} noise {sigma:<4} occasions: " + "  ".join(cells))
                pairs = [f"{n} pairs {np.median(sel('pairs', pairs=n)):.3f}" for n in (4, 8)] + [f"16 pairs {np.median(sel('occasions', 5)):.3f}", f"grid only {np.median(sel('grid_only')):.3f}", f"pairs only {np.median(sel('pairs_only')):.3f}"]
                lines.append(f"{'':11s} {'':6s} {'':10s} at 5 occasions:  " + "  ".join(pairs))
                ret = returns(rows, m, check, sigma)
                lines.append(f"{'':11s} {'':6s} {'':10s} step k->k+1 (mean decrease, 95% CI, share of the error at k): " + "  ".join(f"{k}->{k + 1} {d:+.3f} [{lo:+.3f},{hi:+.3f}] {100 * d / max(mean, 1e-9):.0f}%" for k, mean, d, lo, hi in ret))
        lines.append("")
    Path(str(out) + "_summary.txt").write_text("\n".join(lines) + "\n")
    return figure(rows, out), "\n".join(lines)


def figure(rows, out):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    maps = [m for m in ("easy", "medium", "hard") if any(r["map"] == m for r in rows)]
    fig, axes = plt.subplots(len(CHECKS), len(maps), figsize=(4 * len(maps), 9), squeeze=False)
    colours = {0.25: "#f58518", 0.5: "#b279a2"}
    for i, check in enumerate(CHECKS):
        for j, m in enumerate(maps):
            ax = axes[i, j]
            if not rec.applicable(m, check):
                ax.set_axis_off()
                continue
            for sigma in SIGMAS:
                med = [np.median([r["error"] for r in rows if (r["map"], r["check"], r["sigma"], r["config"], r["k"]) == (m, check, sigma, "occasions", k)]) for k in range(1, 6)]
                ax.plot(range(1, 6), med, "o-", color=colours[sigma], label=f"noise {sigma}")
                base = med[0]
                ax.plot(range(1, 6), [base / np.sqrt(k) for k in range(1, 6)], ":", color=colours[sigma], linewidth=0.8)
            ax.set_title(f"{m}: {check}", fontsize=9)
            ax.set_xlabel("occasions used")
            ax.set_ylabel("median error (dotted: 1/sqrt(k))")
            ax.set_ylim(bottom=0)
    axes[0, 0].legend(fontsize=8)
    fig.tight_layout()
    path = Path(str(out) + ".png")
    fig.savefig(path, dpi=130)
    plt.close(fig)
    return path


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("command", choices=["run", "report"])
    ap.add_argument("--maps", nargs="*", default=["easy", "medium", "hard"])
    ap.add_argument("--reps", type=int, default=25)
    ap.add_argument("--workers", type=int, default=14)
    ap.add_argument("--out", default=str(figure_paths.figure_path("value_maps", "cx2_curves")))
    a = ap.parse_args(argv)
    out = Path(a.out)
    if a.command == "run":
        print(run(a.maps, a.reps, a.workers, out))
    path, text = write_report(read(out.with_suffix(".csv")), out)
    print(text)
    print(path)


if __name__ == "__main__":
    main()
