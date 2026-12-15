"""The four test tools of the CX2 test-sensitivity harness: their item sets, a simulated participant's response, and the likelihood of a response under a candidate belief (spec: docs/CX2_SENSITIVITY_SPEC.md; PI, 2026-12-10).

Every tool queries a belief B(shape, colour) (`cx2_pool`) and adds independent noise of sd `sigma` (absolute units; the callers give sigma x the map's SD) to each query. An item set is fixed for everybody (it depends on the map and the design, never on a participant).
    top-k     a grid of m x m bushes over a window of the plane; the participant picks the k they believe best (the k highest noisy values).
              Likelihood (an approximation, no closed form): each bush is picked with probability sigmoid((B - theta) / tau), tau = sigma sqrt(3) / pi, theta set so that the probabilities add up to k.
    morph     the participant moves one or both features of a bush, in steps of STEP = 0.1 of the feature range, from the centre to the version they like best (the highest noisy value over the positions).
              Likelihood (an approximation): softmax of B / tau over the positions of each morph, same tau. 1 degree of freedom freezes one feature (at chosen values); 2 degrees of freedom move both.
    binary    pairs of bushes (or 2 x 2 grids, each giving two pairs); the participant picks the one with the higher noisy value. Likelihood: P(pick a) = Phi((B(a) - B(b)) / (sigma sqrt 2)), exact.
    estimate  the participant reports the value of a bush on a slider from 0 to the maximum fruit reward (the map's 0 to 1): B + noise on the true scale (no gain or offset), the noise sd sqrt(sigma^2 + ESTIMATE_RESPONSE_SD^2).
              Likelihood: Gaussian, exact (the slider's ends do not clip the response).
Item families (binary and estimate; estimate uses the points of the same items):
    weights      pairs where shape favours one bush and colour the other by a similar amount, the conjunction nearly the same (the choice shows the weights)
    conjunction  2 x 2 grids whose true interaction contrast is largest (the preference between two shapes at one colour against the other colour)
    region       one bush near the best, the other in the middle of the value range
    random       any pair; mixed: a third each of the first three
`loglik` returns the log-likelihood on a grid of sigma, shape (participants, candidates, sigmas), so the caller can profile sigma (or share it across occasions).
"""

from dataclasses import dataclass

import numpy as np
from scipy.special import expit, log_ndtr, logsumexp

STEP = 0.1
POSITIONS = np.round(np.arange(0.0, 1.0 + 1e-9, STEP), 10)
ESTIMATE_RESPONSE_SD = 0.15           # the slider's own noise, as a fraction of its range 0 to the maximum fruit reward (the map runs 0 to 1): about 15 points on a 0 to 100 slider; added to the belief noise (PI, 2026-12-10)
SIGMA_GRID = np.logspace(np.log10(0.05), 0.0, 12)             # the classifier's noise grid, in units of the map's SD
WINDOWS = {"full": ((0.0, 1.0), (0.0, 1.0)), "wide_shape": ((0.0, 1.0), (0.25, 0.75)), "wide_colour": ((0.25, 0.75), (0.0, 1.0)), "centre": ((0.25, 0.75), (0.25, 0.75))}
FAMILIES = ("weights", "conjunction", "region", "random", "mixed")
TOOLS = ("topk", "morph", "binary", "estimate")
MIN_SEPARATION = 0.05                 # two pairs closer than this at both ends count as the same item


class NotApplicable(Exception):
    """The map has no such structure (for example no weights to tell apart)."""


# ---------------------------------------------------------------- designs

def designs(tool):
    """The free parameters swept for a tool, one dict per design."""
    if tool == "topk":
        return [{"tool": tool, "m": m, "k": k, "window": w} for w in WINDOWS for m in (5, 7, 9, 11) for k in (3, 5, 10)]
    if tool == "morph":
        two = [{"tool": tool, "dof": 2, "n": n, "axis": "both", "values": "none"} for n in (1, 2, 4, 8)]
        one = [{"tool": tool, "dof": 1, "n": n, "axis": a, "values": v} for a in ("shape", "colour", "both") for v in ("spread", "conditional") for n in (2, 4, 8)]
        return two + one
    if tool in ("binary", "estimate"):
        return [{"tool": tool, "family": f, "n": n} for f in FAMILIES for n in (4, 8, 16, 32)]
    raise ValueError(f"unknown tool {tool!r}")


def label(design):
    return " ".join(f"{k}={v}" for k, v in design.items() if k != "tool")


