"""Structured binary pairs for the CX2 battery: some for the weights, some for the interaction, built from the logic of the value map (PI, 2026-12-14; exploratory: not used by `cx2_items` yet).

    ./venv/bin/python scripts/cx2_structured_pairs.py [--diagonal] [--noise 0.25 0.5] [--out figures/value_maps/cx2_structured_pairs]

The belief family of `cx2_recovery`: B = mu + norm (a f + b g + lam h), a = exp(rho / 2), b = exp(-rho / 2), f, g, h the ANOVA terms of the true map (the shape and colour main effects and the interaction).
Three kinds of pair, each with a stated job:
  weight ladder   a trade-off pair: the shape difference df and the colour difference dg of the two bushes have opposite signs, and the interaction part dh is small. The pair's answer flips when rho passes ln(|dg| / |df|), so choosing |dg| / |df| puts the pair's threshold where we want
                  it: a ladder of pairs with thresholds rho* = +-0.15 ... +-0.7 brackets a participant's shape-to-colour weight ratio (a participant who weighs shape more than the threshold answers one way, otherwise the other). True gap of at least 0.05 of the map's range, so the true answer exists.
  interaction ladder  the same for the interaction: the additive part and the interaction part pull opposite ways, the answer flips at an interaction strength lam* = |df + dg| / |dh| (0.25 ... 0.9), the shape and colour effects alike so that the weights do not matter.
  pure-interaction pair  the two bushes have the same shape effect and the same colour effect (|df|, |dg| small) and differ in the interaction: no weighting of the features and no additive belief can tell them apart, the true answer is the interaction's.
  crossover quartet  four corners (s1, c1), (s2, c1), (s1, c2), (s2, c2) at which the shape effect s2 against s1 changes sign between c1 and c2 and the colour effect changes sign between s1 and s2 (which feature is better depends on the other), each effect at least 0.4 map SD: four pairs, two varying in shape alone
                  and two in colour alone. An additive participant answers both shape pairs alike; a conjunctive one differently.
All bushes are in the upper part of the map (at least 0.5 of the way from its lowest to its highest value; relaxed in steps if too few candidates). Per occasion: easy 16 weight-ladder pairs; medium 6 weight-ladder, 4 interaction-ladder, 2 pure-interaction, 1 quartet; hard 4 interaction-ladder, 4 pure-interaction, 2 quartets. New pairs every occasion (no pair within 0.05 of an earlier one at both ends).
Writes `<out>.png` (one occasion drawn) and `<out>_summary.txt` (the information of the five occasions' 80 pairs: the standard error of rho and lam, the additive-versus-conjunctive divergence, and the specificity of each kind: what the weight pairs say about the interaction and the reverse).
"""

import os

for _v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ.setdefault(_v, "1")

import argparse
from pathlib import Path

import numpy as np

import cx2_items
import cx2_maps
import cx2_pair_information as pi
import cx2_pool as pool
import cx2_recovery as rec
import cx2_tools as tools
import figure_paths

LADDER = (0.15, 0.3, 0.45, 0.7)                  # rho thresholds of the ladder, each used with both signs
MAPS = ("easy", "medium", "hard")
PLAN = {"easy": {"ladder": 16, "ilad": 0, "tie": 0, "quartets": 0}, "medium": {"ladder": 6, "ilad": 4, "tie": 2, "quartets": 1}, "hard": {"ladder": 0, "ilad": 4, "tie": 4, "quartets": 2}}
ILADDER = (0.25, 0.5, 0.75, 0.9)
GAP = 0.05                                       # least true gap of a ladder pair, as a share of the map's range
EFFECT = 0.4                                     # least effect of a crossover quartet, in map SDs


