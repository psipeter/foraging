"""Which kind of mistake? Model recovery on the CX2 battery (plan: docs/CX2_IDENTIFIABILITY_PLAN.md, part 2; PI, 2026-12-11).

    ./venv/bin/python scripts/cx2_confusion.py run [--maps easy medium hard] [--reps 20] [--workers 14] [--out figures/value_maps/cx2_confusion]
    ./venv/bin/python scripts/cx2_confusion.py report --out ...

A simulated participant holds the true map except for one mistake (the belief family and the simulation are those of `cx2_recovery`):
    weights       the shape-to-colour weight ratio is off by a factor k = 1.25, 1.5, 2 (either way)            fitted by the model "weights" (rho free)
    separable     only part of the interaction is known: lam = 0.75, 0.5, 0 (0 = the additive part alone)      fitted by "separable" (lam free)
    displaced     the best region is off by d = 0.1, 0.2, 0.3 (a random direction)                           fitted by "displaced" (dx, dy free)
    none          the true map
and answers the shipped battery (noise 0.1, 0.25, 0.5 of the map's SD). Every participant is fitted by four models: "none" (noise only) and the three one-mistake models above, each also with noise free. The winner is the model with the lowest BIC
(n = 485 responses), "none" unless a mistake model beats it by `MARGIN` = 6 (a Bayes factor of about 20). Reported, per map and noise:
    the confusion matrix (true mistake and size against the winning model),
    the size recovered within the right model (median error) and the smallest size recognised at least 80% of the time,
    the cross-fit: what each model reports for a participant who holds another mistake (median fitted |rho| for the weights model, lam for the separable one, shift length for the displaced one): how to read an empirical estimate.
Easy has no interaction, so "separable" cannot be told from "none" there by design; hard has no weights (the weights model and family are skipped). Shrinking the belief toward its mean is the same as more noise in every likelihood used here (the belief enters only as a difference over the
noise), so it is not a mistake the tests can name; and a blurred belief is not tested (PI, 2026-12-11). Writes `<out>.csv` (a row per participant), `<out>_summary.txt`, `<out>_summary.csv`, `<out>.png` and `<out>_provenance.json`. Exploratory: nothing is recorded in the results database.
"""

import argparse
import csv
import json
from datetime import date
from multiprocessing import Pool
from pathlib import Path

import numpy as np

import cx2_pool as pool
import cx2_recovery as rec
import figure_paths

SIGMAS = rec.SIGMAS
FAMILIES = {"weights": (1.25, 1.5, 2.0), "separable": (0.75, 0.5, 0.0), "displaced": (0.1, 0.2, 0.3)}
CHECK_OF = {"weights": "weights", "separable": "conjunction", "displaced": "region"}
MODELS = {"none": {0: 0.0, 1: 0.0, 2: 0.0, 3: 1.0}, "weights": {0: 0.0, 1: 0.0, 3: 1.0}, "separable": {0: 0.0, 1: 0.0, 2: 0.0}, "displaced": {2: 0.0, 3: 1.0}}          # the parameters each model holds fixed
FREE = {"none": 1, "weights": 2, "separable": 2, "displaced": 3}                                                                                                            # free parameters, noise included
N_RESPONSES = 5 * 81 + 5 * 16
MARGIN = 6.0
RECOGNISED = 0.8


def applicable(map_name, family):
    return rec.applicable(map_name, CHECK_OF[family])


def one(job):
    map_name, family, level, sigma, rep = job
    m = rec.model(map_name)
    rng = np.random.default_rng(pool.seed_of("confusion", map_name, family, level, sigma, rep))
    if family == "none":
        theta0 = np.array([0.0, 0.0, 0.0, 1.0])
    else:
        theta0 = rec.truth(CHECK_OF[family], level if family != "weights" else level, rng)
    data = m.respond(theta0, sigma, rng)
    row = {"map": map_name, "family": family, "level": level, "sigma": sigma, "rep": rep}
    bic = {}
    for name, fixed in MODELS.items():
        if name == "weights" and not applicable(map_name, "weights"):
            continue
        hat, s_hat, ll = m.fit(data, fixed=fixed)
        bic[name] = -2.0 * ll + FREE[name] * np.log(N_RESPONSES)
        row[f"bic_{name}"] = float(bic[name])
        row[f"rho_{name}"], row[f"lam_{name}"], row[f"shift_{name}"] = float(hat[2]), float(hat[3]), float(np.hypot(hat[0], hat[1]))
    best = min(bic, key=bic.get)
    row["chosen"] = best if best != "none" and bic["none"] - bic[best] >= MARGIN else "none"
    row["truth_rho"], row["truth_lam"], row["truth_shift"] = float(theta0[2]), float(theta0[3]), float(np.hypot(theta0[0], theta0[1]))
    return row


