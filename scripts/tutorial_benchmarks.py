"""Rough benchmarks for the tutorial's timed lesson: what simple agents score in the 90 s that follow the two exhausted patches of TUT_S1, against what they score from a fresh world.

    ./venv/bin/python scripts/tutorial_benchmarks.py check [--session TUT_S1]    # the world matches the tutorial's, one situation of each agent, timings
    ./venv/bin/python scripts/tutorial_benchmarks.py run [--session TUT_S1] [--situations 20] [--learner-seeds 1] [--workers 6]     # -> results/tutorial_benchmarks_<session>.csv
    ./venv/bin/python scripts/tutorial_benchmarks.py summary [--session TUT_S1]
    ./venv/bin/python scripts/tutorial_benchmarks.py triple                      # every session's CSV -> results/tutorial_benchmarks.json: one triple per world (PI, 2026-12-04)

A *situation* is what the participant has when the clock starts: a first patch A and a second patch B fully harvested (their 5 bushes each are gone from the world), standing at the edge between B and a
neighbour T. The agents: `nearest` (harvest each bush fully, nearest first: the "harvest everything" strategy), the exact `PlannerAgent` with true values (the "best AI": the best whole-bush route),
and the delta-rule `learner`, warm-started on the full rewards of the 10 bushes of A and B (what the participant learned) as well as cold. Results are exploratory and not recorded in the results
database (it has no place for a start position or removed bushes). The simulator and the agents are not edited: a situation is a filtered copy of the world, the warm start a critic subclass here.
"""

import argparse
import csv
import dataclasses
import math
import random
import time
from multiprocessing import Pool
from pathlib import Path

import numpy as np

import agents
import sim
import world as worldmod

SESSION, SEED, SECONDS = "TUT_S1", 9102, 90.0
HUMAN_DELAY = 1.0            # seconds of decision time before every bush visited, added to every benchmark agent's ideal run (PI, 2026-12-04): the agents already pay the game's own turn and key-press times, a person also looks for and chooses the next bush
RESULTS = Path(__file__).resolve().parent.parent / "results"
TRIPLES = RESULTS / "tutorial_benchmarks.json"          # the benchmark triple of each tutorial world (`triple`): what the score bar will show
CLUSTER_LINK = 25.0              # bushes of one patch lie within about 20 of each other, patches are 45 or more apart


class WarmDeltaRuleCritic(agents.DeltaRuleCritic):
    """The delta-rule critic that starts with what a participant learned in the first two patches: `warm` = (attrs (m, 3), bush mean rewards (m,)), passed over `epochs` times. The weights alone carry it
    (`_learned` is untouched, so the bushes of the situation are learned from as usual)."""
    warm = None
    epochs = 3

    def begin(self, task):
        super().begin(task)
        if self.warm is None:
            return
        attrs, means = self.warm
        baseline = self.prior.value(None)
        for _ in range(self.epochs):
            for a, m in zip(attrs, means):
                phi = self.features(a[None])[0]
                self.w = self.w + self.alpha * (m - (baseline + self.w @ phi)) * phi


def learner(warm=None):
    critic = WarmDeltaRuleCritic()
    critic.warm = warm
    return agents.ComposedAgent(agents.UtilityActor("rate", 15.0), critic, agents.FullMemory())


def base_world():
    return worldmod.make_world(SESSION, SEED, session_duration=SECONDS)


def patches(w):
    """Bush ids of each patch (a cluster of bushes within CLUSTER_LINK of one another) and the patch centres, found from the bush positions."""
    n = w.n
    label = -np.ones(n, dtype=int)
    count = 0
    for i in range(n):
        if label[i] >= 0:
            continue
        stack = [i]
        label[i] = count
        while stack:
            j = stack.pop()
            near = np.flatnonzero((label < 0) & (np.linalg.norm(w.pos - w.pos[j], axis=1) < CLUSTER_LINK))
            label[near] = count
            stack.extend(near.tolist())
        count += 1
    members = [np.flatnonzero(label == c) for c in range(count)]
    centres = np.array([w.pos[m].mean(axis=0) for m in members])
    return members, centres


