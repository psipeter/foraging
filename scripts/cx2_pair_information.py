"""How much do the battery's binary pairs tell us, and how much could well-chosen pairs tell us? (PI, 2026-12-14)

    ./venv/bin/python scripts/cx2_pair_information.py [--diagonal] [--pool 20000] [--workers 1] [--out figures/value_maps/cx2_pair_information]

For a map, a participant holds the belief B(theta) of `cx2_recovery` (theta = (dx, dy, rho, lam): the best region shifted, the shape-to-colour weight ratio, the share of the interaction) and answers a pair (a, b) by choosing a with probability Phi(z), z = (B(a) - B(b)) / (sigma sqrt 2), sigma in map SDs.
At the true belief theta0 = (0, 0, 0, 1) a pair carries the Fisher information F = w(z) g g^T, g = dz/dtheta (central differences), w(z) = phi(z)^2 / (Phi(z) (1 - Phi(z))). Summed over a set of pairs (here the 80 pairs of the five occasions) and inverted, with the region shift (dx, dy) and the noise level treated as nuisance, it gives the
Cramer-Rao standard error of rho (the weights, in log ratio) and of lam (the interaction): the best any estimator could do from those pairs alone (the grids add to it). For telling an additive learner (theta = (0, 0, 0, 0)) from a conjunctive one, a pair carries the Kullback-Leibler divergence between the two answer probabilities, summed over the set.
Compared: the shipped pairs (`cx2_items`), the best 80 pairs from a pool of random candidate pairs chosen greedily to minimise the summed variance of rho and lam (A-optimal, with a minimum separation of 0.05 between pairs), the best 80 for the additive-versus-conjunctive divergence, and the same number of random pairs.
Exploratory: nothing is recorded in the results database.
"""

import os

for _v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ.setdefault(_v, "1")

import argparse
from pathlib import Path

import numpy as np
from scipy.special import log_ndtr, ndtr
from scipy.stats import norm

import cx2_items
import cx2_maps
import cx2_pool as pool
import cx2_recovery as rec
import figure_paths

SIGMAS = (0.25, 0.5)
THETA0 = np.array([0.0, 0.0, 0.0, 1.0])
ADDITIVE = np.array([0.0, 0.0, 0.0, 0.0])
EPS = 1e-3
N_PAIRS = 80
MIN_SEPARATION = 0.05
MAPS = ("easy", "medium", "hard")


def gradients(model, a, b):
    """(P, 4) dDelta/dtheta at theta0 and (P,) Delta at theta0 and at the additive belief, for pairs (a, b) of shape (P, 2) each."""
    thetas = [THETA0]
    for j in range(4):
        for sign in (1.0, -1.0):
            t = THETA0.copy()
            t[j] += sign * EPS
            thetas.append(t)
    thetas.append(ADDITIVE)
    thetas = np.array(thetas)
    delta = model.values(thetas, a) - model.values(thetas, b)                     # (10, P)
    grad = np.stack([(delta[1 + 2 * j] - delta[2 + 2 * j]) / (2 * EPS) for j in range(4)], axis=1)
    return grad, delta[0], delta[9]


def weight_of(z):
    p = np.clip(ndtr(z), 1e-12, 1 - 1e-12)
    return norm.pdf(z) ** 2 / (p * (1 - p))


def kl(z_true, z_add):
    p, q = np.clip(ndtr(z_true), 1e-12, 1 - 1e-12), np.clip(ndtr(z_add), 1e-12, 1 - 1e-12)
    return p * np.log(p / q) + (1 - p) * np.log((1 - p) / (1 - q))


def full_gradient(grad, delta, scale):
    """(P, 5): dz/d(dx, dy, rho, lam, log sigma): the noise level is a free parameter too (shrinking a belief is the same as more noise)."""
    z = delta / scale
    return np.concatenate([grad / scale, -z[:, None]], axis=1)


def fisher_set(grad, delta, scale):
    """Sum of the pairs' Fisher matrices (5, 5) at noise `scale` (= sigma sqrt 2 in value units)."""
    g = full_gradient(grad, delta, scale)
    return (weight_of(delta / scale)[:, None, None] * g[:, :, None] * g[:, None, :]).sum(axis=0)


def standard_errors(F):
    """(se of rho, se of lam) with the region shift and the other parameter profiled out: sqrt of the diagonal of the inverse."""
    inv = np.linalg.inv(F + 1e-9 * np.eye(5))
    return float(np.sqrt(inv[2, 2])), float(np.sqrt(inv[3, 3]))


def separated(a, b, chosen):
    if not chosen:
        return True
    ca, cb = np.array([c[0] for c in chosen]), np.array([c[1] for c in chosen])
    return not np.any((np.hypot(*(ca - a).T) < MIN_SEPARATION) & (np.hypot(*(cb - b).T) < MIN_SEPARATION))