def jobs(maps, reps):
    out = []
    for map_name in maps:
        for sigma in SIGMAS:
            out += [(map_name, "none", 0.0, sigma, r) for r in range(3 * reps)]
            for family, levels in FAMILIES.items():
                if applicable(map_name, family):
                    out += [(map_name, family, level, sigma, r) for level in levels for r in range(reps)]
    return out


def run(maps, reps, workers, out):
    todo = jobs(maps, reps)
    print(f"{len(todo)} participants", flush=True)
    with Pool(workers) as p:
        rows = []
        for i, row in enumerate(p.imap_unordered(one, todo, chunksize=4)):
            rows.append(row)
            if (i + 1) % 200 == 0:
                print(f"{i + 1}/{len(todo)}", flush=True)
    rows.sort(key=lambda r: (r["map"], r["sigma"], r["family"], r["level"], r["rep"]))
    keys = sorted({k for r in rows for k in r}, key=lambda k: (k not in ("map", "family", "level", "sigma", "rep", "chosen"), k))
    path = Path(out).with_suffix(".csv")
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=keys)
        w.writeheader()
        w.writerows(rows)
    Path(str(out) + "_provenance.json").write_text(json.dumps({"script": "scripts/cx2_confusion.py", "date": date.today().isoformat(), "commit": rec._commit(), "maps": list(maps), "reps": reps, "sigmas": SIGMAS, "families": FAMILIES, "margin": MARGIN}, indent=1))
    return path


# ---------------------------------------------------------------- the report

def read(path):
    with open(path) as f:
        return [{k: (float(v) if k not in ("map", "family", "chosen") else v) for k, v in r.items() if v != ""} for r in csv.DictReader(f)]


def cells(rows, map_name, sigma):
    out = {}
    for r in rows:
        if r["map"] == map_name and r["sigma"] == sigma:
            out.setdefault((r["family"], r["level"]), []).append(r)
    return out


def size_error(family, r):
    """The error of the right model's own parameter: |rho| error, |lam| error, shift-length error."""
    return {"weights": abs(r["rho_weights"] - r["truth_rho"]) if "rho_weights" in r else float("nan"), "separable": abs(r["lam_separable"] - r["truth_lam"]),
            "displaced": abs(r["shift_displaced"] - r["truth_shift"])}[family]


def summarise(rows):
    out = []
    for map_name in sorted({r["map"] for r in rows}):
        for sigma in SIGMAS:
            for (family, level), rs in sorted(cells(rows, map_name, sigma).items(), key=lambda kv: (kv[0][0] != "none", kv[0])):
                n = len(rs)
                share = {c: sum(r["chosen"] == c for r in rs) / n for c in MODELS}
                right = share.get(family, share["none"]) if family != "none" else share["none"]
                chosen_right = [r for r in rs if r["chosen"] == family]
                out.append({"map": map_name, "sigma": sigma, "family": family, "level": level, "n": n, **{f"chosen_{c}": share[c] for c in MODELS}, "correct": right,
                            "size_error_median": float(np.median([size_error(family, r) for r in chosen_right])) if chosen_right and family != "none" else float("nan"),
                            "cross_rho": float(np.median([abs(r["rho_weights"]) for r in rs if "rho_weights" in r])) if any("rho_weights" in r for r in rs) else float("nan"),
                            "cross_lam": float(np.median([r["lam_separable"] for r in rs])), "cross_shift": float(np.median([r["shift_displaced"] for r in rs]))})
    return out


