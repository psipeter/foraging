"""Pair-design options for the CX2 battery (PI, 2026-12-14; brainstorm): where the best pairs sit on the value scale, and what it costs, in information about the weights and the interaction, to restrict the pairs to the high-value region, to one feature at a time, or to factorial quartets.

    ./venv/bin/python scripts/cx2_pair_design_options.py [--diagonal] [--pool 40000]

Information as in `cx2_pair_information` (the Cramer-Rao standard error of rho and lam of 80 pairs at the true belief, region shift and noise level free, noise 0.25 of the map's SD), for candidate pools that are: `unconstrained` (random pairs 0.15 apart or more), `high value` (both bushes at least 0.6 of the way from the map's lowest to its highest value),
`one feature` (the two bushes differ in shape alone or in colour alone), `one feature, high value`, and `quartets` (four corners of a rectangle, all at least 0.5 of the way up: its two shape-only and two colour-only pairs, 20 quartets). Chosen greedily (A-optimal for rho and lam). Reports the standard errors and the share of the chosen bushes that are high-value. Exploratory.
"""
import os

for _v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ.setdefault(_v, "1")

import argparse
import numpy as np

import cx2_maps
import cx2_items
import cx2_pair_information as pi
import cx2_recovery as rec

SIGMA = 0.25


def norm_value(m):
    lo, hi = float(m.terms.r.min()), float(m.terms.r.max())
    return lambda p: (m.terms.value(p) - lo) / (hi - lo)


def candidates(kind, m, n, rng):
    vn = norm_value(m)
    if kind in ("unconstrained", "high value"):
        a, b = rng.random((n, 2)), rng.random((n, 2))
    else:
        a = rng.random((n, 2))
        step = rng.uniform(0.15, 0.6, n) * rng.choice([-1.0, 1.0], n)
        axis = rng.integers(0, 2, n)
        b = a.copy()
        b[np.arange(n), axis] += step
        ok = (b >= 0).all(axis=1) & (b <= 1).all(axis=1)
        a, b = a[ok], b[ok]
    keep = np.hypot(*(a - b).T) >= 0.15
    a, b = a[keep], b[keep]
    if kind in ("high value", "one feature, high value"):
        keep = (vn(a) >= 0.6) & (vn(b) >= 0.6)
        a, b = a[keep], b[keep]
    return a, b


def quartet_candidates(m, n, rng):
    vn = norm_value(m)
    s1, c1 = rng.random(n), rng.random(n)
    ds, dc = rng.uniform(0.15, 0.5, n), rng.uniform(0.15, 0.5, n)
    s2, c2 = s1 + ds, c1 + dc
    ok = (s2 <= 1) & (c2 <= 1)
    s1, s2, c1, c2 = s1[ok], s2[ok], c1[ok], c2[ok]
    corners = np.stack([np.stack([s1, c1], -1), np.stack([s2, c1], -1), np.stack([s1, c2], -1), np.stack([s2, c2], -1)], axis=1)      # (Q, 4, 2): 00, 10, 01, 11
    keep = (vn(corners) >= 0.5).all(axis=1)
    return corners[keep]


def quartet_pairs(corners):
    """(Q, 4, 2, 2): the two shape-only pairs (at each colour) and the two colour-only pairs (at each shape) of each quartet."""
    c = corners
    return np.stack([np.stack([c[:, 0], c[:, 1]], 1), np.stack([c[:, 2], c[:, 3]], 1), np.stack([c[:, 0], c[:, 2]], 1), np.stack([c[:, 1], c[:, 3]], 1)], axis=1)


def high_share(m, pairs):
    vn = norm_value(m)
    v = vn(pairs.reshape(-1, 2))
    return float(np.mean(v >= 0.6)), float(v.mean())


def run(name, pool_size, rng):
    m = rec.model(name)
    scale = SIGMA * m.terms.sd * np.sqrt(2.0)
    rows = {}
    shipped = np.array([[p["left"], p["right"]] for o in cx2_items.build(name) for p in o["pairs"]])
    def se(pairs):
        grad, delta, _ = pi.gradients(m, pairs[:, 0], pairs[:, 1])
        return pi.standard_errors(pi.fisher_set(grad, delta, scale))
    rows["shipped"] = (se(shipped), high_share(m, shipped))
    for kind in ("unconstrained", "high value", "one feature", "one feature, high value"):
        a, b = candidates(kind, m, pool_size, rng)
        if len(a) < 200:
            rows[kind] = None
            continue
        grad, delta, add = pi.gradients(m, a, b)
        pick = pi.greedy(a, b, grad, delta, scale, pi.N_PAIRS, "rho_lam")
        chosen = np.stack([a[pick], b[pick]], axis=1)
        rows[kind] = (se(chosen), high_share(m, chosen))
    q = quartet_candidates(m, pool_size, rng)
    if len(q) >= 100:
        prs = quartet_pairs(q)                                                           # (Q, 4, 2, 2)
        Q = len(q)
        parts = [pi.gradients(m, prs[:, k, 0], prs[:, k, 1]) for k in range(4)]
        g = np.stack([pi.full_gradient(gr, dl, scale) for gr, dl, _ in parts], axis=1)                                      # (Q, 4, 5)
        d = np.stack([dl for _, dl, _ in parts], axis=1)
        w = pi.weight_of(d / scale)
        Fq = (w[:, :, None, None] * g[:, :, :, None] * g[:, :, None, :]).sum(axis=1)       # (Q, 5, 5)
        F = 1e-6 * np.eye(5)
        chosen = []
        for _ in range(pi.N_PAIRS // 4):
            inv = np.linalg.inv(F + Fq)
            score = inv[:, 2, 2] + inv[:, 3, 3]
            for i in np.argsort(score):
                centre = q[i].mean(axis=0)
                if all(np.hypot(*(centre - q[j].mean(axis=0))) >= 0.1 for j in chosen):
                    chosen.append(int(i))
                    F = F + Fq[i]
                    break
        pairs = prs[chosen].reshape(-1, 2, 2)
        rows["quartets (2 shape-only + 2 colour-only pairs)"] = (se(pairs), high_share(m, pairs))
    return rows


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--diagonal", action="store_true")
    ap.add_argument("--pool", type=int, default=40000)
    a = ap.parse_args(argv)
    if a.diagonal:
        cx2_maps.use_diagonal()
    rng = np.random.default_rng(0)
    for name in ("easy", "medium", "hard"):
        print(name)
        for kind, v in run(name, a.pool, rng).items():
            if v is None:
                print(f"   {kind:48s} (too few candidates)")
                continue
            (se_rho, se_lam), (share, mean) = v
            r = f"{se_rho:.3f}" if se_rho < 5 else "not identified"
            l = f"{se_lam:.3f}" if se_lam < 50 else "not identified"
            print(f"   {kind:48s} se(rho) {r:>14s}  se(lam) {l:>14s}   bushes in the high-value zone {100 * share:3.0f}%  (mean relative value {mean:.2f})")


if __name__ == "__main__":
    main()
