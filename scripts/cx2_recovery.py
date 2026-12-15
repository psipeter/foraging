"""Parameter recovery of the CX2 battery (plan: docs/CX2_IDENTIFIABILITY_PLAN.md, part 1; PI, 2026-12-11): can the shipped tests *estimate* a participant's best region, shape-to-colour weight ratio and amount of non-separable value?

    ./venv/bin/python scripts/cx2_recovery.py run [--maps easy medium hard] [--reps 30] [--workers 12] [--out figures/value_maps/cx2_recovery]
    ./venv/bin/python scripts/cx2_recovery.py report --out ...        (tables, figure and the pass checks from a written run)

The belief family (the ANOVA terms of the true map, `value_composition.decompose`, shifted by (dx, dy)):
    B(s, c) = mu + norm * (a f(s - dx, c - dy) + b g(...) + lam h(...)),   a = exp(rho / 2), b = exp(-rho / 2)   (rho = log of the shape-to-colour weight ratio; 0 = the true weights),
    norm keeps the belief's SD at the true map's when lam = 1 (as `cx2_pool` rescales a re-weighted belief), lam = 1 is the true interaction and 0 the additive part alone.
A participant is (theta = (dx, dy, rho, lam), sigma): independent noise of sd sigma x the map's SD on every query, answering the shipped battery (`cx2_items`: per occasion the 9 x 9 top-8 grid and 16 pairs, 5 occasions). The fit is maximum likelihood over all five
parameters (sigma continuous, the likelihoods of `cx2_tools`: a pair exactly, a grid by the same logistic approximation as the harness), started from a coarse grid on (dx, dy). Checks, per map and noise level:
    region        truth shifted by d = 0, 0.1, 0.2, 0.3 (a random direction): error of (dx, dy), error of the best bush of the fitted belief to the nearest best bush of the true one, likelihood-ratio test of (dx, dy) = 0
    weights       rho = +- log k for k = 1 (the true weights), 1.25, 1.5, 2: error of rho, LR test of rho = 0                (hard has no weights: not applicable)
    conjunction   lam = 0 (additive), 0.25, 0.5, 0.75, 1: error of lam, LR test of lam = 0                            (easy has no interaction: the negative control; its test must reject at the nominal rate only)
Every other parameter is fitted freely, so the tables are the joint recovery (the cost of the parameters trading off), and the correlation of the estimates at the truth is written. The LR tests are calibrated on their own null participants (95th percentile of
the LR of the participants who hold the null), the share above the chi-square critical value is reported beside it. Further runs at noise 0.25: ablations (grids only, pairs only, 3 occasions) and realism sweeps (5% lapses, a smooth per-participant
distortion of the belief of sd 0.5 sigma, correlation length 0.2, and a left-bush bias of 0.2 SD; the fit does not model them). Writes `<out>.csv` (a row per participant), `<out>_summary.csv`, `<out>_summary.txt`, `<out>.png` and `<out>_provenance.json`.
Exploratory: nothing is recorded in the results database.
"""

import argparse
import csv
import json
import subprocess
from datetime import date
from functools import lru_cache
from multiprocessing import Pool
from pathlib import Path

import numpy as np
from scipy.optimize import minimize
from scipy.special import expit, log_ndtr

import cx2_items
import cx2_maps
import cx2_pool as pool
import cx2_tools as tools
import figure_paths

SIGMAS = (0.1, 0.25, 0.5)
LEVELS = {"region": (0.0, 0.1, 0.2), "weights": (1.0, 1.25, 1.5), "conjunction": (0.0, 0.5, 1.0)}          # lean (a run is minutes): the null, the smallest and the middle error of each check; `--full` adds the larger ones
NULL_LEVEL = {"region": 0.0, "weights": 1.0, "conjunction": 0.0}
MIDDLE = {"region": 0.2, "weights": 1.5, "conjunction": 0.5}
NAMES = ("dx", "dy", "rho", "lam")
LOWER = np.array([-0.5, -0.5, -1.6, 0.0, np.log(0.03)])
UPPER = np.array([0.5, 0.5, 1.6, 1.5, np.log(1.5)])
SIGMA_START = np.logspace(np.log10(0.04), np.log10(1.2), 14)
CONDITIONS = {"base": {}, "lapse": {"lapse": 0.05}, "distorted": {"field": 0.5}, "biased": {"bias": 0.2}}
ABLATIONS = {"all": {}, "grids_only": {"pairs": False}, "pairs_only": {"grid": False}, "three_occasions": {"occasions": 3}}
CHI2_95 = {1: 3.841, 2: 5.991}
LR_FLOOR = 0.5                    # a likelihood-ratio statistic below this is optimiser noise: where a parameter has no effect (lam on easy) the true LR is 0 and the calibrated critical value would be 0, so every optimiser miss would read as a rejection
RESTRICTED = {"region": {0: 0.0, 1: 0.0}, "weights": {2: 0.0}, "conjunction": {3: 0.0}}          # the parameters held at the null of each check's likelihood-ratio test


