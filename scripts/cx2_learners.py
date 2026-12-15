"""Learners in the CX2 sessions (plan: docs/CX2_IDENTIFIABILITY_PLAN.md, part 3 and section 8; PI, 2026-12-11): one long episode per learner, map, world and repetition, with the critic read out at every test time.

    ./venv/bin/python scripts/cx2_learners.py run [--worlds 10] [--reps 1] [--length 0.25] [--duration 1200] [--workers 14] [--out results/cx2_learners]
    ./venv/bin/python scripts/cx2_learners.py check-prefix           (a 300 s episode is the first 300 s of a longer one: what lets the long run stand for the session)

The learners (the standard rate actor, no exploration bonus, so they differ only in how they represent value):
    delta     the delta rule on one set of bumps per attribute (additive: cannot represent an interaction)       gp_add   a Gaussian process, additive kernel of length 0.25 (separable)
    delta2d   the delta rule on a joint 8 x 8 grid of bumps (can represent an interaction)                        gp2d     a Gaussian process, one isotropic joint kernel of length 0.25 (combined)
(constructors copied from `learning_measures.local_agents`, so that edits of the learning scripts cannot break this file.) Each plays the session's own world and `--worlds` - 1 more worlds of the same map for `--duration` seconds (1200: the first 300 s are the session), with a test every
30 s (39 tests). At every test the critic's predicted value is saved on a 41 x 41 lattice of the (shape, colour) plane; at the five session tests (30, 90, 150, 210, 270 s) also on that occasion's items of the battery (`cx2_items`: the 81 nodes of the grid and the 16 pairs' two bushes) with
their true values at the game's scale. Writes `<out>/<learner>_<session>_<seed>_<rep>.npz` (arrays `lattice` (39, 1681), `nodes` (5, 81), `left` and `right` (5, 16), their true values `node_values`, `left_values`, `right_values`, the points earned per 60 s window `windows`, the
metadata `meta` as JSON) and `<out>/runs.csv`. The analysis is `cx2_learner_analysis.py`. Exploratory: nothing is recorded in the results database.
"""

import os

for _v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):          # one thread per worker (the numerical libraries' own threads oversubscribe the cores)
    os.environ.setdefault(_v, "1")

import argparse
import json
import re
import subprocess
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
STREAMING = ROOT / "Assets" / "StreamingAssets" / "Experiments" / "CX2"
SESSIONS = ("CX2_S1", "CX2_S2", "CX2_S3")
DIAGONAL_SESSIONS = ("diag_easy", "diag_medium", "diag_hard")        # the picked diagonal maps (PI, 2026-12-14), played in the world of TEMPLATE_SESSION
TEMPLATE_SESSION, PEAK, REWARD_STD = "CX2_S1", 6.0, 0.5               # the CX2 sessions: peak pay 6 at gain 1, per-fruit SD 0.5
BANK, BANK_UNTIL = 10, 300.0                                          # the item bank of a diagonal run: 10 occasions (the session's 5, then 5 more), read at every test time up to 300 s
LEARNERS = ("delta", "gp_add", "delta2d", "gp2d")
SEPARABLE = ("delta", "gp_add")                              # the learners whose representation cannot hold an interaction
EVERY = 30.0
SESSION_TIMES = (30.0, 90.0, 150.0, 210.0, 270.0)            # the CX2 schedule (`design/tabled.SCHEDULES`)
GP_LENGTH = 0.25
LATTICE_N = 41
EXTRA_SEEDS = 1000                                           # `agent_benchmark.EXTRA_SEEDS`: the extra worlds are seeds 1000, 1001, ...
WINDOW = 60.0


def lattice_points():
    """(1681, 2) (shape, colour) of the lattice, shape the slow index."""
    ax = np.linspace(0.0, 1.0, LATTICE_N)
    return np.stack(np.meshgrid(ax, ax, indexing="ij"), axis=-1).reshape(-1, 2)


def roster(length=GP_LENGTH):
    """{name: zero-argument agent factory}; `length` is the one radius of every representation (the bump width of the delta rules, the kernel length of the GPs: PI, 2026-12-14)."""
    import agents

    class PairKernel(agents.Kernel):
        def __init__(self, length_scale, additive):
            self.length_scale, self.additive = float(length_scale), bool(additive)

        def params(self):
            return {"length_scale": self.length_scale, "additive": self.additive}

        def matrix(self, a, b):
            return agents.RBFKernel(self.length_scale, self.additive).matrix(np.asarray(a, float)[:, :2], np.asarray(b, float)[:, :2])

    class PairFeatures(agents.Features):
        """Gaussian bumps on a joint 8 x 8 grid over (shape, colour): the delta rule on these can represent an interaction."""

        def __init__(self, length_scale=length, n_centers=8):
            self.length_scale = float(length_scale)
            c = np.linspace(0.0, 1.0, int(n_centers))
            self.grid = np.stack(np.meshgrid(c, c, indexing="ij"), axis=-1).reshape(-1, 2)

        def params(self):
            return {"length_scale": self.length_scale}

        def _raw(self, attrs):
            d2 = ((attrs[:, None, :2] - self.grid[None]) ** 2).sum(-1)
            return np.exp(-d2 / (2.0 * self.length_scale ** 2))

    return {"delta": lambda: agents.DeltaRuleAgent(features=agents.RBFFeatures(length_scale=length, n_centers=8, additive=True)), "delta2d": lambda: agents.DeltaRuleAgent(features=PairFeatures()),
            "gp_add": lambda: agents.GPAgent(kernel=PairKernel(length, True)), "gp2d": lambda: agents.GPAgent(kernel=PairKernel(length, False))}


