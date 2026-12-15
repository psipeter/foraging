"""What the CX2 battery says about learners (plan: docs/CX2_IDENTIFIABILITY_PLAN.md, section 8; PI, 2026-12-11): learning and its limit, the separability of a learner's representation, and whether the five tests can tell a learner still learning from one that has stopped.

    ./venv/bin/python scripts/cx2_learner_analysis.py analyse [--runs results/cx2_learners] [--sigmas 0.1 0.25 0.5] [--workers 14] [--out figures/value_maps/cx2_learners]
    ./venv/bin/python scripts/cx2_learner_analysis.py report [--out ...]         (tables and figure from a written analysis)

Input: the runs of `cx2_learners.py` (a critic read out at every test of a 1200 s episode, and on the battery's items at the five session tests). Per run and decision-noise level sigma (units of the SD of the learner's own predictions over the plane):
    the learner answers the shipped battery (the grid: the 8 highest noisy predictions; a pair: the higher noisy prediction; ties random), scored by the game's rules (grid 0 to 150, pairs 10 each up to 150);
    the responses are fitted as in parts 1 and 2: each occasion alone (the five-parameter belief family of `cx2_recovery`), the pooled five, and the four models of `cx2_confusion` (none, weights, separable, displaced) on the prefixes of 1 to 5 occasions;
    the ground truth: the critic's correlation with the true map over the lattice at every test, and its own fit to the family (dx, dy, rho, lam by maximising the correlation) at the session tests.
Labels (thresholds `STILL` and `CONVERGED`, the PI's to set): a run is *still learning* if the critic's correlation with the truth in the last 5 tests of the long run exceeds the one at 270 s by more than 0.05, and *converged wrong* if it is not still learning and that
long-run correlation is under 0.95. Representation: delta and gp_add are separable, delta2d and gp2d combined. The report gives, per map: the learning curves (grid and pair points per occasion, the slope with a 95% interval over runs, the plateau as a share of the 300 points of a test, the critic's
correlation at 270 s and in the long run), the recovery of the representation (the AUC of the pooled lam estimate and of the evidence for "separable" against "none" for separable against combined learners, by prefix), the dynamics (the AUC and a split-half rule for each candidate feature against "still learning" and
"converged wrong", the tracking error of the per-occasion fits against the critic's own fit) and, as the method's own check, the same features on scripted learners whose lam rises from 0 to 1 with a time constant tau. Writes `<out>.csv` (a row per run and sigma), `<out>_scripted.csv` and `<out>_summary.txt`.
Exploratory: nothing is recorded in the results database.
"""

import argparse
import csv
import json
from multiprocessing import Pool
from pathlib import Path

import numpy as np
from scipy.optimize import minimize

import cx2_confusion as cc
import cx2_learners as cl
import cx2_pool as pool
import cx2_recovery as rec
import figure_paths
import selection

SIGMAS = (0.1, 0.25, 0.5)
STILL = 0.05
CONVERGED = 0.95
TIE = selection.TIE_TOLERANCE
K = 8
GRID_POINTS, PAIR_POINTS, CAP = 150.0, 10.0, 150.0
TAUS = (60.0, 150.0, 300.0, 1000.0)                 # the scripted learners' time constants, seconds
LONG_TESTS = 5                                       # the long run's asymptote: the mean over its last tests
SESSION_INDEX = [int(t / cl.EVERY) - 1 for t in cl.SESSION_TIMES]


def corr(a, b):
    a, b = np.asarray(a, float), np.asarray(b, float)
    if a.std() < 1e-12 or b.std() < 1e-12:
        return 0.0
    return float(np.corrcoef(a, b)[0, 1])


def auc(score, label):
    """The probability that a random positive run has a higher score than a random negative one (ties count half); nan when a class is empty."""
    score, label = np.asarray(score, float), np.asarray(label, bool)
    keep = ~np.isnan(score)                                                  # a feature that is not defined for a run (a scripted learner has no game score) is left out
    score, label = score[keep], label[keep]
    pos, neg = score[label], score[~label]
    if len(pos) == 0 or len(neg) == 0:
        return float("nan")
    greater = (pos[:, None] > neg[None, :]).sum() + 0.5 * (pos[:, None] == neg[None, :]).sum()
    return float(greater / (len(pos) * len(neg)))