class Model:
    """One map's battery: the item points, the belief family and the likelihood of a response set."""

    def __init__(self, map_name):
        self.map = map_name
        self.terms = pool.Terms(cx2_maps.MAPS[map_name])
        t = self.terms
        self.var = (float(t.F.var()), float(t.G.var()), float(t.h.grid.var()))
        occasions = cx2_items.build(map_name)
        self.nodes = np.array([o["grid"]["nodes"] for o in occasions])                                                   # (T, 81, 2)
        self.k = int(occasions[0]["grid"]["k"])
        self.pairs = np.array([[[p["left"], p["right"]] for p in o["pairs"]] for o in occasions])                          # (T, 16, 2, 2)

    def values(self, theta, points):
        """The belief of each row of `theta` (N, 4) at `points` (..., 2): (N, ...)."""
        t = self.terms
        theta = np.atleast_2d(theta)
        shape = (len(theta),) + (1,) * (points.ndim - 1) + (2,)
        p = points[None] - theta[:, :2].reshape(shape)
        a, b = np.exp(theta[:, 2] / 2.0), np.exp(-theta[:, 2] / 2.0)
        norm = t.sd / np.sqrt(a ** 2 * self.var[0] + b ** 2 * self.var[1] + self.var[2])
        bc = lambda x: x.reshape((len(theta),) + (1,) * (points.ndim - 1))
        return t.mu + bc(norm) * (bc(a) * t.f(p) + bc(b) * t.g(p) + bc(theta[:, 3]) * t.h(p))

    # ---- a participant's responses

    def respond(self, theta, sigma, rng, lapse=0.0, field=0.0, bias=0.0):
        """(grid picks (T, 81) of 0 / 1, pair answers (T, 16) 1 = the left bush) of a participant with belief `theta` and noise `sigma` (units of the map's SD)."""
        t, s = self.terms, sigma * self.terms.sd
        if field > 0.0:
            from scipy.ndimage import gaussian_filter
            raw = gaussian_filter(rng.standard_normal((101, 101)), sigma=0.2 * 100, mode="nearest")
            distortion = pool.Belief(raw / raw.std() * field * s)
        else:
            distortion = lambda p: 0.0
        v = lambda p: self.values(theta, p)[0] + distortion(p)
        noisy = v(self.nodes) + rng.normal(0.0, s, self.nodes.shape[:2])
        picks = np.zeros(noisy.shape)
        for i in range(len(noisy)):
            chosen = list(np.argsort(-noisy[i])[:self.k])
            for j in range(self.k):
                if lapse > 0.0 and rng.random() < lapse:
                    chosen[j] = rng.choice([n for n in range(noisy.shape[1]) if n not in chosen])
            picks[i, chosen] = 1.0
        left = v(self.pairs[:, :, 0]) + bias * t.sd + rng.normal(0.0, s, self.pairs.shape[:2])
        right = v(self.pairs[:, :, 1]) + rng.normal(0.0, s, self.pairs.shape[:2])
        answers = (left > right).astype(float)
        if lapse > 0.0:
            flip = rng.random(answers.shape) < lapse
            answers = np.where(flip, rng.integers(0, 2, answers.shape), answers).astype(float)
        return picks, answers

    # ---- the likelihood

    def loglik(self, thetas, sigmas, data, grid=True, pairs=True, occasions=5, start=0, occ=None, pair_idx=None):
        """(N, S) log-likelihood of the responses `data` under each row of `thetas` (N, 4) and each noise level of `sigmas` (S, units of the map's SD), over `occasions` occasions from occasion `start` (or the occasions listed in `occ`), and the pairs `pair_idx` of each (default all 16)."""
        idx = list(occ) if occ is not None else list(range(start, start + occasions))
        picks, answers = data[0][idx], data[1][idx]
        nodes, pair_points = self.nodes[idx], self.pairs[idx]
        if pair_idx is not None:
            answers, pair_points = answers[:, pair_idx], pair_points[:, pair_idx]
        s = np.asarray(sigmas, dtype=float) * self.terms.sd
        out = np.zeros((len(thetas), len(s)))
        T = len(picks)
        if grid:
            v = self.values(thetas, nodes)                                                                    # (N, T, 81)
            tau = tools._tau(s)
            lo = v.min(axis=2)[:, :, None] - 12.0 * tau
            hi = v.max(axis=2)[:, :, None] + 12.0 * tau
            for _ in range(32):
                mid = 0.5 * (lo + hi)
                total = expit((v[:, :, None, :] - mid[..., None]) / tau[None, None, :, None]).sum(axis=3)
                hi = np.where(total < self.k, mid, hi)
                lo = np.where(total < self.k, lo, mid)
            theta_k = 0.5 * (lo + hi)
            p = np.clip(expit((v[:, :, None, :] - theta_k[..., None]) / tau[None, None, :, None]), 1e-9, 1 - 1e-9)       # (N, T, S, 81)
            r = picks[None, :, None, :]
            out += (r * np.log(p) + (1.0 - r) * np.log1p(-p)).sum(axis=(1, 3))
        if pairs:
            d = self.values(thetas, pair_points[:, :, 0]) - self.values(thetas, pair_points[:, :, 1])                # (N, T, 16)
            x = d[:, None] / (s[None, :, None, None] * np.sqrt(2.0))
            r = answers[None, None]
            out += (r * log_ndtr(x) + (1.0 - r) * log_ndtr(-x)).sum(axis=(2, 3))
        return out

    # ---- the fit

    def fit(self, data, fixed=None, **subset):
        """(theta_hat (4,), sigma_hat, loglik) of the maximum-likelihood fit with the parameters in `fixed` ({index: value}) held."""
        fixed = fixed or {}
        free = [i for i in range(5) if i not in fixed]
        base = np.array([0.0, 0.0, 0.0, 0.5, 0.0])
        for i, v in fixed.items():
            base[i] = v

        def expand(x):
            full = base.copy()
            full[free] = x
            return full

        shifts = np.linspace(-0.4, 0.4, 7)
        rhos = (-0.8, 0.0, 0.8) if 2 not in fixed else (base[2],)
        lams = (0.2, 1.0) if 3 not in fixed else (base[3],)
        starts = np.array([[dx, dy, rho, lam] for dx in (shifts if 0 not in fixed else [base[0]]) for dy in (shifts if 1 not in fixed else [base[1]]) for rho in rhos for lam in lams])
        ll = self.loglik(starts, SIGMA_START, data, **subset)
        order = np.argsort(-ll.max(axis=1))[:5]
        best = None
        for idx in order:
            x0 = np.concatenate([starts[idx], [np.log(SIGMA_START[ll[idx].argmax()])]])
            run = minimize(lambda x: -self.loglik(expand(x)[None, :4], [np.exp(expand(x)[4])], data, **subset)[0, 0], x0[free], method="Nelder-Mead",
                           bounds=list(zip(LOWER[free], UPPER[free])), options={"xatol": 1e-3, "fatol": 1e-3, "maxiter": 500})
            if best is None or run.fun < best.fun:
                best = run
        full = expand(best.x)
        return full[:4], float(np.exp(full[4])), float(-best.fun)

    def best_set(self, theta):
        """Points of a 41 x 41 lattice whose belief is within 5% of the map's SD of the maximum."""
        ax = np.linspace(0.0, 1.0, 41)
        pts = np.stack(np.meshgrid(ax, ax, indexing="ij"), axis=-1).reshape(-1, 2)
        v = self.values(np.asarray(theta, dtype=float)[None], pts)[0]
        return pts[v >= v.max() - 0.05 * self.terms.sd], pts[v.argmax()]


