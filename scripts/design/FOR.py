"""FOR, foraging in tiles (2026-11-12): the experiment that varies the reward function and the spatial arrangement together, in a world of hexagonal tiles with a cluster of bushes
in the middle of each (`tiles.py`). One instance at a time (the combination of a between-tile mode and a within-tile mode being tried), with selection breaks in the session (`SELECTION_FIELDS`;
the selection pools come from `selection.py`). The reward is a value map (`value_maps.py`): the additive rung, a wide Gaussian in the corner where both features pay more when higher, both alike. An empty mode ("" and "") means the features ignore the tiles (`none` between, `pool` within).
"""

import value_maps
from design import Instance
from design.common import instruction_page

CODE = "FOR"
TITLE = "Foraging task"
REQUIRES = ("TUT",)                 # the tutorial experiment (design/TUT.py) must be finished first
TEMPLATE_SESSION = "FOR_S1"         # copied only when an instance has no asset yet (the lighting, camera and so on come from it)

REWARD_STD = 0.5                    # the per-fruit reward noise of every built session (PI, 2026-12-04; it was 0.6): `tabled.instances_of` and `design/TUT.py` set it on the realised maps, whose stored noise is the 0.6 they were calibrated at
REWARD_SCALE = 4.0                  # the best bush pays about this much, as in every built experiment
VALUE_MAP = value_maps.wide_corner((1.0, 1.0), shape_share=0.5, base=0.7, scale=REWARD_SCALE, std=REWARD_STD)       # the additive rung: both features pay more when higher, both alike
SECONDS = 180                    # 180 s (PI, 2026-11-17); the learner earns 1132 points at gain 1 on 40 worlds, the anchor 1125 (6.25 per second)
FIRST_WORLD_SEED = 7001
TILE_FIELDS = {"tilePlacement": "balanced", "tileSumTol": 1.0, "tileRadius": 45.0, "tileRampWidth": 14.0, "tileMoistureLevels": 4, "tileBushes": 15, "tileClusterRadius": 14.0, "tileClusterSpacing": 7.0, "tileArrangement": "hex"}          # 15 bushes on a hexagonal lattice of spacing 7 in a cluster of radius 14, turned at random per patch (PI, 2026-12-08, for the main sessions as for the tutorial's part 2; 7 bushes in radius 12 at spacing 8, random, before)
FEEDBACK_FIELDS = {"rewardFeedbackMax": REWARD_SCALE, "pitchSemitoneRange": 12.0}      # popup size and pick pitch rise with the points up to the session's maximum (here the map's peak); the pitch spans an octave from 440 Hz in every session
CROSSHAIR_RING_DEG = 3.5            # the harvest ring the crosshair becomes on a bush (SessionConfig.crosshairRingSizeDeg)
CROSSHAIR_RADIUS = 7.0              # the hidden hit circle of the crosshair (degrees; SessionConfig.crosshairRadius)
# the older selection design (a set of bushes on an arc after patch leavings, ordered-pair points; `selectionEvery` 1, `selectionBonusPerPair`, ...): kept in SELECTION_FIELDS for the template FOR_S1 only; docs/RETIRE_ARC_DESIGN.md
SELECTION_TEXT = "Select the {picks} most valuable bushes"           # the banner of a selection (a "selection" to participants), pilots and tutorial
SELECTION_FIELDS = {"selectionEvery": 1, "selectionLeavings.Array.size": 0, "selectionMinBushes": 1, "selectionSets": 1, "selectionSeconds": 20.0, "selectionCooldown": 0.0, "selectionPoolSets": 30, "selectionSettleDepth": 0.0, "selectionBonusPerPair": 4.0, "selectionPointsMode": "pair_mean_value", "selectionCrosshairRadius": 1.0, "selectionStageDrop": 3.0, "selectionStageMargin": 4.0, "selectionStageWorldGray": 0.6, "selectionText": SELECTION_TEXT}