def load_runs(path):
    runs = []
    for f in sorted(Path(path).glob("*.npz")):
        z = np.load(f)
        run = {k: z[k] for k in z.files if k != "meta"}
        run["meta"] = json.loads(str(z["meta"]))
        runs.append(run)
    return runs


# ---------------------------------------------------------------- answering the battery

def answer(run, sigma, rng):
    """The responses of a learner to the five occasions: (picks (5, 81) 0 / 1, answers (5, 16) 1 = the left bush), and their points: (grid points (5,), pair points (5,))."""
    lattice = run["lattice"]
    picks, answers, grid_pts, pair_pts = np.zeros((5, 81)), np.zeros((5, 16)), np.zeros(5), np.zeros(5)
    for o, n in enumerate(SESSION_INDEX):
        s = sigma * lattice[n].std()
        noisy = run["nodes"][o] + rng.normal(0.0, s, 81) + 1e-9 * rng.random(81)
        top = np.argsort(-noisy, kind="stable")[:K]
        picks[o, top] = 1.0
        left = run["left"][o] + rng.normal(0.0, s, 16) + 1e-9 * rng.standard_normal(16)
        right = run["right"][o] + rng.normal(0.0, s, 16) + 1e-9 * rng.standard_normal(16)
        answers[o] = (left > right).astype(float)
        values = run["node_values"][o]
        grid_pts[o] = selection.top_k_score(values[top], values, K, GRID_POINTS)
        picked = np.where(answers[o] == 1.0, run["left_values"][o], run["right_values"][o])
        other = np.where(answers[o] == 1.0, run["right_values"][o], run["left_values"][o])
        pair_pts[o] = min(PAIR_POINTS * float(np.sum(picked >= other - TIE)), CAP)
    return (picks, answers), grid_pts, pair_pts


# ---------------------------------------------------------------- the fits

def features(model, data, with_prefixes=True, lean=False):
    """Per-occasion fits, the pooled fit and the model comparison on the prefixes of 1 to 5 occasions (BIC of each of cx2_confusion's models). `lean` (PI, 2026-12-14: dynamics dropped as a goal) skips the per-occasion fits and the lam variants."""
    out = {}
    for o in (() if lean else range(5)):
        hat, sigma_hat, ll = model.fit(data, occasions=1, start=o)
        out[f"lam_{o}"], out[f"rho_{o}"], out[f"shift_{o}"], out[f"sig_{o}"] = float(hat[3]), float(hat[2]), float(np.hypot(hat[0], hat[1])), sigma_hat
    hat, sigma_hat, ll = model.fit(data)
    out.update({"lam_pooled": float(hat[3]), "rho_pooled": float(hat[2]), "shift_pooled": float(np.hypot(hat[0], hat[1])), "sig_pooled": sigma_hat})
    if with_prefixes:
        for k in range(1, 6):
            bic = {}
            for name, fixed in cc.MODELS.items():
                if name == "weights" and not cc.applicable(model.map, "weights"):
                    continue
                _, _, ll = model.fit(data, fixed=fixed, occasions=k)
                bic[name] = -2.0 * ll + cc.FREE[name] * np.log(97 * k)
                out[f"bic_{name}_{k}"] = float(bic[name])
            best = min(bic, key=bic.get)
            out[f"win_{k}"] = best if best != "none" and bic["none"] - bic[best] >= cc.MARGIN else "none"
        if lean:
            return out
        perm = np.random.default_rng(0).permutation(16)                      # a fixed random order of the pairs of every occasion
        lam = lambda **subset: float(model.fit(data, **subset)[0][3])
        for k in range(1, 5):                                                # the pooled lam from the first k occasions and from the last k (the fifth is `lam_pooled`)
            out[f"lam_prefix_{k}"], out[f"lam_last_{k}"] = lam(occ=list(range(k))), lam(occ=list(range(5 - k, 5)))
        out["lam_prefix_5"] = out["lam_last_5"] = out["lam_pooled"]
        for n in (4, 8):
            out[f"lam_pairs_{n}"] = lam(pair_idx=sorted(int(i) for i in perm[:n]))
        out["lam_pairs_16"] = out["lam_pooled"]
        out["lam_grid_only"], out["lam_pairs_only"] = lam(pairs=False), lam(grid=False)
    return out


