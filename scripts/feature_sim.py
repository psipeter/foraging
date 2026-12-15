"""Feature-learning study, phase 1: good learning agents on the stretched and rotated PCX maps (complexities 2 and 3), simulated on more worlds, for longer and with more tests than a participant sees (PI, 2026-12-09).

    ./venv/bin/python scripts/feature_sim.py run [--complexities 2 3] [--worlds 10] [--reps 2] [--duration 600] [--test-every 30] [--agents ...] [--workers 14] [--out results/feature_learning/phase1]
    ./venv/bin/python scripts/feature_sim.py check-prefix        (a 300 s run is the first 300 s of a 600 s run: what lets phase 3 cut sessions down)

What it simulates. For each agent, complexity (2 or 3), kind (S the base map, M its transposed copy), world (the session's own seed, then `--worlds` - 1 extra seeds of `agent_benchmark.EXTRA_SEEDS` up) and repetition: one foraging
episode of `--duration` seconds (600: twice a participant's), with a selection at every `--test-every` seconds (30: 19 tests, a participant has 5), taken from the agent's critic at that moment on the session's fine 9 x 9 lattice (the sets of the session's
selection pool, used in turn: the lattice is the same for every world of the map). The agent picks the k highest predictions (k = 10), random among ties. Phase 3 cuts these runs down (fewer tests, shorter, fewer worlds) to see how little data
is enough: a shorter session is the prefix of the long one (the agents' actors do not read the time left; `check-prefix` tests it), and fewer tests are a subset.

The roster (the learners whose structure the analysis must tell apart; every one runs the standard rate actor, no exploration bonus):
    learner         the delta-rule critic on one set of bumps per attribute (additive)           gp_add         a Gaussian process, additive over (shape, colour), length 0.25
    delta2d         the delta rule on a joint 8 x 8 grid of bumps (can learn an interaction)       gp_iso         a Gaussian process, one isotropic joint kernel, length 0.25
    gp_shape        a joint kernel, long axis along colour: shape matters twice as much           gp_colour      the same with the axes swapped: colour matters twice as much
    gp_diag         a joint kernel, long axis along the diagonal (shape = colour) at 2:1             gp_anti        the same along the anti-diagonal
(the anisotropic kernels have geometric-mean length 0.25, as gp_iso; `MetricKernel`.) A critic that knows nothing of the map's orientation is mis-specified for some maps: that is the point, phase 2 asks whether participants' behaviour can tell the matched from the mis-specified.

Writes `<out>/harvests.csv.gz` (a row per bush harvested: agent, complexity, kind, seed, rep, bush, patch, shape, colour, value, t_first, t_last, n_fruits, reward), `<out>/picks.csv.gz` (a row per picked bush: ..., test, t, set, rank, node, shape, colour, value, predicted),
`<out>/runs.csv` (a row per episode: points, bushes, seconds) and `<out>/settings.json` (the arguments, the roster, the commit and the hash of `agents.py`). Exploratory: nothing is recorded in the results database.
"""

import os

for _v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):          # one thread per worker: with many workers the numerical libraries' own threads oversubscribe the cores (an episode took minutes instead of seconds)
    os.environ.setdefault(_v, "1")

import argparse
import hashlib
import json
import subprocess
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
GEOMEAN = 0.25
K_PICKS = 10
ROSTER_TEXT = {"learner": "delta rule, additive bumps", "delta2d": "delta rule, joint 8x8 bumps", "gp_add": "GP, additive kernel 0.25", "gp_iso": "GP, isotropic joint kernel 0.25",
               "gp_shape": "GP, joint kernel, shape twice as important", "gp_colour": "GP, joint kernel, colour twice as important", "gp_diag": "GP, joint kernel, long axis on the diagonal", "gp_anti": "GP, joint kernel, long axis on the anti-diagonal"}


