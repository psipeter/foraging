"""A quick check of skewed worlds (PI, 2026-12-04): patches of 7 bushes with only a few high-value bushes and many low-value ones, made by drawing the world's pool of (shape, colour) points with more density in the
low-paying part of the value map. Two questions: does it separate the agents (the nearest agent, which harvests everything, should lose against the learner and the oracle), and does it leak the rule (are the high-value bushes
the odd ones out in their patch, or the rare ones in the world, so that a participant could guess which bushes are good before sampling)?

    ./venv/bin/python scripts/skewed_worlds_check.py [--session TUT_S2] [--worlds 8] [--skews 0,1,2,3,4]

Skew k draws the pool with density proportional to (1 - value / peak + 0.02) ** k over the plane (0 = the uniform cover of the plane that worlds have now), then deals it into the patches with the greedy balanced deal of
`tiles.place_balanced` (`--placement random` deals the pool in random order instead, so patches differ in quality) (every patch gets one bush of every value band, best band first to the poorest patch: equal patch sums). The world is the session's own map and layout with 7 bushes per patch; only the features of the bushes are
replaced (a filtered rebuild of the world: neither the simulator nor tiles.py is edited). Exploratory: nothing is recorded in the results database.
"""

import argparse
import dataclasses

import numpy as np
from scipy.stats import qmc, spearmanr

import agents
import sim
import world as worldmod
from tutorial_benchmarks import patches


def skewed_pool(n, valuemap_fn, skew, rng):
    """`n` points of the plane with density ~ (1 - value/peak + 0.02) ** skew, evenly: the points of a 3-dimensional scrambled Halton sequence (shape, colour, and a third coordinate that decides acceptance) whose third
    coordinate is below the density at the point's (shape, colour). With skew 0 every point is accepted: the first `n` points of the sequence, the same even cover of the plane that worlds have now."""
    sampler = qmc.Halton(d=3, scramble=True, seed=rng)
    peak = float(valuemap_fn(*np.random.default_rng(1).uniform(0, 1, (2, 50000))).max())
    kept = np.empty((0, 2))
    while len(kept) < n:
        cand = sampler.random(4096)
        v = valuemap_fn(cand[:, 0], cand[:, 1])
        w = (1.0 - v / peak + 0.02) ** skew
        kept = np.concatenate([kept, cand[cand[:, 2] < w / w.max() if skew > 0 else np.ones(len(cand), bool)][:, :2]]) if skew > 0 else np.concatenate([kept, cand[:, :2]])
    return kept[:n]


def deal_balanced(values, site_patch, n_patches, rng):
    """The greedy balanced deal: the pool in bands of one per patch, best first; inside a band the best bush to the patch with the least so far. Returns the pool index of each site."""
    order = np.argsort(-values, kind="stable")
    sites = [rng.permutation(np.flatnonzero(site_patch == t)) for t in range(n_patches)]
    total, filled, out, cursor = np.zeros(n_patches), np.zeros(n_patches, dtype=int), np.empty(len(values), dtype=int), 0
    while cursor < len(order):
        open_p = np.flatnonzero(filled < np.array([len(s) for s in sites]))
        ranked = open_p[np.lexsort((rng.random(len(open_p)), total[open_p]))]
        for t, b in zip(ranked, order[cursor:cursor + len(open_p)]):
            out[sites[t][filled[t]]] = b
            total[t] += values[b]
            filled[t] += 1
        cursor += len(open_p)
    return out


def rebuild(w, shape, color, rng):
    """The world `w` with the bushes' features replaced (value, canopy, moisture and the fruit rewards follow, by the generator's own formulas)."""
    p = w.params
    layout, assignment, reward_name = worldmod.stage_names(p)
    value = worldmod.REWARDS[reward_name](p.reward_function, shape, color)
    lo, hi = p.shape_range
    t = np.clip((shape - lo) / max(hi - lo, 1e-9), 0.0, 1.0)
    w_lo, w_hi = p.canopy_width_range
    radius = (w_hi + (w_lo - w_hi) * t) * 0.5
    moisture = w.terrain.moisture(w.pos[:, 0], w.pos[:, 1])
    fruit = np.maximum(0, np.rint(value[:, None] + rng.standard_normal((len(shape), int(p.fruit_count))) * float(p.reward_std))).astype(np.int32)
    out = dataclasses.replace(w, shape=shape, color=color, moisture=moisture, canopy_radius=radius, value=value, fruit_reward=fruit)
    out._terrain = w.terrain
    return out


def knn_rarity(points, k=10):
    """Distance to the k-th nearest other point (larger = rarer)."""
    d = np.linalg.norm(points[:, None] - points[None], axis=-1)
    return np.sort(d, axis=1)[:, k]