class Design:
    def __init__(self, map_name):
        self.m = rec.model(map_name)
        self.terms = self.m.terms
        lo, hi = float(self.terms.r.min()), float(self.terms.r.max())
        self.range = hi - lo
        self.vn = lambda p: (self.terms.value(p) - lo) / self.range
        self.additive = self.terms.combine(kh=0.0)

    def zone(self, p, level):
        return self.vn(p) >= level

    def pool(self, rng, n=80000, far=0.15):
        a, b = rng.random((n, 2)), rng.random((n, 2))
        keep = np.hypot(*(a - b).T) >= far
        return a[keep], b[keep]

    def ladder(self, thresholds, count, rng, avoid):
        """`count` trade-off pairs, `count` / len(thresholds) near each threshold rho*."""
        t = self.terms
        for level in (0.6, 0.5, 0.4, 0.0):
            a, b = self.pool(rng)
            ok = self.zone(a, level) & self.zone(b, level)
            a, b = a[ok], b[ok]
            df, dg, dh = t.f(a) - t.f(b), t.g(a) - t.g(b), t.h(a) - t.h(b)
            gap = np.abs(t.value(a) - t.value(b)) / self.range
            valid = (df * dg < 0) & (np.abs(dh) <= 0.25 * np.minimum(np.abs(df), np.abs(dg))) & (gap >= GAP) & (np.abs(df) + np.abs(dg) >= 0.5 * t.sd) & tools.clear_of(a, b, avoid)
            rho_star = np.log(np.abs(dg) / np.maximum(np.abs(df), 1e-12))
            per = count // len(thresholds)
            chosen = []
            for target in thresholds:
                for tol in (0.05, 0.1, 0.2):                                       # (a threshold with few candidates is found within a wider band)
                    close = np.flatnonzero(valid & (np.abs(rho_star - target) <= tol))
                    if len(close) >= 3 * per:
                        break
                if len(close) < per:
                    break
                top = close[np.argsort(-(np.abs(df) + np.abs(dg))[close])[:30]]
                chosen += list(rng.choice(top, size=per, replace=False))
            else:
                return np.stack([a[chosen], b[chosen]], axis=1), [float(rho_star[i]) for i in chosen]
        raise RuntimeError("no weight ladder found")

    def ties(self, count, rng, avoid):
        """Pure-interaction pairs: the two bushes have the same shape effect (|df| small) and the same colour effect (|dg| small), so no weighting of the features and no additive belief can tell them apart, but they differ in the interaction (|dh| large): the true answer is the interaction's."""
        t = self.terms
        for level in (0.6, 0.5, 0.4, 0.0):
            a, b = self.pool(rng, n=300000)
            ok = self.zone(a, level) & self.zone(b, level)
            a, b = a[ok], b[ok]
            df, dg, dh = t.f(a) - t.f(b), t.g(a) - t.g(b), t.h(a) - t.h(b)
            valid = (np.abs(df) <= 0.1 * t.sd) & (np.abs(dg) <= 0.1 * t.sd) & (np.abs(dh) >= 0.5 * t.sd) & tools.clear_of(a, b, avoid)
            idx = np.flatnonzero(valid)
            if len(idx) >= 3 * count:
                top = idx[np.argsort(-np.abs(dh)[idx])[:max(60, 6 * count)]]
                pick = rng.choice(top, size=count, replace=False)
                return np.stack([a[pick], b[pick]], axis=1)
        raise RuntimeError("no tie pairs found")

    def interaction_ladder(self, thresholds, count, rng, avoid):
        """Pairs whose answer flips at an interaction strength lam* = |df + dg| / |dh|: the additive part and the interaction part pull opposite ways, the shape and colour effects are alike (robust to the weights: |df - dg| <= 0.5 |df + dg|)."""
        t = self.terms
        for level in (0.6, 0.5, 0.4, 0.0):
            a, b = self.pool(rng, n=200000)
            ok = self.zone(a, level) & self.zone(b, level)
            a, b = a[ok], b[ok]
            df, dg, dh = t.f(a) - t.f(b), t.g(a) - t.g(b), t.h(a) - t.h(b)
            add = df + dg
            valid = (add * dh < 0) & (np.abs(df - dg) <= 0.5 * np.abs(add)) & (np.abs(dh) >= 0.5 * t.sd) & tools.clear_of(a, b, avoid)
            lam_star = np.abs(add) / np.maximum(np.abs(dh), 1e-12)
            per = count // len(thresholds)
            chosen = []
            for target in thresholds:
                for tol in (0.05, 0.1, 0.2):
                    close = np.flatnonzero(valid & (np.abs(lam_star - target) <= tol))
                    if len(close) >= 3 * per:
                        break
                if len(close) < per:
                    break
                top = close[np.argsort(-np.abs(dh)[close])[:30]]
                chosen += list(rng.choice(top, size=per, replace=False))
            else:
                return np.stack([a[chosen], b[chosen]], axis=1)
        raise RuntimeError("no interaction ladder found")

    def quartets(self, count, rng, avoid):
        t = self.terms
        n = 80000
        s1, c1 = rng.random(n), rng.random(n)
        s2, c2 = s1 + rng.uniform(0.15, 0.5, n), c1 + rng.uniform(0.15, 0.5, n)
        ok = (s2 <= 1) & (c2 <= 1)
        s1, s2, c1, c2 = s1[ok], s2[ok], c1[ok], c2[ok]
        q = np.stack([np.stack([s1, c1], -1), np.stack([s2, c1], -1), np.stack([s1, c2], -1), np.stack([s2, c2], -1)], axis=1)
        v = t.value(q)
        es1, es2 = v[:, 1] - v[:, 0], v[:, 3] - v[:, 2]                    # the shape effect at c1 and at c2
        ec1, ec2 = v[:, 2] - v[:, 0], v[:, 3] - v[:, 1]                    # the colour effect at s1 and at s2
        cross = (es1 * es2 < 0) & (ec1 * ec2 < 0)
        size = np.minimum.reduce([np.abs(es1), np.abs(es2), np.abs(ec1), np.abs(ec2)]) / t.sd
        low = self.vn(q).min(axis=1)
        out = []
        while len(out) < count:
            for effect in (EFFECT, 0.25, 0.15):                            # the strictest setting that still leaves candidates: high corners first, then a strong crossover
                for level in (0.5, 0.4, 0.3, 0.0):
                    good = np.flatnonzero(cross & (low >= level) & (size >= effect))
                    if len(good) < 20:
                        continue
                    top = good[np.argsort(-size[good])[:max(400, 40 * count)]]
                    found = None
                    for i in rng.permutation(top):
                        pairs = np.stack([q[i, [0, 2, 0, 1]], q[i, [1, 3, 2, 3]]], axis=1)              # (4, 2, 2): shape at c1, shape at c2, colour at s1, colour at s2
                        if tools.clear_of(pairs[:, 0], pairs[:, 1], avoid).all() and all(np.hypot(*(q[i].mean(axis=0) - o.mean(axis=0))) >= 0.15 for o in out):
                            found = i
                            break
                    if found is not None:
                        out.append(q[found])
                        break
                else:
                    continue
                break
            else:
                raise RuntimeError("no crossover quartets found")
        return np.concatenate([np.stack([c[[0, 2, 0, 1]], c[[1, 3, 2, 3]]], axis=1) for c in out], axis=0)