# --- the agents ---------------------------------------------------------------------------------------------------------------------------------------------------
def roster():
    """{name: zero-argument factory}: the agents of the module docstring (built on `learning_measures.local_agents` and `agents.REGISTRY`; nothing is added to the hashed `agents.py`)."""
    import agents
    import learning_measures as lm

    class MetricKernel(agents.Kernel):
        """A joint Gaussian kernel on (shape, colour) with length `long` along the axis turned `angle` degrees from the shape axis and `short` along the other (`value_maps.Bump`'s convention): the kernel of a map with that bump."""

        def __init__(self, long, short, angle):
            self.long, self.short, self.angle = float(long), float(short), float(angle)

        def matrix(self, a, b):
            a, b = np.asarray(a, float)[:, :2], np.asarray(b, float)[:, :2]
            d = a[:, None, :] - b[None, :, :]
            th = np.deg2rad(self.angle)
            u = d[..., 0] * np.cos(th) + d[..., 1] * np.sin(th)            # along the long axis
            v = -d[..., 0] * np.sin(th) + d[..., 1] * np.cos(th)           # along the short one
            return np.exp(-(u ** 2 / (2 * self.long ** 2) + v ** 2 / (2 * self.short ** 2)))

    hi, lo = GEOMEAN * np.sqrt(2.0), GEOMEAN / np.sqrt(2.0)
    local = lm.local_agents()
    return {"learner": agents.REGISTRY["learner"], "delta2d": local["delta2d"], "gp_add": local["gp_add"], "gp_iso": local["gp2d"],
            "gp_shape": lambda: agents.GPAgent(kernel=MetricKernel(hi, lo, 90.0)),          # long axis along colour (90 degrees from shape): shape is the tight, important one
            "gp_colour": lambda: agents.GPAgent(kernel=MetricKernel(hi, lo, 0.0)),
            "gp_diag": lambda: agents.GPAgent(kernel=MetricKernel(hi, lo, 45.0)),
            "gp_anti": lambda: agents.GPAgent(kernel=MetricKernel(hi, lo, -45.0))}


# --- one episode --------------------------------------------------------------------------------------------------------------------------------------------------
def session_inputs(complexity, kind):
    """(session name, params factory input, own world seed, lattice attributes (n, 3) per pool set, their true values per set) of complexity `complexity` (2 or 3), kind 'S' or 'M'."""
    import agent_benchmark as ab
    import value_maps
    job = ab.jobs_of("PCX", 1)[complexity - 1]
    _c, name, session, duration, cell, _w, _ci = job
    vm = value_maps.ValueMap.from_dict(cell["map"])
    if kind == "M":
        vm = vm.mirror()
        name = name.replace("_S", "_M")
    own = int(cell["world_seed"])
    pool = json.loads((ROOT / "Assets" / "StreamingAssets" / "Experiments" / "PCX" / f"{name}_seed{own}.ranking.json").read_text())["sets"]
    attrs = [np.array([[b["shape"], b["color"], b["moisture"]] for b in s["bushes"]], float) for s in pool]
    values = [np.array([b["value"] for b in s["bushes"]], float) for s in pool]
    return name, (session, cell, vm), own, attrs, values


def run_episode(agent_name, complexity, kind, seed, rep, duration, test_every, k=K_PICKS):
    """One episode: (harvest rows, pick rows, run row). See the module docstring."""
    import sim
    import tile_calibration as tc
    import world
    name, (session, cell, vm), own, attrs, values = session_inputs(complexity, kind)
    params = world.load_session(session, session_duration=float(duration), **cell["settings"], **vm.compile())
    w = world.generate_world(params, seed)
    patch, _ = tc.tile_of_world(w)
    agent = roster()[agent_name]()
    times = list(np.arange(test_every, duration - 1e-9, test_every))
    rng = np.random.default_rng([seed, rep, 7])
    snaps = []
    original = agent.act

    def act(body):
        while len(snaps) < len(times) and w.session_duration - body.time_left >= times[len(snaps)]:
            i = len(snaps) % len(attrs)
            critic = getattr(agent, "critic", None)
            snaps.append(None if critic is None else np.asarray(critic.value(attrs[i])[0], float))
        return original(body)

    agent.act = act
    t0 = time.time()
    res = sim.run_episode(agent, w, agent_rng=np.random.default_rng([seed, rep]))
    while len(snaps) < len(times):
        i = len(snaps) % len(attrs)
        critic = getattr(agent, "critic", None)
        snaps.append(None if critic is None else np.asarray(critic.value(attrs[i])[0], float))
    base = dict(agent=agent_name, complexity=complexity, kind=kind, seed=seed, rep=rep)
    fruits = pd.DataFrame(res.fruits, columns=["t", "bush", "k", "reward", "total"])
    g = fruits.groupby("bush").agg(t_first=("t", "min"), t_last=("t", "max"), n_fruits=("t", "size"), reward=("reward", "sum")).reset_index()
    harvests = g.assign(patch=np.asarray(patch)[g["bush"]], shape=np.asarray(w.shape)[g["bush"]], colour=np.asarray(w.color)[g["bush"]], value=np.asarray(w.value)[g["bush"]], **base)
    picks = []
    for i, (t, pred) in enumerate(zip(times, snaps)):
        s = i % len(attrs)
        noise = rng.random(len(attrs[s]))
        order = np.argsort(-(noise if pred is None else pred + 1e-9 * noise), kind="stable")[:k]
        for r, j in enumerate(order):
            picks.append(dict(**base, test=i + 1, t=float(t), set=s, rank=r + 1, node=int(j), shape=float(attrs[s][j, 0]), colour=float(attrs[s][j, 1]), value=float(values[s][j]), predicted=(float("nan") if pred is None else float(pred[j]))))
    run = dict(**base, points=float(fruits["total"].iloc[-1]) if len(fruits) else 0.0, bushes=len(g), seconds=time.time() - t0)
    return harvests, pd.DataFrame(picks), run


