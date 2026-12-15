"""TUT, the tutorial: its own experiment of one practice session that must be finished before FOR unlocks (FOR.REQUIRES). The world is the tiles world of FOR in its own seed, played for practice
(`isPractice`: not paid, not counted in the menu's total; `clockHeldAtStart`: no time limit until a hint starts the clock, 2026-12-04), with popup hints fired by what the participant does (`SessionConfig.hintsFile`, `UI/TutorialHints.cs`). Shape and colour both pay (the additive rung): a round Gaussian in a corner, at FOR's baseline knobs (`design/tables/TUT.json`, realised by `cells.py realize design/tables/TUT.json`),
but in the corner where shape pays more when LOWER, so the practice does not teach FOR's both-increasing rule.
The instruction page and the hints are `instructions_S1.txt` and `hints_S1.txt`, written here; edit the text in this file and rebuild (`build_experiment.py TUT`).
"""

from pathlib import Path

import value_maps
from design.common import BONUS_PER_100_POINTS, score_bar_fields
from design import Instance
from design.FOR import REWARD_STD as FOR_REWARD_STD, ALLOW_PAUSE, DENSE_SELECTION_FIELDS, SELECTION_TEXT, CROSSHAIR_RADIUS, CROSSHAIR_RING_DEG, FEEDBACK_FIELDS, SELECTION_FIELDS, CONTROLS_FIELDS, _fields

CODE = "TUT"
TITLE = "Tutorial"
REQUIRES = ()
COUNTS_TOWARD_TOTAL = False
TEMPLATE_SESSION = "FOR_S1"             # copied only when the session has no asset yet (the lighting, camera and so on come from it)

TIMED_SECONDS = 90                             # the length of the timed lesson at the end of the tutorial (a config value; the popup says it: `{seconds}`): the clock is held and hidden until the `!start_clock` hint is dismissed (`clockHeldAtStart`), then runs this long and ends the session
SECONDS = TIMED_SECONDS
TILE_CLUSTER_RADIUS, TILE_CLUSTER_SPACING = 14.0, 7.0        # a tight cluster: fifteen bushes within 14 units of the patch's middle, on a hexagonal lattice of spacing 7, turned at random per patch (PI, 2026-12-08; five bushes within 10, 8 apart before)
TRAVEL_SECONDS = 4.0                           # the walk between neighbouring clusters, in both parts (FOR 5 s; the table's cells say 4.0 too since 2026-12-08): the tile radius follows from it and the cluster radius (`factors.travel_time_settings`)
TILE_BUSHES = 15                               # bushes per patch in the tutorial's part 2 (PI, 2026-12-08; the pilots' 7 to 9): fifteen within a tight cluster
PART1_BUSHES, PART1_CLUSTER_RADIUS, PART1_CLUSTER_SPACING = 5, 10.0, 7.0          # part 1 keeps 5 bushes per patch (PI, 2026-12-08): the participant must harvest two patches empty, which with 15 would take too long; the same hexagonal lattice, in a cluster of radius 10
SUN_START_ELEVATION = 62.0                     # the sun starts at solar noon (90 - |latitude - declination| = 62 at the defaults), so the untimed start, where the sun is held, is bright; the timed part then runs noon to dusk
TUT_SCHEDULE = {"selectionTimes.Array.size": 0, "selectionLeavings.Array.size": 2, "selectionLeavings.Array.data[0]": 1, "selectionLeavings.Array.data[1]": 2, "selectionPoolSets": 3, "selectionUntimedBreaks": 2, "selectionFinal": True, "selectionScoreFinalOnly": True}      # the pilots' dense selection (design/FOR.py) played once, at the first patch leaving (PI, 2026-12-04; it was at 30 s and 90 s of the session clock, which is held at the start of the tutorial now)
CONTROLS_REMINDER = "Mouse / Arrows: look. + / -: look sensitivity. W / S: walk. Space: hold to harvest" + (". Escape: pause" if ALLOW_PAUSE else "")      # the bar at the bottom of the screen for the whole tutorial ("Key: action" pairs, `InstructionsPanel.FormatControls`)
CONTROLS_REMINDER_SELECTION = "Mouse / Arrows: move cursor. Space / Click: select or unselect. Enter: confirm"      # the bottom bar during a selection (`controlsReminderSelection`)
LABEL = "Tutorial"                      # the small blue line over every instruction screen and popup, and on the end screen

INSTRUCTIONS = """Welcome

Welcome to the Orchard! This world is filled with fruit bushes.

Your **goal** is to gather **points** by harvesting fruit.
In the main study, the more points you gather, the more ==money== you earn.

Using the **controls** (below), walk up to a bush and harvest it.

Press [Enter] to continue
"""

