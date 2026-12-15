"""Measures of performance improvement in foraging and in the selection sets, for participants and for simulated agents, in one tidy table.

    ./venv/bin/python scripts/learning_measures.py humans [--exclude petertest ...] [--out results/learning/humans.csv]
    ./venv/bin/python scripts/learning_measures.py agents PCX PSC PSP [--worlds 10] [--reps 5] [--out results/learning/agents.csv]
    ./venv/bin/python scripts/learning_measures.py report results/learning/humans.csv results/learning/agents.csv [--measure patch_pct ...]

The table has one row per (unit, measure): columns `source` (human or agent), `who` (a participant, or the agent's name), `run` (the run id, or the world seed of an agent), `code`, `name` (PCX_S1), `session_index` (the play position), `slot` (the complexity: 0 for S1 and M1, 1 for S2 and M2),
`world_seed`, `same_world` (1 when the world is the design's current file: for an agent, the session's own world rather than another seed; for a participant, the world file's hash equals the current one, 0 for a session played before its map was replaced), `unit` (harvest, encounter, set), `unit_index`, `t` and `frac` (session seconds, and as a share of the session), `visit` and `first_in_visit`
(harvests), `note` (the best single-feature rule of a set), `measure` and `value`. Values in the table are in points per fruit (the world's own `value`, before noise) unless a name says `_rel` (divided by the world's mean bush value).

Foraging measures (unit `harvest`: one row per bush harvested, in time order; a bush counts at its first fruit)
    value                  the bush's true mean reward per fruit, in points (not divided by anything; added 2026-12-08 for the value-versus-time figure).
    patch_top              the best true value among all the bushes of the tile the bush is in, in points per fruit (the patch's top bush, whether or not it was taken; added 2026-12-08).
    patch_pct              the bush's rank among the bushes of its tile not yet harvested (itself included): 1 = the best one left, 0 = the worst, ties half; empty when it was the last one.
    patch_regret_rel       the best value left in the tile minus the bush's, over the world's mean (0 = it took the best).
    best_in_patch          1 when no bush left in the tile is worth more.
    gain_vs_nearest_rel    its value minus the value of the nearest bush left in the tile (from where the previous harvest was): 0 for a forager that takes the nearest, so what choice adds beyond distance.
    gain_vs_patch_mean_rel its value minus the mean of the bushes left in the tile.
    patch_left             how many bushes the tile had left.
    enc_n_new, enc_beat    how many bushes came in range for the first time on the way to this bush, and the share of them it beats (ties half; empty when none).
Encounters (unit `encounter`: one row per bush that came within harvest range of the straight walk between consecutive harvests, at its first time)
    enc_value_rel, enc_took_first (it was the bush harvested then), enc_took_ever (harvested at some point in the session).
    `auc` of took_first on value (and `auc_ever`) is the selectivity: 0.5 = value does not decide, 1 = always takes the better bush; computed in `report`.
Selection sets (unit `set`: one row per set; `t` is when the break started: the logged time for a participant, the session's scheduled time for an agent)
    pick_gain              mean value of the picked bushes minus the mean of the grid, in points per fruit; pick_gain_z over the grid's standard deviation; pick_frac over the best picks' gain (0 random, 1 the best five).
    hits                   picks among the true top k by value (k = the selection's picks) (a tie at the boundary counts as a hit); n_picked how many were picked.
    rank_rho               Spearman correlation of the picks' rank (1 = best) with their value, among the picks.
    pick_w_shape, pick_w_color     correlation of "picked" with the bush's shape and colour in the set (the direction people chose); value_w_*: the same for the true value; feature_align: their cosine.
    rule_best_overlap      the best overlap (0 to n_picked) of the picks with the top bushes of a one-feature rule (shape up, shape down, colour up, colour down), the rule in `note`.
    pick_centre_dist       distance between the picks' centre and the true top k's centre in (shape, colour).
Rank sets (unit `set`, a set of four bushes ranked best to worst; `rank_set_measures`, docs/RANK_PROBES_PLAN.md): one row per measure of the probe, value = the share of the measure's designed contrasts ranked correctly (both bushes ranked, the better first), `note` the probe's kind
    rank_peak_order (which high region is better), rank_decoy (the additive learner's peak ranked below the better region), rank_gradient (the order along a transect), rank_interaction (the truth against the additive belief in a rectangle), rank_anchor (a peak set's pairs with its low reference).
Agents: `nearest` (takes the nearest bush, no value) and `mvt` give foraging rows; `learner` gives both: its critic ranks the set at each break time (selection picks the k highest predictions, random among ties); `nearest`
picks at random. Selection pools exist only for a session's own world.
"""

