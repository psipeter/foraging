"""The factors of a session as realised in a generated world (docs/SESSION_FACTORS_PLAN.md, milestone 1): what to measure on a world, so that a knob's target can be compared with what was made.

    ./venv/bin/python scripts/factors.py measure FOR_S1 [--seeds 0-9]
    ./venv/bin/python scripts/factors.py calibrate FOR_S1 --travel-time 8 [--seeds 0-19]

`measure(world)` takes a world from `world.generate_world` and returns the patch factors (travel time, contrast between tiles, diversity within a tile), the mean bush value (anchor a of the
plan), the bush Gini, the realised per-fruit noise and the descriptors of the reward map (`value_maps.descriptors`, the part that does not depend on the world's draw). A tile is a patch: its
cluster of bushes. `measure` changes nothing; the calibrators (`travel_time_settings`, `calibrate`) go the other way, from a target to the generator settings that make it, and
`verify` generates worlds from those settings and reports the realised value against the target and what else moved.
"""

import argparse
import math

import numpy as np

import tiles
import value_maps
from world import REWARDS, _camel, bush_value, generate_world, load_session, stage_names

NOISE_FLOOR_SDS = 3.0        # the realised noise is read from bushes paying at least this many noise SDs, where the clip at 0 does not bite


def map_descriptors(params):
    """The value-map descriptors (`value_maps.descriptors`) of a session's reward function, on the unit plane."""
    axis = np.linspace(0.0, 1.0, value_maps.GRID)
    return value_maps.descriptors(axis, bush_value(params.reward_function, axis[:, None], axis[None, :]))


def measure(world):
    """The realised factors of a world.

    Patch factors:
      `travel_time` (s) = the walk across the gap between two neighbouring clusters (centre to centre `tile pitch` less two cluster radii) over the player's speed; `travel_time_nearest_bush` the
      same with the median, over neighbouring pairs, of the distance between their nearest bushes; `travel_time_centres` centre to centre.
      `contrast` = SD across tiles of the tile's mean bush value (reward units); `neighbour_difference` = the mean |difference| of the mean values of neighbouring tiles.
      `diversity` = the mean over tiles of the SD of the bush values inside a tile.
    Also: `mean_bush_value` (anchor a), `bush_gini`, `max_bush_value`, `noise_sd` (the SD of a fruit's pay about its bush value, nan when no bush pays enough to read it), `n_tiles`, `n_bushes`,
    `walk_visits` (the visits a session could make by walking alone: `session_duration` over `travel_time`, a ceiling, harvesting takes time too)."""
    params, grid = world.params, world.terrain.tiles
    ts = tiles.TileSet(grid, world.pos)
    v, speed = np.asarray(world.value, dtype=float), float(params.player_move_speed)
    means = np.array([v[ts.tile_of == t].mean() for t in range(ts.n_tiles)])
    within = np.array([v[ts.tile_of == t].std(ddof=1) for t in range(ts.n_tiles)])
    pairs = [(t, u) for t in range(ts.n_tiles) for u in ts.neighbours[t] if t < u]
    nearest = [np.hypot(*(world.pos[ts.tile_of == t][:, None, :] - world.pos[ts.tile_of == u][None, :, :]).T).min() for t, u in pairs]
    gap = grid.pitch - 2.0 * grid.cluster_radius
    rich = v >= NOISE_FLOOR_SDS * float(params.reward_std)
    noise = world.fruit_reward[rich] - v[rich, None]
    return {"travel_time": gap / speed, "travel_time_nearest_bush": float(np.median(nearest)) / speed, "travel_time_centres": grid.pitch / speed,
            "contrast": float(means.std()), "neighbour_difference": float(np.mean([abs(means[t] - means[u]) for t, u in pairs])), "diversity": float(within.mean()),
            "mean_bush_value": float(v.mean()), "bush_gini": value_maps.gini(v), "max_bush_value": float(v.max()),
            "noise_sd": float(noise.std()) if noise.size > 1 else float("nan"),
            "max_fruit": float(world.fruit_reward.max()), "share_fruit_over_cap": float(np.mean(world.fruit_reward > FRUIT_CAP)),
            "n_tiles": int(ts.n_tiles), "n_bushes": int(len(v)), "walk_visits": float(params.session_duration) / (gap / speed)}


