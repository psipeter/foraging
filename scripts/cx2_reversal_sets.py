"""Structured pair collections for the CX2 battery (PI, 2026-12-14; exploratory, not used by `cx2_items` yet): the axis triad (weights and directions), the rank-reversal trio and the ridge-aligned crossover quartet (interaction), their symmetric equivalents, how many of each it takes, and the sets of an occasion.

    ./venv/bin/python scripts/cx2_reversal_sets.py [--occasions 5] [--out figures/value_maps/cx2_reversal_sets]

Each map is a bump in shape and a bump in colour (the plus, crossing at P) plus a tilted diagonal ridge (`value_maps.DIAGONAL_PARAMS`). Key points: P (the plus crossing), A (the peak of the best additive belief, where an additive learner heads), S (the ridge summit, the true best bush). Every point is jittered
from the key points, every pair has a true gap of at least 8% of the map's range, and no pair is within 0.05 of another at both ends.
  axis triad          P jittered, a step in shape alone and a step in colour alone, the pairs P-shape step, P-colour step, shape step-colour step. The first two ask whether a feature's direction is known, the third which feature's loss is larger (the weights): its steps are chosen so that the pair flips when
                      the weights are off by about 1.2 to 1.6 times. Symmetric equivalents: the same triad with the steps on the other side of P.
  rank-reversal trio  three bushes near A, P and S and the three pairs between them: the additive belief and the true map order them differently. Symmetric equivalents: other exemplars of the same three roles (any bush within 0.05 of the additive peak's value, any bush within 8% of the best, a bush near P).
  crossover quartet   the four corners of a rectangle whose diagonal lies along the ridge, with its four single-feature pairs: the better shape depends on the colour. Symmetric equivalents: the rectangle on either side of the summit along the ridge.
Easy has no ridge structure (the plus, the additive peak and the best bush coincide): five axis triads and an anchor pair. Medium and hard: two axis triads (mirrored), two trios and one quartet = 16 pairs.
The power table simulates participants who hold one of the candidate beliefs (the true map, the additive belief, the plus only; shape-heavy, colour-heavy), answer with noise 0.25 or 0.5 of the map's SD, and are classified by likelihood: how often the belief is named correctly from n collections.
Writes `<out>.png` (every occasion's collections of every map), `<out>_summary.txt` (the budget and the power table).
"""

import os

for _v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ.setdefault(_v, "1")

import argparse
import textwrap
from pathlib import Path

import numpy as np
from scipy.special import ndtr

import cx2_maps
import cx2_pool as pool
import cx2_structured_pairs as sp
import cx2_tools as tools
import figure_paths
import value_composition as vc
import value_maps

GAP = 0.08                       # least true gap of a pair, in shares of the map's range
JITTER = 0.02