import argparse
import json
import math
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "results" / "learning"
RULES = ("shape_up", "shape_down", "color_up", "color_down")
TOL = 1e-9
GP_LENGTH = 0.25     # the Gaussian-process agents' kernel width in attribute units (the grid's levels are 0.19 apart)
BREAK_EVERY = 30.0   # an agent's break times when its session names none (foraging seconds); the sessions' own are `SessionConfig.selectionTimes` (PCX: 30, 90, 150, 210, 270)
def slot_of(name):
    """The complexity slot of a session name, 0-based: the number it ends with, minus one (`PCX_S2` and `PCX_M2` are both 1). The figures and statistics put a session in its slot, not at its play position (`session_index`): the play order is shuffled per participant."""
    import re
    m = re.search(r"(\d+)$", name)
    return int(m.group(1)) - 1 if m else 0


K_PICKS = 10         # the bushes a selection asks for when a log does not say (`selectionPicks`: 10 of the 81 of a 9x9 lattice since 2026-12-08; 5 of 25 before)


@dataclass
class Layout:
    """What the measures read of a world: the bushes, their tiles, the harvest reach and where the player started."""
    pos: np.ndarray        # (n, 2)
    value: np.ndarray      # (n,) the true mean reward per fruit
    shape: np.ndarray
    color: np.ndarray
    moisture: np.ndarray
    reach: np.ndarray      # (n,) centre distance within which a bush can be harvested
    tile_of: np.ndarray    # (n,)
    start: np.ndarray      # (2,)
    duration: float

    @property
    def mean_value(self):
        return float(self.value.mean())


def layout_of_world(w):
    """From a generated `world.World` (an agent's)."""
    import tile_calibration as tc
    tile_of, _ = tc.tile_of_world(w)
    return Layout(np.asarray(w.pos, float), np.asarray(w.value, float), np.asarray(w.shape, float), np.asarray(w.color, float), np.asarray(w.moisture, float),
                  np.asarray(w.reach, float), np.asarray(tile_of), np.asarray(w.start, float), float(w.session_duration))


def layout_of_header(header, config, start, duration):
    """From a world file's header and the logged config (a participant's session); the tiles are the nearest tile centre."""
    n = len(header["canopyRadius"])
    pos = np.asarray(header["treePos"], float).reshape(n, 2)
    centres = np.asarray(header["tileCentres"], float).reshape(-1, 2)
    radius = np.asarray(header["canopyRadius"], float)
    reach = radius + config["harvestRangeGapBase"] + config["harvestRangeGapPerRadius"] * radius
    return Layout(pos, np.asarray(header["value"], float), np.asarray(header["shape"], float), np.asarray(header["color"], float), np.asarray(header["moisture"], float),
                  reach, np.argmin(((pos[:, None, :] - centres[None]) ** 2).sum(-1), axis=1), np.asarray(start, float), float(duration))


# --------------------------------------------------------------------------------------------------
# Foraging
# --------------------------------------------------------------------------------------------------

def _segment_distance(points, a, b):
    """Distance of each point to the segment a-b."""
    ab = b - a
    length = float(ab @ ab)
    s = np.clip(((points - a) @ ab) / length, 0.0, 1.0) if length > 0 else np.zeros(len(points))
    return np.linalg.norm(points - (a + s[:, None] * ab), axis=1)