def greedy(a, b, grad, delta, scale, n, criterion, kl_gain=None):
    """Indices of n pairs chosen greedily: criterion 'rho_lam' = the largest drop of the summed variance of rho and lam (Sherman-Morrison on the running information matrix), 'kl' = the largest additive-vs-conjunctive divergence."""
    z = delta / scale
    g = full_gradient(grad, delta, scale)
    w = weight_of(z)
    chosen, idx = [], []
    F = 1e-6 * np.eye(5)
    alive = np.ones(len(a), bool)
    for _ in range(n):
        if criterion == "kl":
            score = np.where(alive, kl_gain, -np.inf)
        else:
            S = np.linalg.inv(F)
            Sg = g @ S                                                           # (P, 4): the rows of S g
            drop = w * (Sg[:, 2] ** 2 + Sg[:, 3] ** 2) / (1.0 + w * np.einsum("pi,pi->p", Sg, g))
            score = np.where(alive, drop, -np.inf)
        for i in np.argsort(-score):
            if not alive[i]:
                continue
            if separated(a[i], b[i], chosen):
                break
            alive[i] = False
        else:
            break
        chosen.append((a[i], b[i]))
        idx.append(int(i))
        alive[i] = False
        F = F + w[i] * np.outer(g[i], g[i])
    return np.array(idx)


def study(map_name, pool_size, rng):
    m = rec.model(map_name)
    items = cx2_items.build(map_name)
    shipped = np.array([[p["left"], p["right"]] for o in items for p in o["pairs"]])               # (80, 2, 2)
    kinds = [p["kind"] for o in items for p in o["pairs"]]
    a, b = rng.random((pool_size, 2)), rng.random((pool_size, 2))
    far = np.hypot(*(a - b).T) >= 0.15                                                           # (as the weights family: a pair is two clearly different bushes)
    a, b = a[far], b[far]
    out = {"map": map_name, "kinds": {k: kinds.count(k) for k in set(kinds)}}
    for sigma in SIGMAS:
        scale = sigma * m.terms.sd * np.sqrt(2.0)
        res = {}
        sets = {"shipped": shipped}
        grad_c, delta_c, add_c = gradients(m, a, b)
        kl_c = kl(delta_c / scale, add_c / scale)
        pick = greedy(a, b, grad_c, delta_c, scale, N_PAIRS, "rho_lam")
        sets["best for weights + interaction"] = np.stack([a[pick], b[pick]], axis=1)
        pick = greedy(a, b, grad_c, delta_c, scale, N_PAIRS, "kl", kl_gain=kl_c)
        sets["best for additive vs conjunctive"] = np.stack([a[pick], b[pick]], axis=1)
        sets["random pairs"] = np.stack([a[:N_PAIRS], b[:N_PAIRS]], axis=1)
        for name, s in sets.items():
            grad, delta, add = gradients(m, s[:, 0], s[:, 1])
            F = fisher_set(grad, delta, scale)
            se_rho, se_lam = standard_errors(F)
            info_kl = float(kl(delta / scale, add / scale).sum())
            res[name] = {"se_rho": se_rho, "se_lam": se_lam, "kl": info_kl}
        out[sigma] = res
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--diagonal", action="store_true")
    ap.add_argument("--pool", type=int, default=20000)
    ap.add_argument("--out", default=str(figure_paths.figure_path("value_maps", "cx2_pair_information")))
    a = ap.parse_args(argv)
    if a.diagonal:
        cx2_maps.use_diagonal()
    rng = np.random.default_rng(0)
    lines = ["Information in the binary pairs (80 pairs = 5 occasions; the grids add more): Cramer-Rao standard error of the weights (rho, log ratio) and of the interaction (lam), region shift and noise level profiled out; and the summed KL divergence (nats) between an additive and a conjunctive learner's answers",
             "(a larger KL means an additive learner is easier to tell from a conjunctive one; the noise level is a free parameter in the standard errors)", ""]
    for map_name in MAPS:
        r = study(map_name, a.pool, rng)
        lines.append(f"{map_name}: shipped pairs by kind {r['kinds']}")
        for sigma in SIGMAS:
            for name, v in r[sigma].items():
                se_rho = f"{v['se_rho']:.3f}" if v["se_rho"] < 5 else "  not identified"
                lines.append(f"   noise {sigma}  {name:34s} se(rho) {se_rho}   se(lam) {v['se_lam']:.3f}   KL {v['kl']:.1f}")
        lines.append("")
    text = "\n".join(lines)
    Path(a.out + "_summary.txt").write_text(text + "\n")
    print(text)


if __name__ == "__main__":
    main()