@lru_cache(maxsize=None)
def model(map_name):
    return Model(map_name)


# ---------------------------------------------------------------- the simulation

def truth(check, level, rng):
    if check == "region":
        a = rng.uniform(0.0, 2.0 * np.pi)
        return np.array([level * np.cos(a), level * np.sin(a), 0.0, 1.0])
    if check == "weights":
        return np.array([0.0, 0.0, rng.choice([-1.0, 1.0]) * np.log(level), 1.0])
    return np.array([0.0, 0.0, 0.0, level])


def applicable(map_name, check):
    return not (map_name == "hard" and check == "weights")


def one(job):
    map_name, check, level, sigma, rep, condition, ablation = job
    m = model(map_name)
    rng = np.random.default_rng(pool.seed_of(map_name, check, level, sigma, rep, condition, ablation))
    theta0 = truth(check, level, rng)
    data = m.respond(theta0, sigma, rng, **CONDITIONS[condition])
    subset = ABLATIONS[ablation]
    hat, sigma_hat, ll = m.fit(data, **subset)
    _, _, ll_null = m.fit(data, fixed=RESTRICTED[check], **subset)
    true_best, _ = m.best_set(theta0)
    _, est_best = m.best_set(hat)
    v_true = m.values(theta0[None], np.concatenate([true_best, est_best[None]]))[0]
    row = {"map": map_name, "check": check, "level": level, "sigma": sigma, "rep": rep, "condition": condition, "ablation": ablation, "sigma_hat": sigma_hat, "lr": max(0.0, 2.0 * (ll - ll_null)), "inconsistent": float(ll_null > ll + 0.05),          # the restricted fit beating the full one is an optimiser miss
           
           "best_error": float(np.hypot(*(true_best - est_best).T).min()),
           "regret": float((v_true[:-1].max() - v_true[-1]) / m.terms.sd)}          # what choosing the fitted belief's best bush costs under the true belief, in map SDs
    for i, name in enumerate(NAMES):
        row[name], row[name + "_hat"] = float(theta0[i]), float(hat[i])
    return row