def _midrank(v, x):
    """Where x stands among v (x one of them): 0 the lowest, 1 the highest, ties half; None when v has one entry."""
    if len(v) < 2:
        return None
    below, ties = float((v < x - TOL).sum()), float((np.abs(v - x) <= TOL).sum())
    return (below + 0.5 * (ties - 1.0)) / (len(v) - 1.0)


def _beats(passed, x):
    if len(passed) == 0:
        return None
    return float(((x > passed + TOL).sum() + 0.5 * (np.abs(passed - x) <= TOL).sum()) / len(passed))


def foraging_rows(lay, bushes, times):
    """(harvest rows, encounter rows) of a sequence of harvested bushes (ids, in time order, each bush once) at `times`. Rows are dicts: unit, unit_index, t, measure, value (+ visit, first_in_visit)."""
    n, mean = len(lay.pos), lay.mean_value
    members = [np.flatnonzero(lay.tile_of == t) for t in range(int(lay.tile_of.max()) + 1)]
    harvested = np.zeros(n, bool)
    seen = np.zeros(n, bool)
    enc_index = {}
    harvest, encounter = [], []
    prev, prev_tile, visit = lay.start.copy(), None, -1
    for k, (j, t) in enumerate(zip(bushes, times)):
        j = int(j)
        tile = int(lay.tile_of[j])
        if tile != prev_tile:
            visit += 1
        first = int(tile != prev_tile)
        left = members[tile][~harvested[members[tile]]]
        if j not in left:
            left = np.append(left, j)
        v = lay.value[left]
        nearest = left[np.argmin(np.linalg.norm(lay.pos[left] - prev, axis=1))]
        passed = np.flatnonzero(~harvested & ~seen & (np.arange(n) != j) & (_segment_distance(lay.pos, prev, lay.pos[j]) <= lay.reach))
        meas = {"value": float(lay.value[j]), "patch_top": float(lay.value[members[tile]].max()), "patch_left": float(len(left)), "patch_regret_rel": (v.max() - lay.value[j]) / mean, "best_in_patch": float(lay.value[j] >= v.max() - TOL),
                "gain_vs_nearest_rel": (lay.value[j] - lay.value[nearest]) / mean, "gain_vs_patch_mean_rel": (lay.value[j] - v.mean()) / mean, "enc_n_new": float(len(passed))}
        for name, x in (("patch_pct", _midrank(v, lay.value[j])), ("enc_beat", _beats(lay.value[passed], lay.value[j]))):
            if x is not None:
                meas[name] = x
        for name, x in meas.items():
            harvest.append({"unit": "harvest", "unit_index": k, "t": float(t), "visit": visit, "first_in_visit": first, "measure": name, "value": float(x)})
        for i in [*passed, j] if not seen[j] else list(passed):
            encounter.append({"bush": int(i), "t": float(t), "value_rel": lay.value[i] / mean, "took_first": float(i == j)})
        seen[passed] = True
        seen[j] = True
        harvested[j] = True
        prev, prev_tile = lay.pos[j].copy(), tile
    rows = []
    for e in encounter:
        for name, x in (("enc_value_rel", e["value_rel"]), ("enc_took_first", e["took_first"]), ("enc_took_ever", float(harvested[e["bush"]]))):
            rows.append({"unit": "encounter", "unit_index": e["bush"], "t": e["t"], "measure": name, "value": float(x)})
    return harvest, rows


# --------------------------------------------------------------------------------------------------
# Selection sets
# --------------------------------------------------------------------------------------------------

