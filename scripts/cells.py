"""Sessions from a table of knob settings (docs/SESSION_FACTORS_PLAN.md, milestone 5).

    ./venv/bin/python scripts/cells.py realize scripts/design/tables/FORX.json [--workers 6]
    ./venv/bin/python scripts/cells.py show FORX

A table (`scripts/design/tables/<code>.json`) lists cells: {"id", "class" ("cx2": one of the CX2 maps of `value_maps.cx2`, "map" easy, medium or hard (with "family" "diagonal": the picked diagonal maps of `value_maps.diagonal`), with a "travel_time" and no Gini or interaction (they are measured); additive, multiplicative, nonseparable, or "round" / "stretched": a Gaussian centred exactly at "at" ([shape, colour]), round or stretched by "aspect" (shape width over colour width, axes on the features), its size solved for the Gini), "gini", "travel_time"} and optionally "interaction".
`realize` turns each cell into a session with `factors.realize` and writes `scripts/design/realized/<code>.json`, which the design module of that experiment reads (`design/tabled.py`), so that
`build_experiment.py <code>` is fast and deterministic: realising a cell takes minutes (simulation), building a session does not.

A table may give a "duration" in seconds (default 120): the sessions are realised at that length. A cell may give its own "duration", which replaces the table's for that cell.

A cell is realised with up to `draws` nuisance draws (which corner an additive map sits in, the start of the search that places the other maps' bumps), the first that holds the cap on the
best bush (`factors.MAX_PEAK`), and a cell for which none does is recorded as inaccessible with the reasons. The session's world is the cell's `world_seed` if it gives one, else `FIRST_WORLD_SEED + 100 * id` (no search among worlds since 2026-11-18: with the pool placed at random the learner's points vary 9 to 11 percent of the anchor across worlds; a placement that needs a redraw or a search will bring its own). The best bush
sets the session's `rewardFeedbackMax`. A rerun skips the cells already done.
"""

import argparse
import json
import math
import multiprocessing as mp
import time
from pathlib import Path

import numpy as np

import factors
import value_maps
import world

ROOT = Path(__file__).resolve().parent.parent
TABLES = ROOT / "scripts" / "design" / "tables"
REALIZED = ROOT / "scripts" / "design" / "realized"
CALIBRATOR = 3                   # the version of the recipe (the peak, the cap, the classes): raise it when a change would realise a cell differently (2: the gain is no longer solved for an anchor, the peak is `factors.PEAK` at gain 1; 3: cells are realised in the build's tile fields, 7 bushes per patch, cluster radius 12, spacing 8; 2026-12-04)
FIRST_WORLD_SEED = 9001
DRAWS = 6


def corner_of(cell_id, draw):
    """The corner an additive map sits in for a cell and a draw (which feature pays more when higher: a nuisance)."""
    rng = np.random.default_rng([int(cell_id), int(draw), 77])
    return tuple(float(c) for c in rng.integers(0, 2, 2))


def aspect_of(cell_id, draw):
    """The stretch of an additive map for a cell and a draw (round, 2:1 or 3:1, along shape or along colour: a nuisance), as `value_maps.corner_aspect`."""
    rng = np.random.default_rng([int(cell_id), int(draw), 78])
    return value_maps.corner_aspect(rng.choice(value_maps.CORNER_STRETCHES), bool(rng.integers(2)))


def tile_overrides():
    """The tile fields every built session shares (`design/FOR.py` TILE_FIELDS: bushes per patch, cluster radius and spacing) as `load_session` overrides, so that a cell is realised, its tile radius calibrated and its worlds
    measured in the layout the sessions are built with, not in that of the template asset (FOR_S1). TUT S1 sets its own in `design/TUT.py` and takes only the realised map."""
    from design import FOR
    import re
    keys = ("tileBushes", "tileClusterRadius", "tileClusterSpacing", "tileArrangement")
    return {re.sub(r"([A-Z])", lambda m: "_" + m.group(1).lower(), k): FOR.TILE_FIELDS[k] for k in keys}