def write_report(rows, out):
    summary = summarise(rows)
    out = Path(out)
    with open(str(out) + "_summary.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(summary[0]))
        w.writeheader()
        w.writerows(summary)
    lines = [f"CX2 model recovery: the share of participants each model wins (BIC, a mistake model must beat 'none' by {MARGIN:g}); rows = what the participant holds. Chance among four models is 0.25.", ""]
    for map_name in ("easy", "medium", "hard"):
        for sigma in SIGMAS:
            sel = [s for s in summary if s["map"] == map_name and s["sigma"] == sigma]
            if not sel:
                continue
            lines.append(f"-- {map_name}, noise {sigma}:                 wins: none  weights  separable  displaced | size error of the right model (median) | cross-fit: median |rho|, lam, shift of the weights / separable / displaced models")
            for s in sel:
                label = "holds the truth" if s["family"] == "none" else f"{s['family']} {s['level']:g}"
                lines.append(f"   {label:22s} n={s['n']:3d}     {s['chosen_none']:5.2f} {s['chosen_weights']:7.2f} {s['chosen_separable']:9.2f} {s['chosen_displaced']:9.2f}  | {s['size_error_median']:5.2f} | {s['cross_rho']:5.2f} {s['cross_lam']:5.2f} {s['cross_shift']:5.2f}")
            lines.append("")
    lines.append(f"== smallest size recognised (the right model wins) at least {RECOGNISED:.0%} of the time; 'none' = not reached at the sizes tried")
    for map_name in ("easy", "medium", "hard"):
        for sigma in SIGMAS:
            cell = []
            for family, levels in FAMILIES.items():
                hit = [s for s in summary if s["map"] == map_name and s["sigma"] == sigma and s["family"] == family and s["correct"] >= RECOGNISED]
                if any(s["map"] == map_name and s["family"] == family for s in summary):
                    if hit:
                        order = sorted(hit, key=lambda s: levels.index(s["level"]))
                        cell.append(f"{family} {order[0]['level']:g}")
                    else:
                        cell.append(f"{family} none")
            lines.append(f"  {map_name:6s} noise {sigma:<4}  " + ";  ".join(cell))
    lines += ["", "== false alarms: the share of true-belief participants who win a mistake model"]
    for map_name in ("easy", "medium", "hard"):
        cells_ = [f"noise {s['sigma']}: {1 - s['chosen_none']:.2f}" for s in summary if s["map"] == map_name and s["family"] == "none"]
        lines.append(f"  {map_name:6s} " + "  ".join(cells_))
    Path(str(out) + "_summary.txt").write_text("\n".join(lines) + "\n")
    return figure(summary, out), "\n".join(lines)


def figure(summary, out):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    labels = list(MODELS)
    rows_def = [("none", 0.0)] + [(f, l) for f, ls in FAMILIES.items() for l in ls]
    fig, axes = plt.subplots(3, 3, figsize=(12, 10), squeeze=False)
    for i, map_name in enumerate(("easy", "medium", "hard")):
        for j, sigma in enumerate(SIGMAS):
            ax = axes[i, j]
            grid = np.full((len(rows_def), len(labels)), np.nan)
            for a, (family, level) in enumerate(rows_def):
                s = [x for x in summary if x["map"] == map_name and x["sigma"] == sigma and x["family"] == family and x["level"] == level]
                if s:
                    grid[a] = [s[0][f"chosen_{c}"] for c in labels]
            ax.imshow(grid, vmin=0, vmax=1, cmap="Blues", aspect="auto")
            for a in range(grid.shape[0]):
                for b in range(grid.shape[1]):
                    if grid[a, b] == grid[a, b]:
                        ax.text(b, a, f"{grid[a, b]:.2f}", ha="center", va="center", fontsize=7, color="white" if grid[a, b] > 0.6 else "black")
            ax.set_xticks(range(len(labels)), labels, fontsize=7, rotation=30)
            ax.set_yticks(range(len(rows_def)), [("truth" if f == "none" else f"{f} {l:g}") for f, l in rows_def], fontsize=7)
            ax.set_title(f"{map_name}, noise {sigma}", fontsize=9)
    fig.suptitle("Winning model (columns) for each mistake the participant holds (rows)", fontsize=10)
    fig.tight_layout()
    path = Path(str(out) + ".png")
    fig.savefig(path, dpi=130)
    plt.close(fig)
    return path


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("command", choices=["run", "report"])
    ap.add_argument("--maps", nargs="*", default=["easy", "medium", "hard"])
    ap.add_argument("--reps", type=int, default=20)
    ap.add_argument("--workers", type=int, default=14)
    ap.add_argument("--out", default=str(figure_paths.figure_path("value_maps", "cx2_confusion")))
    a = ap.parse_args(argv)
    out = Path(a.out)
    if a.command == "run":
        print(run(a.maps, a.reps, a.workers, out))
    path, text = write_report(read(out.with_suffix(".csv")), out)
    print(text)
    print(path)


if __name__ == "__main__":
    main()