# --------------------------------------------------------------------------------------------------
# Calibrators: a target factor to the generator settings (snake_case names, `load_session` overrides; `fields` gives the serialized names a design module passes on)
# --------------------------------------------------------------------------------------------------

def travel_time_settings(params, seconds):
    """`tile_radius` at which the walk across the gap between two neighbouring clusters takes `seconds` at the player's speed: the tile pitch is sqrt(3) * radius, the gap the pitch less two cluster
    radii, so radius = (seconds * speed + 2 * cluster radius) / sqrt(3). Closed form and exact. Refused when the gap is narrower than the ramp between plateaus (the cluster would not fit its plateau)."""
    gap = float(seconds) * float(params.player_move_speed)
    if gap < float(params.tile_ramp_width):
        raise ValueError(f"a travel time of {seconds} s is a gap of {gap:.1f} units, less than the ramp between plateaus ({params.tile_ramp_width}): at least {params.tile_ramp_width / params.player_move_speed:.2f} s")
    return {"tile_radius": (gap + 2.0 * float(params.tile_cluster_radius)) / math.sqrt(3.0)}


def calibrate(params, travel_time=None):
    """The settings for the stated target (a target left None is not set): {"tile_radius": ...}. The within-patch diversity is no longer set: with the pool placed at random (`tiles.PLACEMENTS`) it is
    the map's own, and `measure` reports it."""
    return travel_time_settings(params, travel_time) if travel_time is not None else {}


FRUIT_CAP = 9                   # the per-fruit range of every session is 0 to this (PI, 2026-11-17)
MAX_PEAK = 9.0                  # the best bush is worth at most this (PI, 2026-11-18: it was 8, so that a fruit of the best bush stayed at or below FRUIT_CAP with the noise; the aim is no double-digit bush, so a few fruits of the best bushes can pay over FRUIT_CAP: `measure` reports their share)


def check(session, valuemap, settings, seeds, agents=("nearest", "oracle"), leaving=False, **overrides):
    """What a realised session is on fresh worlds: for each seed generate the world (the map and the layout `settings` on `session`), measure it and run each registry agent on it, and, when `leaving` is asked for (off by default since 2026-11-18: the default check is the planner on the session's own world, `cells.planner_record`), run the shape check of the patch-leaving policies on the same worlds (`tile_calibration.leaving_summary`: top-1 to top-n and thr-q against the best, a warning not a gate).
    Returns {"factors": {name: (mean, standard error)}, "points": {agent: (mean, standard error)}, "leaving": the summary}."""
    import sim
    from agents import REGISTRY
    params = load_session(session, **overrides, **settings, **valuemap.compile())
    worlds = [generate_world(params, s) for s in seeds]
    rows = [measure(w) for w in worlds]
    n = len(rows)
    stats = lambda x: (float(np.nanmean(x)), float(np.nanstd(x, ddof=1) / math.sqrt(n)) if n > 1 else float("nan"))
    out = {"factors": {k: stats([r[k] for r in rows]) for k in rows[0]},
           "points": {a: stats(sim.run_n(REGISTRY[a], worlds=worlds).totals) for a in agents}}
    if leaving:
        import tile_calibration
        out["leaving"] = tile_calibration.leaving_summary(worlds)
    return out


PLACEMENT = {"tile_placement": "balanced", "tile_sum_tol": 1.0}      # how the pool is dealt in realised sessions (equal patch totals, PI 2026-11-18; the design modules' TILE_FIELDS say the same)


PEAK = 6.0                      # the best bush of every session is worth this: the height of the Gaussian, at gain 1 (PI, 2026-12-04). The gain is no longer solved: it held the points an anchor agent earns equal across sessions, which let the peak
                                # range from 5 to 9; now the peak, and with it the meaning of the reward noise (0.5) and of the feedback scale, is the same in every session and the points differ with the difficulty