def main_knob(design):
    """(x, variant): the number the figures put on the x axis and the rest of the design as a line label."""
    d = dict(design)
    if d["tool"] == "topk":
        return d["m"], f"k={d['k']} {d['window']}"
    if d["tool"] == "morph":
        return d["n"], f"{d['dof']} dof {d['axis']} {d['values']}".replace(" none", "")
    return d["n"], d["family"]


# ---------------------------------------------------------------- items

@dataclass(frozen=True)
class Items:
    tool: str
    points: np.ndarray                  # binary: (n, 2, 2) pairs (a, b); estimate: (n, 2); topk: (m*m, 2); morph: (n, positions, 2)
    k: int = 0


def clear_of(a, b, avoid, separation=MIN_SEPARATION):
    """Mask of the candidate pairs (a[i], b[i]) that are not within `separation` at both ends of any pair of `avoid` (shape (M, 2, 2), either way round)."""
    if avoid is None or len(avoid) == 0:
        return np.ones(len(a), dtype=bool)
    avoid = np.asarray(avoid, dtype=float)
    d = lambda x, y: np.linalg.norm(x[:, None, :] - y[None, :, :], axis=2)                                # (N, M)
    straight = np.maximum(d(a, avoid[:, 0]), d(b, avoid[:, 1]))
    swapped = np.maximum(d(a, avoid[:, 1]), d(b, avoid[:, 0]))
    return np.minimum(straight, swapped).min(axis=1) >= separation


WEIGHT_CHECK_K = 1.5                 # the weight error the pairs are chosen to expose (the middle of cx2_pool.SIZES["weights"])
MIN_WEIGHT_SPLIT = 0.4               # least disagreement of the shape-heavy and colour-heavy beliefs, in map SDs: d' >= 1 at noise 0.25 (PI, 2026-12-10)


def _pairs_weights(terms, n, rng, avoid=None):
    if terms.sd_f ** 2 + terms.sd_g ** 2 < 0.1 * terms.sd ** 2:
        raise NotApplicable("no main effects to weigh")
    a, b = rng.random((8000, 2)), rng.random((8000, 2))
    far = np.hypot(*(a - b).T) >= 0.15
    a, b = a[far], b[far]
    df, dg, dh = terms.f(a) - terms.f(b), terms.g(a) - terms.g(b), terms.h(a) - terms.h(b)
    shape_heavy, colour_heavy = (terms.rescaled(terms.combine(**{key: WEIGHT_CHECK_K})) for key in ("kf", "kg"))
    split = abs((shape_heavy(a) - shape_heavy(b)) - (colour_heavy(a) - colour_heavy(b)))            # how far the two heavy beliefs disagree about the pair's value difference
    ok = clear_of(a, b, avoid) & (df * dg < 0) & (split >= MIN_WEIGHT_SPLIT * terms.sd) & (abs(df) / abs(dg) > 0.5) & (abs(df) / abs(dg) < 2.0) & (abs(dh) <= 0.25 * np.minimum(abs(df), abs(dg)))
    idx = np.flatnonzero(ok)
    if len(idx) < n:
        raise NotApplicable("too few trade-off pairs in this map")
    pick = rng.choice(idx, size=n, replace=False)
    return np.stack([a[pick], b[pick]], axis=1)


def _quartets(terms, count, rng, avoid=None):
    """(count, 4, 2) corners (s1,c1), (s2,c1), (s1,c2), (s2,c2) with the largest true interaction contrast, spread over the plane."""
    q = 6000
    s1, s2, c1, c2 = rng.random((4, q))
    far = (abs(s1 - s2) >= 0.3) & (abs(c1 - c2) >= 0.3)
    s1, s2, c1, c2 = s1[far], s2[far], c1[far], c2[far]
    corners = np.stack([np.stack([s1, c1], -1), np.stack([s2, c1], -1), np.stack([s1, c2], -1), np.stack([s2, c2], -1)], axis=1)
    corners = corners[clear_of(corners[:, 0], corners[:, 1], avoid) & clear_of(corners[:, 2], corners[:, 3], avoid)]
    v = terms.value(corners)
    contrast = np.abs(v[:, 0] - v[:, 1] - v[:, 2] + v[:, 3])
    centres = corners.mean(axis=1)
    for gap in (0.2, 0.1, 0.0):
        chosen = []
        for i in np.argsort(-contrast):
            if all(np.hypot(*(centres[i] - centres[j])) >= gap for j in chosen):
                chosen.append(i)
            if len(chosen) == count:
                return corners[chosen]
    raise NotApplicable("too few quartets")