def situations(w, count, seed=0):
    """`count` draws of (A, B, T) patch indices and the start position: A one of the three patches nearest the start, B a neighbour of A, T a neighbour of B other than A."""
    members, centres = patches(w)
    pitch = np.sort(np.linalg.norm(centres[:, None] - centres[None], axis=-1), axis=1)[:, 1].min()
    near = lambda c: [j for j in range(len(centres)) if j != c and np.linalg.norm(centres[j] - centres[c]) < pitch * 1.25]
    first = np.argsort(np.linalg.norm(centres - w.start, axis=1))[:3]
    rng = random.Random(seed)
    out = []
    while len(out) < count:
        a = int(rng.choice(list(first)))
        b = rng.choice(near(a))
        t_options = [j for j in near(b) if j != a]
        if not t_options:
            continue
        t = rng.choice(t_options)
        mid = (centres[b] + centres[t]) / 2.0
        start = mid + (centres[t] - centres[b]) / np.linalg.norm(centres[t] - centres[b]) * 3.0       # just inside T: where the second selection ends
        out.append({"a": a, "b": b, "t": int(t), "start": start})
    return out, members


def situation_world(w, members, sit):
    gone = np.concatenate([members[sit["a"]], members[sit["b"]]])
    keep = np.setdiff1d(np.arange(w.n), gone)
    out = dataclasses.replace(w, pos=w.pos[keep], shape=w.shape[keep], color=w.color[keep], moisture=w.moisture[keep], canopy_radius=w.canopy_radius[keep],
                              value=w.value[keep], fruit_reward=w.fruit_reward[keep], start=np.asarray(sit["start"], dtype=float))
    out._terrain = w.terrain                          # the terrain is of (params, seed), not of the bushes
    warm = (np.stack([w.shape[gone], w.color[gone], w.moisture[gone]], axis=1), w.fruit_reward[gone].mean(axis=1))
    return out, warm


def delayed_total(res, delay=HUMAN_DELAY, duration=None):
    """The points an ideal run `res` would have earned if every bush visit had also cost `delay` seconds: its fruit timeline stretched by `delay` per visit started (exact for an agent whose choices do not depend on the clock:
    the nearest-bush forager and the planner's fixed route; a close approximation for the others). A visit is a run of consecutive fruits from one bush."""
    if not res.fruits:
        return 0.0
    duration = float(duration if duration is not None else SECONDS)
    t = np.array([f[0] for f in res.fruits])
    b = np.array([f[1] for f in res.fruits])
    total = np.array([f[4] for f in res.fruits])
    visit = np.concatenate([[1], 1 + np.cumsum(b[1:] != b[:-1])])
    ok = (t + delay * visit) <= duration
    return float(total[ok][-1]) if ok.any() else 0.0


def run_agent(agent, world, seed=0):
    t0 = time.time()
    res = sim.run_episode(agent, world, agent_rng=np.random.default_rng(np.random.SeedSequence([world.seed, seed])))
    return res, time.time() - t0


_BASE = None


def _init():
    global _BASE
    _BASE = base_world()


def _one(args):
    """All the agents on one situation (index `i`, or None for the fresh world) -> list of CSV rows."""
    i, sit, learner_seeds, warm_for_fresh = args
    w = _BASE
    members, _ = patches(w)
    rows = []
    if sit is None:
        world, warm = w, warm_for_fresh
        label = "fresh"
    else:
        world, warm = situation_world(w, members, sit)
        label = f"s{i}"
    def row(agent_name, seed, res, secs, extra=""):
        rows.append({"situation": label, "agent": agent_name, "seed": seed, "total": res.total, "total_delayed": delayed_total(res, HUMAN_DELAY, world.session_duration), "visits": res.n_visits, "fruits": res.n_fruits, "walk": round(res.walk_time, 1),
                     "harvest": round(res.harvest_time, 1), "seconds": round(secs, 1), "extra": extra, "a": "" if sit is None else sit["a"], "b": "" if sit is None else sit["b"], "t": "" if sit is None else sit["t"]})
    res, secs = run_agent(agents.NearestAgent(), world)
    row("nearest", 0, res, secs)
    planner = agents.PlannerAgent("exact")
    res, secs = run_agent(planner, world)
    row("planner", 0, res, secs, f"exact={getattr(planner, 'exact', '?')};nodes={getattr(planner, 'nodes', '?')}")
    for s in range(learner_seeds):
        res, secs = run_agent(learner(None), world, s)
        row("learner_cold", s, res, secs)
        res, secs = run_agent(learner(warm), world, s)
        row("learner_warm", s, res, secs)
    return rows