def own_seed(session):
    path = next(STREAMING.glob(f"{session}_seed*.world"))
    return int(re.search(r"_seed(\d+)", path.name).group(1))


def map_of(session):
    import world
    return json.loads(world.load_session(session).design_json)["knobs"]["map"]


def true_values(params, points):
    """The session's own map at the game's scale at (n, 2) (shape, colour) points."""
    import selection
    p = np.asarray(points, float)
    return np.asarray(selection.REWARDS[selection.stage_names(params)[2]](params.reward_function, p[:, 0], p[:, 1]), dtype=float)


def episode(args):
    """One long episode: (the saved arrays, the run row)."""
    learner, session, seed, rep, duration, length = args
    import cx2_items
    import sim
    import world
    diagonal = session in DIAGONAL_SESSIONS
    if diagonal:                                   # a picked diagonal map: the session template's world (tiles, terrain, travel time) with the map's bumps in place of its own
        import cx2_maps
        import value_maps
        cx2_maps.use_diagonal()
        params = world.load_session(TEMPLATE_SESSION, session_duration=float(duration), **value_maps.diagonal(session, peak=PEAK, std=REWARD_STD).compile())
        map_name = session[len("diag_"):]
    else:
        params = world.load_session(session, session_duration=float(duration))
        map_name = map_of(session)
    w = world.generate_world(params, seed)
    occasions = cx2_items.build(map_name, BANK if diagonal else 5)
    moisture = float(params.moisture_when_fixed)
    pts = lattice_points()
    lattice_attrs = np.column_stack([pts, np.full(len(pts), moisture)])
    nodes = np.array([o["grid"]["nodes"] for o in occasions])
    left = np.array([[p["left"] for p in o["pairs"]] for o in occasions])
    right = np.array([[p["right"] for p in o["pairs"]] for o in occasions])
    attrs = lambda xy: np.column_stack([xy, np.full(len(xy), moisture)])
    times = list(np.arange(EVERY, duration - 1e-9, EVERY))
    agent = roster(length)[learner]()
    taken = {"lattice": [], "items": {}, "bank": []}
    if diagonal:
        b_left, b_right = left, right
        bank_points = np.concatenate([attrs(nodes.reshape(-1, 2)), attrs(b_left.reshape(-1, 2)), attrs(b_right.reshape(-1, 2))])
        n_nodes, n_pairs = nodes.shape[0] * nodes.shape[1], left.shape[0] * left.shape[1]

    def snapshot():
        n = len(taken["lattice"])
        critic = getattr(agent, "critic", None)
        read = lambda a: np.asarray(critic.value(a)[0], float)
        taken["lattice"].append(read(lattice_attrs))
        if diagonal and times[n] <= BANK_UNTIL:                                     # every occasion of the bank, at every test time of the session
            both = read(bank_points)
            taken["bank"].append((both[:n_nodes].reshape(nodes.shape[:2]), both[n_nodes:n_nodes + n_pairs].reshape(left.shape[:2]), both[n_nodes + n_pairs:].reshape(right.shape[:2])))
        if times[n] in SESSION_TIMES:
            o = SESSION_TIMES.index(times[n])
            if diagonal:
                bn, bl, br = taken["bank"][-1]
                taken["items"][o] = (bn[o], bl[o], br[o])
            else:
                both = read(np.concatenate([attrs(nodes[o]), attrs(left[o]), attrs(right[o])]))
                taken["items"][o] = (both[:81], both[81:97], both[97:113])

    original = agent.act

    def act(body):
        while len(taken["lattice"]) < len(times) and w.session_duration - body.time_left >= times[len(taken["lattice"])]:
            snapshot()
        return original(body)

    agent.act = act
    t0 = time.time()
    res = sim.run_episode(agent, w, agent_rng=np.random.default_rng([seed, rep]))
    while len(taken["lattice"]) < len(times):
        snapshot()
    fruits = np.asarray(res.fruits, dtype=float).reshape(-1, 5)
    edges = np.arange(0.0, duration + 1e-9, WINDOW)
    windows = np.histogram(fruits[:, 0], bins=edges, weights=fruits[:, 3])[0] if len(fruits) else np.zeros(len(edges) - 1)
    arrays = {"lattice": np.array(taken["lattice"]), "nodes": np.array([taken["items"][o][0] for o in range(5)]), "left": np.array([taken["items"][o][1] for o in range(5)]),
              "right": np.array([taken["items"][o][2] for o in range(5)]), "node_values": np.array([true_values(params, nodes[o]) for o in range(5)]),
              "left_values": np.array([true_values(params, left[o]) for o in range(5)]), "right_values": np.array([true_values(params, right[o]) for o in range(5)]), "windows": windows}
    if diagonal:                                   # the bank: the critic's value of every bank item at every test time up to BANK_UNTIL, and the items' true values
        arrays.update({"bank_nodes": np.array([b[0] for b in taken["bank"]]), "bank_left": np.array([b[1] for b in taken["bank"]]), "bank_right": np.array([b[2] for b in taken["bank"]]),
                       "bank_node_values": np.array([true_values(params, nodes[o]) for o in range(BANK)]), "bank_left_values": np.array([true_values(params, left[o]) for o in range(BANK)]),
                       "bank_right_values": np.array([true_values(params, right[o]) for o in range(BANK)])})
    meta = {"learner": learner, "session": session, "map": map_name, "seed": int(seed), "rep": int(rep), "duration": float(duration), "length": float(length), "points_300": float(fruits[fruits[:, 0] <= 300.0, 3].sum()) if len(fruits) else 0.0,
            "points": float(res.total), "seconds": time.time() - t0}
    return arrays, meta