def critic_fit(model, lattice_pred):
    """The critic's own belief in the family: (dx, dy, rho, lam) maximising the correlation with the lattice prediction, and that correlation."""
    pts = cl.lattice_points()
    best = None
    for start in ((0.0, 0.0, 0.0, 1.0), (0.0, 0.0, 0.0, 0.0)):
        run = minimize(lambda x: -corr(model.values(np.array([[x[0], x[1], x[2], x[3]]]), pts)[0], lattice_pred), start, method="Nelder-Mead",
                       options={"xatol": 1e-3, "fatol": 1e-4, "maxiter": 300})
        if best is None or run.fun < best.fun:
            best = run
    return best.x, float(-best.fun)


def labels(correlation):
    """(r at 270 s, the long run's asymptote, still learning, converged wrong) from the critic's correlation with the truth at each of the 39 tests."""
    r270, r_inf = float(correlation[SESSION_INDEX[-1]]), float(np.mean(correlation[-LONG_TESTS:]))
    still = r_inf - r270 > STILL
    return r270, r_inf, still, (not still) and r_inf < CONVERGED


def analyse_run(job):   # job = (run, sigmas, lean)
    """The rows (one per decision-noise level) of one run: the labels and the critic's own fit once, the answers and fits per sigma (the prefix comparison at sigma 0.25 only)."""
    run, sigmas, lean = job
    meta = run["meta"]
    model = rec.model(meta["map"])
    truth = model.terms.value(cl.lattice_points())
    correlation = np.array([corr(p, truth) for p in run["lattice"]])
    r270, r_inf, still, wrong = labels(correlation)
    base = {"learner": meta["learner"], "map": meta["map"], "seed": meta["seed"], "rep": meta["rep"], "separable": float(meta["learner"] in cl.SEPARABLE), "r270": r270, "r_inf": r_inf, "still": float(still), "wrong": float(wrong),
            "points_300": meta["points_300"]}
    for o, n in enumerate(SESSION_INDEX):
        x, _ = critic_fit(model, run["lattice"][n])
        base[f"critic_lam_{o}"], base[f"critic_rho_{o}"], base[f"critic_shift_{o}"], base[f"critic_r_{o}"] = float(x[3]), float(x[2]), float(np.hypot(x[0], x[1])), float(correlation[n])
    rows = []
    for sigma in sigmas:
        rng = np.random.default_rng(pool.seed_of("learner", meta["learner"], meta["session"], meta["seed"], meta["rep"], sigma))
        data, grid_pts, pair_pts = answer(run, sigma, rng)
        row = {**base, "sigma": sigma}
        for o in range(5):
            row[f"grid_{o}"], row[f"pairs_{o}"] = float(grid_pts[o]), float(pair_pts[o])
        row.update(features(model, data, abs(sigma - 0.25) < 1e-9, lean))
        rows.append(row)
    return rows


# ---------------------------------------------------------------- scripted learners (the method's own check)

def scripted(map_name, tau, sigma, rep):
    """A learner whose lam rises 1 - exp(-t / tau) from additive to the truth (everything else true): (the row of `analyse_run`'s labels and features, with the true lam)."""
    model = rec.model(map_name)
    rng = np.random.default_rng(pool.seed_of("scripted", map_name, tau, sigma, rep))
    lam = 1.0 - np.exp(-np.asarray(cl.SESSION_TIMES) / tau)
    picks, answers = np.zeros((5, 81)), np.zeros((5, 16))
    for o in range(5):
        p, a = model.respond(np.array([0.0, 0.0, 0.0, lam[o]]), sigma, rng)
        picks[o], answers[o] = p[o], a[o]
    row = {"map": map_name, "tau": tau, "sigma": sigma, "rep": rep, "still": float(1.0 - lam[-1] > STILL), "wrong": 0.0, "separable": 0.0}
    for o in range(5):
        row[f"critic_lam_{o}"] = float(lam[o])
    row.update(features(model, (picks, answers), with_prefixes=False))
    return row


def _scripted(job):
    return scripted(*job)