def leakage(w, members):
    """What a participant could read off the bushes without sampling: the rank correlation of value with (a) how rare a bush's features are in the world, (b) how far it is from its patch's centroid, and
    the share of patches whose best bush is also the rarest (c) or the most outlying (d) one of the patch (chance 1/7)."""
    f = np.stack([w.shape, w.color], axis=1)
    rare = knn_rarity(f)
    rare_shape = knn_rarity(f[:, :1])
    rare_color = knn_rarity(f[:, 1:])
    out_of_patch = np.empty(w.n)
    top_rare = top_out = 0
    for m in members:
        out_of_patch[m] = np.linalg.norm(f[m] - f[m].mean(axis=0), axis=1)
        best = m[np.argmax(w.value[m])]
        top_rare += int(best == m[np.argmax(rare[m])])
        top_out += int(best == m[np.argmax(out_of_patch[m])])
    return {"rho_rarity": spearmanr(w.value, rare)[0], "rho_rarity_shape": spearmanr(w.value, rare_shape)[0], "rho_rarity_color": spearmanr(w.value, rare_color)[0],
            "rho_outlier": spearmanr(w.value, out_of_patch)[0], "best_is_rarest": top_rare / len(members), "best_is_outlier": top_out / len(members)}


def run(session, n_worlds, skews, seed, placement="balanced"):
    base = worldmod.make_world(session, seed, tile_bushes=7, session_duration=180.0)
    members, _ = patches(base)
    site_patch = np.empty(base.n, dtype=int)
    for t, m in enumerate(members):
        site_patch[m] = t
    p = base.params
    _, _, reward_name = worldmod.stage_names(p)
    fn = lambda s, c: worldmod.REWARDS[reward_name](p.reward_function, s, c)
    peak = float(fn(*np.random.default_rng(1).uniform(0, 1, (2, 50000))).max())
    print(f"placement {placement}: {session}: {base.n} bushes in {len(members)} patches of {sorted({len(m) for m in members})}, duration {base.session_duration:.0f} s, reward noise {p.reward_std}, map peak about {peak:.1f}\n")
    rows = {}
    for skew in skews:
        res = {k: [] for k in ("nearest", "oracle", "learner")}
        stats = {"mean_value": [], "good_share": [], "patch_good": [], "patch_top2_share": []}
        leaks = []
        for i in range(n_worlds):
            rng = np.random.default_rng([seed, i, int(skew * 10)])
            pool = skewed_pool(base.n, fn, skew, rng)
            v = fn(pool[:, 0], pool[:, 1])
            pick = deal_balanced(v, site_patch, len(members), rng) if placement == "balanced" else rng.permutation(len(v))          # "random": the pool in random order, so patches differ in quality
            w = rebuild(base, pool[pick, 0], pool[pick, 1], rng)
            stats["mean_value"].append(w.value.mean())
            stats["good_share"].append((w.value >= 0.7 * peak).mean())
            stats["patch_good"].append(np.mean([(w.value[m] >= 0.7 * peak).sum() for m in members]))
            stats["patch_top2_share"].append(np.mean([np.sort(w.value[m])[-2:].sum() / w.value[m].sum() for m in members]))
            leaks.append(leakage(w, members))
            for name, factory in (("nearest", agents.NearestAgent), ("oracle", lambda: agents.GreedyAgent(15.0, "rate")), ("learner", agents.DeltaRuleAgent)):
                res[name].append(sim.run_episode(factory(), w, agent_rng=np.random.default_rng(i)).total)
        rows[skew] = (res, stats, leaks)
        m = {k: float(np.mean(v)) for k, v in res.items()}
        se = {k: float(np.std(v, ddof=1) / np.sqrt(len(v))) for k, v in res.items()}
        print(f"skew {skew}: bush value mean {np.mean(stats['mean_value']):.2f} | bushes >= 70% of peak: {100 * np.mean(stats['good_share']):.1f}% of the world, {np.mean(stats['patch_good']):.2f} per patch | the best 2 bushes hold {100 * np.mean(stats['patch_top2_share']):.0f}% of a patch's value")
        print(f"        points in 180 s: nearest {m['nearest']:.0f} (se {se['nearest']:.0f}), oracle {m['oracle']:.0f} (se {se['oracle']:.0f}), learner {m['learner']:.0f} (se {se['learner']:.0f}) | learner - nearest {m['learner'] - m['nearest']:+.0f}, oracle - nearest {m['oracle'] - m['nearest']:+.0f}")
        lk = {k: float(np.mean([l[k] for l in leaks])) for k in leaks[0]}
        print(f"        leakage: rank correlation of value with world rarity {lk['rho_rarity']:+.2f} (shape alone {lk['rho_rarity_shape']:+.2f}, colour alone {lk['rho_rarity_color']:+.2f}), with the distance from the patch centroid {lk['rho_outlier']:+.2f}; "
              f"the patch's best bush is its rarest one in {100 * lk['best_is_rarest']:.0f}% and its most outlying in {100 * lk['best_is_outlier']:.0f}% of patches (chance {100 / 7:.0f}%)")
    return rows


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--session", default="TUT_S2")
    ap.add_argument("--worlds", type=int, default=8)
    ap.add_argument("--skews", default="0,1,2,3,4")
    ap.add_argument("--seed", type=int, default=9182)
    ap.add_argument("--placement", choices=["balanced", "random"], default="balanced", help="balanced = equal patch totals (what worlds have now), random = patches differ")
    args = ap.parse_args()
    run(args.session, args.worlds, [float(x) for x in args.skews.split(",")], args.seed, args.placement)


if __name__ == "__main__":
    main()
