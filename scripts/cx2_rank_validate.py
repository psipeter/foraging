"""R2 and R3 of the rank-4 plan (PI, 2026-12-15; docs/RANK_PROBES_PLAN.md): do the six rank-4 probes of the shipped battery read the learners, against the shipped pairs, and which probes carry the information?

    ./venv/bin/python scripts/cx2_rank_validate.py [--runs results/cx2_learners_diag] [--draws 5] [--workers 8] [--out figures/value_maps/cx2_rank_validate]

Input: the saved critics of the four learners (`cx2_learners.py run --maps diagonal`: delta and gp_add are separable, delta2d and gp2d can hold an interaction; 20 worlds per map), each read at the five session tests (30, 90, 150, 210, 270 s). A participant answers the occasion's six probes of `cx2_rank_items`
(occasion k at the k-th test time) by ranking the critic's values at the four bushes plus independent noise (0.25 or 0.5 of the SD of the critic's predictions, as `cx2_learning_detect`); the shipped format is the 9 x 9 grid and the 16 pairs of the same critic and noise (`cx2_learning_detect.points_of_test`).
Reported per map and noise level:
  detection   the share of improving learners (critic quality up by 0.10 or more from the first to the last test) whose points trend is above the 95th percentile of frozen participants (the critic held at the middle test), for: the shipped battery (grid + pairs), the new one (grid + rank sets, 4 points a correct pair of the six) and the rank sets alone.
  separable vs joint   the AUC of telling the learners that can hold an interaction from those that cannot, from each landmark measure (share of its designed contrasts ranked correctly), their mean, and the pairs where the additive belief disagrees with the truth, over all five tests and over the last three.
  probes     (R2) per probe of the plan: that probe's AUC for separable vs joint over the last three tests, and the correlation of its points with the critic's quality: which probes carry the information, and which repeat another.
Writes `<out>.csv` (a row per participant), `<out>_summary.txt` and `<out>.png`. Exploratory: nothing is recorded in the results database.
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
from scipy.interpolate import RegularGridInterpolator

import cx2_items
import cx2_learners as cl
import cx2_learning_detect as cld
import cx2_maps
import cx2_pool as pool
import cx2_rank_items as ri
import cx2_recovery as rec
import figure_paths

MAPS = ("easy", "medium", "hard")
SIGMAS = (0.25, 0.5)
TIMES = (30, 90, 150, 210, 270)
MEASURES = ("peak order", "decoy", "gradient", "interaction", "anchor")
RANK_POINTS, TIE = 4.0, 0.005
AXIS = np.linspace(0.0, 1.0, cl.LATTICE_N)
_CACHE = {}


def items_of(name):
    """(rank occasions, the disagreement flags of the bank's pairs) of a map on the diagonal maps, built once per process."""
    if name not in _CACHE:
        occasions = ri.build_map(name)
        cx2_maps.use_diagonal()
        rec.model.cache_clear()
        disagree = np.array([[p["additive_belief_disagrees"] for p in occ["pairs"]] for occ in cx2_items.build(name, cl.BANK)])
        _CACHE[name] = (occasions, disagree)
    return _CACHE[name]


def answer(run, ti, o, sigma, occasions, rng, interp):
    """One occasion's rank answers: per probe, (correct pairs of six, {measure: [correct flags]}, the points of the probe)."""
    sd = sigma * run["lattice"][ti].std()
    out = []
    for probe in occasions[o]["probes"]:
        items = np.array(probe["items"])
        belief = interp(items) + rng.normal(0.0, sd, 4)
        rank = np.empty(4, dtype=int)
        rank[np.argsort(-belief, kind="stable")] = np.arange(4)
        true = np.array(probe["true"])
        correct = sum(1 for i in range(4) for j in range(i + 1, 4) if abs(true[i] - true[j]) >= TIE and (rank[i] < rank[j]) == (true[i] > true[j]))
        flags = {}
        for better, worse, m in probe["contrasts"]:
            flags.setdefault(m, []).append(float(rank[better] < rank[worse]))
        out.append((correct, flags))
    return out


def one(job):
    path, draws = job
    z = np.load(path)
    run = {k: z[k] for k in z.files if k != "meta"}
    meta = json.loads(str(z["meta"]))
    name, learner = meta["map"], meta["learner"]
    occasions, disagree = items_of(name)
    truth = rec.model(name).terms.value(cl.lattice_points())
    quality = np.array([cld.corr(p, truth) for p in run["lattice"]])
    tis = [cld.tidx(t) for t in TIMES]
    dq = float(quality[tis[-1]] - quality[tis[0]])
    mid = tis[len(tis) // 2]
    rng = np.random.default_rng(pool.seed_of("rank_validate", learner, name, meta["seed"]))
    rows = []
    lattice = lambda ti: RegularGridInterpolator((AXIS, AXIS), run["lattice"][ti].reshape(cl.LATTICE_N, cl.LATTICE_N), bounds_error=False, fill_value=None)
    interps = {ti: lattice(ti) for ti in set(tis)}
    for sigma in SIGMAS:
        for d in range(draws):
            row = {"map": name, "learner": learner, "joint": int(learner not in cl.SEPARABLE), "seed": meta["seed"], "sigma": sigma, "draw": d, "dq": dq}
            for tag, frozen_at in (("", None), ("_frozen", mid)):
                grid_pair, grid_rank, rank_only, per_probe = [], [], [], []
                share, pair_flags = [], []
                for o, ti in enumerate(tis):
                    t = ti if frozen_at is None else frozen_at
                    old = cld.points_of_test(run, ti, o, sigma, rng, frozen_at=frozen_at)
                    got = answer(run, t, o, sigma, occasions, rng, interps[t])
                    points = RANK_POINTS * sum(c for c, _ in got)
                    sd = sigma * run["lattice"][t].std()
                    grid_pair.append(old)
                    rank_only.append(points)
                    per_probe.append([RANK_POINTS * c for c, _ in got])
                    share.append([f for _, f in got])
                    left = run["bank_left"][t, o] + rng.normal(0.0, sd, 16)
                    right = run["bank_right"][t, o] + rng.normal(0.0, sd, 16)
                    first = left > right
                    picked = np.where(first, run["bank_left_values"][o], run["bank_right_values"][o])
                    other = np.where(first, run["bank_right_values"][o], run["bank_left_values"][o])
                    pair_flags.append((picked >= other - cld.TIE)[disagree[o]].astype(float))
                    grid_rank.append(grid_only(run, t, o, sigma, rng) + points)
                row["slope_old" + tag] = cld.slope(TIMES, grid_pair)
                row["slope_new" + tag] = cld.slope(TIMES, grid_rank)
                row["slope_rank" + tag] = cld.slope(TIMES, rank_only)
                if tag == "":
                    for last, key in ((0, "all"), (2, "last3")):
                        for m in MEASURES:
                            v = [x for o in range(last, 5) for f in share[o] for x in f.get(m, [])]
                            row[f"{m}_{key}"] = float(np.mean(v)) if v else float("nan")
                        v = [x for o in range(last, 5) for x in pair_flags[o]]
                        row[f"pairs_disagree_{key}"] = float(np.mean(v)) if v else float("nan")
                    for k in range(len(per_probe[0])):
                        row[f"probe{k}_last3"] = float(np.mean([per_probe[o][k] for o in range(2, 5)]))
                    row["qual_last"] = float(quality[tis[-1]])
                    row["rank_points_last"] = float(rank_only[-1])
            rows.append(row)
    return rows


def grid_only(run, ti, o, sigma, rng):
    s = sigma * run["lattice"][ti].std()
    noisy = run["bank_nodes"][ti, o] + rng.normal(0.0, s, 81) + 1e-9 * rng.random(81)
    top = np.argsort(-noisy, kind="stable")[: cld.K]
    values = run["bank_node_values"][o]
    return cld.selection.top_k_score(values[top], values, cld.K, cld.GRID_POINTS)


def auc(pos, neg):
    return cld.auc(pos, neg)


def detect(rows, m, sigma, key):
    sel = [r for r in rows if r["map"] == m and r["sigma"] == sigma]
    dq = np.array([r["dq"] for r in sel])
    real = np.array([r["slope_" + key] for r in sel])
    frozen = np.array([r["slope_" + key + "_frozen"] for r in sel])
    thr = float(np.quantile(frozen, 0.95))
    pos = dq >= cld.IMPROVE
    return float(np.mean(real[pos] > thr)) if pos.any() else float("nan"), int(pos.sum())


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--runs", default="results/cx2_learners_diag")
    ap.add_argument("--draws", type=int, default=5)
    ap.add_argument("--workers", type=int, default=8)
    ap.add_argument("--out", default=str(figure_paths.figure_path("value_maps", "cx2_rank_validate")))
    a = ap.parse_args(argv)
    files = sorted(Path(a.runs).glob("*.npz"))
    print(f"{len(files)} runs, {a.draws} draws", flush=True)
    with Pool(a.workers) as p:
        rows = [r for rs in p.imap_unordered(one, [(f, a.draws) for f in files], chunksize=2) for r in rs]
    path = Path(a.out + ".csv")
    path.parent.mkdir(parents=True, exist_ok=True)
    cols = sorted({k for r in rows for k in r})
    with open(path, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=cols)
        w.writeheader()
        w.writerows(rows)
    lines = ["R2 and R3: rank-4 probes against the shipped pairs, on the saved critics of four learners (delta, gp_add separable; delta2d, gp2d joint), the five session tests", ""]
    lines.append("detection of improving learners (critic quality up by >= 0.10), 5% false positives by construction: shipped (grid + pairs) | new (grid + rank sets) | rank sets alone")
    for m in MAPS:
        for sigma in SIGMAS:
            cells = [detect(rows, m, sigma, k) for k in ("old", "new", "rank")]
            lines.append(f"  {m:6s} noise {sigma}: " + " | ".join(f"{100 * x:4.0f}%" for x, _ in cells) + f"   (n improving {cells[0][1]})")
    lines += ["", "separable vs joint learners: AUC of each statistic (0.5 = no information), all five tests | last three"]
    keys = list(MEASURES) + ["pairs_disagree"]
    for m in MAPS:
        for sigma in SIGMAS:
            sel = [r for r in rows if r["map"] == m and r["sigma"] == sigma]
            cells = []
            for k in keys:
                out = []
                for seg in ("all", "last3"):
                    v = np.array([r.get(f"{k}_{seg}", np.nan) for r in sel])
                    j = np.array([r["joint"] for r in sel]) == 1
                    if np.isnan(v).all():
                        out.append(" n/a")
                    else:
                        out.append(f"{auc(v[j][~np.isnan(v[j])], v[~j][~np.isnan(v[~j])]):.2f}")
                cells.append(f"{k} {out[0]}|{out[1]}")
            comb = {}
            for seg in ("all", "last3"):
                v = np.array([np.nanmean([r[f"{k}_{seg}"] for k in ("interaction", "decoy", "peak order") if not np.isnan(r.get(f"{k}_{seg}", np.nan))] or [np.nan]) for r in sel])
                j = np.array([r["joint"] for r in sel]) == 1
                comb[seg] = auc(v[j], v[~j])
            lines.append(f"  {m:6s} noise {sigma}: " + "   ".join(cells) + f"   | mean(interaction, decoy, peak order) {comb['all']:.2f}|{comb['last3']:.2f}")
    lines += ["", "R2, per probe of the plan (slot k): AUC separable vs joint of the probe's points over the last three tests, and the correlation of those points with the critic's final quality (noise 0.25)"]
    for m in MAPS:
        sel = [r for r in rows if r["map"] == m and r["sigma"] == 0.25]
        j = np.array([r["joint"] for r in sel]) == 1
        q = np.array([r["qual_last"] for r in sel])
        cells = []
        for k, (kind, kw) in enumerate(ri.PLAN[m]):
            v = np.array([r[f"probe{k}_last3"] for r in sel])
            cells.append(f"{k + 1}.{kind}{'(' + str(kw.get('which', 'away' if kw.get('away') else 'roles' if kw.get('roles') else '')) + ')' if kw else ''} AUC {auc(v[j], v[~j]):.2f} r {cld.corr(v, q):+.2f}")
        lines.append(f"  {m:6s} " + "   ".join(cells))
    text = "\n".join(lines)
    Path(a.out + "_summary.txt").write_text(text + "\n")
    print(text)


if __name__ == "__main__":
    main()