FULL_LEVELS = {"region": (0.0, 0.1, 0.2, 0.3), "weights": (1.0, 1.25, 1.5, 2.0), "conjunction": (0.0, 0.25, 0.5, 0.75, 1.0)}


def jobs(maps, reps, extras=False, full=False):
    out = []
    for map_name in maps:
        for check, levels in (FULL_LEVELS if full else LEVELS).items():
            if not applicable(map_name, check):
                continue
            for level in levels:
                for sigma in SIGMAS:
                    n = 3 * reps if level == NULL_LEVEL[check] else reps                    # the null participants calibrate the test, so they are three times as many
                    out += [(map_name, check, level, sigma, r, "base", "all") for r in range(n)]
            for level in ((NULL_LEVEL[check], MIDDLE[check]) if extras else ()):                # the ablations and the realism sweeps: the null and the middle level, noise 0.25
                for kind, table in (("condition", CONDITIONS), ("ablation", ABLATIONS)):
                    for name in table:
                        if name == "base" or name == "all":
                            continue
                        out += [(map_name, check, level, 0.25, r, name if kind == "condition" else "base", name if kind == "ablation" else "all") for r in range(reps)]
    return out


def run(maps, reps, workers, out, extras=False, full=False):
    todo = jobs(maps, reps, extras, full)
    print(f"{len(todo)} participants", flush=True)
    with Pool(workers) as p:
        rows = []
        for i, row in enumerate(p.imap_unordered(one, todo, chunksize=4)):
            rows.append(row)
            if (i + 1) % 200 == 0:
                print(f"{i + 1}/{len(todo)}", flush=True)
    rows.sort(key=lambda r: (r["map"], r["check"], r["condition"], r["ablation"], r["sigma"], r["level"], r["rep"]))
    path = Path(out).with_suffix(".csv")
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    Path(str(out) + "_provenance.json").write_text(json.dumps({"script": "scripts/cx2_recovery.py", "date": date.today().isoformat(), "commit": _commit(), "maps": list(maps), "reps": reps, "sigmas": SIGMAS, "levels": LEVELS}, indent=1))
    return path


def _commit():
    try:
        return subprocess.run(["git", "rev-parse", "--short", "HEAD"], capture_output=True, text=True, cwd=figure_paths.ROOT).stdout.strip()
    except OSError:
        return ""


# ---------------------------------------------------------------- the report

def read(path):
    with open(path) as f:
        return [{k: (float(v) if k not in ("map", "check", "condition", "ablation") else v) for k, v in r.items()} for r in csv.DictReader(f)]


PARAM = {"region": ("dx", "dy"), "weights": ("rho",), "conjunction": ("lam",)}