# The dense selection of the pilots (2026-11-25, DECISIONS "Dense 5x5 selection grid" and "Build of the dense selection"): a selection at 30, 60, 90, 120 and 150 s of the session clock (soft: it waits for a harvest bout to end, 10 s at most),
# the best 5 of a 5x5 grid of bushes (on a wall in front of the player; the camera does not move) picked in 30 s, scored 0 to 100 (every selection pays, so up to 500 over a session). The grids are planned by `scripts/dense_grid.py` (preset balanced).
SELECTION_TIMES = (45.0, 90.0, 135.0, 180.0)          # four selections, one every 45 s (PI, 2026-12-04); a session of 180 s or less plays the last one as the final selection at its end (design/tabled.py)
SELECTION_PICKS = 10                 # the bushes picked in a selection (PI, 2026-12-08; 5 before): the best 10 of the 81 of a 9 x 9 lattice (`docs/DECISIONS.md`: information against the number of picks)
SELECTION_SECONDS = 45.0             # the seconds a selection allows (30 for five picks of 25): to be tuned from the PI's own playing
DENSE_SELECTION_FIELDS = {"selectionDesign": "dense", "selectionTimes.Array.size": len(SELECTION_TIMES), **{f"selectionTimes.Array.data[{i}]": t for i, t in enumerate(SELECTION_TIMES)},
                        "selectionMaxWait": 10.0, "selectionSeconds": SELECTION_SECONDS, "selectionMissedSeconds": 30.0, "selectionPoolSets": len(SELECTION_TIMES), "selectionPicks": SELECTION_PICKS, "selectionGridPlan": "fine", "selectionGridNodes": 9, "selectionFitStage": True, "selectionGridSpacing": 7.0, "selectionGridDistance": 28.0, "selectionStageTilt": 90.0, "selectionStageDrop": -5.1,
                        "selectionGridPreset": "balanced", "selectionTopKPoints": 200.0, "selectionPaid": "all",
                        "selectionPointsMode": "top_k", "selectionStageMargin": 5.5, "selectionText": SELECTION_TEXT, "selectionStyle": "minigame", "selectionCameraPitch": 40.0, "selectionCameraDistance": 46.0, "selectionCameraShift": 5.0, "selectionMarker": "ring", "selectionPickScale": 1.0, "selectionTileRadius": 40.0}


# The main sessions' controls (PI, 2026-12-04; `SessionConfig.controlsToggle`): a small "[C] controls" pill at the lower left, the key shows the full bar and hides it, and the bar shows by itself for the first
# 15 s of the session and of its first selection. No Escape (no pause is offered). The tutorial has its own always-on bar (design/TUT.py).
CONTROLS_FIELDS = {"controlsReminder": "Mouse / Arrows: look. + / -: look sensitivity. W / S: walk. Space: hold to harvest", "controlsReminderSelection": "Mouse / Arrows: move cursor. Space / Click: select or unselect. Enter: confirm",
                   "controlsToggle": True, "controlsAutoShowSeconds": 15.0,
                   "keyLookYawSpeed": 94.5, "keyLookPitchSpeed": 63.0, "selectionCursorKeySpeed": 490.0}          # the arrow keys 30% slower than the first build (135, 90 degrees per second and 700 pixels per second) (PI, 2026-12-08)

ALLOW_PAUSE = False        # PI, 2026-11-30: no pause is offered (no tutorial pause hint, no Escape in the controls reminder, a tutorial 30 s shorter); `SessionConfig.allowPause`


def _fields(extra, seed, valuemap=VALUE_MAP):
    return {"allowPause": ALLOW_PAUSE, "worldSeed": seed, "layout": "tiles", "assignment": "tiles", "tileArrangement": "random", **{**TILE_FIELDS, **extra}, "terrainMaxElevation": 9.0, "shapeVaries": True, "colorVaries": True, "moistureVaries": True,
            **valuemap.fields()}


def instances():
    """FOR's one session is the realised cell of `design/tables/FOR.json` (`cells.py realize design/tables/FOR.json`): the additive rung, a round Gaussian in the corner where both features pay more when higher, at the baseline knobs (PI, 2026-11-17)."""
    from design import tabled
    return tabled.instances_of(CODE)


def texts():
    return {f"instructions_S{n}.txt": instruction_page() for n in range(1, len(instances()) + 1)}