def _job(args):
    return run_episode(*args)


# --- commands -----------------------------------------------------------------------------------------------------------------------------------------------------
def run(args):
    import agent_benchmark as ab
    names = args.agents or list(ROSTER_TEXT)
    seeds_of = lambda c, kind: [int(session_inputs(c, kind)[2])] + [ab.EXTRA_SEEDS + i for i in range(args.worlds - 1)]
    jobs = [(a, c, kind, s, rep, args.duration, args.test_every) for a in names for c in args.complexities for kind in ("S", "M") for s in seeds_of(c, kind) for rep in range(args.reps)]
    print(f"{len(jobs)} episodes on {args.workers} workers", flush=True)
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    hs, ps, rs = [], [], []
    t0 = time.time()
    with ProcessPoolExecutor(args.workers) as pool:
        for n, (h, p, r) in enumerate(pool.map(_job, jobs, chunksize=1), 1):
            hs.append(h), ps.append(p), rs.append(r)
            if n % 20 == 0 or n == len(jobs):
                print(f"{n}/{len(jobs)} episodes, {time.time() - t0:.0f} s", flush=True)
    pd.concat(hs, ignore_index=True).to_csv(out / "harvests.csv.gz", index=False)
    pd.concat(ps, ignore_index=True).to_csv(out / "picks.csv.gz", index=False)
    pd.DataFrame(rs).to_csv(out / "runs.csv", index=False)
    git = lambda *a: subprocess.run(["git", "-C", str(ROOT), *a], capture_output=True, text=True).stdout.strip()
    settings = {"arguments": vars(args), "roster": {a: ROSTER_TEXT[a] for a in names}, "commit": git("rev-parse", "--short", "HEAD"), "dirty": bool(git("status", "--porcelain", "--untracked-files=no")),
                "agents_py_sha256": hashlib.sha256((ROOT / "scripts" / "agents.py").read_bytes()).hexdigest(), "k": K_PICKS, "episodes": len(jobs)}
    (out / "settings.json").write_text(json.dumps(settings, indent=2) + "\n")
    print(f"wrote {out}/harvests.csv.gz, picks.csv.gz, runs.csv, settings.json")


def check_prefix(args):
    """Whether a shorter session is the prefix of a longer one: the same agent and seed at 300 s and 600 s, compared fruit by fruit over the first 300 s (and the picks of the shared tests)."""
    bad = 0
    for agent in ("learner", "gp_iso", "gp_diag"):
        for complexity in (2, 3):
            h1, p1, _ = run_episode(agent, complexity, "S", 9200 + complexity, 0, 300.0, 30.0)
            h2, p2, _ = run_episode(agent, complexity, "S", 9200 + complexity, 0, 600.0, 30.0)
            a = h1.sort_values("t_first")[["bush", "t_first", "reward"]].reset_index(drop=True)
            b = h2[h2["t_first"] < 300.0].sort_values("t_first")[["bush", "t_first", "reward"]].reset_index(drop=True).iloc[:len(a)]
            same_h = len(a) == len(b) and (a["bush"].to_numpy() == b["bush"].to_numpy()).all()
            m = p2[p2["t"] <= p1["t"].max()]
            same_p = len(m) == len(p1) and (m["node"].to_numpy() == p1["node"].to_numpy()).all()
            bad += (not same_h) + (not same_p)
            print(f"{agent} C{complexity}: harvests {'same' if same_h else 'DIFFERENT'} ({len(a)} bushes), picks {'same' if same_p else 'DIFFERENT'}", flush=True)
    print("a shorter session is the prefix of a longer one" if not bad else f"NOT a prefix in {bad} comparisons")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="command", required=True)
    r = sub.add_parser("run")
    r.add_argument("--complexities", nargs="+", type=int, default=[2, 3])
    r.add_argument("--worlds", type=int, default=10)
    r.add_argument("--reps", type=int, default=2)
    r.add_argument("--duration", type=float, default=600.0)
    r.add_argument("--test-every", type=float, default=30.0)
    r.add_argument("--agents", nargs="+", default=None, choices=list(ROSTER_TEXT))
    r.add_argument("--workers", type=int, default=14)
    r.add_argument("--out", default=str(ROOT / "results" / "feature_learning" / "phase1"))
    sub.add_parser("check-prefix")
    args = ap.parse_args(argv)
    {"run": run, "check-prefix": check_prefix}[args.command](args)


if __name__ == "__main__":
    main()
