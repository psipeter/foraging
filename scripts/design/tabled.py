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
from design.common import BONUS_PER_100_POINTS, score_bar_fields

SCHEDULES = {"PCX": (30.0, 90.0, 150.0, 210.0, 270.0), "CX2": (30.0, 90.0, 150.0, 210.0, 270.0)}          # an experiment's own selection times in session seconds (default `FOR.SELECTION_TIMES`): PCX five tests at 30 s and every 60 s from then, the last 30 s before the end (PI, 2026-12-08)
CHOICE_FIELDS = {"selectionGridPlan": "items", "selectionPicks": 8, "selectionChoiceSeconds": 7.0, "selectionChoicePoints": 10.0, "selectionTopKPoints": 150.0, "selectionChoiceMax": 150.0,
                 "selectionChoiceDistance": 11.0, "selectionChoiceSpacing": 9.0, "selectionChoiceCameraHeight": 5.1, "selectionChoiceCameraPitch": 6.0, "selectionChoiceCameraFov": 75.0,
                 "selectionChoiceGapSeconds": 0.3, "selectionChoiceHoldSeconds": 0.35, "controlsReminderChoice": "Mouse / Arrows: move cursor. Space / Click: choose", "selectionChoiceText": "Which bush is worth more?"}          # the pair picker's fields, shared by CX2 and the tutorial (PI, 2026-12-11: the top-k test picks the best 8, pays up to 150, 10 points a pair, a break pays at most 300)
RANK_FIELDS = {"selectionRankSeconds": 25.0, "selectionRankPoints": 4.0, "selectionRankSpacing": 6.5, "selectionRankDistance": 12.0, "selectionRankMarker": "number",
               "selectionRankText": "Rank these four bushes from best (1) to worst (4)"}          # the rank block (docs/RANK_PROBES_PLAN.md; seconds and points are placeholders until the pilots and the pay structure)
FIELDS_BY_CODE = {"CX2": {"selectionSets": 7, "selectionPicks": 8, "selectionPoolSets": 35, **CHOICE_FIELDS, **RANK_FIELDS}}          # an experiment's own fields, merged last: CX2's battery (a 9 x 9 grid, best 8, then six sets of four bushes to rank on the diagonal maps; docs/RANK_PROBES_PLAN.md)
SELECTION_LAST_SECONDS = 10.0          # SessionConfig.selectionLastSeconds: no scheduled selection starts in the last seconds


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
        base = value_maps.ValueMap(tuple(value_maps.Bump(**b) for b in m["bumps"]), {**m["noise"], "sd": FOR.REWARD_STD}, m["equaliser"])          # the noise of the build (FOR.REWARD_STD), not the one the cell was realised at
        duration = float(c.get("duration", FOR.SECONDS))
        planned = SCHEDULES.get(code, FOR.SELECTION_TIMES)
        times = [t for t in planned if t <= duration - SELECTION_LAST_SECONDS]
        schedule = {"selectionTimes.Array.size": len(times), **{f"selectionTimes.Array.data[{i}]": t for i, t in enumerate(times)}, "selectionFinal": len(times) < len(planned), "selectionPoolSets": len(planned)}          # the last selection is the final one, at the clock's 0, when no time is left for it
        for kind, valuemap in (("S", base), ("M", base.mirror())) if mirrors else (("S", base),):
            fields = FOR._fields({"tileRadius": s["tile_radius"]}, c["world_seed"], valuemap)
            session_fields = {"sessionDuration": float(c.get("duration", FOR.SECONDS)), "instructionsFile": f"Experiments/{code}/instructions_S{n}.txt", "isPractice": False, "crosshairRadius": FOR.CROSSHAIR_RADIUS,
                              "crosshairRingSizeDeg": FOR.CROSSHAIR_RING_DEG, **FOR.FEEDBACK_FIELDS, "rewardFeedbackMax": float(c["feedback_max"]), **FOR.SELECTION_FIELDS, **{k: v for k, v in FOR.DENSE_SELECTION_FIELDS.items() if not k.startswith("selectionTimes")}, **schedule, **FIELDS_BY_CODE.get(code, {}), **FOR.CONTROLS_FIELDS, "scoreMoneyPer100Points": BONUS_PER_100_POINTS, **score_bar_fields(f"{code}_{kind}{n}")}
            design = {"experiment": code, "index": n, "cell": c["id"], "knobs": c["knobs"], "nuisance_draw": c["draw"], "world_seed": c["world_seed"], "calibrator": c["calibrator"], "transposed": kind == "M",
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
