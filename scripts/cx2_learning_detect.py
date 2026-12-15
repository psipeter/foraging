"""How many tests, and when, establish that a participant is learning? (PI, 2026-12-14; learners of `cx2_learners.py run --maps diagonal`)

    ./venv/bin/python scripts/cx2_learning_detect.py [--runs results/cx2_learners_diag] [--draws 10] [--workers 14] [--out figures/value_maps/cx2_learning_detect]

Input: the saved critics of the learners on the picked diagonal maps (4 learners x 3 maps x 20 worlds), each read at every test time of the session (30, 60, ..., 300 s) on a bank of 10 occasions' items (the session's five, then five more with new pairs).
A test is one occasion's battery (the 9 x 9 top-8 grid and the 16 pairs, 0 to 300 points as in the game) answered from the critic at the test's time with decision noise sigma (0.25 or 0.5 of the SD of the critic's predictions); a schedule is a list of test times (multiples of 30 s, 30 to 270),
the k-th test using the k-th occasion of the bank. The learner's own quality at a time is the correlation of its critic with the true map over the plane. A run is *improving* over a schedule when its quality rises by at least 0.10 between the first and the last test (`IMPROVE`; 'strongly' at 0.30).
Detection: the statistic is the least-squares slope of the points of the tests against time (points per 100 s). The null is the same participants with the critic frozen at the middle test's time (same quality, no trend: the answers differ only by the noise and the items); the threshold is its 95th
percentile for the map, noise level and schedule, so the false-positive rate of 'learning' is 5% by construction. Reported per map, noise level and schedule: the share of improving participants detected (and of strongly improving ones), the AUC of improving against frozen, and the share of real non-improving runs flagged
(their trajectory is genuine: a check that the 5% holds for real flat learners). Also per map the correlation between a test's points and the critic's quality. Writes `<out>.csv`, `<out>_summary.txt`, `<out>.png`. Exploratory: nothing is recorded in the results database.
"""

import os

for _v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ.setdefault(_v, "1")

import argparse
import csv
import json
from multiprocessing import Pool
from pathlib import Path

import numpy as np

import cx2_learners as cl
import cx2_maps
import cx2_pool as pool
import cx2_recovery as rec
import figure_paths
import selection

SIGMAS = (0.25, 0.5)
K, GRID_POINTS, PAIR_POINTS, CAP, TIE = 8, 150.0, 10.0, 150.0, selection.TIE_TOLERANCE
IMPROVE, STRONG, FLAT = 0.10, 0.30, 0.03
FIRST, LAST = 30, 270


def tidx(t):
    return int(round(t / 30.0)) - 1


def even(n):
    """n tests spread evenly over 30 to 270 s, on the 30 s clock."""
    return tuple(int(30 * round(t / 30.0)) for t in np.linspace(FIRST, LAST, n))


SCHEDULES = {f"even {n}": even(n) for n in range(2, 10)}
SCHEDULES.update({"shipped 5 (30 90 150 210 270)": (30, 90, 150, 210, 270), "early 5 (30 60 90 150 270)": (30, 60, 90, 150, 270), "late 5 (30 150 210 240 270)": (30, 150, 210, 240, 270),
                  "ends 5 (30 60 150 240 270)": (30, 60, 150, 240, 270), "first half 5 (30 60 90 120 150)": (30, 60, 90, 120, 150), "second half 5 (150 180 210 240 270)": (150, 180, 210, 240, 270),
                  "early 3 (30 60 270)": (30, 60, 270), "early 4 (30 60 90 270)": (30, 60, 90, 270)})


def points_of_test(run, ti, o, sigma, rng, frozen_at=None):
    """The points (0 to 300) of the occasion o of the bank, answered from the critic at time index ti (or at `frozen_at`)."""
    t = ti if frozen_at is None else frozen_at
    s = sigma * run["lattice"][t].std()
    noisy = run["bank_nodes"][t, o] + rng.normal(0.0, s, 81) + 1e-9 * rng.random(81)
    top = np.argsort(-noisy, kind="stable")[:K]
    values = run["bank_node_values"][o]
    grid = selection.top_k_score(values[top], values, K, GRID_POINTS)
    left = run["bank_left"][t, o] + rng.normal(0.0, s, 16) + 1e-9 * rng.standard_normal(16)
    right = run["bank_right"][t, o] + rng.normal(0.0, s, 16) + 1e-9 * rng.standard_normal(16)
    first = left > right
    picked = np.where(first, run["bank_left_values"][o], run["bank_right_values"][o])
    other = np.where(first, run["bank_right_values"][o], run["bank_left_values"][o])
    return grid + min(PAIR_POINTS * float(np.sum(picked >= other - TIE)), CAP)


def slope(times, points):
    t = (np.asarray(times, float) - np.mean(times)) / 100.0
    return float(np.dot(t, np.asarray(points) - np.mean(points)) / np.dot(t, t))