INSTRUCTIONS_PART_TWO = """Part 2

This is a new world with a **new rule** for points and bushes
In this practice session, you have 3 minutes to collect points by foraging and taking tests

Press [Enter] to begin
"""          # (a first text: the PI will say what Part 2 should explain)

# The hints: none yet. The file keeps the format and the list of triggers as comments; add blocks here (or in the design) when they are chosen.
HINTS = """# Tutorial hints. A block is a trigger line, then the popup: title, text, and a "Press [Enter] to ..." prompt. Each block is shown once.
#
#     @bout 1
#     Your first harvest
#     You earned {points} points.
#
#     Press [Enter] to continue
#
# Triggers (Assets/Scripts/UI/TutorialHints.cs; an unknown one is an error): bout n (a harvest that took fruit ends), patch_switch n (the nth qualifying patch leaving, as the selections count them),
# selection_start n, selection_end n, time_elapsed s (the first moment s foraging seconds have passed), time_left s (the first moment s foraging seconds or fewer are left; the clock pulses yellow while the hint is up). A waiting foraging hint holds back a selection hint behind it; after a resume, counts carry on from the highest hint of a trigger already shown.
# {points} is what the harvest that fired it earned.
# A line `!objective text` adds an entry to the Objectives column when the popup is dismissed (checking off the open ones when it is shown); `!complete` only checks them off, `!reword_objective text` rewords the open one, `!flash_score` pulses the score pill, `!unless id` drops the popup if that one was shown. Triggers added: `ready`, `partial`, `bush_done` (see TutorialHints.cs). The trigger `start` fires when the session's instruction page is dismissed.
# `partial_timed` is `partial` once the clock runs (a count of its own). `!reset_score` sets the score to 0 when the popup is dismissed, `!pulse_clock` keeps the clock pulsing yellow to the end, `{seconds}` is the session's length.
# A line `!start_clock` in a block (with `clockHeldAtStart`): the popup shows the clock, still held, and dismissing it starts the clock (`clock_start`). Until then there is no time limit and the clock is hidden.

@start
!objective Harvest a bush

@ready
Harvesting
!delay 0.5

When you are close to a bush and looking at it, your cursor will look like [Ring]

You are now ready to harvest. **Hold** [Space] to continuously pick fruit.

Press [Enter] to continue

@partial
Partial harvesting
!reword_objective Harvest a bush => Fully harvest a bush

You released [Space] before you picked all the fruit from this bush.

This is often a good strategy for **sampling** a bush.

For now, please finish harvesting the bush.

Press [Enter] to continue

@partial_timed
Partial harvesting

You released [Space] before you picked all the fruit from this bush.

This is often a good strategy for **sampling** a bush.

Press [Enter] to continue

@bush_done
Points
!objective Harvest all nearby bushes
!flash_score

The fruit from this bush were worth =={points} points==.

These points are added to your total **score**.

Try harvesting another bush.

Press [Enter] to continue

@bush_done 2
Color & shape

The fruit from this bush were worth =={points} points==.

The **color** and **shape** of each bush is different.

A hidden **rule** determines how points depend on color and shape.

To make more ==money==, you must **discover** this rule.

Harvest the remaining nearby bushes.

Press [Enter] to continue

@wall_touch
Keep harvesting

Please fully harvest all the **nearby bushes** before moving on.

Press [Enter] to continue

@patch_done
Learning
!delay 0.5
!objective Walk to a new set of bushes

Look back at the bushes you harvested.

**Think** about which bushes earned the most points.

The point rule is the **same** for all bushes in a world.

Now walk to a new set of bushes.

Press [Enter] to continue

@patch_done 2
!objective Walk to a new set of bushes

@selection_start 1
Selection
!objective Select the {picks} most valuable bushes

We will sometimes **test** what you've learned.

For this test, **select** the {picks} most valuable bushes.

Press [Enter] to continue

@selection_end 1
Test performance
!objective Harvest a new set of bushes

Each test earns up to =={test_points} points==.

Scores stay **hidden** until later.

Press [Enter] to continue

@selection_start 2
Selection
!objective Rank the bushes from best to worst

We will sometimes **test** what you've learned.

For this test, **rank** the bushes from best (1) to worst (4).

Press [Enter] to continue

@selection_start 3
!objective Select the {picks} most valuable bushes

@selection_end 3
!complete

@selection_end 2
Time and Selectivity
!start_clock
!reset_score
!pulse_clock
!objective Earn as many points as you can by harvesting high-value bushes

In the main study, you have **limited time** to forage.

To earn money, you must be **selective** in which bushes you harvest.

You do **not** have to fully harvest all bushes.

In the next {seconds} seconds, collect as many points as you can by harvesting high-value bushes.

Press [Enter] to start the clock

"""