# ---------------------------------------------------------------- the analysis

def analyse(runs_dir, sigmas, workers, out, with_scripted=True, lean=False):
    runs = load_runs(runs_dir)
    jobs = [(run, tuple(sigmas), lean) for run in runs]
    with_scripted = with_scripted and not lean
    print(f"{len(runs)} runs x {len(sigmas)} noise levels", flush=True)
    with Pool(workers) as p:
        rows = [row for batch in p.imap_unordered(analyse_run, jobs, chunksize=1) for row in batch]
        srows = []
        if with_scripted:
            sjobs = [(m, tau, 0.25, r) for m in ("medium", "hard") for tau in TAUS for r in range(20)]
            srows = list(p.imap_unordered(_scripted, sjobs, chunksize=2))
    for name, table in ((out, rows), (str(out) + "_scripted", srows)):
        if table:
            keys = sorted({k for r in table for k in r}, key=lambda k: (k not in ("learner", "map", "seed", "rep", "sigma", "tau"), k))
            with open(Path(name).with_suffix(".csv"), "w", newline="") as f:
                w = csv.DictWriter(f, fieldnames=keys)
                w.writeheader()
                w.writerows(sorted(table, key=lambda r: (r["map"], r.get("learner", ""), r.get("tau", 0), r["sigma"], r.get("seed", 0), r["rep"])))


def read(path):
    with open(path) as f:
        return [{k: (v if k in ("learner", "map") or k.startswith("win_") else float(v) if v != "" else float("nan")) for k, v in r.items()} for r in csv.DictReader(f)]


def auc_gain(rows, feature_a, feature_b, flag, value, boots=400, seed=0):
    """(AUC of a, AUC of b, b - a, 95% bootstrap interval of the difference) for telling the runs with `flag` == `value` from the others, a higher feature meaning a positive. The bootstrap resamples worlds (a world's runs
    share their critics: the learners are deterministic, so a repetition differs only in the decision noise), not runs."""
    a = np.array([r[feature_a] for r in rows])
    b = np.array([r[feature_b] for r in rows])
    y = np.array([r[flag] == value for r in rows])
    worlds = np.array([r["seed"] for r in rows])
    members = {w: np.flatnonzero(worlds == w) for w in np.unique(worlds)}
    keys = list(members)
    rng = np.random.default_rng(seed)
    diffs = []
    for _ in range(boots):
        i = np.concatenate([members[keys[j]] for j in rng.integers(0, len(keys), len(keys))])
        da, db = auc(a[i], y[i]), auc(b[i], y[i])
        if da == da and db == db:
            diffs.append(db - da)
    lo, hi = (float(np.quantile(diffs, 0.025)), float(np.quantile(diffs, 0.975))) if diffs else (float("nan"), float("nan"))
    return auc(a, y), auc(b, y), auc(b, y) - auc(a, y), lo, hi


def slope(y):
    """The least-squares slope of y against the occasion number."""
    x = np.arange(len(y))
    return float(np.polyfit(x, y, 1)[0])


def interval(values):
    v = np.asarray(values, float)
    v = v[~np.isnan(v)]
    if len(v) < 3:
        return float("nan"), float("nan")
    half = 1.96 * v.std(ddof=1) / np.sqrt(len(v))
    return float(v.mean() - half), float(v.mean() + half)


def split_rule(rows, feature, label):
    """A threshold on `feature` chosen on the runs of the first half of the worlds (by seed) and scored on the second half: the balanced accuracy there (nan when a class is missing)."""
    seeds = sorted({r["seed"] for r in rows})
    fit_seeds = set(seeds[::2])
    fit = [r for r in rows if r["seed"] in fit_seeds]
    test = [r for r in rows if r["seed"] not in fit_seeds]
    if not fit or not test:
        return float("nan")
    x, y = np.array([r[feature] for r in fit]), np.array([r[label] for r in fit], bool)
    if y.all() or not y.any():
        return float("nan")
    best = (-1.0, 0.0, 1)
    levels = np.unique(x)
    for thr in np.concatenate([[levels[0] - 1.0], (levels[:-1] + levels[1:]) / 2.0, [levels[-1] + 1.0]]):          # thresholds between the observed values
        for sign in (1, -1):
            pred = sign * (x - thr) > 0
            bal = 0.5 * (pred[y].mean() + (~pred[~y]).mean())
            if bal > best[0]:
                best = (bal, thr, sign)
    _, thr, sign = best
    xt, yt = np.array([r[feature] for r in test]), np.array([r[label] for r in test], bool)
    if yt.all() or not yt.any():
        return float("nan")
    pred = sign * (xt - thr) > 0
    return float(0.5 * (pred[yt].mean() + (~pred[~yt]).mean()))