def set_rows(value, shape, color, picked, k=K_PICKS):
    """Measures of one selection set. `picked`: indices into the set's bushes, in rank order (best first). Returns {measure: value} and the best single-feature rule."""
    value, shape, color = (np.asarray(a, float) for a in (value, shape, color))
    picked = list(picked)
    m = len(picked)
    out = {"n_picked": float(m)}
    grid_mean = float(value.mean())
    order = np.argsort(-value, kind="stable")
    best = value[order[:k]]
    boundary = best.min()
    if 0 < m < len(value):
        gain = float(value[picked].mean() - grid_mean)
        out["pick_gain"] = gain
        if value.std() > 0:
            out["pick_gain_z"] = gain / float(value.std())
        if best.mean() - grid_mean > TOL:
            out["pick_frac"] = gain / float(best.mean() - grid_mean)
    if m:
        out["hits"] = float((value[picked] >= boundary - TOL).sum())
    if m >= 3 and np.ptp(value[picked]) > 0:
        out["rank_rho"] = float(pd.Series(np.arange(1, m + 1)).corr(pd.Series(-value[picked]), method="spearman"))
    flag = np.zeros(len(value))
    flag[picked] = 1.0
    note = ""
    if 0 < m < len(value):
        w = {}
        for name, f in (("shape", shape), ("color", color)):
            w[name] = float(np.corrcoef(flag, f)[0, 1]) if f.std() > 0 else 0.0
            out[f"pick_w_{name}"] = w[name]
            out[f"value_w_{name}"] = float(np.corrcoef(value, f)[0, 1]) if f.std() > 0 and value.std() > 0 else 0.0
        a, b = np.array([w["shape"], w["color"]]), np.array([out["value_w_shape"], out["value_w_color"]])
        if np.linalg.norm(a) > 0 and np.linalg.norm(b) > 0:
            out["feature_align"] = float(a @ b / (np.linalg.norm(a) * np.linalg.norm(b)))
        overlaps = {}
        for rule, f in (("shape_up", shape), ("shape_down", -shape), ("color_up", color), ("color_down", -color)):
            top = np.argsort(-f, kind="stable")[:k]
            overlaps[rule] = len(set(top.tolist()) & set(picked))
        note = max(RULES, key=lambda r: overlaps[r])
        out["rule_best_overlap"] = float(overlaps[note])
        centre = lambda idx: np.array([shape[idx].mean(), color[idx].mean()])
        out["pick_centre_dist"] = float(np.linalg.norm(centre(picked) - centre(order[:k])))
    return out, note


# --------------------------------------------------------------------------------------------------
# Participants
# --------------------------------------------------------------------------------------------------