def _pairs_region(terms, n, rng, avoid=None):
    pts = rng.random((6000, 2))
    v = terms.value(pts)
    top, mid = pts[v >= 0.85], pts[(v >= 0.4) & (v <= 0.7)]
    if len(top) < 1 or len(mid) < 1:
        raise NotApplicable("no region pairs")
    pairs = np.stack([top[rng.integers(len(top), size=4 * n)], mid[rng.integers(len(mid), size=4 * n)]], axis=1)
    pairs = pairs[clear_of(pairs[:, 0], pairs[:, 1], avoid)]
    if len(pairs) < n:
        raise NotApplicable("too few region pairs")
    return pairs[:n]


def _pairs_random(terms, n, rng, avoid=None):
    a, b = rng.random((4 * n + 50, 2)), rng.random((4 * n + 50, 2))
    ok = np.flatnonzero((abs(terms.value(a) - terms.value(b)) >= 0.05) & clear_of(a, b, avoid))
    if len(ok) < n:
        raise NotApplicable("too few random pairs")
    return np.stack([a[ok[:n]], b[ok[:n]]], axis=1)


def binary_pairs(terms, family, n, rng, avoid=None):
    """(n, 2, 2): n pairs (a, b) of a family, none within 0.05 at both ends of a pair of `avoid` (default none)."""
    if family == "weights":
        return _pairs_weights(terms, n, rng, avoid)
    if family == "conjunction":
        if n % 2:
            raise ValueError("a quartet gives two pairs: n must be even")
        corners = _quartets(terms, max(1, n // 2), rng, avoid)
        return np.concatenate([corners[:, [0, 1]], corners[:, [2, 3]]], axis=0)[:n]
    if family == "region":
        return _pairs_region(terms, n, rng, avoid)
    if family == "random":
        return _pairs_random(terms, n, rng, avoid)
    if family == "mixed":
        n_w = n // 3
        n_c = 2 * max(1, (n // 3) // 2)
        parts = []
        try:
            parts.append(_pairs_weights(terms, n_w, rng, avoid))
        except NotApplicable:
            n_w = 0
        parts.append(binary_pairs(terms, "conjunction", n_c, rng, avoid))
        parts.append(_pairs_region(terms, n - n_w - n_c, rng, avoid))
        return np.concatenate(parts, axis=0)
    raise ValueError(f"unknown family {family!r}")


def _line(axis, v):
    """The morph positions with `axis` frozen at v: (positions, 2) points (shape, colour)."""
    frozen = np.full_like(POSITIONS, v)
    return np.stack([frozen, POSITIONS] if axis == "shape" else [POSITIONS, frozen], axis=1)


def _conditional_values(terms, axis):
    """Two frozen values whose conditional best position along the free feature differs most (0.2 and 0.8 when it never moves)."""
    best = POSITIONS[terms.value(np.stack([_line(axis, v) for v in POSITIONS])).argmax(axis=1)]
    gaps = np.abs(best[:, None] - best[None, :]) - 10.0 * (np.abs(POSITIONS[:, None] - POSITIONS[None, :]) < 0.3)
    i, j = np.unravel_index(np.argmax(gaps), gaps.shape)
    if gaps[i, j] <= 0:
        return (0.2, 0.8)
    return (float(POSITIONS[i]), float(POSITIONS[j]))


def make_items(terms, design, seed):
    """The fixed item set of a design on a map. Raises NotApplicable when the map has no such items."""
    rng = np.random.default_rng(seed)
    tool = design["tool"]
    if tool == "binary":
        return Items(tool, binary_pairs(terms, design["family"], design["n"], rng))
    if tool == "estimate":
        pairs = binary_pairs(terms, design["family"], design["n"] // 2, rng)
        return Items(tool, pairs.reshape(-1, 2))
    if tool == "topk":
        (s0, s1), (c0, c1) = WINDOWS[design["window"]]
        s, c = np.meshgrid(np.linspace(s0, s1, design["m"]), np.linspace(c0, c1, design["m"]), indexing="ij")
        return Items(tool, np.stack([s.ravel(), c.ravel()], axis=1), k=design["k"])
    if tool == "morph":
        n, line = design["n"], POSITIONS
        if design["dof"] == 2:
            s, c = np.meshgrid(line, line, indexing="ij")
            plane = np.stack([s.ravel(), c.ravel()], axis=1)
            return Items(tool, np.repeat(plane[None], n, axis=0))
        axes = ["shape", "colour"] if design["axis"] == "both" else [design["axis"]]
        values = {a: ((0.2, 0.5, 0.8) if design["values"] == "spread" else _conditional_values(terms, a)) for a in axes}
        morphs = []
        for i in range(n):
            a = axes[i % len(axes)]
            morphs.append(_line(a, values[a][(i // len(axes)) % len(values[a])]))
        return Items(tool, np.stack(morphs))
    raise ValueError(f"unknown tool {tool!r}")


# ---------------------------------------------------------------- responses

def respond(items, belief, sigma, rng, reps):
    """The responses of `reps` participants who hold `belief` (absolute noise sd `sigma`) to the items."""
    tool = items.tool
    if tool == "binary":
        va, vb = belief(items.points[:, 0]), belief(items.points[:, 1])
        n = len(va)
        return (va + rng.normal(0.0, sigma, (reps, n)) > vb + rng.normal(0.0, sigma, (reps, n))).astype(float)
    if tool == "estimate":
        v = belief(items.points)
        return v + rng.normal(0.0, np.hypot(sigma, ESTIMATE_RESPONSE_SD), (reps, len(v)))
    if tool == "topk":
        noisy = belief(items.points) + rng.normal(0.0, sigma, (reps, len(items.points)))
        top = np.argpartition(-noisy, items.k - 1, axis=1)[:, :items.k]
        x = np.zeros_like(noisy)
        np.put_along_axis(x, top, 1.0, axis=1)
        return x
    if tool == "morph":
        v = belief(items.points)
        noisy = v[None] + rng.normal(0.0, sigma, (reps,) + v.shape)
        return noisy.argmax(axis=2)
    raise ValueError(f"unknown tool {tool!r}")


# ---------------------------------------------------------------- likelihood

def _tau(sigma):
    return sigma * np.sqrt(3.0) / np.pi


def loglik(items, beliefs, responses, sigmas):
    """Log-likelihood (participants, candidates, sigmas) of the responses under each candidate belief and noise level (absolute sd, an array)."""
    tool = items.tool
    sigmas = np.asarray(sigmas, dtype=float)
    if tool == "binary":
        d = np.stack([b(items.points[:, 0]) - b(items.points[:, 1]) for b in beliefs])               # (c, n)
        x = d[:, None, :] / (sigmas[None, :, None] * np.sqrt(2.0))
        return np.einsum("ri,csi->rcs", responses, log_ndtr(x)) + np.einsum("ri,csi->rcs", 1.0 - responses, log_ndtr(-x))
    if tool == "estimate":
        m = np.stack([b(items.points) for b in beliefs])                                           # (c, n)
        rss = ((responses[:, None, :] - m[None]) ** 2).sum(axis=2)                                 # (r, c)
        n = m.shape[1]
        sd = np.hypot(sigmas, ESTIMATE_RESPONSE_SD)[None, None, :]
        return -n * np.log(sd) - rss[:, :, None] / (2.0 * sd ** 2)
    if tool == "topk":
        v = np.stack([b(items.points) for b in beliefs])                                            # (c, nodes)
        tau = _tau(sigmas)
        lo = v.min(axis=1)[:, None] - 12.0 * tau[None, :]
        hi = v.max(axis=1)[:, None] + 12.0 * tau[None, :]
        for _ in range(45):
            mid = 0.5 * (lo + hi)
            total = expit((v[:, None, :] - mid[:, :, None]) / tau[None, :, None]).sum(axis=2)
            hi = np.where(total < items.k, mid, hi)
            lo = np.where(total < items.k, lo, mid)
        theta = 0.5 * (lo + hi)
        p = np.clip(expit((v[:, None, :] - theta[:, :, None]) / tau[None, :, None]), 1e-9, 1 - 1e-9)
        return np.einsum("rn,csn->rcs", responses, np.log(p)) + np.einsum("rn,csn->rcs", 1.0 - responses, np.log1p(-p))
    if tool == "morph":
        v = np.stack([b(items.points) for b in beliefs])                                            # (c, morphs, positions)
        z = v[:, None] / _tau(sigmas)[None, :, None, None]                                          # (c, s, morphs, positions)
        logsm = z - logsumexp(z, axis=3, keepdims=True)
        jj = np.arange(v.shape[1])
        gathered = logsm[:, :, jj[None, :], responses.astype(int)]                                  # (c, s, r, morphs)
        return gathered.sum(axis=3).transpose(2, 0, 1)
    raise ValueError(f"unknown tool {tool!r}")
