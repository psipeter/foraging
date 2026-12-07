"""Benchmarks for the score bar of every session (PI, 2026-12-04): what simple agents earn in the session's own world, with a human-speed decision delay on every bush visit.

    ./venv/bin/python scripts/session_benchmarks.py run [--workers 12]       # runs every session below, merges the tutorial phase's triples, writes results/session_benchmarks.json
    ./venv/bin/python scripts/session_benchmarks.py show

The bar's arrows (PI, 2026-12-04): `nearest` ("harvest everything") and `mvt` ("perfect forager": the marginal-value forager of `patch_foraging.py`, which knows every bush's value and leaves a patch when the next bush pays less than the average rate). The cold-start delta-rule `learner` and the exact `PlannerAgent` ("best_ai") are kept for reference, not drawn.
Each runs once on the session's world (its seed is the one of the session's world file), for the session's duration, from the start; they are deterministic. Every run is then stretched by `HUMAN_DELAY` seconds per bush
visit (`tutorial_benchmarks.delayed_total`), so that all three arrows are what a human-speed player of that strategy would earn; the ideal points are kept beside them. TUT S1 and M1 are the tutorial's timed phase, not a
whole session (the world minus two patches, a warm-started learner): their triples come from `tutorial_benchmarks.py triple`. Exploratory numbers: nothing is recorded in the results database.
"""

import argparse
import json
import re
from multiprocessing import Pool
from pathlib import Path

import numpy as np

import agents
import patch_foraging
import sim
import world as worldmod
from tutorial_benchmarks import HUMAN_DELAY, delayed_total

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "results" / "session_benchmarks.json"
PHASE = ROOT / "results" / "tutorial_benchmarks.json"
STREAMING = ROOT / "Assets" / "StreamingAssets" / "Experiments"
SESSIONS = [f"TUT_{g}2" for g in "SM"] + [f"{code}_{g}{n}" for code in ("PCX", "PSC") for g in "SM" for n in (1, 2, 3)]


def seed_of(name):
    path = next((STREAMING / name.split("_")[0]).glob(f"{name}_seed*.world"))
    return int(re.search(r"_seed(\d+)", path.name).group(1))


def one(name):
    w = worldmod.make_world(name, seed_of(name))
    runs = {"nearest": agents.NearestAgent(), "learner": agents.DeltaRuleAgent(), "best_ai": agents.PlannerAgent("exact"), "mvt": None}
    out = {"seconds": float(w.session_duration), "bushes": int(w.n), "delay": HUMAN_DELAY, "kind": "session", "ideal": {}}
    for label, agent in runs.items():
        res = patch_foraging.run("mvt", w) if label == "mvt" else sim.run_episode(agent, w, agent_rng=np.random.default_rng(0))
        out[label] = int(round(delayed_total(res, HUMAN_DELAY, w.session_duration)))
        out["ideal"][label] = int(round(res.total))
        out[label + "_visits"] = int(res.n_visits)
        if label == "best_ai":
            out["best_ai_exact"] = bool(getattr(agent, "exact", False))
    return name, out


def run(workers):
    with Pool(workers) as pool:
        results = dict(pool.map(one, SESSIONS))
    if PHASE.exists():
        for name, entry in json.loads(PHASE.read_text()).items():
            results[name] = {**entry, "kind": "phase"}
    results = dict(sorted(results.items()))
    OUT.write_text(json.dumps(results, indent=2) + "\n")
    print("wrote", OUT)
    show()


def show():
    data = json.loads(OUT.read_text())
    print(f"{'session':8s} {'kind':8s} {'secs':>5s} | {'harvest everything':>18s} {'perfect forager':>15s} | reference: learner, planner | ideal (no delay): nearest, mvt")
    for name, e in data.items():
        i = e["ideal"]
        print(f"{name:8s} {e['kind']:8s} {e['seconds']:5.0f} | {e['nearest']:18d} {e['mvt']:15d} | {e['learner']:8d} {e['best_ai']:8d} | {i['nearest']:6d} {i['mvt']:6d}")


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("command", choices=["run", "show"])
    ap.add_argument("--workers", type=int, default=12)
    args = ap.parse_args()
    run(args.workers) if args.command == "run" else show()


if __name__ == "__main__":
    main()