def error(row):
    """The error of the check's parameter(s): the length of the shift error, the absolute error of rho or of lam."""
    if row["check"] == "region":
        return float(np.hypot(row["dx_hat"] - row["dx"], row["dy_hat"] - row["dy"]))
    name = PARAM[row["check"]][0]
    return abs(row[name + "_hat"] - row[name])


def summarise(rows):
    """One row per (map, check, condition, ablation, sigma, level): n, median and 90th percentile of the error, the best-bush error, bias of rho / lam, and power of the calibrated LR test (the nominal chi-square one beside it)."""
    groups = {}
    for r in rows:
        groups.setdefault((r["map"], r["check"], r["condition"], r["ablation"], r["sigma"]), {}).setdefault(r["level"], []).append(r)
    out = []
    for (map_name, check, condition, ablation, sigma), by_level in sorted(groups.items()):
        null = [r["lr"] for r in by_level.get(NULL_LEVEL[check], [])]
        crit = max(float(np.quantile(null, 0.95)), LR_FLOOR) if len(null) >= 20 else float("nan")
        dof = len(RESTRICTED[check])
        for level, rs in sorted(by_level.items()):
            err = np.array([error(r) for r in rs])
            lr = np.array([r["lr"] for r in rs])
            name = PARAM[check][0]
            bias = float(np.mean([r[name + "_hat"] - r[name] for r in rs])) if check != "region" else float("nan")
            out.append({"map": map_name, "check": check, "condition": condition, "ablation": ablation, "sigma": sigma, "level": level, "n": len(rs), "median_error": float(np.median(err)), "p90_error": float(np.quantile(err, 0.9)),
                        "bias": bias, "best_median": float(np.median([r["best_error"] for r in rs])), "best_p90": float(np.quantile([r["best_error"] for r in rs], 0.9)),
                        "regret_median": float(np.median([r["regret"] for r in rs])), "regret_p90": float(np.quantile([r["regret"] for r in rs], 0.9)), "sigma_hat_median": float(np.median([r["sigma_hat"] for r in rs])),
                        "lr_crit": crit, "inconsistent": float(np.mean([r["inconsistent"] for r in rs])), "rate": float((lr > crit).mean()) if crit == crit else float("nan"), "rate_nominal": float((lr > CHI2_95[dof]).mean())})
    return out


def correlations(rows):
    """Correlation and SD of the five estimates over the participants who hold the true belief (level = the null of the region check, no shift), per map and noise."""
    out = {}
    for map_name in sorted({r["map"] for r in rows}):
        for sigma in SIGMAS:
            rs = [r for r in rows if r["map"] == map_name and r["sigma"] == sigma and r["check"] == "region" and r["level"] == 0.0 and r["condition"] == "base" and r["ablation"] == "all"]
            if len(rs) >= 10:
                x = np.array([[r["dx_hat"], r["dy_hat"], r["rho_hat"], r["lam_hat"], np.log(r["sigma_hat"])] for r in rs])
                out[(map_name, sigma)] = (np.corrcoef(x.T), x.std(axis=0))
    return out


def checks(summary):
    """The pass criteria proposed in the plan (noise 0.25, the middle level of each check): (label, value, limit, passed)."""
    def find(map_name, check, level, **kw):
        for s in summary:
            if (s["map"], s["check"], s["level"], s["sigma"], s["condition"], s["ablation"]) == (map_name, check, level, 0.25, kw.get("condition", "base"), kw.get("ablation", "all")):
                return s
        return None
    out = []
    for map_name in ("easy", "medium", "hard"):
        s = find(map_name, "region", MIDDLE["region"])
        if s:
            out.append((f"{map_name}: median shift error at d = 0.2", s["median_error"], 0.15, s["median_error"] <= 0.15))
    for map_name in ("easy", "medium"):
        s = find(map_name, "weights", MIDDLE["weights"])
        if s:
            out.append((f"{map_name}: median |rho error| at k = 1.5", s["median_error"], float(np.log(1.5)), s["median_error"] <= np.log(1.5)))
    for map_name in ("medium", "hard"):
        s = find(map_name, "conjunction", MIDDLE["conjunction"])
        if s:
            out.append((f"{map_name}: median |lam error| at lam = 0.5", s["median_error"], 0.25, s["median_error"] <= 0.25))
    s = find("easy", "conjunction", 1.0)
    if s:
        out.append(("easy: share of lam = 1 participants the calibrated test calls non-additive (negative control)", s["rate"], 0.10, s["rate"] <= 0.10))
    return out