# Hints taken out of the tutorial while it is redesigned (PI, 2026-12-04; the `bout 4` Time popup, which starts the clock, until the PI reintroduces it: without it the tutorial stays untimed): the old text and triggers, kept so the wording is not lost. Not written to the hints file; paste a block back into HINTS to restore it.
PARKED_HINTS = """
@bout 4
Time
!start_clock

Until now there was no time limit
From here the clock **counts down**: you have a limited **time** in each session
Learn and harvest **efficiently** to earn more **points**

Press [Enter] to start the clock

@time_elapsed 20
Looking around

You can control the **sensitivity** of the mouse with [+/-]
The arrow keys always look at a fixed rate

Press [Enter] to continue

@bout 2
Features

Harvesting this bush earned {points} points
A bush's **shape** and/or **color** determine how many points you get
Try harvesting a few more bushes, then move to a new area

Press [Enter] to continue

@selection_start 1
Selection

**Select** the {picks} most valuable bushes
Move the cursor with the [Mouse] or [Arrows]
Press [Space] or [Click] on a bush to select or unselect it
Press [Enter] to confirm your choices

Press [Enter] to continue

@selection_end 1
Selection

You earn up to **{test_points} points** for selecting better bushes
These **hidden** points are added at the end of the session

Press [Enter] to continue
"""

PAUSE_HINT = """
@time_left 30
Pausing

You can **pause** the game at any time
The timer stops while you are paused

Press [Escape] to pause
"""


TUT_PAIRS = {"selectionBreakSets": "1,16,17", "selectionPoolSets": 34}      # break 1 a grid, break 2 the 16 pairs, break 3 both (PI, 2026-12-11)


def score_bar(kind):
    """The end screen's score bar of S1 (the timed phase): the benchmark triple of the session's world (`design/common.score_bar_fields`)."""
    return score_bar_fields(f"{CODE}_{kind}1")


def instances():
    """The session is the realised cell of `design/tables/TUT.json`: the map, tile layout, world seed and feedback maximum come from it, the texts and hints from this file. Two assets: `TUT_S1` (the cell as realised) and
    `TUT_M1` (its transposed copy, the other counterbalance group's: `counterbalance.py`)."""
    from design import tabled
    import factors
    import world
    c = next(c for c in tabled.realized(CODE)["cells"] if c["id"] == 1 and c["status"] == "ok")          # cell 1 is S1 (cell 2 is Part 2: `part_two`)
    m, s = c["map"], c["settings"]
    tile_radius = factors.travel_time_settings(world.load_session(TEMPLATE_SESSION, tile_cluster_radius=PART1_CLUSTER_RADIUS), TRAVEL_SECONDS)["tile_radius"]      # not the realised cell's (5 s, radius 15)
    base = value_maps.ValueMap(tuple(value_maps.Bump(**b) for b in m["bumps"]), {**m["noise"], "sd": FOR_REWARD_STD}, m["equaliser"])          # the noise of the build (FOR.REWARD_STD), not the one the cell was realised at
    out = []
    for kind, valuemap in (("S", base), ("M", base.transposed())):
        fields = _fields({"tileRadius": tile_radius, "tileBushes": PART1_BUSHES, "tileClusterRadius": PART1_CLUSTER_RADIUS, "tileClusterSpacing": PART1_CLUSTER_SPACING, "tileArrangement": "hex"}, c["world_seed"], valuemap)
        out.append(Instance(f"{CODE}_{kind}1", fields,
                     {"keyLookYawSpeed": CONTROLS_FIELDS["keyLookYawSpeed"], "keyLookPitchSpeed": CONTROLS_FIELDS["keyLookPitchSpeed"], "selectionCursorKeySpeed": CONTROLS_FIELDS["selectionCursorKeySpeed"], "sessionDuration": SECONDS, "instructionsFile": f"Experiments/{CODE}/instructions_S1.txt", "hintsFile": f"Experiments/{CODE}/hints_S1.txt", "sessionLabel": LABEL, "controlsReminder": CONTROLS_REMINDER, "controlsReminderSelection": CONTROLS_REMINDER_SELECTION,
                      "scoreCaptionForaging": "Points earned from harvesting bushes", "scoreCaptionSelection": "Points earned from tests",
                      "scoreNote": "", "scoreMoneyPer100Points": BONUS_PER_100_POINTS, **score_bar(kind),
                      "isPractice": True, "clockHeldAtStart": True, "patchWalls": 2, "memoryAid": True, "memoryAidFruitAlpha": 0.95, "memoryAidFruitGray": 0.0, "memoryAidCanopyAlpha": 0.95, "memoryAidCanopyGray": 0.0, "memoryAidLabelFullSizeDistance": 15.0, "sunStartElevation": SUN_START_ELEVATION, "crosshairRadius": CROSSHAIR_RADIUS, "crosshairRingSizeDeg": CROSSHAIR_RING_DEG, **FEEDBACK_FIELDS, "rewardFeedbackMax": float(c["feedback_max"]), **SELECTION_FIELDS, **{k: v for k, v in DENSE_SELECTION_FIELDS.items() if not k.startswith("selectionTimes")}, **TUT_SCHEDULE, **tabled.CHOICE_FIELDS, **TUT_PAIRS, "selectionText": ""},
                     {"experiment": CODE, "index": 1, "cell": "tutorial", "tutorial": True, "knobs": c["knobs"], "world_seed": c["world_seed"], "calibrator": c["calibrator"], "transposed": kind == "M", **valuemap.describe()}))
    out.extend(part_two())
    return out