def human_rows(exclude=("petertest",), only=None, log=print):
    """The tidy rows of every participant's pilot sessions (practice and tutorial left out)."""
    import human_data
    import replay
    import rundata
    from world import read_unity_world
    h = human_data.load(exclude=tuple(exclude))
    people = h.participants.set_index("run_id")
    picks = h.picks()
    fruits = h.fruits
    rows = []
    for s in h.sessions[(h.sessions["practice"] == 0) & (h.sessions["completed"] == 1) & (h.sessions["experiment"] != "TUT")].itertuples():
        who = people.loc[s.run_id, "participant"]
        if only and who not in only:
            continue
        folder = ROOT / "ForagingData" / s.run_id / f"{s.session_index:02d}"
        try:
            data = rundata.read_session(folder)
            row = data["session"]
            header, _ = read_unity_world(replay.find_world_file(row["world_file"], row["world_sha256"], replay.DATA_DIR / "_worlds"))
        except (FileNotFoundError, KeyError, ValueError) as e:
            log(f"skipped {who} {s.name}: {e}")
            continue
        cfg = row["config"]
        try:
            lay = layout_of_header(header, cfg, data["traj"][0][1:3] if len(data["traj"]) else (0.0, 0.0), s.duration_s)
        except KeyError as e:
            log(f"skipped {who} {s.name}: no {e} in its world file (a session without tiles)")
            continue
        seed = int(header["seed"])
        current = ROOT / "Assets" / "StreamingAssets" / "Experiments" / s.experiment / row["world_file"]
        same = float(current.exists() and replay._sha256(current) == row["world_sha256"])      # the world the design has now (a session played before a map was replaced is 0)
        base = {"source": "human", "who": who, "run": s.run_id, "code": s.experiment, "name": s.name, "session_index": int(s.session_index), "slot": slot_of(s.name), "world_seed": seed, "same_world": same, "duration": lay.duration}
        f = fruits[(fruits["run_id"] == s.run_id) & (fruits["session_index"] == s.session_index) & (fruits["tree_id"] < len(lay.pos))].sort_values("t").drop_duplicates("tree_id")
        harvest, enc = foraging_rows(lay, f["tree_id"].to_numpy(), f["t"].to_numpy())
        rows += [{**base, **r} for r in harvest + enc]
        breaks = sorted(e["t"] for e in data["events"] if e["type"] == "rank_break_start")
        p = picks[(picks["run_id"] == s.run_id) & (picks["session_index"] == s.session_index)]
        for (seq, set_index), g in p.groupby(["seq", "set_index"]):
            g = g.sort_values("slot")
            if len(g) == 2:
                continue                                       # a choice (the pair picker: two bushes, one pick), not a top-k set: it has its own measures
            if len(g) == 4:                                    # a rank set (docs/RANK_PROBES_PLAN.md): the landmark measures of its probe's designed contrasts
                per_break = int((cfg.get("selectionSets") if isinstance(cfg, dict) else None) or 1)
                t = float(breaks[int(set_index) // per_break]) if int(set_index) // per_break < len(breaks) else float("nan")
                rows += [{**base, "unit": "set", "unit_index": int(set_index), "t": t, "note": note, "measure": name, "value": x} for name, x, note in rank_set_measures(g, rank_pool_sets(s.experiment, row["world_file"]).get(int(set_index)))]
                continue
            ranked = g[g["rank"].notna()].sort_values("rank")
            idx = [int(np.flatnonzero(g["bush_id"].to_numpy() == b)[0]) for b in ranked["bush_id"]]
            m, note = set_rows(g["value"], g["shape"], g["color"], idx, k=int((cfg.get("selectionPicks") if isinstance(cfg, dict) else None) or K_PICKS))
            per_break = int((cfg.get("selectionSets") if isinstance(cfg, dict) else None) or 1)          # the sets of a break come one after another (17 in the CX2 battery: a grid and 16 choices)
            t = float(breaks[int(set_index) // per_break]) if int(set_index) // per_break < len(breaks) else float("nan")
            rows += [{**base, "unit": "set", "unit_index": int(set_index), "t": t, "note": note, "measure": name, "value": x} for name, x in m.items()]
    return finish(rows)


def rank_pool_sets(experiment, world_file):
    """{pool set index: the pool's set} of the session's current pool file (`<world file stem>.ranking.json` beside the world file); {} when there is none."""
    path = ROOT / "Assets" / "StreamingAssets" / "Experiments" / experiment / (Path(world_file).stem + ".ranking.json")
    if not path.exists():
        return {}
    return {int(x["index"]): x for x in json.loads(path.read_text())["sets"] if x.get("kind") == "rank"}


def rank_set_measures(g, pool_set):
    """[(measure, share of that measure's designed contrasts ranked correctly, probe kind)] of one rank set: `g` its logged rows (a bush per row: `slot`, `rank`; unranked is NaN) and `pool_set` the pool's set with the probe's contrasts
    (`rank.contrasts`: the better and worse bush by pool id, and the measure: anchor, peak order, decoy, gradient, interaction; scripts/cx2_rank_items.py `tagged_pairs`). A contrast is correct when both bushes were ranked and the better one first (the payout rule);
    a set with no pool set or no contrasts gives nothing."""
    if not pool_set or "rank" not in pool_set:
        return []
    slot_of = {int(b["id"]): int(b["slot"]) for b in pool_set["bushes"]}
    rank = {int(r["slot"]): r["rank"] for _, r in g.iterrows()}
    tally = {}
    for c in pool_set["rank"]["contrasts"]:
        better, worse = rank.get(slot_of[int(c["better"])]), rank.get(slot_of[int(c["worse"])])
        ok = better is not None and worse is not None and not np.isnan(better) and not np.isnan(worse) and better < worse
        tally.setdefault(c["measure"], []).append(float(ok))
    kind = pool_set["rank"]["probeKind"]
    return [("rank_" + m.replace(" ", "_"), float(np.mean(v)), kind) for m, v in tally.items()]


def finish(rows):
    df = pd.DataFrame(rows)
    df["frac"] = (df["t"] / df["duration"]).clip(upper=1.0)
    return df


# --------------------------------------------------------------------------------------------------
# Agents
# --------------------------------------------------------------------------------------------------

def local_agents():
    """Agents defined here, not in agents.py (which is hashed into every stored simulation result): the standard rate actor with a Gaussian-process critic whose kernel is additive over (shape, colour)
    (`gp_add`, what the delta-rule learner can represent) or one isotropic Gaussian on (shape, colour) jointly (`gp2d`, which can represent an interaction such as a diagonal ridge), and `delta2d`: the delta-rule learner on a joint 8 x 8 grid of bumps over (shape, colour). Moisture never pays and is left out."""
    import agents

    class PairKernel(agents.Kernel):
        def __init__(self, length_scale, additive):
            self.length_scale, self.additive = float(length_scale), bool(additive)

        def params(self):
            return {"length_scale": self.length_scale, "additive": self.additive}

        def matrix(self, a, b):
            return agents.RBFKernel(self.length_scale, self.additive).matrix(np.asarray(a, float)[:, :2], np.asarray(b, float)[:, :2])

    class PairFeatures(agents.Features):
        """Gaussian bumps on a joint 8 x 8 grid over (shape, colour), width `length_scale`: the delta rule on these can represent an interaction (the default features are one set of bumps per attribute)."""

        def __init__(self, length_scale=0.3, n_centers=8):
            self.length_scale = float(length_scale)
            c = np.linspace(0.0, 1.0, int(n_centers))
            self.grid = np.stack(np.meshgrid(c, c, indexing="ij"), axis=-1).reshape(-1, 2)

        def params(self):
            return {"length_scale": self.length_scale}

        def _raw(self, attrs):
            d2 = ((attrs[:, None, :2] - self.grid[None]) ** 2).sum(-1)
            return np.exp(-d2 / (2.0 * self.length_scale ** 2))

    return {"gp_add": lambda: agents.GPAgent(kernel=PairKernel(GP_LENGTH, True)), "gp2d": lambda: agents.GPAgent(kernel=PairKernel(GP_LENGTH, False)),
            "delta2d": lambda: agents.DeltaRuleAgent(features=PairFeatures())}


def _predict(agent, attrs):
    critic = getattr(agent, "critic", None)
    return None if critic is None or getattr(critic, "omniscient", False) else np.asarray(critic.value(attrs)[0], float)


def _pick_from(pred, rng, size, k=K_PICKS):
    """The k highest predictions in rank order, random among ties (all random when there is no prediction)."""
    noise = rng.random(size)
    key = noise if pred is None else pred + 1e-9 * noise
    return [int(i) for i in np.argsort(-key, kind="stable")[:k]]


def run_agent(name, w, rng_seed, pool=None, times=None, k=K_PICKS):
    """One episode of an agent: (harvested bushes, their times, {set index: picked indices}). `pool`: the selection pool's sets; the learner's critic is asked at each break time."""
    import patch_foraging
    import sim
    from agents import REGISTRY
    rng = np.random.default_rng(rng_seed)
    snaps = []
    if name == "mvt":
        res = patch_foraging.run("mvt", w, None)
    else:
        agent = (local_agents().get(name) or REGISTRY[name])()
        if pool:
            times = list(times) if times else [BREAK_EVERY * (i + 1) for i in range(len(pool))]
            attrs = [np.column_stack([[b["shape"] for b in s["bushes"]], [b["color"] for b in s["bushes"]], [b["moisture"] for b in s["bushes"]]]) for s in pool]
            original = agent.act

            def act(body):
                while len(snaps) < len(pool) and w.session_duration - body.time_left >= times[len(snaps)]:
                    snaps.append(_predict(agent, attrs[len(snaps)]))
                return original(body)

            agent.act = act
        res = sim.run_episode(agent, w, agent_rng=np.random.default_rng(rng_seed))
        while pool and len(snaps) < len(pool):
            snaps.append(_predict(agent, attrs[len(snaps)]))
    seen, bushes, times = set(), [], []
    for t, j, _k, _r, _tot in res.fruits:
        if j not in seen:
            seen.add(j)
            bushes.append(j)
            times.append(t)
    picks = {i: _pick_from(p, rng, len(pool[i]["bushes"]), k) for i, p in enumerate(snaps)} if pool else {}
    return bushes, times, picks


def agent_rows(codes, n_worlds=10, reps=5, agents=("nearest", "learner", "mvt"), log=print, mirrors=False):
    import agent_benchmark as ab
    import value_maps
    import world
    rows = []
    for code in codes:
        jobs = [(name, vm, job) for job in ab.jobs_of(code, n_worlds) for name, vm in [(job[1], value_maps.ValueMap.from_dict(job[4]["map"]))]]
        if mirrors:          # the transposed copy of each session (`<code>_M<n>`: the same world seed and layout, the value map mirrored), which the participants play too
            jobs += [(name.replace("_S", "_M"), vm.mirror(), job) for name, vm, job in list(jobs)]
        for name, vm, (_c, _name, session, duration, cell, _n, _cin) in jobs:
            params = world.load_session(session, session_duration=float(duration), **cell["settings"], **vm.compile())
            own = int(cell["world_seed"])
            schedule = [float(t) for t in (getattr(params, "selection_times", None) or [])]          # the session's own break times
            k = int(getattr(params, "selection_picks", None) or K_PICKS)
            pool_file = ROOT / "Assets" / "StreamingAssets" / "Experiments" / code / f"{name}_seed{own}.ranking.json"
            pool = json.loads(pool_file.read_text())["sets"] if pool_file.exists() else None
            for seed in [own] + [ab.EXTRA_SEEDS + i for i in range(n_worlds - 1)]:
                w = world.generate_world(params, seed)
                lay = layout_of_world(w)
                for a in agents:
                    for rep in range(reps if (seed == own and pool and a != "mvt") else 1):
                        bushes, times, picks = run_agent(a, w, [seed, rep], pool if seed == own else None, schedule, k)
                        base = {"source": "agent", "who": a, "run": f"seed{seed}.{rep}", "code": code, "name": name, "session_index": int(name[-1]) - 1, "slot": slot_of(name), "world_seed": seed, "same_world": float(seed == own), "duration": lay.duration}
                        harvest, enc = foraging_rows(lay, bushes, times)
                        rows += [{**base, **r} for r in harvest + enc]
                        for i, idx in picks.items():
                            s = pool[i]["bushes"]
                            m, note = set_rows([b["value"] for b in s], [b["shape"] for b in s], [b["color"] for b in s], idx, k=k)
                            rows += [{**base, "unit": "set", "unit_index": i, "t": (schedule[i] if i < len(schedule) else BREAK_EVERY * (i + 1)), "note": note, "measure": mm, "value": x} for mm, x in m.items()]
                log(f"{name} seed {seed}: {len(rows)} rows")
    return finish(rows)


# --------------------------------------------------------------------------------------------------
# Report
# --------------------------------------------------------------------------------------------------

THIRDS = ("early", "middle", "late")
KEY = ["source", "who", "code", "name"]


def add_frac(df):
    """`frac` (t over the session's duration) if the table lacks it."""
    df = df.copy()
    if "frac" not in df:
        df["frac"] = (df["t"] / df["duration"]).clip(upper=1.0)
    return df


def auc(x, took):
    """P(a bush taken is worth more than a bush passed), ties half: 0.5 when value does not decide. None unless both kinds exist."""
    x, took = np.asarray(x, float), np.asarray(took, bool)
    a, b = x[took], x[~took]
    if len(a) == 0 or len(b) == 0:
        return None
    return float(((a[:, None] > b[None] + TOL).sum() + 0.5 * (np.abs(a[:, None] - b[None]) <= TOL).sum()) / (len(a) * len(b)))


def third_of(frac):
    return np.minimum((np.asarray(frac) * 3).astype(int), 2)


def summary(df, measures=None):
    """A row per (source, who, session, measure) with the mean in each third of the session (by time) and the late minus early difference; encounters add `auc` (took_first against value) and `auc_ever`."""
    df = add_frac(df)
    df["third"] = third_of(df["frac"])
    keep = df[df["unit"] != "encounter"] if measures is None else df[df["measure"].isin(measures)]
    keep = keep[keep["unit"] != "encounter"]
    t = keep.groupby(KEY + ["measure", "third"])["value"].mean().unstack("third")
    t.columns = [THIRDS[c] for c in t.columns]
    t = t.reindex(columns=list(THIRDS))
    t["late_minus_early"] = t["late"] - t["early"]
    t["n"] = keep.groupby(KEY + ["measure"])["value"].count()
    enc = df[df["unit"] == "encounter"]
    out = []
    if len(enc):
        wide = enc.pivot_table(index=KEY + ["run", "unit_index", "third"], columns="measure", values="value").reset_index()
        for key, g in wide.groupby(KEY):
            for label, col in (("auc", "enc_took_first"), ("auc_ever", "enc_took_ever")):
                vals = {}
                for th in range(3):
                    gg = g[g["third"] == th]
                    vals[THIRDS[th]] = auc(gg["enc_value_rel"], gg[col] > 0.5) if len(gg) else None
                vals["late_minus_early"] = None if None in (vals["late"], vals["early"]) else vals["late"] - vals["early"]
                out.append({**dict(zip(KEY, key)), "measure": label, **vals})
    t = t.reset_index()
    return pd.concat([t, pd.DataFrame(out)], ignore_index=True) if out else t


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = ap.add_subparsers(dest="command", required=True)
    h = sub.add_parser("humans")
    h.add_argument("--exclude", nargs="*", default=["petertest"])
    h.add_argument("--only", nargs="*", default=None)
    h.add_argument("--out", default=str(OUT / "humans.csv"))
    a = sub.add_parser("agents")
    a.add_argument("codes", nargs="+")
    a.add_argument("--worlds", type=int, default=10)
    a.add_argument("--reps", type=int, default=5, help="episodes of an agent on a session's own world, for the selection sets")
    a.add_argument("--agents", nargs="+", default=["nearest", "learner", "mvt"], help="nearest, learner, mvt, gp_add, gp2d, delta2d")
    a.add_argument("--mirrors", action="store_true", help="also run each session's transposed copy (`<code>_M<n>`), as the participants play both (2026-12-09)")
    a.add_argument("--out", default=str(OUT / "agents.csv"))
    r = sub.add_parser("report")
    r.add_argument("files", nargs="+")
    r.add_argument("--measure", nargs="*", default=None)
    r.add_argument("--who", nargs="*", default=None)
    args = ap.parse_args()
    if args.command in ("humans", "agents"):
        df = human_rows(args.exclude, args.only) if args.command == "humans" else agent_rows(args.codes, args.worlds, args.reps, tuple(args.agents), mirrors=args.mirrors)
        Path(args.out).parent.mkdir(parents=True, exist_ok=True)
        df.to_csv(args.out, index=False)
        print(f"{len(df)} rows -> {args.out}")
        return
    pd.set_option("display.width", 250)
    pd.set_option("display.max_rows", 500)
    df = pd.concat([pd.read_csv(f) for f in args.files], ignore_index=True)
    if args.who:
        df = df[df["who"].isin(args.who)]
    s = summary(df, args.measure)
    if args.measure:
        s = s[s["measure"].isin(args.measure + ["auc", "auc_ever"] if any(m.startswith("auc") for m in args.measure) else args.measure)]
    print(s.round(3).to_string(index=False))


if __name__ == "__main__":
    main()