def write_report(rows, out):
    summary = summarise(rows)
    out = Path(out)
    with open(str(out) + "_summary.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(summary[0]))
        w.writeheader()
        w.writerows(summary)
    lines = ["CX2 recovery: median (90th percentile) error and power of the calibrated 5% LR test; noise in map SDs; every parameter fitted freely.", ""]
    for check in LEVELS:
        lines.append(f"== {check}: error is {'the shift length (feature range)' if check == 'region' else '|rho error| (log ratio)' if check == 'weights' else '|lam error|'}; rate = share of participants the test rejects the null for (the null level is the false-positive rate)")
        for map_name in ("easy", "medium", "hard"):
            for sigma in SIGMAS:
                sel = [s for s in summary if s["map"] == map_name and s["check"] == check and s["condition"] == "base" and s["ablation"] == "all" and s["sigma"] == sigma]
                if sel:
                    lines.append(f"  {map_name:6s} noise {sigma:<4}" + "  ".join(f"[{s['level']:g}] {s['median_error']:.2f} ({s['p90_error']:.2f}) p={s['rate']:.2f}" for s in sel))
        lines.append("")
    lines.append("== best bush: median (90th percentile) distance of the fitted belief's best bush to the nearest best bush of the true belief, region check")
    for map_name in ("easy", "medium", "hard"):
        for sigma in SIGMAS:
            sel = [s for s in summary if s["map"] == map_name and s["check"] == "region" and s["condition"] == "base" and s["ablation"] == "all" and s["sigma"] == sigma]
            if sel:
                lines.append(f"  {map_name:6s} noise {sigma:<4}" + "  ".join(f"[{s['level']:g}] {s['best_median']:.2f} ({s['best_p90']:.2f})" for s in sel))
    lines += ["", "== regret of the fitted belief's best bush: the true belief's best value minus its value at the fitted best bush, in map SDs; median (90th percentile). Easy's best bush sits on a plateau at an edge, so its distance above can read 0 while regret does not."]
    for map_name in ("easy", "medium", "hard"):
        for sigma in SIGMAS:
            sel = [s for s in summary if s["map"] == map_name and s["check"] == "region" and s["condition"] == "base" and s["ablation"] == "all" and s["sigma"] == sigma]
            if sel:
                lines.append(f"  {map_name:6s} noise {sigma:<4}" + "  ".join(f"[{s['level']:g}] {s['regret_median']:.2f} ({s['regret_p90']:.2f})" for s in sel))
    lines += ["", "== nominal chi-square 5% test on the null participants: the share it rejects (should be 0.05)"]
    for s in summary:
        if s["condition"] == "base" and s["ablation"] == "all" and s["level"] == NULL_LEVEL[s["check"]] and s["sigma"] == 0.25:
            lines.append(f"  {s['map']:6s} {s['check']:12s} {s['rate_nominal']:.2f} (calibrated critical value {s['lr_crit']:.2f})")
    lines += ["", "== optimiser misses: share of fits where the restricted model fitted better than the full one (base runs)"]
    for check in LEVELS:
        sel = [s for s in summary if s["check"] == check and s["condition"] == "base" and s["ablation"] == "all"]
        if sel:
            lines.append(f"  {check:12s} {np.mean([s['inconsistent'] for s in sel]):.3f}")
    lines += ["", "== correlation of the estimates at the true belief (dx, dy, rho, lam, log sigma) and their SDs"]
    for (map_name, sigma), (corr, sd) in correlations(rows).items():
        lines.append(f"  {map_name} noise {sigma}: SD " + " ".join(f"{x:.2f}" for x in sd) + " | corr " + "; ".join(f"{a}-{b} {corr[i, j]:+.2f}" for i, a in enumerate(("dx", "dy", "rho", "lam", "sig")) for j, b in enumerate(("dx", "dy", "rho", "lam", "sig")) if i < j and abs(corr[i, j]) >= 0.3))
    lines += ["", "== what drives the precision (noise 0.25, the middle level: median error)"]
    for ablation in ABLATIONS:
        cells = []
        for check in LEVELS:
            for map_name in ("easy", "medium", "hard"):
                s = [x for x in summary if (x["map"], x["check"], x["level"], x["sigma"], x["condition"], x["ablation"]) == (map_name, check, MIDDLE[check], 0.25, "base", ablation)]
                if s:
                    cells.append(f"{check[:4]}/{map_name[:3]} {s[0]['median_error']:.2f}")
        lines.append(f"  {ablation:16s}" + "  ".join(cells))
    lines += ["", "== realism sweeps (noise 0.25, the middle level: median error)"]
    for condition in CONDITIONS:
        cells = []
        for check in LEVELS:
            for map_name in ("easy", "medium", "hard"):
                s = [x for x in summary if (x["map"], x["check"], x["level"], x["sigma"], x["condition"], x["ablation"]) == (map_name, check, MIDDLE[check], 0.25, condition, "all" if condition == "base" else "all")]
                if s:
                    cells.append(f"{check[:4]}/{map_name[:3]} {s[0]['median_error']:.2f}")
        lines.append(f"  {condition:16s}" + "  ".join(cells))
    lines += ["", "== pass checks (the plan's proposed criteria)"]
    for label, value, limit, ok in checks(summary):
        lines.append(f"  {'PASS' if ok else 'FAIL'}  {label}: {value:.3f} (limit {limit:.3f})")
    Path(str(out) + "_summary.txt").write_text("\n".join(lines) + "\n")
    return figure(rows, out), "\n".join(lines)


def figure(rows, out):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    colours = {0.1: "#4c78a8", 0.25: "#f58518", 0.5: "#b279a2"}
    fig, axes = plt.subplots(3, 3, figsize=(11, 9), squeeze=False)
    for i, check in enumerate(LEVELS):
        for j, map_name in enumerate(("easy", "medium", "hard")):
            ax = axes[i, j]
            if not applicable(map_name, check):
                ax.text(0.5, 0.5, "not applicable", ha="center", va="center", transform=ax.transAxes)
                ax.set_axis_off()
                continue
            for sigma in SIGMAS:
                xs, med, lo, hi = [], [], [], []
                for level in LEVELS[check]:
                    rs = [r for r in rows if (r["map"], r["check"], r["level"], r["sigma"], r["condition"], r["ablation"]) == (map_name, check, level, sigma, "base", "all")]
                    if not rs:
                        continue
                    if check == "region":
                        est = np.array([np.hypot(r["dx_hat"], r["dy_hat"]) for r in rs])
                    elif check == "weights":
                        est = np.array([abs(r["rho_hat"]) for r in rs])
                    else:
                        est = np.array([r["lam_hat"] for r in rs])
                    xs.append(np.log(level) if check == "weights" else level)
                    med.append(np.median(est))
                    lo.append(np.quantile(est, 0.1))
                    hi.append(np.quantile(est, 0.9))
                ax.plot(xs, med, "o-", color=colours[sigma], label=f"noise {sigma}")
                ax.fill_between(xs, lo, hi, color=colours[sigma], alpha=0.15, linewidth=0)
            lim = [0, max(xs) * 1.05 if xs else 1]
            ax.plot(lim, lim, color="0.5", linewidth=0.8, linestyle=":")
            ax.set_title(f"{map_name}: " + {"region": "shift length", "weights": "|rho| = |log weight ratio|", "conjunction": "lam (interaction)"}[check], fontsize=9)
            ax.set_xlabel("true")
            ax.set_ylabel("estimated (median, 10-90%)")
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
    ap.add_argument("--reps", type=int, default=15)
    ap.add_argument("--extras", action="store_true", help="also the ablations and the realism sweeps (about 2x the participants)")
    ap.add_argument("--full", action="store_true", help="all error sizes")
    ap.add_argument("--workers", type=int, default=12)
    ap.add_argument("--diagonal", action="store_true", help="the picked diagonal maps (`cx2_maps.use_diagonal`) under the names easy / medium / hard")
    ap.add_argument("--out", default=str(figure_paths.figure_path("value_maps", "cx2_recovery")))
    a = ap.parse_args(argv)
    if a.diagonal:
        cx2_maps.use_diagonal()
    out = Path(a.out)
    if a.command == "run":
        print(run(a.maps, a.reps, a.workers, out, a.extras, a.full))
    path, text = write_report(read(out.with_suffix(".csv")), out)
    print(text)
    print(path)


if __name__ == "__main__":
    main()