def realize_cell(cell, session="FOR_S1", draws=DRAWS, duration=120.0, **overrides):
    """The realised session of one cell (at `duration` seconds), or an `inaccessible` record naming why each draw failed. A cell may fix the nuisance of an additive map: `corner` ([shape, colour], each 0 or 1) and `aspect` (shape width over colour width), else they are drawn, and limit the centre of any other map to `center` ([lowest, highest] of both coordinates, or [[shape lowest, highest], [colour lowest, highest]], default [0, 1]) and a non-separable map's tilt to `angle` ([lowest, highest] degrees, default [15, 75]); `world_candidates` sets how many worlds are searched."""
    overrides = {**tile_overrides(), **overrides, "session_duration": float(duration)}
    name, cid = cell["class"], int(cell["id"])
    if name == "cx2":
        return _realize_cx2(cell, session, duration, overrides)
    gini = float(cell["gini"])
    interaction = cell["interaction"] if "interaction" in cell else value_maps.default_interaction(name, gini)
    failed = []
    for draw in range(draws):
        try:
            r = factors.realize(session, gini, interaction, value_maps.CLASS_KLASS[name], float(cell["travel_time"]), corner=tuple(float(x) for x in cell["corner"]) if "corner" in cell else corner_of(cid, draw), aspect=float(cell["aspect"]) if "aspect" in cell else aspect_of(cid, draw), seed=draw, **{k: cell[k] for k in ("center", "at", "angle") if k in cell}, **overrides)
        except ValueError as e:
            failed.append({"draw": draw, "error": str(e)[:220]})
            continue
        valuemap, settings = r["map"], r["settings"]
        peak = valuemap.descriptors()["max"]
        world_seed = int(cell.get("world_seed", FIRST_WORLD_SEED + 100 * cid))
        return {"id": cid, "status": "ok", "knobs": {k: cell[k] for k in cell if k != "id"}, "interaction": interaction, "draw": draw, "failed_draws": failed, "map": valuemap.to_dict(), "settings": settings,
                "peak": peak, "feedback_max": min(factors.FRUIT_CAP, math.ceil(peak)), "duration": float(duration), "world_seed": world_seed, "achieved": r["achieved"], "within_tolerance": r["within_tolerance"],
                "calibrator": CALIBRATOR}
    return {"id": cid, "status": "inaccessible", "knobs": {k: cell[k] for k in cell if k != "id"}, "failed_draws": failed, "duration": float(duration), "calibrator": CALIBRATOR}


def _realize_cx2(cell, session, duration, overrides):
    """A cell of class "cx2" (`value_maps.cx2`: "map" is easy, medium or hard; no nuisance to draw and no Gini or interaction asked: they are measured and recorded in the knobs as `gini` and `interaction`).
    The best bush is worth `factors.PEAK`, the reward noise the session's own."""
    cid = int(cell["id"])
    std = float(world.load_session(session, **overrides).reward_std)
    try:
        r = factors.realize(session, None, None, None, float(cell["travel_time"]), valuemap=(value_maps.diagonal("diag_" + cell["map"], peak=factors.PEAK, std=std) if cell.get("family") == "diagonal" else value_maps.cx2(cell["map"], peak=factors.PEAK, std=std)), **overrides)
    except ValueError as e:
        return {"id": cid, "status": "inaccessible", "knobs": {k: cell[k] for k in cell if k != "id"}, "failed_draws": [{"draw": 0, "error": str(e)[:220]}], "duration": float(duration), "calibrator": CALIBRATOR}
    valuemap, settings = r["map"], r["settings"]
    d = valuemap.descriptors()
    peak = d["max"]
    world_seed = int(cell.get("world_seed", FIRST_WORLD_SEED + 100 * cid))
    return {"id": cid, "status": "ok", "knobs": {**{k: cell[k] for k in cell if k != "id"}, "gini": round(d["gini"], 4), "interaction": round(d["interaction"], 4)}, "interaction": d["interaction"], "draw": 0, "failed_draws": [],
            "map": valuemap.to_dict(), "settings": settings, "peak": peak, "feedback_max": min(factors.FRUIT_CAP, math.ceil(peak)), "duration": float(duration), "world_seed": world_seed,
            "achieved": r["achieved"], "within_tolerance": r["within_tolerance"], "calibrator": CALIBRATOR}