def path_of(out, meta):
    return Path(out) / f"{meta['learner']}_{meta['session']}_{meta['seed']}_{meta['rep']}.npz"


def _job(args):
    arrays, meta = episode(args)
    return arrays, meta


def jobs(worlds, reps, duration, learners=LEARNERS, sessions=SESSIONS, length=GP_LENGTH):
    return [(learner, session, seed, rep, duration, length) for learner in learners for session in sessions for seed in ([EXTRA_SEEDS + i for i in range(worlds)] if session in DIAGONAL_SESSIONS else [own_seed(session)] + [EXTRA_SEEDS + i for i in range(worlds - 1)]) for rep in range(reps)]


def run(args):
    todo = jobs(args.worlds, args.reps, args.duration, sessions=DIAGONAL_SESSIONS if args.maps == "diagonal" else SESSIONS, length=args.length)
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    print(f"{len(todo)} episodes of {args.duration:g} s on {args.workers} workers", flush=True)
    rows = []
    t0 = time.time()
    with ProcessPoolExecutor(args.workers) as pool:
        for n, (arrays, meta) in enumerate(pool.map(_job, todo, chunksize=1), 1):
            np.savez_compressed(path_of(out, meta), meta=json.dumps(meta), **arrays)
            rows.append(meta)
            if n % 20 == 0 or n == len(todo):
                print(f"{n}/{len(todo)} episodes, {time.time() - t0:.0f} s", flush=True)
    import csv
    with open(out / "runs.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    git = subprocess.run(["git", "-C", str(ROOT), "rev-parse", "--short", "HEAD"], capture_output=True, text=True).stdout.strip()
    (out / "settings.json").write_text(json.dumps({"arguments": {k: v for k, v in vars(args).items() if k != "fn"}, "commit": git, "learners": list(LEARNERS), "sessions": sorted({t[1] for t in todo}), "episodes": len(todo)}, indent=2) + "\n")
    print(f"wrote {out}")


def check_prefix(args):
    """The first 300 s of a 600 s episode against a 300 s episode of the same learner and world: the harvest sequence must be the same (an actor that read the time left would differ)."""
    import sim
    import world
    ok = True
    for learner in LEARNERS:
        seqs = []
        for duration in (300.0, 600.0):
            params = world.load_session("CX2_S1", session_duration=duration)
            w = world.generate_world(params, own_seed("CX2_S1"))
            res = sim.run_episode(roster()[learner](), w, agent_rng=np.random.default_rng([own_seed("CX2_S1"), 0]))
            f = np.asarray(res.fruits, dtype=float).reshape(-1, 5)
            seqs.append(f[f[:, 0] <= 300.0][:, [0, 1]])
        same = seqs[0].shape == seqs[1].shape and np.allclose(seqs[0], seqs[1])
        ok = ok and same
        print(f"{learner:8s} first 300 s of a 600 s run = a 300 s run: {same}")
    print("prefix property holds" if ok else "PREFIX PROPERTY FAILS: the long run cannot stand for the session")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("run")
    r.add_argument("--worlds", type=int, default=10)
    r.add_argument("--reps", type=int, default=1)
    r.add_argument("--maps", choices=["built", "diagonal"], default="built", help="the CX2 sessions as built, or the picked diagonal maps (an item bank is saved)")
    r.add_argument("--length", type=float, default=GP_LENGTH, help="the one radius of every representation")
    r.add_argument("--duration", type=float, default=1200.0)
    r.add_argument("--workers", type=int, default=14)
    r.add_argument("--out", default=str(ROOT / "results" / "cx2_learners"))
    r.set_defaults(fn=run)
    c = sub.add_parser("check-prefix")
    c.set_defaults(fn=check_prefix)
    args = ap.parse_args(argv)
    args.fn(args)


if __name__ == "__main__":
    main()