def occasion(design, plan, thresholds_signed, rng, earlier):
    """One occasion's 16 pairs and their kinds."""
    avoid = np.array(earlier).reshape(-1, 2, 2) if len(earlier) else None
    pairs, kinds = [], []
    parts = []
    if plan["ladder"]:
        p, _ = design.ladder(thresholds_signed, plan["ladder"], rng, avoid)
        parts.append((p, "ladder"))
    if plan["ilad"]:
        parts.append((design.interaction_ladder(ILADDER[:plan["ilad"]] if plan["ilad"] <= len(ILADDER) else ILADDER, plan["ilad"], rng, avoid), "ilad"))
    if plan["tie"]:
        parts.append((design.ties(plan["tie"], rng, avoid), "tie"))
    if plan["quartets"]:
        parts.append((design.quartets(plan["quartets"], rng, avoid), "quartet"))
    for p, k in parts:
        pairs.append(p)
        kinds += [k] * len(p)
    pairs = np.concatenate(pairs)
    flip = rng.random(len(pairs)) < 0.5
    return np.where(flip[:, None, None], pairs[:, ::-1], pairs), kinds


def build(map_name, occasions=5, seed=0):
    design = Design(map_name)
    plan = PLAN[map_name]
    rng = np.random.default_rng(pool.seed_of("structured", map_name, seed))
    n_w = plan["ladder"]
    thresholds = [s * x for x in LADDER for s in (-1, 1)][:n_w] if n_w <= 8 else [s * x for x in (0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.8, 1.0) for s in (-1, 1)][:n_w // 2 * 2]
    thresholds = thresholds[: max(1, min(len(thresholds), n_w))] if n_w else []
    items, earlier = [], []
    for o in range(occasions):
        pairs, kinds = occasion(design, plan, thresholds, rng, earlier)
        earlier += [tuple(p) for p in pairs]
        items.append((pairs, kinds))
    return design, items


def information(design, items, sigma):
    """Standard errors and KL of the five occasions' pairs, by kind: {set name: (se rho, se lam, KL)}."""
    m, scale = design.m, sigma * design.terms.sd * np.sqrt(2.0)
    allp = np.concatenate([p for p, _ in items])
    kinds = np.array([k for _, ks in items for k in ks])
    out = {}
    for name, sel in (("all", np.ones(len(allp), bool)), ("weight ladder", kinds == "ladder"), ("interaction ladder", kinds == "ilad"), ("pure interaction", kinds == "tie"), ("quartet", kinds == "quartet")):
        if not sel.any():
            continue
        grad, delta, add = pi.gradients(m, allp[sel, 0], allp[sel, 1])
        F = pi.fisher_set(grad, delta, scale)
        out[name] = (pi.standard_errors(F), float(pi.kl(delta / scale, add / scale).sum()), int(sel.sum()))
    return out


def discrimination(design, items, sigma):
    """{kind: (weights, interaction detection, interaction half)}: the summed Kullback-Leibler divergence (nats) of the answers of a participant with the true belief from one whose weights are off by 1.5 (the nearer of the two directions), whose interaction is absent (lam 0) and whose interaction is half (lam 0.5)."""
    m, scale = design.m, sigma * design.terms.sd * np.sqrt(2.0)
    allp = np.concatenate([p for p, _ in items])
    kinds = np.array([k for _, ks in items for k in ks])
    thetas = np.array([[0, 0, 0, 1.0], [0, 0, np.log(1.5), 1.0], [0, 0, -np.log(1.5), 1.0], [0, 0, 0, 0.0], [0, 0, 0, 0.5]])
    delta = m.values(thetas, allp[:, 0]) - m.values(thetas, allp[:, 1])                  # (5, P)
    z = delta / scale
    div = [pi.kl(z[0], z[i]) for i in range(1, 5)]
    per = {"weights": np.minimum(div[0], div[1]), "lam 0": div[2], "lam 0.5": div[3]}
    out = {}
    for name, sel in (("weight ladder", kinds == "ladder"), ("interaction ladder", kinds == "ilad"), ("pure interaction", kinds == "tie"), ("quartet", kinds == "quartet"), ("all", np.ones(len(kinds), bool))):
        if sel.any():
            out[name] = tuple(float(per[k][sel].sum()) for k in ("weights", "lam 0", "lam 0.5"))
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--diagonal", action="store_true")
    ap.add_argument("--noise", type=float, nargs="*", default=[0.25, 0.5])
    ap.add_argument("--out", default=str(figure_paths.figure_path("value_maps", "cx2_structured_pairs")))
    a = ap.parse_args(argv)
    if a.diagonal:
        cx2_maps.use_diagonal()
    lines = ["Structured pairs (80 pairs of 5 occasions): Cramer-Rao standard errors of the weights (rho) and the interaction (lam), region shift and noise level free, and the additive-versus-conjunctive divergence (nats), by kind of pair; against the shipped pairs", ""]
    built = {}
    for name in MAPS:
        design, items = build(name)
        built[name] = (design, items)
        shipped = [(np.array([[p["left"], p["right"]] for p in o["pairs"]]), [p["kind"] for p in o["pairs"]]) for o in cx2_items.build(name)]
        lines.append(f"{name}: plan per occasion {PLAN[name]}")
        for sigma in a.noise:
            for label, its in (("shipped", shipped), ("structured", items)):
                info = information(design, its, sigma)
                disc = discrimination(design, its, sigma)
                for kind, ((se_rho, se_lam), kl, n) in info.items():
                    if label == "shipped" and kind != "all":
                        continue
                    r = f"{se_rho:.3f}" if se_rho < 5 else "not identified"
                    l = f"{se_lam:.3f}" if se_lam < 50 else "not identified"
                    dw, d0, dh = disc[kind]
                    lines.append(f"   noise {sigma}  {label:10s} {kind:19s} n={n:3d}  se(rho) {r:>14s}  se(lam) {l:>14s}  | divergence from: weights x1.5 {dw:6.1f}  no interaction {d0:6.1f}  half interaction {dh:6.1f}")
        vn = design.vn(np.concatenate([p for p, _ in items]).reshape(-1, 2))
        lines.append(f"   structured pairs: bushes in the high-value zone (>= 0.6) {100 * np.mean(vn >= 0.6):.0f}%, mean relative value {vn.mean():.2f}")
        lines.append("")
    text = "\n".join(lines)
    Path(a.out + "_summary.txt").write_text(text + "\n")
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    import value_composition as vc
    colours = {"ladder": "#e76f51", "ilad": "#f4a261", "tie": "#2a9d8f", "quartet": "#6a4c93"}
    fig, axes = plt.subplots(1, 3, figsize=(15, 5.4))
    for ax, name in zip(axes, MAPS):
        design, items = built[name]
        r = design.terms.r
        ax.imshow(r.T, origin="lower", extent=(0, 1, 0, 1), cmap="Blues", vmin=r.min(), vmax=r.max(), alpha=0.8)
        pairs, kinds = items[0]
        v = design.terms.value(pairs)
        for k, (pq, kind) in enumerate(zip(pairs, kinds)):
            win = 0 if v[k, 0] > v[k, 1] else 1
            ax.plot([pq[0][0], pq[1][0]], [pq[0][1], pq[1][1]], "-", color=colours[kind], linewidth=1.6, alpha=0.9)
            ax.plot(*pq[win], "o", color="#f2c200", markeredgecolor="k", markersize=5)
            ax.plot(*pq[1 - win], "o", color="white", markeredgecolor="k", markersize=5)
        ax.set_title(f"{name}: occasion 1", fontsize=10)
        ax.set_xlim(0, 1)
        ax.set_ylim(0, 1)
        ax.set_xlabel("shape")
        ax.set_ylabel("colour")
    handles = [plt.Line2D([0], [0], color=c, label={"ladder": "weight ladder (trade-off)", "ilad": "interaction-strength ladder", "tie": "pure-interaction pair", "quartet": "crossover quartet (single-feature pairs)"}[k]) for k, c in colours.items()]
    axes[0].legend(handles=handles, fontsize=7, loc="lower right")
    fig.tight_layout()
    fig.savefig(a.out + ".png", dpi=130)
    print(text)


if __name__ == "__main__":
    main()