def derived(row):
    """The candidate features of the dynamics analysis, from the per-occasion fits and scores."""
    nan = float("nan")
    total = [row[f"grid_{o}"] + row[f"pairs_{o}"] for o in range(5)] if "grid_0" in row else None             # (a scripted learner has no game scores)
    row["f_score_slope"] = slope(total) if total else nan
    row["f_score_late"] = float(np.mean(total[3:]) - np.mean(total[1:3])) if total else nan
    if "lam_0" not in row:                                                                                  # (a lean analysis has no per-occasion fits)
        return row
    row["f_lam_slope"] = slope([row[f"lam_{o}"] for o in range(5)])
    row["f_lam_late"] = float(np.mean([row[f"lam_{o}"] for o in (3, 4)]) - np.mean([row[f"lam_{o}"] for o in (1, 2)]))
    row["f_sig_slope"] = slope([row[f"sig_{o}"] for o in range(5)])
    row["f_lam_last"] = row["lam_4"]
    row["f_score_last"] = total[4] if total else nan
    return row


FEATURES = ("f_score_slope", "f_score_late", "f_lam_slope", "f_lam_late", "f_sig_slope", "f_lam_last", "f_score_last")


def report(rows, srows, out):
    rows = [derived(dict(r)) for r in rows]
    srows = [derived(dict(r)) for r in srows]
    lines = ["CX2 learners: what the battery says (decision noise sigma = 0.25 of the learner's prediction SD unless stated; runs = worlds x repetitions)", ""]
    maps = [m for m in ("easy", "medium", "hard") if any(r["map"] == m for r in rows)]
    learners = [l for l in cl.LEARNERS if any(r["learner"] == l for r in rows)]
    lines.append("== (a) learning: points per occasion (grid 0-150 / pairs 0-150), slope per occasion with its 95% interval, the share of the 300 at the last occasion; the critic's correlation with the truth at 270 s and in the long run")
    for m in maps:
        for l in learners:
            rs = [r for r in rows if r["map"] == m and r["learner"] == l and r["sigma"] == 0.25]
            if not rs:
                continue
            g = [np.mean([r[f"grid_{o}"] for r in rs]) for o in range(5)]
            p = [np.mean([r[f"pairs_{o}"] for r in rs]) for o in range(5)]
            sl = interval([slope([r[f"grid_{o}"] + r[f"pairs_{o}"] for o in range(5)]) for r in rs])
            lines.append(f"  {m:6s} {l:8s} n={len(rs):3d}  grid " + " ".join(f"{x:5.1f}" for x in g) + " | pairs " + " ".join(f"{x:5.1f}" for x in p) + f" | slope {np.mean([slope([r[f'grid_{o}'] + r[f'pairs_{o}'] for o in range(5)]) for r in rs]):+.1f} [{sl[0]:+.1f}, {sl[1]:+.1f}] | last {100 * (g[4] + p[4]) / 300:.0f}% | critic r {np.mean([r['r270'] for r in rs]):.2f} -> {np.mean([r['r_inf'] for r in rs]):.2f}")
    lines += ["", "== (b) separable against combined learners: AUC of the pooled lam estimate (higher lam = combined) and of the evidence for 'separable' over 'none' (BIC none - BIC separable, higher = separable), by sigma; chance 0.5"]
    for m in maps:
        for sigma in SIGMAS:
            rs = [r for r in rows if r["map"] == m and r["sigma"] == sigma]
            if not rs:
                continue
            lam = auc([r["lam_pooled"] for r in rs], [r["separable"] == 0 for r in rs])
            evidence = [r["bic_none_5"] - r["bic_separable_5"] for r in rs if "bic_separable_5" in r and r["bic_separable_5"] == r["bic_separable_5"]]
            ev = auc(evidence, [r["separable"] == 1 for r in rs if "bic_separable_5" in r and r["bic_separable_5"] == r["bic_separable_5"]]) if evidence else float("nan")
            lines.append(f"  {m:6s} noise {sigma:<4} lam_pooled {lam:.2f}   evidence(separable) {ev:.2f}   n={len(rs)}")
    lines += ["", "   by the number of occasions pooled (noise 0.25): AUC of the evidence for 'separable'"]
    for m in maps:
        rs = [r for r in rows if r["map"] == m and r["sigma"] == 0.25]
        cells = []
        for k in range(1, 6):
            ok = [r for r in rs if f"bic_separable_{k}" in r and r[f"bic_separable_{k}"] == r[f"bic_separable_{k}"]]
            cells.append(f"k={k} {auc([r[f'bic_none_{k}'] - r[f'bic_separable_{k}'] for r in ok], [r['separable'] == 1 for r in ok]):.2f}" if ok else f"k={k} n/a")
        lines.append(f"  {m:6s} " + "  ".join(cells))
    lines += ["", "   the model each learner wins on the five pooled occasions (noise 0.25): share none / weights / separable / displaced"]
    for m in maps:
        for l in learners:
            rs = [r for r in rows if r["map"] == m and r["learner"] == l and r["sigma"] == 0.25]
            if rs:
                lines.append(f"  {m:6s} {l:8s} " + " ".join(f"{np.mean([r['win_5'] == c for r in rs]):.2f}" for c in cc.MODELS))
    lines += ["", "== (d) returns to more tests and samples (noise 0.25): the AUC of the pooled lam for combined against separable learners as occasions are added (first k, and the last k), the gain of each step with a 95% bootstrap interval over runs, and with fewer pairs or no grid / no pairs",
              "   a step whose interval includes zero has flattened; one that excludes it by a margin is still paying"]
    for m in maps:
        rs = [r for r in rows if r["map"] == m and r["sigma"] == 0.25 and "lam_prefix_1" in r and r["lam_prefix_1"] == r["lam_prefix_1"]]
        if len(rs) < 10:
            continue
        for kind in ("prefix", "last"):
            cells = [f"k={k} {auc([r[f'lam_{kind}_{k}'] for r in rs], [r['separable'] == 0 for r in rs]):.2f}" for k in range(1, 6)]
            steps = []
            for k in range(1, 5):
                a, b, d, lo, hi = auc_gain(rs, f"lam_{kind}_{k}", f"lam_{kind}_{k + 1}", "separable", 0)
                steps.append(f"{k}->{k + 1} {d:+.2f} [{lo:+.2f},{hi:+.2f}]")
            lines.append(f"  {m:6s} {kind:6s} AUC " + "  ".join(cells) + "  | gain " + "  ".join(steps))
        pairs = [f"{n} pairs {auc([r[f'lam_pairs_{n}'] for r in rs], [r['separable'] == 0 for r in rs]):.2f}" for n in (4, 8, 16)]
        lines.append(f"  {m:6s} samples at 5 occasions: " + "  ".join(pairs) + f"  grid only {auc([r['lam_grid_only'] for r in rs], [r['separable'] == 0 for r in rs]):.2f}  pairs only {auc([r['lam_pairs_only'] for r in rs], [r['separable'] == 0 for r in rs]):.2f}  (n={len(rs)} runs)")
    dynamic = any("f_lam_slope" in r for r in rows)
    lines += ["", "== (e) the representation against the critic's own fitted interaction (noise 0.25): per learner the mean critic lam at the fifth occasion, the critic's correlation with the truth and the battery's pooled lam; then per map how the battery's lam tracks the critic's (Pearson r) and the AUC of the critic's lam for the label combined"]
    for m in maps:
        for l in learners:
            rs = [r for r in rows if r["map"] == m and r["learner"] == l and r["sigma"] == 0.25]
            if rs:
                lines.append(f"  {m:6s} {l:8s} critic lam {np.mean([r['critic_lam_4'] for r in rs]):+.2f}  critic r {np.mean([r['critic_r_4'] for r in rs]):.2f}  battery lam {np.mean([r['lam_pooled'] for r in rs]):+.2f}")
        rs = [r for r in rows if r["map"] == m and r["sigma"] == 0.25]
        if rs:
            lines.append(f"  {m:6s} battery lam against critic lam: r = {corr([r['lam_pooled'] for r in rs], [r['critic_lam_4'] for r in rs]):.2f};  AUC of the critic's lam for combined {auc([r['critic_lam_4'] for r in rs], [r['separable'] == 0 for r in rs]):.2f}")
    lines += ["", "== (c) dynamics: the labels, then each feature's AUC for 'still learning' and 'converged wrong' and the split-half balanced accuracy of a threshold on it (noise 0.25; nan = a class is missing)"] if dynamic else []
    for m in (maps if dynamic else []):
        rs = [r for r in rows if r["map"] == m and r["sigma"] == 0.25]
        if not rs:
            continue
        lines.append(f"  {m}: {len(rs)} runs, still learning {sum(r['still'] for r in rs):.0f}, converged wrong {sum(r['wrong'] for r in rs):.0f}")
        for label in ("still", "wrong"):
            lines.append(f"     {label:6s} " + "  ".join(f"{f[2:]} {auc([r[f] for r in rs], [r[label] == 1 for r in rs]):.2f}/{split_rule(rs, f, label):.2f}" for f in FEATURES))
    lines += ["", "   tracking: median absolute error of each per-occasion fit against the critic's own fit at that test (noise 0.25)"] if dynamic else []
    for m in (maps if dynamic else []):
        rs = [r for r in rows if r["map"] == m and r["sigma"] == 0.25]
        if rs:
            err = lambda a, b: float(np.nanmedian([abs(r[f"{a}_{o}"] - r[f"{b}_{o}"]) for r in rs for o in range(5)]))
            lines.append(f"  {m:6s} lam {err('lam', 'critic_lam'):.2f}   rho {err('rho', 'critic_rho'):.2f}   shift {err('shift', 'critic_shift'):.2f}")
    if srows:
        lines += ["", "== the method's own check: scripted learners whose lam rises 1 - exp(-t / tau) (noise 0.25; 20 each): tau, the true lam at 270 s, the share the lam trend calls improving, the median fitted lam at occasions 1 to 5"]
        for m in ("medium", "hard"):
            for tau in TAUS:
                rs = [r for r in srows if r["map"] == m and r["tau"] == tau]
                if rs:
                    lines.append(f"  {m:6s} tau {tau:6.0f}  true lam(270) {rs[0]['critic_lam_4']:.2f}  still learning {rs[0]['still']:.0f}  fitted lam " + " ".join(f"{np.median([r[f'lam_{o}'] for r in rs]):.2f}" for o in range(5)) + f"  mean lam slope {np.mean([r['f_lam_slope'] for r in rs]):+.3f}")
            both = [r for r in srows if r["map"] == m]
            lines.append(f"  {m:6s} AUC for 'still learning' over all tau: " + "  ".join(f"{f[2:]} {auc([r[f] for r in both], [r['still'] == 1 for r in both]):.2f}" for f in FEATURES))
    Path(str(out) + "_summary.txt").write_text("\n".join(lines) + "\n")
    return "\n".join(lines)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("command", choices=["analyse", "report"])
    ap.add_argument("--runs", default=str(cl.ROOT / "results" / "cx2_learners"))
    ap.add_argument("--sigmas", type=float, nargs="*", default=list(SIGMAS))
    ap.add_argument("--workers", type=int, default=14)
    ap.add_argument("--lean", action="store_true", help="skip the per-occasion fits, the lam variants and the scripted learners (dynamics is not a goal)")
    ap.add_argument("--out", default=str(figure_paths.figure_path("value_maps", "cx2_learners")))
    a = ap.parse_args(argv)
    out = Path(a.out)
    if a.command == "analyse":
        analyse(a.runs, tuple(a.sigmas), a.workers, out, lean=a.lean)
    srows = read(str(out) + "_scripted.csv") if Path(str(out) + "_scripted.csv").exists() else []
    print(report(read(out.with_suffix(".csv")), srows, out))


if __name__ == "__main__":
    main()
