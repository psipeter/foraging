"""Instances for a design module whose sessions come from a table of knob settings (`cells.py`): one session of the foraging task per realised cell, in the table's order.

The session's reward is the realised value map (its gain included), its layout the realised tile radius, its world the world seed `cells.py` chose, its feedback maximum the best bush's
value rounded up; everything else is FOR's (`design/FOR.py`). The logged design (`designJson`) carries the knobs asked, the nuisance draw, the map and its descriptors, the anchor and what the
session earned for it, and the version of the recipe. A cell that was inaccessible has no session."""

import json

import cells
import factors
import value_maps
from design import Instance
from design import FOR


def realized(code):
    path = cells.REALIZED / f"{code}.json"
    return json.loads(path.read_text()) if path.exists() else {"cells": []}


def instances_of(code, data=None, mirrors=None):
    """The experiment's session instances: the base session of each realised cell (`<code>_S<n>`) and, with `mirrors`, its transposed copy (`<code>_M<n>`, same world seed, gain and layout, shape and colour swapped:
    `counterbalance.py`). The groups' play orders are `groups_of`."""
    import counterbalance
    if mirrors is None:
        mirrors = any(c == code for c, _ in counterbalance.SEQUENCE)
    out = []
    for c in (realized(code) if data is None else data)["cells"]:
        if c["status"] != "ok":
            continue
        n = len([i for i in out if i.name.split("_")[1].startswith("S")]) + 1
        m, s = c["map"], c["settings"]
        base = value_maps.ValueMap(tuple(value_maps.Bump(**b) for b in m["bumps"]), m["noise"], m["equaliser"])
        for kind, valuemap in (("S", base), ("M", base.transposed())) if mirrors else (("S", base),):
            fields = FOR._fields({"tileRadius": s["tile_radius"]}, c["world_seed"], valuemap)
            session_fields = {"sessionDuration": float(c.get("duration", FOR.SECONDS)), "instructionsFile": f"Experiments/{code}/instructions_S{n}.txt", "isPractice": False, "crosshairRadius": FOR.CROSSHAIR_RADIUS,
                              "crosshairRingSizeDeg": FOR.CROSSHAIR_RING_DEG, **FOR.FEEDBACK_FIELDS, "rewardFeedbackMax": float(c["feedback_max"]), **FOR.SELECTION_FIELDS, **FOR.DENSE_SELECTION_FIELDS}
            design = {"experiment": code, "index": n, "cell": c["id"], "knobs": c["knobs"], "nuisance_draw": c["draw"], "world_seed": c["world_seed"], "calibrator": c["calibrator"], "transposed": kind == "M",
                      "anchor": {"agent": factors.ANCHOR_AGENT, "rate": factors.ANCHOR_RATE, "points": c.get("anchor_points", factors.anchor_points(120.0)), "duration": c.get("duration", FOR.SECONDS), "check_points": {a: round(v[0]) for a, v in c["achieved"]["points"].items()}},
                      **valuemap.describe()}
            out.append(Instance(f"{code}_{kind}{n}", fields, session_fields, design))
    return out


def groups_of(code, data=None):
    """{"A": [session names], "B": [...]} in play order: each group's session at every slot of the experiment (`counterbalance.names`); {} for an experiment outside the counterbalanced progression."""
    import counterbalance
    base = [i for i in instances_of(code, data, mirrors=True) if i.name.split("_")[1].startswith("S")]
    if not any(c == code for c, _ in counterbalance.SEQUENCE):
        return {}
    out = {g: [] for g in counterbalance.GROUPS}
    for i in base:
        n = i.design["index"]
        dom = counterbalance.dominant(i.design["value_map"]["bumps"])
        for g in out:
            out[g].append(counterbalance.names(code, n, g, dom))
    return out