def realize(session, gini, interaction, klass, travel_time, peak=PEAK, check_seeds=range(1000, 1040), max_peak=MAX_PEAK, corner=(1.0, 1.0), aspect=1.0, seed=0, center=(0.0, 1.0), at=(0.5, 0.5), angle=(15.0, 75.0), valuemap=None, **overrides):
    """A session from three knobs: the Gaussian with the stated sparsity (`gini`) and complexity (`klass`, `interaction`), whose height is `peak` (the best bush of the session; the Gini does not depend on it) at gain 1, and the tile layout with
    the stated `travel_time` (the pool of bushes placed at random: no diversity knob since 2026-11-18). Nothing is solved for the points: `check` measures what the registry agents earn on fresh worlds, for information (the benchmarks of the score bar
    are computed afterwards). Returns {"map": the ValueMap, "settings": the layout, "fields": the serialized SessionConfig fields of both, "achieved": `check` on `check_seeds`, "within_tolerance": True, "rounds": 0}. `overrides` are `load_session`
    overrides (for example `session_duration`). Raises ValueError when the peak is over `max_peak` (the per-fruit cap), or when the Gaussian asked for does not exist (`calibrate_map`).
    `valuemap`: a ready value map (a CX2 map, `value_maps.cx2`) used as it is, in place of the Gaussian searched for: `gini`, `interaction` and `klass` are then ignored (None), and the peak is the map's own."""
    peak = valuemap.descriptors()["max"] if valuemap is not None else peak
    if max_peak is not None and peak > max_peak:
        raise ValueError(f"the best bush would be worth {peak:.1f} points, over the cap of {max_peak}")
    base = load_session(session, **overrides)
    shape_map = valuemap or value_maps.calibrate_map(gini, interaction, klass, scale=float(peak), std=float(base.reward_std), corner=corner, aspect=aspect, seed=seed, center=center, at=at, angle=angle)
    settings = {**calibrate(load_session(session, **overrides, **shape_map.compile()), travel_time), **PLACEMENT}
    achieved = check(session, shape_map, settings, check_seeds, agents=tuple(dict.fromkeys(("nearest", "oracle", "learner"))), **overrides)
    return {"map": shape_map, "settings": settings, "fields": {**shape_map.fields(), **fields(settings)}, "achieved": achieved, "within_tolerance": True, "rounds": 0}


def fields(settings):
    """The SessionConfig field settings (serialized names) of calibrated `settings`, for a design module."""
    return {_camel(k): v for k, v in settings.items()}


def verify(session, settings, seeds, **overrides):
    """Generate a world of `session` with `settings` for each seed and measure it: [measure(world)], one dict per seed."""
    params = load_session(session, **{**overrides, **settings})
    return [measure(generate_world(params, s)) for s in seeds]


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("command", choices=["measure", "calibrate"])
    ap.add_argument("session", help="a session asset name, e.g. FOR_S1")
    ap.add_argument("--seeds", default=None, help="world seeds, e.g. 0-9 or 1,2,7 (default: the session's own seed)")
    ap.add_argument("--travel-time", type=float, default=None, help="calibrate: target travel time in seconds")
    args = ap.parse_args()
    params = load_session(args.session)
    if args.command == "calibrate":
        settings = calibrate(params, args.travel_time)
        print("settings:", {k: (round(v, 4) if isinstance(v, float) else v) for k, v in settings.items()})
        seeds = _parse_seeds(args.seeds) if args.seeds else list(range(10))
        rows = verify(args.session, settings, seeds)
        for key, target in (("travel_time", args.travel_time),):
            if target is not None:
                got = np.array([r[key] for r in rows])
                print(f"  {key}: target {target}, realised {got.mean():.3f} +- {got.std():.3f} over {len(seeds)} worlds ({100 * (got.mean() - target) / target:+.1f}%)")
        print("  what else (mean over the worlds): " + ", ".join(f"{k} {np.mean([r[k] for r in rows]):.3f}" for k in ("contrast", "diversity", "mean_bush_value", "bush_gini", "n_tiles")))
        return
    seeds = _parse_seeds(args.seeds) if args.seeds else [int(params.world_seed)]
    rows = [measure(generate_world(params, s)) for s in seeds]
    print(f"{args.session}, {len(seeds)} world(s), seeds {seeds[0]}" + (f" to {seeds[-1]}" if len(seeds) > 1 else ""))
    for key in rows[0]:
        values = np.array([r[key] for r in rows], dtype=float)
        print(f"  {key:26s} {np.nanmean(values):9.3f}" + (f" +- {np.nanstd(values):.3f}" if len(seeds) > 1 else ""))
    print("map descriptors:")
    for key, value in map_descriptors(params).items():
        print(f"  {key:26s} {value:9.3f}")


def _parse_seeds(text):
    seeds = []
    for part in text.split(","):
        lo, _, hi = part.partition("-")
        seeds.extend(range(int(lo), int(hi or lo) + 1))
    return seeds


if __name__ == "__main__":
    main()