class Sets:
    def __init__(self, name):
        cx2_maps.use_diagonal()
        self.name = name
        self.p = value_maps.DIAGONAL_PARAMS[f"diag_{name}"]
        self.design = sp.Design(name)
        self.t = self.design.terms
        self.range = self.design.range
        self.lo = float(self.t.r.min())
        self.additive = self.t.combine(kh=0.0)
        self.heavy = [self.t.rescaled(self.t.combine(**{key: 1.5})) for key in ("kf", "kg")]
        bump = cx2_maps.bump
        self.plus_only = lambda x: self.p["a_s"] * bump(x[..., 0], self.p["s0"], self.p["w_s"]) + self.p["a_c"] * bump(x[..., 1], self.p["c0"], self.p["w_c"])
        i, j = np.unravel_index(self.t.r.argmax(), self.t.r.shape)
        self.S = np.array([vc.AX[i], vc.AX[j]])
        ia, ja = np.unravel_index(self.additive.grid.argmax(), self.additive.grid.shape)
        self.A = np.array([vc.AX[ia], vc.AX[ja]])
        self.P = np.array([self.p["s0"], self.p["c0"]])
        grid = np.stack(np.meshgrid(vc.AX, vc.AX, indexing="ij"), axis=-1).reshape(-1, 2)
        self.grid = grid
        self.true_n = (self.t.r.reshape(-1) - self.lo) / self.range
        add_n = (self.additive.grid.reshape(-1) - self.lo) / self.range
        self.A_set = grid[add_n >= add_n.max() - 0.05]               # exemplars of the additive peak
        self.S_set = grid[self.true_n >= 0.92]                         # exemplars of the best region
        self.root2 = np.sqrt(2.0)
        self.fallbacks = 0

    def jitter(self, x, rng, lo=0.0, hi=JITTER):
        r, th = rng.uniform(lo, hi), rng.uniform(0.0, 2.0 * np.pi)
        return np.clip(x + r * np.array([np.cos(th), np.sin(th)]), 0.02, 0.98)

    def beliefs(self, pts):
        """(true, additive, plus only, shape-heavy, colour-heavy) values of an array of points, in shares of the map's range."""
        pts = np.asarray(pts)
        f = lambda b: (b(pts) - self.lo) / self.range
        return (f(self.t.value), f(self.additive), self.plus_only(pts) / self.range, f(self.heavy[0]), f(self.heavy[1]))

    # ---- the collections

    def trio(self, rng, avoid):
        """Exemplars of A (the additive peak), P (the plus crossing, up to 0.1 off) and S (the best region); pairs (A, S), (P, S), (A, P) and (S, an added easy corner: `easy_corner`); true gaps of at least GAP; the additive belief's order opposite to the true one for all three pairs (medium) or for A-S and A-P (hard)."""
        names = (("A", "S"), ("P", "S"), ("A", "P"))
        for _ in range(8000):
            pts = {"A": self.jitter(self.A_set[rng.integers(len(self.A_set))], rng), "S": self.jitter(self.S_set[rng.integers(len(self.S_set))], rng), "P": self.jitter(self.P, rng, 0.0, 0.1)}
            if min(np.hypot(*(pts[a] - pts[b])) for a, b in names) < 0.15:
                continue
            b = self.beliefs(np.array([pts["A"], pts["P"], pts["S"]]))
            val, add = dict(zip("APS", b[0])), dict(zip("APS", b[1]))
            if min(abs(val[a] - val[c]) for a, c in names) < GAP:
                continue
            conflict = [np.sign(val[a] - val[c]) != np.sign(add[a] - add[c]) for a, c in names]
            need = [True, False, True] if self.name == "hard" else [True, True, True]
            if not all(c for c, n in zip(conflict, need) if n):
                continue
            x = self.easy_corner(pts["A"], pts["P"], pts["S"], rng)
            if x is None:
                continue
            pairs = np.array([[pts[a], pts[c]] for a, c in names] + [[pts["S"], x]])
            if tools.clear_of(pairs[:, 0], pairs[:, 1], avoid).all():
                return pairs, [f"{a} vs {c}" for a, c in names] + ["S vs the added corner (easy)"]
        raise RuntimeError("no trio found")

    def easy_corner(self, a, p, s_pt, rng):
        """The fourth point of a trio: a completion of the parallelogram (A + S - P, A + P - S, P + S - A) that is clearly low (under 0.3 of the range, at least 0.3 below S) and at least 0.12 from the three; else a low point near them. The pair S against it is easy."""
        low = lambda x: (self.t.value(x[None])[0] - self.lo) / self.range
        best = (self.t.value(s_pt[None])[0] - self.lo) / self.range
        ok = lambda x: 0.02 <= x.min() and x.max() <= 0.98 and min(np.hypot(*(x - y)) for y in (a, p, s_pt)) >= 0.12 and low(x) <= 0.3 and best - low(x) >= 0.3
        cands = [c for c in (a + s_pt - p, a + p - s_pt, p + s_pt - a) if ok(c)]
        if cands:
            return min(cands, key=low)
        centre = (a + p + s_pt) / 3.0
        for _ in range(400):
            c = np.clip(centre + rng.uniform(-0.35, 0.35, 2), 0.02, 0.98)
            if ok(c):
                return c
        return None

    def quartet(self, rng, avoid, side):
        """A rectangle with its diagonal along the ridge, centred on the ridge `side` (-1 or +1) of the summit (0.05 to 0.3 along it), jittered; the crossover must hold with effects of at least 0.3 map SD and GAP."""
        kind = self.p["kind"]
        direction = np.array([1.0, 1.0] if kind == "main" else [1.0, -1.0]) / self.root2
        for _ in range(10000):
            centre = self.S + direction * side * rng.uniform(0.05, 0.3)
            half = rng.uniform(0.09, 0.22)
            on1, on2 = centre - direction * half * self.root2, centre + direction * half * self.root2
            on1, on2 = self.jitter(on1, rng, 0.0, 0.03), self.jitter(on2, rng, 0.0, 0.03)
            s1, s2, c1, c2 = (on1[0], on2[0], on1[1], on2[1]) if kind == "main" else (on1[0], on2[0], on2[1], on1[1])
            if not (s2 - s1 >= 0.18 and c2 - c1 >= 0.18):
                continue
            corners = np.array([[s1, c1], [s2, c1], [s1, c2], [s2, c2]])
            if corners.min() < 0.02 or corners.max() > 0.98:
                continue
            v = self.t.value(corners)
            es1, es2, ec1, ec2 = v[1] - v[0], v[3] - v[2], v[2] - v[0], v[3] - v[1]
            effect = min(abs(es1), abs(es2), abs(ec1), abs(ec2))
            if not (es1 * es2 < 0 and ec1 * ec2 < 0) or effect < 0.3 * self.t.sd or effect / self.range < GAP:
                continue
            pairs = np.array([[corners[0], corners[1]], [corners[2], corners[3]], [corners[0], corners[2]], [corners[1], corners[3]]])
            if tools.clear_of(pairs[:, 0], pairs[:, 1], avoid).all():
                return pairs, ["shape pair, lower colour", "shape pair, higher colour", "colour pair, lower shape", "colour pair, higher shape"]
        raise RuntimeError("no quartet found")

    def axis_triad(self, rng, avoid, signs=None):
        """P jittered (up to 0.08), a step in shape alone and one in colour alone (the quad adds the corner with both steps, clearly the lowest: its pair with P is easy) (signs `signs` = (shape, colour) or random), both losing value; the colour step is chosen so that the third pair's flip point log(|dg| / |df|) (from the belief family's shape and colour terms) is a target (0.2 to 0.45 either way) and its interaction part is small: the third pair has a true gap and
        flips when the weights are off by about that much (a 1.5-times shape-heavy or colour-heavy participant answers it differently from the truth when the target is under 0.4)."""
        mags = np.linspace(0.06, 0.4, 35)
        for attempt in range(14000):
            base = self.jitter(self.P, rng, 0.0, 0.08)
            sgn = signs or (rng.choice([-1.0, 1.0]), rng.choice([-1.0, 1.0]))
            s_pt = base + np.array([sgn[0] * rng.uniform(0.1, 0.3), 0.0])
            c_pts = base + np.stack([np.zeros(len(mags)), sgn[1] * mags], axis=1)
            inside = (c_pts.min(axis=1) >= 0.02) & (c_pts.max(axis=1) <= 0.98)
            if s_pt.min() < 0.02 or s_pt.max() > 0.98 or not inside.any():
                continue
            c_pts = np.clip(c_pts, 0.0, 1.0)
            v0 = self.beliefs(base[None])[0][0]
            ls = v0 - self.beliefs(s_pt[None])[0][0]
            lc = v0 - self.beliefs(c_pts)[0]
            df, dg, dh, gap = self.pair_terms(np.repeat(s_pt[None], len(mags), axis=0), c_pts)                       # the third pair: shape step against colour step
            rho = np.log(np.abs(dg) / np.maximum(np.abs(df), 1e-9))
            target = rng.choice([-1.0, 1.0]) * rng.uniform(0.2, 0.45)
            good = inside & (ls >= 0.06) & (lc >= 0.06) & (df * dg < 0) & (np.abs(dh) <= 0.25 * np.minimum(np.abs(df), np.abs(dg))) & (gap >= 0.04) & (np.abs(rho - target) <= 0.07)
            if not good.any():
                continue
            k = int(np.flatnonzero(good)[0])
            d_pt = np.array([s_pt[0], c_pts[k][1]])                                               # the fourth corner of the rectangle: both steps
            if d_pt.min() < 0.02 or d_pt.max() > 0.98:
                continue
            vs = self.beliefs(np.array([base, s_pt, c_pts[k], d_pt]))[0]
            if not (vs[0] - vs[3] >= 0.15 and vs[3] <= min(vs[1], vs[2])):                        # the corner must be clearly the lowest, so that P against it is easy
                continue
            pairs = np.array([[base, s_pt], [base, c_pts[k]], [s_pt, c_pts[k]], [base, d_pt]])
            if tools.clear_of(pairs[:, 0], pairs[:, 1], avoid, 0.05 if attempt < 7000 else 0.03).all():                   # (crowded near P: the separation from earlier pairs relaxes after half the attempts)
                return pairs, ["P vs shape step", "P vs colour step", "shape step vs colour step", "P vs the far corner (easy)"]
        raise RuntimeError("no axis triad found")

    def pair_terms(self, a, b):
        """(df, dg, dh, gap): the shape, colour and interaction differences of the belief family's terms between bushes a and b (arrays (N, 2)), and the true gap as a share of the range."""
        t = self.t
        return t.f(a) - t.f(b), t.g(a) - t.g(b), t.h(a) - t.h(b), np.abs(t.value(a) - t.value(b)) / self.range

    def weight_pair(self, rng, avoid, target, steps=(0.15, 0.4), mags=(0.08, 0.5), jitter=0.12, dh_max=0.25):
        """One weights pair: S' (a shape step from a base near the plus crossing) against C' (a colour step), the colour step chosen so that the pair's flip point rho* = log(|dg| / |df|) is `target`, where df and dg are the shape and colour differences between the two bushes in the belief family's terms.
        The pair is matched on the interaction (|dh| at most `dh_max` of the smaller main-effect difference), so that a participant who lacks the interaction answers it as one who has it: only the weights decide. The base cancels in an additive belief; it is kept near P so that each bush differs
        from the plus's best in one feature only."""
        grid = np.linspace(mags[0], mags[1], 40)
        for attempt in range(9000):
            tol = (0.07, 0.12, 0.2)[attempt // 3000]                                  # (a threshold that is hard to reach is found within a wider band)
            base = self.jitter(self.P, rng, 0.0, jitter)
            sgn = (rng.choice([-1.0, 1.0]), rng.choice([-1.0, 1.0]))
            s_pt = base + np.array([sgn[0] * rng.uniform(*steps), 0.0])
            c_pts = base + np.stack([np.zeros(len(grid)), sgn[1] * grid], axis=1)
            inside = (c_pts.min(axis=1) >= 0.02) & (c_pts.max(axis=1) <= 0.98)
            if s_pt.min() < 0.02 or s_pt.max() > 0.98 or not inside.any():
                continue
            c_pts = np.clip(c_pts, 0.0, 1.0)
            df, dg, dh, gap = self.pair_terms(np.repeat(s_pt[None], len(grid), axis=0), c_pts)
            rho = np.log(np.abs(dg) / np.maximum(np.abs(df), 1e-9))
            ok = inside & (df * dg < 0) & (np.abs(dh) <= dh_max * np.minimum(np.abs(df), np.abs(dg))) & (gap >= 0.04) & (np.abs(df) + np.abs(dg) >= 0.3 * self.t.sd) & (np.abs(rho - target) <= tol)
            for k in np.flatnonzero(ok):
                pair = np.array([[s_pt, c_pts[k]]])
                if tools.clear_of(pair[:, 0], pair[:, 1], avoid, (0.05, 0.04, 0.03)[attempt // 3000]).all():
                    return pair, ["shape step vs colour step"]
        raise RuntimeError("no weights pair found")

    def anchor(self, rng, avoid):
        """An obvious pair: a bush within 8% of the best against one far down (true value under 0.3 of the range), for the noise level."""
        for _ in range(2000):
            hi, lo_ = self.grid[rng.choice(np.flatnonzero(self.true_n >= 0.92))], self.grid[rng.choice(np.flatnonzero(self.true_n <= 0.3))]
            pair = np.array([[self.jitter(hi, rng), self.jitter(lo_, rng)]])
            if tools.clear_of(pair[:, 0], pair[:, 1], avoid).all():
                return pair, ["anchor"]
        raise RuntimeError("no anchor found")


PLAN = {"easy": {"axis": 2, "weights": 12, "trio": 0, "quartet": 0}, "medium": {"axis": 1, "weights": 8, "trio": 1, "quartet": 1}, "hard": {"axis": 1, "weights": 0, "trio": 2, "quartet": 2}}          # B = 20 pairs per occasion
WEIGHT_TARGETS = {"easy": (0.1, 0.15, 0.2, 0.3, 0.4, 0.5), "medium": (0.1, 0.2, 0.3, 0.45)}       # the thresholds (log shape loss over colour loss, either sign) of the weights ladder


def build(name, occasions, seed=0):
    s = Sets(name)
    rng = np.random.default_rng(pool.seed_of("reversal", name, seed))
    plan, out, earlier = PLAN[name], [], []
    avoid = lambda: np.array(earlier).reshape(-1, 2, 2) if earlier else None
    for o in range(occasions):
        occ = {"axis": [], "weights": [], "trio": [], "quartet": []}
        first = None
        for k in range(plan["axis"]):
            signs = ((1.0, 1.0) if o % 2 == 0 else (-1.0, -1.0)) if plan["axis"] == 1 else (None if k == 0 else (-first[0], -first[1]))        # one quad: its steps on one side of P, then the other, from occasion to occasion; two: the second mirrors the first
            try:
                pairs, labels = s.axis_triad(rng, avoid(), signs)
            except RuntimeError:                                                     # (a side of P with no room for a good quad falls back to a free one)
                s.fallbacks += 1
                pairs, labels = s.axis_triad(rng, avoid(), None)
            if k == 0:
                first = (np.sign(pairs[0][1][0] - pairs[0][0][0]), np.sign(pairs[1][1][1] - pairs[1][0][1]))
            occ["axis"].append((pairs, labels))
            earlier += [tuple(p) for p in pairs]
        if plan["weights"]:
            targets = list(WEIGHT_TARGETS[name]) + [-t for t in WEIGHT_TARGETS[name]]
            order = [targets[(o + 2 * k + k // len(WEIGHT_TARGETS[name])) % len(targets)] for k in range(plan["weights"])]
            for target in order:
                pairs, labels = s.weight_pair(rng, avoid(), target)
                occ["weights"].append((pairs, labels))
                earlier += [tuple(p) for p in pairs]
        for k in range(plan["trio"]):
            pairs, labels = s.trio(rng, avoid())
            occ["trio"].append((pairs, labels))
            earlier += [tuple(p) for p in pairs]
        for k in range(plan["quartet"]):
            pairs, labels = s.quartet(rng, avoid(), side=-1.0 if (o + k) % 2 else 1.0)
            occ["quartet"].append((pairs, labels))
            earlier += [tuple(p) for p in pairs]
        out.append(occ)
    return s, out


# ---- how many collections does it take?

TYPES = {"trio": (0, 1, 2), "quartet": (0, 1), "weights": (0, 3, 4)}              # indices into `Sets.beliefs`: true, additive, plus only, shape-heavy, colour-heavy


def collections(s, kind, rng, size=250):
    """The belief differences (pool, 5 beliefs, pairs) of `size` jittered collections of a kind."""
    make = {"trio": lambda: s.trio(rng, None), "quartet": lambda: s.quartet(rng, None, rng.choice([-1.0, 1.0])), "weights": lambda: s.weight_pair(rng, None, rng.choice([-1.0, 1.0]) * rng.uniform(0.1, 0.5))}[kind]
    out = []
    for _ in range(size):
        pairs, _ = make()
        k = len(pairs)
        b = s.beliefs(pairs.reshape(-1, 2))
        out.append(np.array([bt.reshape(k, 2)[:, 0] - bt.reshape(k, 2)[:, 1] for bt in b]))
    return np.array(out)


def power(s, D, kind, sigma, n_list, rng, reps=300):
    """{n: share of simulated participants named correctly by likelihood among the candidate beliefs of `kind`} from n collections drawn at random from the pool."""
    scale = sigma * s.t.sd / s.range * np.sqrt(2.0)
    types = TYPES[kind]
    out = {}
    for n in n_list:
        correct = []
        for ti, true in enumerate(types):
            hits = 0
            for _ in range(reps):
                chosen = D[rng.integers(0, len(D), n)]                                           # (n, 5, pairs)
                answers = rng.random((n, D.shape[2])) < ndtr(chosen[:, true, :] / scale)
                ll = []
                for t in types:
                    p = np.clip(ndtr(chosen[:, t, :] / scale), 1e-9, 1 - 1e-9)
                    ll.append(np.where(answers, np.log(p), np.log1p(-p)).sum())
                hits += int(np.argmax(ll) == ti)
            correct.append(hits / reps)
        out[n] = float(np.mean(correct))
    return out


LEGEND = {"axis": "axis quad and weights pairs: are the direction of each feature and the larger loss (the weights) known?", "trio": "rank-reversal quad: does the participant hold the whole map, only the plus, or only the additive peak?", "quartet": "crossover quartet: does the better shape depend on the colour (the interaction)?"}
COLOURS = {"axis": "#f2c200", "weights": "#f2c200", "trio": "#e63946", "quartet": "#6a4c93"}


def occasion_pairs(occ):
    """[(kind, pair, label)] of one occasion."""
    return [(kind, pq, lab) for kind in ("axis", "weights", "trio", "quartet") for pairs, labels in occ[kind] for pq, lab in zip(pairs, labels)]


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--occasions", type=int, default=5)
    ap.add_argument("--out", default=str(figure_paths.figure_path("value_maps", "cx2_reversal_sets")))
    a = ap.parse_args(argv)
    maps = ("easy", "medium", "hard")
    built = {n: build(n, a.occasions) for n in maps}
    rng = np.random.default_rng(0)
    lines = ["Pairs per occasion (B = 20), counted from the built sets:"]
    for n in maps:
        counts = {kind: sum(len(pairs) for pairs, _ in built[n][1][0][kind]) for kind in ("axis", "weights", "trio", "quartet")}
        totals = {len(occasion_pairs(occ)) for occ in built[n][1]}
        easy = sum("easy" in lab for _, _, lab in occasion_pairs(built[n][1][0]))
        lines.append(f"  {n:6s} axis quads {counts['axis']} + weights pairs {counts['weights']} + rank-reversal quads {counts['trio']} + crossover quartets {counts['quartet']} = {sum(counts.values())} pairs (of which {easy} easy pairs from the added corners); every occasion has {sorted(totals)} pairs; {a.occasions} occasions = {a.occasions * sum(counts.values())} pairs")
    lines += ["", "How many does it take? Share of simulated participants whose belief is named correctly by likelihood (noise 0.25 | 0.5): quartets and rank-reversal quads from n collections, weights from m pairs (true weights / shape-heavy x1.5 / colour-heavy x1.5; the axis quad's weights pair counts as one). Weights pairs per occasion: easy 14 (two axis quads and 12), medium 9 (one and 8): 70 and 45 in a session.", ""]
    for n in maps:
        s, _ = built[n]
        for kind, counts in (("weights", (9, 14, 20, 45, 70)), ("trio", (1, 2, 5, 10)), ("quartet", (1, 2, 5, 10))):
            if (kind in ("trio", "quartet") and n == "easy") or (kind == "weights" and n == "hard"):
                continue
            D = collections(s, kind, rng, size=300)
            row = []
            for sigma in (0.25, 0.5):
                pw = power(s, D, kind, sigma, counts, rng)
                row.append(" ".join(f"{k}: {100 * v:3.0f}%" for k, v in pw.items()))
            what = {"weights": "weights pairs m", "trio": "rank-reversal quads n (true map / additive / plus only)", "quartet": "quartets n (true map / additive)"}[kind]
            lines.append(f"  {n:6s} {what:56s} noise 0.25  {row[0]}   |  noise 0.5  {row[1]}")
    lines += ["", "mirrored axis quads that fell back to a free side (no room for a good quad on that side of P): " + ", ".join(f"{n} {built[n][0].fallbacks}" for n in maps)]
    text = "\n".join(lines)
    Path(a.out + "_summary.txt").write_text(text + "\n")

    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, axes = plt.subplots(2, 3, figsize=(16, 11.6), gridspec_kw={"wspace": 0.12, "hspace": 0.2})
    for j, n in enumerate(maps):
        s, occs = built[n]
        for i, shown in enumerate((occs[:1], occs)):
            ax = axes[i, j]
            r = s.t.r
            ax.imshow(r.T, origin="lower", extent=(0, 1, 0, 1), cmap="Blues", vmin=r.min(), vmax=r.max(), alpha=0.75)
            count = 0
            for occ in shown:
                for kind, pq, lab in occasion_pairs(occ):
                    count += 1
                    ax.plot([pq[0][0], pq[1][0]], [pq[0][1], pq[1][1]], "--" if "easy" in lab else "-", color=COLOURS[kind], linewidth=1.8 if i == 0 else 1.3, alpha=0.9 if i == 0 else 0.7, zorder=3)
                    ax.plot([pq[0][0], pq[1][0]], [pq[0][1], pq[1][1]], "o", color=COLOURS[kind], markeredgecolor="k", markeredgewidth=0.4, markersize=5 if i == 0 else 3.5, zorder=4)
            for label, x, mk in (("P", s.P, "+"), ("A", s.A, "x"), ("S", s.S, "*")):
                ax.plot(*x, mk, color="k", markersize=11, markeredgewidth=1.8, zorder=6)
                ax.annotate(label, x + 0.015, fontsize=10, fontweight="bold", zorder=6)
            ax.set_title(f"{n}: " + ("occasion 1" if i == 0 else f"all {len(occs)} occasions") + f" ({count} pairs)", fontsize=11, fontweight="bold", loc="left")
            ax.set_xlim(0, 1)
            ax.set_ylim(0, 1)
            ax.set_aspect("equal")
            ax.set_xlabel("shape")
            ax.set_ylabel("colour")
    handles = [plt.Line2D([0], [0], color=COLOURS[k], lw=3, label=textwrap.fill(LEGEND[k], 60)) for k in ("axis", "trio", "quartet")]
    handles.append(plt.Line2D([0], [0], color="#52606d", lw=2, ls="--", label="dashed: the easy pair from a quad's added corner (for the noise level)"))
    fig.legend(handles=handles, loc="lower center", ncol=2, fontsize=8, frameon=False)
    fig.suptitle("B = 20 pairs per occasion. Top: occasion 1. Bottom: all five occasions overlaid (new jittered sets each occasion). P plus crossing (+), A the additive learner's peak (x), S the ridge summit (*). Easy has only the plus; hard has no usable weights.", fontsize=9, y=0.985)
    fig.subplots_adjust(left=0.04, right=0.99, top=0.93, bottom=0.1)
    fig.savefig(a.out + ".png", dpi=120)
    print(text)


if __name__ == "__main__":
    main()