PERFECT_AGENTS = ("mvt", "dp_finite", "dp_average")          # the patch-foraging agents with the true values, who with the planner make the "perfect forager" (the best of them, without a delay)


def add_patch_agents(out):
    """The patch-foraging agents of `PERFECT_AGENTS` (`patch_foraging.py`) on every situation of the CSV `out`, appended as rows with their own agent names (rows already there are replaced)."""
    import patch_foraging
    w = base_world()
    members, _ = patches(w)
    rows = [r for r in csv.DictReader(open(out)) if r["agent"] not in PERFECT_AGENTS]
    names = sorted({r["situation"] for r in rows if r["situation"] != "fresh"}, key=lambda x: int(x[1:]))
    sits, _ = situations(w, len(names))
    for label, sit in zip(names, sits):
        world, _ = situation_world(w, members, sit)
        for agent in PERFECT_AGENTS:
            t0 = time.time()
            res = patch_foraging.run(agent, world)
            rows.append({**{k: "" for k in rows[0]}, "situation": label, "agent": agent, "seed": 0, "total": res.total, "total_delayed": delayed_total(res, HUMAN_DELAY, world.session_duration),
                         "visits": res.n_visits, "fruits": res.n_fruits, "seconds": round(time.time() - t0, 1), "a": sit["a"], "b": sit["b"], "t": sit["t"]})
    with open(out, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)
    print(f"added {', '.join(PERFECT_AGENTS)} to {len(names)} situations of {out}")


def csv_path(session):
    return RESULTS / f"tutorial_benchmarks_{session}.csv"


def check():
    w = base_world()
    members, centres = patches(w)
    print(f"world {SESSION} seed {SEED}: {w.n} bushes, {len(members)} patches of {sorted(set(len(m) for m in members))} bushes, start {w.start}, duration {w.session_duration}")
    dists = np.linalg.norm(centres - w.start, axis=1)
    print("three nearest patch centres from the start:", np.sort(dists)[:3].round(1))
    sits, members = situations(w, 3)
    for k, sit in enumerate(sits):
        print(f"situation {k}: A={sit['a']} B={sit['b']} T={sit['t']} start={np.round(sit['start'], 1)}")
    _init_global(w)
    rows = _one((0, sits[0], 2, None))
    for r in rows:
        print({k: r[k] for k in ("situation", "agent", "seed", "total", "visits", "fruits", "walk", "harvest", "seconds", "extra")})
    fresh = _one((None, None, 2, situation_world(w, members, sits[0])[1]))
    for r in fresh:
        print({k: r[k] for k in ("situation", "agent", "seed", "total", "visits", "fruits", "walk", "harvest", "seconds", "extra")})


def _init_global(w):
    global _BASE
    _BASE = w


def run(count, learner_seeds, workers, out):
    w = base_world()
    sits, members = situations(w, count)
    warm = situation_world(w, members, sits[0])[1]
    jobs = [(i, s, learner_seeds, None) for i, s in enumerate(sits)] + [(None, None, learner_seeds, warm)]
    t0 = time.time()
    rows = []
    with Pool(workers, initializer=_init) as pool:
        for k, part in enumerate(pool.imap_unordered(_one, jobs)):
            rows.extend(part)
            print(f"{k + 1}/{len(jobs)} situations done, {time.time() - t0:.0f} s", flush=True)
    out.parent.mkdir(parents=True, exist_ok=True)
    with open(out, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)
    print(f"wrote {out}: {len(rows)} episodes in {time.time() - t0:.0f} s")
    summary(out)