def part_two():
    """Part 2 of the tutorial (PI, 2026-12-04): a session like the pilots', with a new hidden rule (cell 2 of the table: the shape of S1's map in the opposite corner, with the opposite feature stretched, in its own world),
    3 minutes, the clock on from the start, selections on the pilots' schedule, no walls, no memory aid, no objectives, the main sessions' controls pill. Practice (unpaid). The hints and nudges for it are still to come."""
    from design import tabled
    out = []
    cell = next(c for c in tabled.realized(CODE)["cells"] if c["id"] == 2 and c["status"] == "ok")
    import factors
    import world
    tile_radius = factors.travel_time_settings(world.load_session(TEMPLATE_SESSION, tile_cluster_radius=TILE_CLUSTER_RADIUS), TRAVEL_SECONDS)["tile_radius"]           # part 2's patches (part 1's are `PART1_*`)
    for inst in tabled.instances_of(CODE, data={"cells": [cell]}, mirrors=True):
        kind = inst.name.split("_")[1][0]
        breaks = int(inst.session_fields["selectionPoolSets"])                                        # one test per planned selection: each is a grid and 16 pairs (PI, 2026-12-11)
        pair_tests = {**tabled.CHOICE_FIELDS, "selectionSets": 17, "selectionPoolSets": 17 * breaks, "selectionBreakSets": ",".join(["17"] * breaks)}
        fields = {**inst.session_fields, **pair_tests, "instructionsFile": f"Experiments/{CODE}/instructions_S2.txt", "isPractice": True, "sessionLabel": LABEL,
                  "scoreCaptionForaging": "Points earned from harvesting bushes", "scoreCaptionSelection": "Points earned from tests", "scoreNote": "**Payment** is based on total points earned", **score_bar_fields(f"{CODE}_{kind}2")}
        patches = {"tileRadius": tile_radius, "tileBushes": TILE_BUSHES, "tileClusterRadius": TILE_CLUSTER_RADIUS, "tileClusterSpacing": TILE_CLUSTER_SPACING, "tileArrangement": "hex"}
        out.append(Instance(f"{CODE}_{kind}2", {**inst.fields, **patches}, fields, {**inst.design, "experiment": CODE, "index": 2, "cell": "tutorial part 2", "tutorial": True}))
    return out


def groups():
    """Each group's two sessions: S1's map or its copy as `counterbalance.names` picks for the group, then S2's map or its copy such that the dominant feature is the OTHER one than in that group's S1 (the alternation inside the
    tutorial). S2 is not in `counterbalance.SEQUENCE` (adding it would shift the alternation of every pilot by one), so the first pilot session can repeat the dominant feature of the tutorial's second."""
    import counterbalance
    base, second = instances()[0], next(i for i in instances() if i.name == f"{CODE}_S2")
    dom1 = counterbalance.dominant(base.design["value_map"]["bumps"])
    dom2 = counterbalance.dominant(second.design["value_map"]["bumps"])
    if dom1 is None or dom2 is None:
        raise NotImplementedError("the tutorial's two maps must each have a dominant feature (the counterbalance of S2 uses it)")
    out = {}
    for g in counterbalance.GROUPS:
        first = counterbalance.names(CODE, 1, g, dom1)
        wanted = "colour" if counterbalance.target(g, 0) == "shape" else "shape"           # the other feature than the one this group's S1 has
        out[g] = [first, f"{CODE}_{'S' if dom2 == wanted else 'M'}2"]
    return out


def texts():
    hints = HINTS + (PAUSE_HINT if ALLOW_PAUSE else "")
    return {"instructions_S1.txt": INSTRUCTIONS, "hints_S1.txt": hints, "instructions_S2.txt": INSTRUCTIONS_PART_TWO}