def _work(args):
    cell, session, duration = args
    t = time.time()
    record = realize_cell(cell, session, duration=duration)
    record["seconds"] = round(time.time() - t)
    return record


def realize_table(table_path, workers=6):
    table = json.loads(Path(table_path).read_text())
    code, session, duration = table["code"], table.get("session", "FOR_S1"), float(table.get("duration", 120.0))
    out = REALIZED / f"{code}.json"
    data = json.loads(out.read_text()) if out.exists() else {"code": code, "session": session, "duration": duration, "cells": []}
    done = {c["id"] for c in data["cells"]}
    todo = [c for c in table["cells"] if c["id"] not in done]
    todo += [c for c in table["cells"] if "gain_of" in c and c["id"] in done and int(c["gain_of"]) in {t["id"] for t in todo}]       # a re-realised cell moves the gain of those that copy it
    data["cells"] = [r for r in data["cells"] if r["id"] not in {t["id"] for t in todo}]
    print(f"{len(todo)} of {len(table['cells'])} cells to realise for {code}, {workers} at a time", flush=True)
    REALIZED.mkdir(exist_ok=True)
    # A cell with `gain_of` (another cell's id) takes that cell's realised gain, so the reward scale is fixed while the layout varies: those cells wait for it.
    waves = [[c for c in todo if "gain_of" not in c], [c for c in todo if "gain_of" in c]]
    with mp.Pool(workers) as pool:
        for wave in waves:
            for c in wave:
                if "gain_of" in c:
                    ref = next((r for r in data["cells"] if r["id"] == int(c["gain_of"])), None)
                    if ref is None:
                        raise ValueError(f"cell {c['id']} takes the gain of cell {c['gain_of']}, which is not a realised cell without a gain_of of its own")
                    if ref["status"] != "ok":
                        raise ValueError(f"cell {c['id']} takes the gain of cell {c['gain_of']}, which is inaccessible")
                    c["gain"] = ref["map"]["equaliser"]["value"]
            for record in pool.imap_unordered(_work, [(c, session, float(c.get("duration", duration))) for c in wave]):
                data["cells"].append(record)
                data["cells"].sort(key=lambda c: c["id"])
                out.write_text(json.dumps(data, indent=1))
                print(f"cell {record['id']}: {record['status']}" + (f", draw {record['draw']}, gain {record['map']['equaliser']['value']:.2f}, peak {record['peak']:.1f}, world seed {record['world_seed']}"
                      if record["status"] == "ok" else "; " + "; ".join(f["error"][:80] for f in record["failed_draws"][:2])) + f" ({record['seconds']} s)", flush=True)
    return out


def show(code):
    data = json.loads((REALIZED / f"{code}.json").read_text())
    for c in data["cells"]:
        k = c["knobs"]
        if c["status"] == "ok":
            a = c["achieved"]["points"]
            print(f"{c['id']:3d} {k['class']:15s} gini {k['gini']:.2f} travel {k['travel_time']:4.1f}: draw {c['draw']}, peak {c['peak']:.1f} (feedback maximum {c['feedback_max']}), "
                  f"learner {a['learner'][0]:.0f} and oracle {a['oracle'][0]:.0f} on the check worlds, world {c['world_seed']}")
            leaving = c["achieved"].get("leaving")
            if leaving:
                for family, label in (("top_k", "top-k"), ("thr_q", "thr-q")):
                    if leaving[family]:
                        print(f"      leaving, {label} ({leaving['n_worlds']} worlds): {leaving[family]['text']}")
        else:
            print(f"{c['id']:3d} {k['class']:15s} gini {k['gini']:.2f}: INACCESSIBLE after {len(c['failed_draws'])} draws")


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("command", choices=["realize", "show"])
    ap.add_argument("target")
    ap.add_argument("--workers", type=int, default=6)
    args = ap.parse_args()
    if args.command == "realize":
        print("wrote", realize_table(args.target, args.workers))
    else:
        show(args.target)


if __name__ == "__main__":
    main()
