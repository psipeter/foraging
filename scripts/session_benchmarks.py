"""Benchmarks for the score bar of every session (PI, 2026-12-04): what simple agents earn in the session's own world, with a human-speed decision delay on every bush visit.

    ./venv/bin/python scripts/session_benchmarks.py run [--workers 12]       # runs every session below, merges the tutorial phase's triples, writes results/session_benchmarks.json
    ./venv/bin/python scripts/session_benchmarks.py show

The bar's arrows (PI, 2026-12-04): `nearest` ("harvest everything") and `perfect` ("perfect forager", PI 2026-12-07: an upper limit, so no delay and the best of the agents that know every bush's value: the marginal-value forager `mvt`, `dp_finite`, `dp_average` of `patch_foraging.py`, and the exact `PlannerAgent` "best_ai", each run once, ideal points). "harvest everything" keeps the delay of `HUMAN_DELAY` seconds per bush visit. The cold-start delta-rule `learner` is kept for reference, not drawn.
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
import tutorial_benchmarks as tb
from tutorial_benchmarks import HUMAN_DELAY, delayed_total

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "results" / "session_benchmarks.json"
PHASE = ROOT / "results" / "tutorial_benchmarks.json"
STREAMING = ROOT / "Assets" / "StreamingAssets" / "Experiments"
SESSIONS = [f"TUT_{g}2" for g in "SM"] + [f"{code}_{g}{n}" for code in ("CX2", "PSC") for g in "SM" for n in (1, 2, 3)]
SESSIONS = [n for n in SESSIONS if not (n.startswith("CX2_M"))]          # CX2 has no transposed copies


def seed_of(name):
    path = next((STREAMING / name.split("_")[0]).glob(f"{name}_seed*.world"))
    return int(re.search(r"_seed(\d+)", path.name).group(1))


def one(name):
    w = worldmod.make_world(name, seed_of(name))
    runs = {"nearest": agents.NearestAgent(), "learner": agents.DeltaRuleAgent(), "best_ai": agents.PlannerAgent("exact"), "mvt": None, "dp_finite": None, "dp_average": None}
    out = {"seconds": float(w.session_duration), "bushes": int(w.n), "delay": HUMAN_DELAY, "kind": "session", "ideal": {}}
    for label, agent in runs.items():
        res = patch_foraging.run(label, w) if label in tb.PERFECT_AGENTS else sim.run_episode(agent, w, agent_rng=np.random.default_rng(0))
        out[label] = int(round(delayed_total(res, HUMAN_DELAY, w.session_duration)))
        out["ideal"][label] = int(round(res.total))
        out[label + "_visits"] = int(res.n_visits)
        if label == "best_ai":
            out["best_ai_exact"] = bool(getattr(agent, "exact", False))
    out["perfect"] = int(round(max(out["ideal"][k] for k in ("best_ai",) + tb.PERFECT_AGENTS)))          # the best ideal (no delay) of the true-value agents: the score bar's "perfect forager"
    out["perfect_agent"] = max(("best_ai",) + tb.PERFECT_AGENTS, key=lambda k: out["ideal"][k])
    return name, out


def selection_points(name, draws=20000):
    """(random, perfect): the selection points of a session's bar arrows. Everything comes from the session's own config, so a change of the maximum per selection (`selectionTopKPoints`), of the number
    of selections (the pool's sets) or of the picks (`pickCount`) needs only a rerun of `selection`: `perfect` is `selectionTopKPoints` per scored selection; `random` is the expected score of picking
    `pickCount` bushes of each grid at random, scored as the game does (`selection.top_k_score`: 0 for the grid's expected random pick, the maximum for the best picks, floored at 0) averaged over `draws`
    draws. A scored selection is every set of the session's pool (`selectionScoreFinalOnly`, the tutorial's timed phase: only the last, the final selection)."""
    import glob
    from selection import break_sets, top_k_score
    path = glob.glob(str(STREAMING / name.split("_")[0] / f"{name}_seed*.ranking.json"))[0]
    pool = json.loads(Path(path).read_text())
    k = int(pool.get("pickCount", 5))
    params = worldmod.load_session(name)
    scale = float(params.selection_top_k_points)
    sets = pool["sets"]
    per_break = break_sets(getattr(params, "selection_break_sets", None)) or [int(params.selection_sets)] * max(len(sets) // max(int(params.selection_sets), 1), 1)
    chunks, at = [], 0
    for n in per_break:                                                        # the sets of each break, in play order
        chunks.append(sets[at:at + n])
        at += n
    if params.selection_score_final_only:                                      # the tutorial's timed phase: only the final break scores
        chunks = chunks[-1:]
    rng = np.random.default_rng(0)
    total = perfect = 0.0
    each, most = float(getattr(params, "selection_choice_points", 0.0) or 0.0), float(getattr(params, "selection_choice_max", 0.0) or 0.0)
    for chunk in chunks:
        choices = 0
        for st in chunk:
            values = np.array([b["value"] for b in st["bushes"]])
            if st.get("kind") == "choice":                                     # a coin toss for a random pick; every pair right for a perfect one
                choices += 1
                continue
            picks = rng.random((draws, len(values))).argsort(axis=1)[:, :k]
            total += float(np.mean([top_k_score(values[p], values, k, scale) for p in picks]))
            perfect += scale
        total += min(0.5 * each * choices, most or float("inf"))               # (a break's choices pay at most selectionChoiceMax together)
        perfect += min(each * choices, most or float("inf"))
    return int(round(total)), int(round(perfect))


def add_selection():
    """Write `selection_random` and `selection_perfect` into every entry of the benchmarks file (without running the agents again)."""
    data = json.loads(OUT.read_text())
    for name, entry in data.items():
        entry["selection_random"], entry["selection_perfect"] = selection_points(name)
    OUT.write_text(json.dumps(data, indent=2) + "\n")
    print("wrote", OUT)
    show()


def run(workers, only=None):
    """Run the sessions (all, or those whose name starts with a prefix of `only`) and merge them into the benchmarks file, keeping the other entries as they are."""
    names = [n for n in SESSIONS if not only or any(n.startswith(o) for o in only)]
    with Pool(workers) as pool:
        results = dict(pool.map(one, names))
    if PHASE.exists():
        for name, entry in json.loads(PHASE.read_text()).items():
            if not only or name in names:
                results[name] = {**entry, "kind": "phase"}
    if only and OUT.exists():
        results = {**json.loads(OUT.read_text()), **results}
    results = dict(sorted(results.items()))
    for name, entry in results.items():
        if not only or name in names:
            entry["selection_random"], entry["selection_perfect"] = selection_points(name)
    OUT.write_text(json.dumps(results, indent=2) + "\n")
    print("wrote", OUT)
    show()


def show():
    data = json.loads(OUT.read_text())
    print(f"{'session':8s} {'kind':8s} {'secs':>5s} | {'harvest everything':>18s} {'perfect forager':>15s} | the best agent | reference: learner, mvt delayed | ideal (no delay): nearest")
    for name, e in data.items():
        i = e["ideal"]
        print(f"{name:8s} {e['kind']:8s} {e['seconds']:5.0f} | {e['nearest']:18d} {e['perfect']:15d} | {e.get('perfect_agent', 'phase'):>10s} | {e['learner']:8d} {e['mvt']:8d} | {i['nearest']:6d} | selection random, perfect: {e.get('selection_random', '-')}, {e.get('selection_perfect', '-')}")


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("command", choices=["run", "show", "selection"])
    ap.add_argument("--only", nargs="*", help="run only the sessions whose name starts with one of these (e.g. CX2); the others stay in the file")
    ap.add_argument("--workers", type=int, default=12)
    args = ap.parse_args()
    {"run": lambda: run(args.workers, args.only), "show": show, "selection": add_selection}[args.command]()


if __name__ == "__main__":
    main()