def summary(out):
    rows = list(csv.DictReader(open(out)))
    by = {}
    for r in rows:
        by.setdefault((r["situation"], r["agent"]), []).append(float(r["total"]))
    agents_ = ["nearest", "learner_cold", "learner_warm", "planner"]
    fresh = {a: float(np.mean(by[("fresh", a)])) for a in agents_}
    sit_names = sorted({r["situation"] for r in rows if r["situation"] != "fresh"}, key=lambda s: int(s[1:]))
    print(f"\n{'agent':14s} {'fresh':>8s} {'situations mean':>16s} {'sd between':>11s} {'min':>7s} {'max':>7s} {'change':>8s}")
    stats = {}
    for a in agents_:
        per = np.array([np.mean(by[(s, a)]) for s in sit_names])
        stats[a] = (fresh[a], per.mean(), per.std(ddof=1), per.min(), per.max())
        print(f"{a:14s} {fresh[a]:8.1f} {per.mean():16.1f} {per.std(ddof=1):11.1f} {per.min():7.0f} {per.max():7.0f} {100 * (per.mean() - fresh[a]) / max(fresh[a], 1e-9):7.1f}%")
    gap = stats["planner"][1] - stats["nearest"][1]
    print(f"\nbest AI minus nearest (situations mean): {gap:.1f}")
    flags = []
    for a in agents_:
        f, m, sd, _, _ = stats[a]
        if abs(m - f) > 0.10 * max(f, 1e-9):
            flags.append(f"{a}: situation mean differs from fresh by {100 * (m - f) / f:.1f}% (> 10%)")
        if sd > 0.10 * gap:
            flags.append(f"{a}: sd between situations {sd:.1f} > 10% of the nearest-to-best gap ({0.1 * gap:.1f})")
    print("DECISION RULE:", "use B (a table by situation)" if flags else "A (one triple per world) is enough")
    for f in flags:
        print("  -", f)
    sanity = [r for r in rows if r["agent"] == "planner" and "exact=False" in r["extra"]]
    print(f"planner not proven optimal in {len(sanity)} of {sum(1 for r in rows if r['agent'] == 'planner')} runs")
    beaten = sum(1 for s in sit_names if np.mean(by[(s, "learner_warm")]) > np.mean(by[(s, "planner")]) or np.mean(by[(s, "nearest")]) > np.mean(by[(s, "planner")]))
    print(f"situations where nearest or the warm learner beat the planner: {beaten}")


def triple():
    """One triple per world: the mean over the situations of `nearest`, the warm `learner` and the `planner` with a decision delay of HUMAN_DELAY seconds per bush visit (the bar's marks), rounded to whole points, and the
    ideal points (no delay) beside them, with the spread between situations."""
    import json
    result = {}
    for path in sorted(RESULTS.glob("tutorial_benchmarks_TUT_*.csv")):
        session = path.stem.replace("tutorial_benchmarks_", "")
        by = {}
        for r in csv.DictReader(open(path)):
            if r["situation"] != "fresh":
                by.setdefault((r["situation"], r["agent"]), []).append((float(r["total"]), float(r["total_delayed"])))
        names = sorted({s for s, _ in by}, key=lambda x: int(x[1:]))
        entry = {"seconds": SECONDS, "situations": len(names), "delay": HUMAN_DELAY, "ideal": {}}
        for label, agent in (("nearest", "nearest"), ("learner", "learner_warm"), ("best_ai", "planner"), ("mvt", "mvt")):
            per = np.array([np.mean([x[1] for x in by[(s, agent)]]) for s in names])
            ideal = np.array([np.mean([x[0] for x in by[(s, agent)]]) for s in names])
            entry[label] = int(round(per.mean()))
            entry[label + "_sd"] = round(float(per.std(ddof=1)), 1)
            entry["ideal"][label] = int(round(ideal.mean()))
        perfect = np.array([max(np.mean([x[0] for x in by[(s, a)]]) for a in ("planner",) + PERFECT_AGENTS) for s in names])          # per situation the best ideal (no delay) of the true-value agents
        entry["perfect"] = int(round(perfect.mean()))
        entry["perfect_sd"] = round(float(perfect.std(ddof=1)), 1)
        result[session] = entry
        print(session, entry)
    TRIPLES.write_text(json.dumps(result, indent=2) + "\n")
    print("wrote", TRIPLES)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("command", choices=["check", "run", "summary", "triple", "patch"])
    p.add_argument("--session", default="TUT_S1", help="the tutorial session whose world is used (TUT_S1, or TUT_M1: the transposed map)")
    p.add_argument("--situations", type=int, default=20)
    p.add_argument("--learner-seeds", type=int, default=10)
    p.add_argument("--workers", type=int, default=6)
    p.add_argument("--out", type=Path, default=None)
    args = p.parse_args()
    global SESSION
    SESSION = args.session
    out = args.out or csv_path(SESSION)
    if args.command == "triple":
        triple()
    elif args.command == "patch":
        add_patch_agents(out)
    elif args.command == "check":
        check()
    elif args.command == "run":
        run(args.situations, args.learner_seeds, args.workers, out)
    else:
        summary(out)


if __name__ == "__main__":
    main()