def corr(a, b):
    a, b = np.asarray(a, float), np.asarray(b, float)
    return 0.0 if a.std() < 1e-12 or b.std() < 1e-12 else float(np.corrcoef(a, b)[0, 1])


def one(job):
    """The participants of one run: per sigma, schedule and draw, (the slope of the real trajectory, the slope of the frozen critic, the run's change in quality) and the points-quality pairs."""
    path, draws = job
    z = np.load(path)
    run = {k: z[k] for k in z.files if k != "meta"}
    meta = json.loads(str(z["meta"]))
    truth = rec.model(meta["map"]).terms.value(cl.lattice_points())
    quality = np.array([corr(p, truth) for p in run["lattice"]])
    rng = np.random.default_rng(pool.seed_of("detect", meta["learner"], meta["map"], meta["seed"]))
    rows, track = [], []
    for sigma in SIGMAS:
        for name, times in SCHEDULES.items():
            tis = [tidx(t) for t in times]
            mid = tis[len(tis) // 2]
            dq = float(quality[tis[-1]] - quality[tis[0]])
            for d in range(draws):
                real = [points_of_test(run, ti, o, sigma, rng) for o, ti in enumerate(tis)]
                frozen = [points_of_test(run, ti, o, sigma, rng, frozen_at=mid) for o, ti in enumerate(tis)]
                rows.append({"map": meta["map"], "learner": meta["learner"], "seed": meta["seed"], "sigma": sigma, "schedule": name, "n": len(times), "dq": dq, "slope_real": slope(times, real), "slope_frozen": slope(times, frozen)})
                if name == "shipped 5 (30 90 150 210 270)":
                    track += [{"map": meta["map"], "sigma": sigma, "points": real[o], "quality": float(quality[ti])} for o, ti in enumerate(tis)]
    return rows, track


def run(runs, draws, workers, out):
    files = sorted(Path(runs).glob("*.npz"))
    print(f"{len(files)} runs, {draws} noise draws each", flush=True)
    with Pool(workers) as p:
        results = list(p.imap_unordered(one, [(f, draws) for f in files], chunksize=2))
    rows = [r for rs, _ in results for r in rs]
    track = [t for _, ts in results for t in ts]
    path = Path(out).with_suffix(".csv")
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    with open(str(out) + "_tracking.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(track[0]))
        w.writeheader()
        w.writerows(track)
    return path


def auc(pos, neg):
    pos, neg = np.asarray(pos), np.asarray(neg)
    if len(pos) == 0 or len(neg) == 0:
        return float("nan")
    return float(((pos[:, None] > neg[None, :]).sum() + 0.5 * (pos[:, None] == neg[None, :]).sum()) / (len(pos) * len(neg)))


def summarise(rows):
    """{(map, sigma, schedule): dict} of the detection numbers."""
    out = {}
    keys = sorted({(r["map"], float(r["sigma"]), r["schedule"]) for r in rows})
    for key in keys:
        sel = [r for r in rows if (r["map"], float(r["sigma"]), r["schedule"]) == key]
        dq = np.array([float(r["dq"]) for r in sel])
        real = np.array([float(r["slope_real"]) for r in sel])
        frozen = np.array([float(r["slope_frozen"]) for r in sel])
        thr = float(np.quantile(frozen, 0.95))
        pos, strong, flat = dq >= IMPROVE, dq >= STRONG, np.abs(dq) < FLAT
        out[key] = {"threshold": thr, "n_pos": int(pos.sum()), "tpr": float(np.mean(real[pos] > thr)) if pos.any() else float("nan"), "tpr_strong": float(np.mean(real[strong] > thr)) if strong.any() else float("nan"),
                    "auc": auc(real[pos], frozen), "flat_flagged": float(np.mean(real[flat] > thr)) if flat.any() else float("nan"), "n_flat": int(flat.sum())}
    return out


def report(rows, track, out):
    s = summarise(rows)
    maps = [m for m in ("easy", "medium", "hard") if any(k[0] == m for k in s)]
    lines = ["Learning detection: the share of improving participants (critic quality up by >= 0.10 between the first and the last test) whose points trend is above the 95th percentile of frozen participants (5% false positives by construction)", ""]
    runs = {}
    for r in rows:
        if r["schedule"] == "shipped 5 (30 90 150 210 270)" and float(r["sigma"]) == 0.25:
            runs[(r["map"], r["learner"], r["seed"])] = float(r["dq"])
    lines.append("who improves over the shipped schedule (quality change 30 -> 270 s): per map and learner, the mean change and the share of the 20 worlds improving by >= 0.10 / >= 0.30")
    for m in maps:
        for l in cl.LEARNERS:
            v = np.array([dq for (mm, ll, _), dq in runs.items() if mm == m and ll == l])
            if len(v):
                lines.append(f"  {m:6s} {l:8s} mean {v.mean():+.2f}   improving {100 * np.mean(v >= IMPROVE):3.0f}%   strongly {100 * np.mean(v >= STRONG):3.0f}%")
    lines += ["", "do the points track the learner's quality? correlation of a test's points with the critic's quality at that time (shipped schedule)"]
    for m in maps:
        for sigma in SIGMAS:
            t = [r for r in track if r["map"] == m and float(r["sigma"]) == sigma]
            lines.append(f"  {m:6s} noise {sigma}: r = {corr([float(x['points']) for x in t], [float(x['quality']) for x in t]):.2f}")
    for m in maps:
        for sigma in SIGMAS:
            lines += ["", f"{m}, noise {sigma}: schedule | improving detected | strongly improving | AUC | real flat runs flagged (n)"]
            for name in SCHEDULES:
                x = s.get((m, sigma, name))
                if x:
                    lines.append(f"  {name:38s} {100 * x['tpr']:4.0f}% (n={x['n_pos']:5d})   {100 * x['tpr_strong']:4.0f}%   {x['auc']:.2f}   {100 * x['flat_flagged']:4.0f}% ({x['n_flat']})")
    lines += ["", "group level: all participants of the map (every learner and world, improving or not): the standardized mean of the points trend above the frozen participants' (d), and the number of participants N for 80% power of a two-sided 5% test of the mean trend (N = (2.80 / d)^2)"]
    for m in maps:
        for sigma in SIGMAS:
            cells = []
            for name in ("even 2", "even 3", "even 5", "even 9", "shipped 5 (30 90 150 210 270)", "early 5 (30 60 90 150 270)", "first half 5 (30 60 90 120 150)", "early 3 (30 60 270)"):
                sel = [r for r in rows if (r["map"], float(r["sigma"]), r["schedule"]) == (m, sigma, name)]
                real = np.array([float(r["slope_real"]) for r in sel])
                frozen = np.array([float(r["slope_frozen"]) for r in sel])
                d = (real.mean() - frozen.mean()) / real.std()
                cells.append(f"{name.split(' (')[0]}: d {d:.2f} N {int(np.ceil((2.8 / max(d, 1e-9)) ** 2)) if d > 0 else 'inf'}")
            lines.append(f"  {m:6s} noise {sigma}: " + "   ".join(cells))
    text = "\n".join(lines)
    Path(str(out) + "_summary.txt").write_text(text + "\n")
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, axes = plt.subplots(2, len(maps), figsize=(4.4 * len(maps), 7.6), squeeze=False)
    for j, m in enumerate(maps):
        ax = axes[0, j]
        for sigma, colour in zip(SIGMAS, ("#1f2933", "#e76f51")):
            ns = range(2, 10)
            ax.plot(ns, [100 * s[(m, sigma, f"even {n}")]["tpr"] for n in ns], "o-", color=colour, label=f"noise {sigma}")
        ax.axhline(80, color="#9aa5b1", linewidth=0.8)
        ax.set_title(f"{m}: improving learners detected (5% false positives)", fontsize=8)
        ax.set_xlabel("number of tests, evenly spaced 30 to 270 s")
        ax.set_ylim(0, 100)
        ax = axes[1, j]
        names = [n for n in SCHEDULES if n.endswith(")") and n.startswith(("shipped", "early 5", "late 5", "ends 5", "first half", "second half"))]
        for k, (sigma, colour) in enumerate(zip(SIGMAS, ("#1f2933", "#e76f51"))):
            ax.barh(np.arange(len(names)) + 0.2 * (k - 0.5) * 2, [100 * s[(m, sigma, n)]["tpr"] for n in names], 0.38, color=colour, label=f"noise {sigma}")
        ax.set_yticks(range(len(names)))
        ax.set_yticklabels([n.split(" (")[0] + " (" + n.split(" (")[1] for n in names], fontsize=6)
        ax.set_xlim(0, 100)
        ax.set_xlabel("improving learners detected (%)")
        ax.set_title(f"{m}: timing of 5 tests", fontsize=8)
    axes[0, 0].legend(fontsize=7)
    fig.tight_layout()
    fig.savefig(str(out) + ".png", dpi=140)
    return text


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("command", choices=["run", "report"])
    ap.add_argument("--runs", default=str(cl.ROOT / "results" / "cx2_learners_diag"))
    ap.add_argument("--draws", type=int, default=10)
    ap.add_argument("--workers", type=int, default=14)
    ap.add_argument("--out", default=str(figure_paths.figure_path("value_maps", "cx2_learning_detect")))
    a = ap.parse_args(argv)
    cx2_maps.use_diagonal()
    out = Path(a.out)
    if a.command == "run":
        run(a.runs, a.draws, a.workers, out)
    with open(out.with_suffix(".csv")) as f:
        rows = list(csv.DictReader(f))
    with open(str(out) + "_tracking.csv") as f:
        track = list(csv.DictReader(f))
    print(report(rows, track, out))
    print(str(out) + ".png")


if __name__ == "__main__":
    main()
