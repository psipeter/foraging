# docs/DECISIONS.md — non-diff-shaped project decisions

This file records decisions that git history can't hold: rejected
alternatives, design rationale, and conclusions reached before code existed
to attach a commit to. Bug fixes and diffable changes belong in commit
messages instead (`git log --grep <term>`, `git log --follow <file>`).

Entries are seeded from the project's earlier README/.cursorrules and the
commit history. Where the original *why* was never written down, the entry
says so rather than inventing one — fill those in (**TODO(PI)**) when
remembered. Newest entries at the bottom of each section's group; add new
ones at the end.

**After the cleanup of 2026-11-14 the game has one experiment, FOR, and no Interlude.** Entries below that describe the Interlude, the practice session and S1-S7
ladder, the experiments TUT, FN, RW and FI, or their tools are history: what the code did then and why, not what it does now. The last entry,
"Cleanup: everything is FOR", has the glossary from the old names to the current ones.

---

## Index of entries

Every `##` entry below, in file order (the file is chronological within each group, newest at the end; the 'Historical' entries at the very end hold what was moved out of SCIENCE.md and the old plan documents on 2026-11-19). Find one with `grep -n '^## ' docs/DECISIONS.md`. Entries marked superseded or removed describe code or designs that no longer exist: read them for the reasoning, not for the current state.

- Research-tool-first design priority
- Attribute channels: shape / fruit color / moisture, with prior management
- Unlit fruits, double-sided lit canopy
- Reward function: weighted basis functions, no normalization; integer, noisy per-fruit rewards
- Trees: half-buried spheres, not hemispheres
- Tree highlight: canopy emission pulse replaces the terrain-projected disc
- Border: four solid walls, not scattered border objects (superseded by mountains, below) (superseded or removed)
- Player: non-kinematic Rigidbody, raycast terrain following, layer-based collision
- Camera: exploration (follow, forward-only) used for S1–S3 (superseded by first person, below) (superseded or removed)
- Camera: first person only; avatar, animations, and Isometric mode removed (superseded or removed)
- Session flow: multiple sessions per participant via scene reload
- Data output: `ForagingData/` in the project root, three files per session
- Tooling: Cursor-prompt workflow replaced by direct Claude Code
- Git: single `main` branch
- Editor automation: official Unity CLI + Pipeline package, not mcp-unity
- Harvest range: gap grows with canopy radius, smaller than the old constant (superseded by first-person harvesting, below) (superseded or removed)
- Border walls: flat top just above the highest possible eye level (superseded by mountains, below) (superseded or removed)
- Time of day: sessions start part-way through the day
- Border: mountains in the terrain geometry replace the walls
- Fog: off by default, toggled per session (`fogEnabled`)
- Harvesting in first person: graded directional glow, distance + bearing threshold, hold Space
- Highlight look: rim light replaces the whole-canopy emission wash (switchable)
- Harvest progress ring, selected rim color, exhausted bushes stay as "spent" landmarks
- Bush placement: jittered hex lattice (replaces random + minimum distance)
- Python world generation and strategy simulator (scripts/)
- Unity loads Python-generated worlds (stage 3)
- Cleanup: single highlight style, ground-ring shader and template leftovers removed (superseded or removed)
- Reward feedback: gamified popups, score/timer plates, synthesized audio
- Session progression: P, S1–S5, one new concept per step (planned)
- P–S4 implemented: practice flag, per-session instruction files, feature rotation
- Faster play (speed 7.5, 0.25 s per fruit) and a much larger map (`worldHalfExtent` 350)
- Terraced moisture in S3/S4; near-flat terrain in P/S1/S2
- S3: moisture (terrain) is the highest-weighted feature
- Ambient audio: synthesized in code, strictly uninformative
- Interlude: a forced-choice block after each session, in the session's own world (choice mode first)
- Interlude length and speed: 20 trials, walking at 15 (2026-11-02)
- Interlude gap modes: trials spread over reward gap and feature gap (2026-11-02)
- S5: two Gaussian bumps over shape x colour plus linear moisture (2026-11-02)
- Feedback box on the final screen; scoreboard left as a TODO (2026-11-02)
- Per-fruit harvest time: 0.2 s in sessions, 0.05 s in Interludes
- Interlude: terrain must not hide the bushes; 10 s trials; 15 s sessions for testing
- Reward popups: fixed cycle of free slots in a central row
- Interlude: per-Interlude score screen (correct x/n and bonus), no per-trial feedback
- Interlude instruction text: terse, no controls or time limit in the text
- Python tests: cached Interlude generation and changed-file selection
- Sun and sky: the same arc every session; the sky is driven on a runtime material copy
- Sun trajectory: a real solar arc from mid-morning to 10 degrees at dusk
- Lighting: physics for hue, curves of elevation for brightness, an exposure ramp (SolarHybrid)
- Lighting performance: ambient rebuilds in steps, terrain tint uploaded only on change
- Lighting cleanup: the LegacyClock model and the terrain vertex tint were removed (superseded or removed)
- Sun start and end are both elevations
- Logging redesigned for exact replay: per-frame trajectory, event log, manifest (replaces `movement.csv` / `session_metadata.json`)
- Frame rate capped at 120 (`SessionConfig.targetFrameRate`), vsync off
- Interludes cut to 5 trials; the time limit removed from the instructions (superseded or removed)
- Start clearing 31 -> 8; Interlude trials aim the camera at the pair vertically
- Visibility is reconstructed offline (`scripts/visibility.py`), not logged; Interlude freshness test
- Agents are actor x critic x memory with the percept in the engine (v1 framework)
- Perception belongs to the environment (`scripts/perception.py`), not to the agent
- Agent boundaries tightened: a narrow `Body`, explicit grants of world knowledge, the Interlude through the agent
- Interlude commitment: the first bush harvested is the choice, and the other bush is hidden
- Motor costs: turning and key presses cost time, and every action must cost some
- The first learner: a delta rule on swappable features, with a swappable prior
- Results database: hash identity, labels at report time
- Interlude random mode (humans and simulation), 50-trial agent Interludes
- Adversarial review: red-team against simplifier, an arbiter for disagreements, mutation testing as the evidence
- An in-range harvest no longer turns the simulated view for free
- Review of the engine-agent boundary (unit A): what changed and what was left
- The assessment battery (`scripts/battery.py`)
- One actor default: rate utility within 15 s (PI)
- Figure colours: a colour-blind-safe glasbey palette, a linestyle per agent, at most 5 agents per figure (PI)
- Figure size and fonts follow evidence_integration (PI)
- Learner parameter scans: learning rate, RBF width, number of centers (100 seeds, S1-S4, dirty tree, tags `scan-alpha`, `scan-length`, `scan-centers`)
- What a score is for: leads and diagnostics, no normalised ratios (PI)
- Why the S3 learner knows the ranking and still earns little: the online delta rule under-scales values (40 worlds, standard learner)
- Gain scan: calibration is a bottleneck in S3, but the best gain differs by session (100 seeds, tag `scan-gain`)
- Baseline scan: a fixed baseline beats the running mean (100 seeds, tag `scan-prior`)
- The learner's default prior is a fixed 0.1 (PI), and a 10-seed check of the new default
- S3 patch size: smaller terraces make S3 learnable (100 seeds, S3 at 180 s, terraces kept, new default learner; tags `s3patch-freq0.6/1/1.5/2`)
- Online data collection: one row-oriented schema, uploaded to Supabase (PI decisions, 2026-10-29)
- Reward scale: best bush 4, `rewardFeedbackMax` 4, `rewardStd` 0.6 (PI, 2026-10-30)
- Review of replay and offline tooling: legacy loader removed, ties, world archive, resumed Interludes (2026-10-31) (superseded or removed)
- S5: equal bump heights (2026-11-02)
- Fruit colour ramp: plasma replaces viridis, and speed 11.25 everywhere (PI, 2026-11-04)
- Fruit colour ramp: viridis, equal perceptual steps (2026-11-02)
- S5: one bump (2026-11-02)
- Downloading participant data for analysis (2026-11-04)
- Interlude design: trial count, repeats and gap windows (agent test bed, PI, 2026-11-04)
- Custom practice feature set: cube bushes, black-to-white fruit (2026-11-05; REMOVED the same day) (superseded or removed)
- Hue-arc colour sets for alternating sessions (2026-11-05)
- Height-only and width-only shape sets (2026-11-05)
- Session structure revised (PI, 2026-11-05)
- ABAB feature sets: machinery (2026-11-05)
- New-ladder plumbing: constant features, random bush value, decoration moisture (2026-11-05)
- Sessions P, S1, S2 of the new ladder (2026-11-05)
- Playtest tweaks to the ABAB sets (PI, 2026-11-05)
- Capsule canopies for the ABAB shape sets (PI, 2026-11-05)
- ABAB is generated and not committed (PI, 2026-11-05)
- ABAB feature sets: the exploration in one place (2026-11-05)
- Sessions S3, S4, S5 of the new ladder (2026-11-05)
- Sessions S6 and S7, and the two new reward terms (2026-11-05)
- Terraced terrain with less relief for every session, and new durations (PI, 2026-11-05)
- Spatial evenness of the reward: tile balancing and swaps (PI, 2026-11-05)
- ABAB archived; adversarial review clean-up (PI, 2026-11-06)
- Experiments: a run per (participant, experiment) (PI, 2026-11-06; server side, milestone 1)
- Experiment assets and the naming scheme (PI, 2026-11-06; milestone 2)
- The experiment menu and login (PI, 2026-11-06; milestone 3, with the client half of milestone 4)
- Session preview in the Editor (PI, 2026-11-06)
- Light fog in the ladder's sessions (PI, 2026-11-06)
- A little more light (PI, 2026-11-06)
- Per-experiment downloads (PI, 2026-11-06; milestone 5)
- Analysis tooling and experiments (PI, 2026-11-06; milestone 6)
- First browser test of the experiments, checked in the database (2026-11-06)
- Totals and points in the menu (PI, 2026-11-06)
- Typography and music (PI, 2026-11-06)
- The study screens restyled (PI, 2026-11-06)
- Review of the experiments work (PI, 2026-11-06)
- Experiments split by question (2026-11-06)
- Generators split into stages; Designed Interludes removed (2026-11-09) (superseded or removed)
- FN built on the new generators (2026-11-09)
- FN progression: a grid of baseline cells (PI, 2026-11-09)
- Tests state a configuration (PI, 2026-11-09)
- CF removed (PI, 2026-11-09) (superseded or removed)
- Publishing is one command (2026-11-09)
- Terrace modes without a level count; FN's ground is diffusion (PI, 2026-11-09)
- Reward balancing leaks which feature pays; each feature is balanced on its own instead (PI, 2026-11-09)
- World files: quantized and compressed grids, format version 2 (PI, 2026-11-10)
- The menu row is one line; the introduction explains the pay (PI, 2026-11-10)
- Hints bold their essential words (PI, 2026-11-10)
- Reduced runs: `short` and `repeats` (PI, 2026-11-10)
- Deploy commit messages come from the build, and the release keeps the record (PI, 2026-11-10)
- Font atlas churn does not make a build dirty (PI, 2026-11-10)
- The moisture feature is called "elevation" in the hints (PI, 2026-11-10)
- RW peak model (PI, 2026-11-10)
- RW plane coverage (PI, 2026-11-10)
- RW screening (PI, 2026-11-10)
- RW built: Interlude trials, margin, ground (PI, 2026-11-10 and 11)
- FI: three Gaussians, not sigmoid and saddle rules (PI, 2026-11-11)
- The ranking Interlude replaces the forced-choice pair (PI, 2026-11-12)
- Reward complexity ladder: one Gaussian primitive (PI, 2026-11-17)
- Reward function: the Gaussian bump is the only term (PI, 2026-11-17)
- Reward scale per session: equalise the points earnable, no cap, the feedback follows the points (PI, 2026-11-17)
- The anchor is a mid-quality learner; every fruit stays in 0 to 9; the worst sparsity cells go (PI, 2026-11-17)
- Sessions from knob settings live in a new experiment, FORX; each session's world is searched for (2026-11-17)
- The anchor is a rate; FORX sessions are 180 s; the world is chosen on two criteria (PI, 2026-11-17)
- The additive rung is a corner Gaussian stretched 1:1, 2:1 or 3:1; FOR is 180 s, TUT 120 s (PI, 2026-11-17)
- Bush generation: a pool of bushes, then a placement; only random placement for now (PI, 2026-11-18)
- One database script, a pasted secret (PI, 2026-11-18)
- Ranking points: a mode, and the mean value of the pair (PI, 2026-11-18)
- The patch-leaving shape check in the session pipeline (PI, 2026-11-18)
- The `balanced` placement: equal patch totals (PI, 2026-11-18)
- A ranking after every patch transition (PI, 2026-11-18)
- Pilot experiments: three sessions of one knob (PI, 2026-11-18)
- Patch-foraging benchmarks replace the beam planner as the upper bound (PI, 2026-11-18)
- The menu's time counts foraging time only (PI, 2026-11-19)
- Pilot Spacing (PSC): fixed gain, fixed world size (PI, 2026-11-19) (superseded or removed)
- The gain is clamped at the peak cap (PI, 2026-11-19)
- WebGL frame pacing: the browser's own refresh rate, not a 120 fps timer (PI, 2026-11-19)
- The browser's Web quality level uses the PC render pipeline asset (PI, 2026-11-19)
- The menu's time quote is set by hand (PI, 2026-11-19)
- Removed (adversarial review, 2026-11-19) (superseded or removed)
- The introduction page and its menu button are gone (PI, 2026-11-19)
- The mouse is captured by the menu click; Escape is taught once, in the tutorial (PI, 2026-11-19)
- The tutorial replay was built and removed (PI, 2026-11-19) (superseded or removed)
- `database.py` no longer asks for the project ref to be typed (PI, 2026-11-19)
- The pause screen is an instruction screen; the menu click asks for the capture itself (PI, 2026-11-19)
- A practice experiment shows no completion code (PI, 2026-11-19)
- Pilot Spacing (PSC): a fresh round bump per session, longer sessions, per-session gains (PI, 2026-11-23)
- Historical: the Interlude, the between-session forced choice (old S1-S7 ladder) (moved from SCIENCE.md, 2026-11-19) (historical: retired design or plan)
- Historical: the S1-S7 era task design (session durations, harvest cone, lattice world, session sequence, instructions) (moved from SCIENCE.md, 2026-11-19) (historical: retired design or plan)
- Historical: earlier session configurations P to S4 (superseded 2026-11-05) (moved from SCIENCE.md, 2026-11-19) (historical: retired design or plan)
- Historical: terrain by session (S1-S7 era) (moved from SCIENCE.md, 2026-11-19) (historical: retired design or plan)
- Historical: session structure of the Complex Features ladder P, S1 to S7 (built 2026-11-05) (moved from SCIENCE.md, 2026-11-19) (historical: retired design or plan)
- Historical: planned experiments FN, RW, FI, PL, PA (2026-11-06) (moved from SCIENCE.md, 2026-11-19) (historical: retired design or plan)
- Historical: earlier session progression P to S5 (superseded 2026-11-05) (moved from SCIENCE.md, 2026-11-19) (historical: retired design or plan)
- Historical: the tile-leaving calibration of the early FOR layout (tile radius 45) (moved from SCIENCE.md, 2026-11-19) (historical: retired design or plan)
- Historical: the direction paragraph and the built-and-not list of FOR (2026-11-13/14) (moved from SCIENCE.md, 2026-11-19) (historical: retired design or plan)
- Historical: the first study's hypothesis and the first-study framing of the goal (2026-11-05) (moved from SCIENCE.md, 2026-11-19) (historical: retired design or plan)
- Historical: the first two rows of the table of four features of "naturalistic" (moved from SCIENCE.md, 2026-11-19) (historical: retired design or plan)
- Historical: the Interlude's data tables and the trial and teleport events (moved from SCIENCE.md, 2026-11-19) (historical: retired design or plan)
- Historical: recorded simulation runs on the S1-S4 environments (results database, 2026-10 and earlier) (moved from SCIENCE.md, 2026-11-19) (historical: retired design or plan)
- Findings and current thread
- Historical: simulated agent baselines (preliminary, STALE) and the old next-steps list (moved from SCIENCE.md, 2026-11-19) (historical: retired design or plan)
- Historical: the Interlude parts of the agent ladder (evaluation of a frozen critic on forced-choice trials) (moved from SCIENCE.md, 2026-11-19) (historical: retired design or plan)
- Historical: open questions of the S1-S7 era (spatial balancing, ABAB, ladder items, legacy machinery, Interlude parameters, moisture) (moved from SCIENCE.md, 2026-11-19) (historical: retired design or plan)
- Historical: the planned experiments FN, RW, FI, PL, PA (moved from docs/EXPERIMENTS.md, 2026-11-19) (historical: retired design or plan)
- Historical: the cleanup plan "everything becomes FOR" (moved from docs/CLEANUP_PLAN.md, 2026-11-19) (historical: retired design or plan)
- Historical: the validation plan (moved from docs/VALIDATION_PLAN.md, 2026-11-14 plan, moved 2026-11-19) (historical: retired design or plan)
- Historical: adversarial review rounds of 2026-10-30 (moved from docs/reviews/2026-10-30-review-rounds.md, 2026-11-19) (historical: retired design or plan)
- Historical: adversarial review 5792605 to b7e1895, 2026-11-06 to 2026-11-16 (moved from docs/reviews/2026-11-16-since-5792605.md, 2026-11-19) (historical: retired design or plan)
- Historical: adversarial review 2026-11-17, the reward function is a sum of Gaussian bumps (moved from docs/reviews/2026-11-17-reward-bumps-only.md, 2026-11-19) (historical: retired design or plan)

## Research-tool-first design priority

**Decision:** design choices favor ecological validity, perceptual clarity
of bush attributes, and unambiguous reward feedback over aesthetic polish
or gameplay complexity. No combat, inventory, or crafting; the loop is
navigate → observe → decide → harvest.

**Why:** the dependent variable (which trees get harvested, in what order)
is only interpretable if participants can actually perceive the attributes
and understand the reward. Polish that obscures or confounds a channel
costs more than it buys.

---

## Attribute channels: shape / fruit color / moisture, with prior management

**Decision:** three continuous attributes on three distinct visual channels —
canopy aspect ratio (tree level), fruit hue on an abstract blue→orange axis
(fruit level), and ground color + elevation (environment level). Fruit count
is held constant across all trees.

**Why:** channels should be perceptually independent and carry weak
ecological priors. Constant fruit count removes a count-based prior (more
fruit = more reward). Blue→orange avoids red/green ripeness associations.
Moisture is the weakest-controlled channel (weak-to-moderate prior).

**Not recorded:** why these three attributes in particular, and why moisture
is tied to terrain rather than assigned per tree (it makes the channel
spatially structured — see SCIENCE.md's open questions).

---

## Unlit fruits, double-sided lit canopy

**Decision:** fruits use a fully unlit shader (`FruitUnlit`); the canopy uses
a double-sided URP/Lit material. Neither is to be switched.

**Why:** fruit color is the signal for the color attribute, so it must read
identically at dawn, noon, and dusk. The canopy and terrain are lit so the
day/night cycle looks natural. Canopy double-sidedness: **not recorded**
(presumably because the procedural canopy is viewed from inside/at grazing
angles — TODO(PI)). Fruit color preservation under lighting was later
tuned via `fruitColorPreservation` in SessionConfig (`15ebf28`).

---

## Reward function: weighted basis functions, no normalization; integer, noisy per-fruit rewards

**Decision:** `R = Σ wᵢ·fᵢ(attributeᵢ)` with no normalization; each fruit's
reward is `max(0, round(N(R, rewardStd)))`, sampled independently, summed
over the harvest. The function is defined entirely in `SessionConfig`.

**Why:** reward normalization was explicitly rejected as a *research*
decision (the original README: "not an oversight"). Integer, per-fruit noisy
draws were introduced in `e42a8f9` ("Redesign reward system"). The earlier design
and the reasons for integer/noisy per-fruit rewards are not recorded.

**Full investigation:** `e42a8f9`.

---

## Trees: half-buried spheres, not hemispheres

**Decision:** canopies are spheres half-buried in the terrain, with fruits
placed above ground. The earlier procedurally generated hemisphere mesh
(dome-up, flat base) was deleted.

**Why:** not recorded beyond the commit (`c466be2` "Turn trees into spheres,
half bury them in the ground", then `a656ddf` "Delete hemisphere mesh").
Likely related to clean intersection with uneven terrain — TODO(PI).

---

## Tree highlight: canopy emission pulse replaces the terrain-projected disc

**Decision:** when the player is in harvest range, the canopy pulses its
emission color. The earlier pulsing semi-transparent disc projected onto the
terrain (`TreeHighlight`, `RingUnlit.shader`) is retired.

**Why:** not recorded beyond the commit (`e82d660`); a follow-up (`bf96a6f`)
fixed canopy emission in standalone builds. `RingUnlit.shader` remains in
`Assets/Shaders/` but is unreferenced.

---

## Border: four solid walls, not scattered border objects (superseded by mountains, below)

**Decision:** the world edge is four solid walls anchored below the terrain
to above max elevation, replacing the earlier `BorderObject`/`BorderGenerator`
perimeter of objects.

**Why:** not recorded beyond the commit (`6b1db1a`) — presumably an
unambiguous, impassable boundary. TODO(PI).

---

## Player: non-kinematic Rigidbody, raycast terrain following, layer-based collision

**Decision:** the player is a non-kinematic Rigidbody with a zero-friction
physics material. The Terrain layer does not collide with the Player (the
terrain is followed by a downward raycast each `FixedUpdate`, not gravity);
Tree↔Player collides.

**Why:** the layer split prevents the player from sliding/sticking on terrain
slopes while still blocking on trees (`7b7cc58`).

---

## Camera: exploration (follow, forward-only) used for S1–S3 (superseded by first person, below)

**Decision:** the original fixed ~45° isometric follow camera (chosen so
canopy shape in profile and fruit color on the dome were visible at once)
was supplemented by an exploration mode — mouse turns, W moves forward only —
and S1–S3 all use exploration. Isometric was then selectable per config via
`cameraMode` (since removed; see the first-person entry).

**Why:** the move to exploration and forward-only movement (`51fa98b`,
`bf96a6f`) is not explained in the commits; it fits the project's
naturalistic-environment goals (continuous navigation; see SCIENCE.md's
rationale).

---

## Camera: first person only; avatar, animations, and Isometric mode removed

**Decision:** the player sees the world from eye height; mouse looks (yaw +
pitch), W/S move forward/back, no strafing. The Remy avatar, its animations
and animator controller, the Isometric camera mode, the `CameraMode` enum, and
camera smoothing were deleted (all recoverable from git; Remy history:
`f89879f`, `f97390b`, `8b669e3`). Harvest has no body animation any more;
feedback is the fruits vanishing plus the score popups.

**Design choices and why:**
- *No `Time.deltaTime` on mouse deltas.* A mouse delta is already a per-frame
  displacement; scaling it by `deltaTime` makes turn rate depend on frame
  rate. The old code did this. Look is gated on `timeScale > 0` and not-frozen
  instead (the old `deltaTime` factor had implicitly blocked look while paused).
- *Sensitivity = degrees per count × multiplier* (`lookDegreesPerCount` ×
  `lookSensitivity`), independent of FOV, so a future settings slider only edits
  the multiplier and turn speed in cm/360 terms is well defined.
- *Yaw/pitch live on the camera, not the player root.* The Rigidbody is
  interpolated and would overwrite root rotation each frame; applying yaw via
  `MoveRotation` would add up to one physics step of look latency. Movement
  direction is derived from the camera yaw. `movement.csv`'s `player_heading` is
  now the camera yaw (same meaning as before: facing direction about Y).
- *Look input behind `ILookInput`.* For VR the headset pose should own the camera
  and scripts should only move the rig root; a VR implementation returns zero look
  and the rest (movement from head yaw, harvest trigger on the root) is unchanged.
  Not built yet. VR also supplies its own projection, so `cameraFieldOfView` is
  flat-screen only.
- *FOV is a scientific parameter.* Unity's `fieldOfView` is vertical (75° vertical
  ≈ 105° horizontal at 16:9); vertical stays fixed across aspect ratios.
  Wide-FOV edge stretch could distort the apparent canopy aspect ratio (the shape
  channel) toward the screen edge, and FOV interacts with monitor size/distance, so
  it is logged in the metadata and should be held fixed across participants.
- *Terrain-following height threshold 0.05 → 0.001.* From far above the 5 cm
  snaps were invisible; at eye level they would read as stair-step jitter.
- *Rejected:* head bob (a comfort problem for some people, and uncontrolled visual
  motion near the fruit-color channel); a reticle (proximity-triggered harvest has
  nothing to aim at); gaze-gated harvest (would add an aiming component to the task).
- *Not yet done:* in-game sensitivity slider (config value only), VR provider.

---

## Session flow: multiple sessions per participant via scene reload

**Decision:** a participant plays an ordered list of `SessionConfig`s
(`GameManager`), with a scene reload between sessions, instructions shown
from `StreamingAssets/instructions.txt` (session 1 only), and a score screen
advanced with Space (`959dc09`, `c740ea8`, `cb598d2`). The earlier idea of a
shared base `DefaultSession` with config inheritance (`dfe041c`) and the
five-config set (`Config_1_Linear` … `Config_5_AllNonlinear`) are gone from the
repo; S1–S3 each stand alone.

**Why:** the progression S1→S3 (one feature → three features → mixed
nonlinear) appears to be a complexity ladder; the rationale for dropping the
base-config inheritance and for reducing five configs to three is **not
recorded** — TODO(PI).

---

## Data output: `ForagingData/` in the project root, three files per session

**Decision:** logs go to `<project root>/ForagingData/<sessionId>/` (gitignored):
`movement.csv`, `harvests.csv`, `session_metadata.json`. The path must not
change (set in `e42a8f9`).

**Why:** keeps participant data out of git (rationale for the specific
location otherwise not recorded). Caveat: gitignored means not backed up by
git — back up separately.

---

## Tooling: Cursor-prompt workflow replaced by direct Claude Code

**Decision:** the project previously ran Claude in chat to *write Cursor
prompts* (never direct edits), with Cursor applying them, guided by
`.cursorrules` and a README written for that workflow. That infrastructure
was retired when the project moved to Claude Code; its durable content was
ported into `CLAUDE.md`, `README.md`, and these docs.

**Why:** Claude Code edits and reads the repo directly, so the prompt-relay
and paste-to-new-chat handoff conventions are obsolete. The previous
`.cursorrules` and README remain in git history (`git log -- .cursorrules`).

---

## Git: single `main` branch

**Decision:** the old README described `main`/`dev`/`feature/*`; in practice
only `main` exists. The convention is: the person commits and pushes;
commit before a large Claude task.

**Why:** the branching scheme was aspirational and never used; docs now
match practice.

---

## Editor automation: official Unity CLI + Pipeline package, not mcp-unity

**Decision:** Claude drives the open Unity Editor through the Unity CLI
(`unity command ...`) and the `com.unity.pipeline` package. The community
`mcp-unity` bridge was trialed on branch `experiment/mcp-unity`, then removed
before merge.

**Why:** the CLI covers everything wanted from a bridge — recompile and
console, scene/asset reads and edits (including nested ScriptableObject
fields), Play mode, screenshots, running project C# via `eval`, plus
`test`/`build`/`run` — in a terminal, with no MCP wiring, and works on Linux
with a Personal license, both with the Editor open and headless (`unity test`
and `unity build` spawn a batch-mode Editor; verified, ~15 s and ~40 s, compile
errors abort with exit 6). Caveats: the CLI
is beta and the Pipeline package experimental (`0.8.0-exp.1`); revert via git
if either breaks.

**Alternatives evaluated:** `mcp-unity` (CoderGamester, MIT) — viable, but
redundant once the CLI worked, and it adds a Node server plus a generated
`ProjectSettings/McpUnitySettings.json`. Unity's official MCP server
(`com.unity.ai.assistant`) needs Unity Cloud and an AI-tools beta
subscription (cost unconfirmed). Hand-editing scene YAML was rejected: ~100
cross-referenced objects, risk of corrupting IDs.

---

## Harvest range: gap grows with canopy radius, smaller than the old constant (superseded by first-person harvesting, below)

**Decision:** the harvest/highlight trigger radius is `R + gap(R)` with
`gap(R) = harvestRangeGapBase + harvestRangeGapPerRadius * R` (SessionConfig;
S1-S3: 0.4 + 0.15 R, i.e. 0.48 for R = 0.5 up to 0.85 for R = 3). This replaces
the constant `highlightRadiusPadding` of 1.5. Setting base 1.5 and per-radius 0
reproduces the old behavior.

**Why:** with the exploration camera (pitch 30 deg, ~34 deg view ray at the
avatar), distance straight ahead is foreshortened to ~0.55x on screen, so a 1.5
gap looked like near-contact while still being out of range, and a constant gap
is 3x the radius of a thin tree but half that of a wide one. A smaller gap that
scales mildly with radius makes "visibly next to the tree" and "in range" agree
better. Not yet verified with participants-style play; the avatar capsule radius
was not measured.

**Caveat:** range sets the travel/approach time cost of each harvest, so this is
a task-difficulty change, not purely cosmetic. Revisit if S1-S3 become too easy
or hard.

---

## Border walls: flat top just above the highest possible eye level (superseded by mountains, below)

**Decision:** wall top = `terrainMaxElevation + borderWallHeight` (S1–S3: 20 + 7 = 27),
a flat height independent of seed; previously 8 boundary samples + 30, which varied
by seed. The walls are a thin band just above the horizon instead of a tall backdrop.

**Why:** with a first-person eye 5.1 above terrain (max terrain 20), eye level
reaches ~25, so a top below that would let the player see over the wall from a
hilltop; 27 never does, yet from valleys the far wall subtends only a few degrees.
Anchoring to `terrainMaxElevation` keeps the look identical across seeds.
`borderWallHeight` should be about `eyeHeight` plus a small margin.

## Time of day: sessions start part-way through the day

**Decision:** `dayStartFraction` (S1–S3: 0.3) offsets the sun/sky clock so a session
runs from mid-morning (sun about 73°) to sunset rather than dawn to sunset; the
timer and logged times are unchanged. Set 0 for the old behavior.

**Why:** the dawn start spent the first part of each session in low, warm, dim
light; later start gives brighter, more neutral light for judging fruit hue. Whether
to also shift the sky tint palette or skew toward afternoon (>0.5) is open.

---

## Border: mountains in the terrain geometry replace the walls

**Decision:** the map edge is a band of unclimbable mountains built into the heightmap
(`TerrainManager`), replacing `BorderWalls` (deleted along with `borderWallHeight/Color`).
Rocky gray with snow above a snow line, no trees on them. Per-seed ridged-noise skyline,
so each direction has distinct peaks.

**Why:** natural barriers are the standard way games hide map edges, with an invisible
barrier only as a backstop; flat-topped walls were a visible artificial seam at the
horizon. Because mountains are distal cues, the skyline is also a global orientation
cue for the task (research on boundaries/distal cues in virtual navigation), so
*distinct peaks per direction* was chosen deliberately over a uniform ring. Rectangular
boundaries helped spatial memory in one study; our valley's inner boundary is
irregular, which is a possible confound to keep in mind.

**How it works (and why):**
- *Elevation = valley + mountain.* Valley elevation stays coupled to moisture
  (`(1 - moisture) × terrainMaxElevation`); the mountain term is added on top and is
  exactly 0 in the valley, so the moisture channel and tree attributes are unchanged.
- *Ramp* `u` = 0 across the valley, 1 at the map edge, from Chebyshev edge distance over
  `mountainBandWidth` (60) with the band's inner boundary jittered (+/-15) by noise. Jitter
  rescales the band only, so the crest at the mesh edge is never lowered. Height is
  `mountainHeight × u^1.5 × (0.55 + 0.45·ridged)`, giving crests of 38–70 above valley
  base (the lowest edge crest on seed 1 was 55 absolute, vs. at most about 30 eye height), so
  the mesh edge is never visible.
- *Blocking:* terrain is not physical for the player (raycast height snap), so
  `PlayerController` refuses movement where `u >= mountainBlockThreshold` (0.15, about a 38° slope),
  per axis so the player slides along the foot, plus a hard clamp 1 unit inside the world edge.
  The block is derived from the same function as the visuals, so there are no invisible walls.
- *Trees* are kept out of the band plus `treeEdgeMargin` (8). `treeCount` went 300 → 147 to hold
  tree density constant (the valley is about 49% of the old area), since density sets travel cost.
- *Rendering:* the terrain shader (`VertexColor.shader`) ignores mesh vertex colors and
  blends textures by moisture, so rock/snow are per-vertex weights in `uv3` plus
  `_RockColor/_SnowColor` set from config on a material instance. Mesh resolution 128 → 257
  (32-bit indices).
- *Fog:* fog is linear 80–120 and the mountains start about 140 away, so at full strength
  they would be pure fog gray. The shader applies `mountainFogStrength` (0.3) of the normal fog on mountains,
  so the skyline stays visible; trees and valley are unchanged, so bush visibility range is unchanged.

**Open / watch:** low sun vs. mountain shading (at sunset the valley-facing slopes and
nearby valley can darken; crest angular height from the valley center is about 20°, `minSunElevation`
is 25°); `UpdateTerrainLighting` re-uploads the (now 66k-vertex) mesh colors every frame even
though the shader ignores them (about 210 fps measured, so left alone).

---

## Fog: off by default, toggled per session (`fogEnabled`)

**Decision:** `SessionConfig.fogEnabled` (default false; S1–S3 off) sets `RenderSettings.fog`
at session start (`GameManager`). The scene's linear fog (80–120, gray) is unchanged and
applies only when the toggle is on; `mountainFogStrength` only matters then.

**Why / watch:** with fog on, bushes beyond about 120 units were invisible, which acted as
a visibility limit on the foraging task; with it off, bushes are visible across the whole
valley, so exploration/search behavior may differ from fog-on data. Debugging output
collected before this change is not comparable. The fog was also the only thing hiding
the far mountains' base, so the skyline is now sharp.

---

## Harvesting in first person: graded directional glow, distance + bearing threshold, hold Space

**Decision:** replaced the proximity trigger and press-once harvest with distance + bearing
targeting in `HarvestManager`: gradual glow ahead of you (steady, graded by edge distance and
bearing), a distinct availability state (pulse + "Hold SPACE" hint) within `gap` = 7 of the
canopy edge and 35 degrees of bearing, harvest by holding Space (one fruit per
`fruitHarvestDuration`, nearest-to-camera first), walking locked while holding, look free, harvest
paused when the bush leaves the cone. `Tree` lost its trigger sphere. TODO(PI): the earlier session's
discussion of the threshold was not available when this was built; the numbers below came from
the user's request and the geometry.

**Why:** from a 5.1 eye height with 75 degrees vertical FOV the near foot of a bush is only on screen
beyond 5.1 / tan(37.5 degrees) = 6.6 units; the old gap (about 1.7) clipped bushes and their +X
popups. `harvestRangeGapBase` 7, `PerRadius` 0 (range is a constant edge distance, since the
visibility argument does not depend on bush size). Bearing uses yaw only so looking down does not
drop bushes from "in front of you", and subtracts the bush's angular radius so large near bushes count.

**Movement/look regime while harvesting:** walking locked (no walking out of range, no
hands-free chaining between bushes); look untouched by default and the harvest pauses outside the
cone, which keeps the VR path open (a script cannot steer a head) and avoids silently changing
each participant's effective sensitivity. Rejected as the default: a leash that slows yaw to zero as you
look away. It exists as `harvestLookResistance` (0 = off), flat-screen only; if used, its value must be
treated as an experimental manipulation (logged in metadata `harvest.lookResistance`).

**Rewards:** +X popups at a fixed slot near screen center (neutral white; not tied to the fruit's
position, so never off screen); the score updates per fruit, not per completed harvest (there is no
"complete" moment any more). The random popup spread was removed, which also stops the UI from consuming
the shared `UnityEngine.Random` stream that the reward noise uses. The per-harvest "Total" popup is gone.

**Data (appended columns only):** `harvests.csv` is now one row per harvest bout (press to release or
exhaustion): `total_received` is the bout's reward, `running_total` the session total after it, and
`fruit_rewards` the bout's fruits only; appended `fruits_collected`, `fruits_remaining`,
`tree_exhausted`. `movement.csv` appended `harvesting`, `focus_tree_id`. Metadata gained a `harvest` block.
Earlier debugging output has one row per whole harvest and is not directly comparable.

**Watch:** harvesting stops costing the exclusive "freeze" time it used to only in the sense that the
player can still look around; the time cost is the held time itself. `DataLogger.maxVisibilityDistance`
(80) still caps `visible_tree_ids` even though fog is off and bushes are visible farther.

---

## Highlight look: rim light replaces the whole-canopy emission wash (switchable)

**Decision:** `SessionConfig.highlightStyle` selects the look. Default `RimLight`: an additive fresnel
overlay (`CanopyRim.shader`, on a 1.03x copy of the canopy sphere, material `CanopyRim.mat` referenced
from `TreeGenerator` so the shader ships in builds) draws a soft wide edge glow that grows with approach, and a thin
crisp edge line (higher fresnel exponent) added only on the selected bush; both ease in and out. `EmissionWash`
(the canopy turning pale, pulsing when selected) is kept for comparison.

**Why:** the wash turned the whole canopy a flat pale beige, hiding the moss texture and shading, and the
pulse looked out of place. The rim leaves the canopy interior alone, so the shape channel (silhouette and aspect ratio) stays readable.
Approach and selection use different kinds of cue, not just brightness: a graded soft glow vs. a crisp line.
Constraints held: no change to canopy aspect ratio or fruit hue/brightness (fruits untouched), no reward information, pale cream
(not a hue near the orange end of the fruit axis), luminance-based so it works without hue discrimination, world-space so it ports to VR.
The canopy's own double-sided Lit material is unchanged (overlay is a separate renderer).

**Rejected / not built:** crisp inverted-hull outline as the selection cue (not requested; the thin rim line
covers selection for now), drifting motes, progress ring, fruit glints/shimmer (touch the fruit channel),
dimming non-selected bushes (biases which bush is chosen), light shaft, ground ring (terrain-projected cues were retired).
Intensities and exponents are `SessionConfig` fields (`rim*`), live-tunable in Play mode.

---

## Harvest progress ring, selected rim color, exhausted bushes stay as "spent" landmarks

**Decision:** (1) the selected bush's rim blends to `rimSelectedColor` (slightly warmer pale gold); (2) a
camera-facing clock-style ring above every in-range bush shows the remaining fraction (bright arc erased
clockwise from 12 o'clock over a faint track), `HarvestRing.shader`/`.mat`; (3) an exhausted bush STAYS in
place, still blocking, and eases (`spentTransitionDuration`) into a spent look: uniform scale `spentScale`
(0.7; uniform so the canopy aspect ratio, the shape channel, is preserved) and a drab canopy tint `spentTint`
multiplied onto the base color; the blocking collider shrinks to match.

**Bush fate: stay vs. vanish (considered and decided).** First built as shrink-and-disappear (same linear
shrink as a collected fruit). Rejected: vanishing makes the remaining bushes an external record of what is
left, removing the memory demand for visited locations from the task, and sparsens landmarks over the session.
Staying is also closer to real plants, keeps spatial landmarks, and leaves navigation constraints unchanged.
The spent look exists because fruits are small and an emptied bush otherwise looks like a fresh one from afar.
Alternatives not built: sink into the terrain, eased/delayed shrink, dissolve (needs a canopy shader change),
wither (changes aspect ratio mid-animation), leaf-puff. Depleted bushes never glow or show a ring (skipped by
`HarvestManager`).

**Why:** fruits on the far side of a bush are not visible, so the ring is the continuous "still harvesting" signal and a record of
what is left on return; it is also a second, non-hue indicator of being in range. The ring is world-space at a constant
apparent size (`harvestRingSizeDeg`) so it reads at 7 and 20 units and ports to VR.

**Details / consequences:**
- The progress through the fruit in hand is stored on the bush (`Tree.PartialProgress`) so releasing Space mid-fruit
  and resuming continues the same fruit and the ring does not jump back up. This slightly changes harvest timing: held
  time is never wasted.
- `visible_tree_ids` in `movement.csv` still includes exhausted bushes (they remain visible); `harvests.csv`
  `tree_exhausted` marks when a bush was emptied.
- Rim color shift is a hue-adjacent change: `rimSelectedColor` should stay pale and near-neutral, not toward the
  orange end of the fruit hue axis.
- Ring shown for every in-range bush (distance + bearing), not just the selected one; selected is only marked by the rim.


## Bush placement: jittered hex lattice (replaces random + minimum distance)

**Decision:** Bushes sit on a hexagonal lattice (`treeSpacing` = nearest-neighbour distance) with a seeded rotation and
offset, each displaced uniformly within a disc of radius `placementJitter * spacing / 2` (default 0.5). Density is set by
spacing; `treeCount` and the hardcoded 5-unit minimum distance were removed, and the count now follows from the valley area.

**Why:** with random placement, clusters of nearby bushes make "harvest whatever is nearest" competitive with walking to
good bushes, which erodes the learning component, and cluster presence varied by seed. A hex lattice gives six equidistant
neighbours (most uniform coverage); jitter removes the artificial look. Simulated (147 pts, 264x264 valley): random NN
distance mean 11, CV 0.57; hex jitter 0.3 / 0.5 / 0.7 -> mean 20 / 18 / 16, CV 0.09 / 0.17 / 0.26, closest pair 16 / 11.5 / 7.
Disc jitter guarantees a minimum separation of `spacing * (1 - jitter)` with no rejection sampling, so it replaces the
separate minimum-distance constant. Jitter above ~0.7 lets near-pairs (clusters) return.

**Rejected:** Poisson-disk (blue noise) - more natural but irregular spacing statistics and no direct density control;
strict square grid - visible alignment and unequal neighbour distances (4 near, 4 far); keeping random placement as a
selectable mode (not needed; jitter 1.0 approximates it).

**Consequences:** all worlds changed relative to earlier debugging runs (no collected data existed). `session_metadata.json`
`treeCount` is now the number actually placed; `treeSpacing` and `placementJitter` were added after it.

## Python world generation and strategy simulator (scripts/)

**Decision:** `scripts/world.py` generates worlds in Python from `SessionConfig` .asset parameters and one world seed;
`scripts/sim.py` simulates sessions on them without 3D or real-time walking. Unity does not yet load these worlds (stage 3:
a loader replacing TreeGenerator/TerrainManager generation); until then the Python world and the Unity world for the same
seed are statistically equivalent, not identical. (Stage 3 is now done: see the loader entry below.)

**Why:** a seed -> world function that runs without the Editor, in a language the researcher reads, lets many seeds and
parameter settings (spacing, speed, session length, reward weights) be evaluated quickly. A bit-exact port of Unity's
`Random`/`Mathf.PerlinNoise` was rejected as fragile; making Python the source of truth avoids two diverging copies.

**Details / consequences:**
- One seed drives everything through fixed named child streams (moisture noise, boundary noise, placement, attributes,
  per-fruit reward noise). Per-fruit rewards are pre-drawn per (bush, fruit index) - a scientific change from the
  unseeded `HarvestManager.GaussianNoise`: independent per fruit as before, but reproducible and identical across agents.
- Noise: classic gradient noise with `PERLIN_GAIN` 1.23, calibrated so the moisture field's std over the valley matches
  Unity's (0.166 over 8 seeds in Play mode vs 0.135 uncalibrated). Placement statistics match Unity (NN mean 18.4,
  CV 0.13, nearest to start 36).
- Engine assumptions (verified in code): no regrowth (`isHarvested` is one-way), horizontal speed unaffected by slope.
  Ignored for now: collisions with canopies, facing time, partial-fruit progress, walkable-boundary detours. Agents decide
  only at fruit boundaries; a fruit unfinished when the clock runs out is not collected.
- Distance to a bush is measured to the edge of its harvest range (`canopy radius + harvestRangeGapBase + perRadius*R`)
  and the simulated player's position is tracked, so each stop leaves it at the range edge, not the bush center.
- Not yet generated in Python (rendering only, needed for stage 3): mountain elevation/ridges/snow weights, terrain mesh.

## Unity loads Python-generated worlds (stage 3)

**Decision:** `TerrainManager` and `TreeGenerator` no longer generate anything. `GameManager.Awake` loads
`StreamingAssets/Worlds/<session>_seed<worldSeed>.world` (`WorldData`) and gives it to both. The C# Perlin/ridge/rock/snow
code, tree-site mask and lattice placement were deleted, not kept as a fallback (two generators would silently produce
different worlds). A missing file logs an error with the export command; `GameManager` also logs a warning per
generation parameter whose SessionConfig value differs from the one the file was generated with.

**Format (v1):** `FWLD`, version, header length, JSON header (bushes as flat arrays, per-fruit rewards, parameter echo),
then float32 grids (moisture, elevation, rock, snow, mountain ramp) at the mesh resolution, flattened `i*res + j` (version 1; version 2, 2026-11-10, quantizes them and gzips the block: see "World files: quantized and compressed grids").
Terrain is the same linear-interpolated mesh as before, now with vertices read from the grids instead of computed;
`SampleElevation/Moisture/Mountain` are bilinear samples of the same grids. ~1.3 MB per world, committed with the
project so the exact worlds participants play are on record.

**Consequences:**
- A bush's attributes and moisture come from the file (the continuous field at its position), not from sampling the
  mesh grid; they agree to within 0.001.
- `HarvestManager` pays the pre-drawn reward for the k-th fruit taken from a bush (falls back to a fresh draw only if a
  bush has no stored rewards). Leaving and returning continues at fruit index k, so rewards cannot be re-rolled.
- Worlds for the same seed differ from earlier Unity-generated ones (different noise implementation); no real data
  existed. `session_metadata.json` gained `worldFile` (before `treeCount`).
- Changing any world-shaping SessionConfig value requires re-exporting; this is the cost of a single source of truth.

## Cleanup: single highlight style, ground-ring shader and template leftovers removed

**Decision:** the rim-light highlight is the only highlight. Removed `EmissionWash` (`Tree.UpdateEmissionWash`, the
`HighlightStyle` enum, `SessionConfig.highlightStyle`, the four emission Inspector fields on `Tree`), `RingUnlit.shader`
(the terrain-projected ring, also dropped from Always Included Shaders), the Unity template `TutorialInfo/` and
`Readme.asset`, and two unreferenced volume profiles. Unused code from the move to a first-person view and Python-owned
worlds was also removed (write-only terrain normal on `Tree`, `SampleNormal`/`SampleMoisture`, `HarvestDuration`,
`SessionProgress`).

**Kept deliberately:** built-in Unity packages/modules (removal risks breakage; compile-time gains are small), the
`Mobile_*` pipeline assets (still referenced by `QualitySettings`), and `VertexColorUnlit.shader` (unreferenced but
still in Always Included Shaders). `S1`-`S3.asset` still contain a stale `highlightStyle` key until Unity next rewrites them.

## Reward feedback: gamified popups, score/timer plates, synthesized audio

**Decision:** harvesting gets stronger feedback while the numeric reward stays the primary signal. Popups (pop-in with
overshoot, outline, pale gold), count-up score with flash, plates behind score/timer, a per-fruit particle burst, and a synthesized pick blip with pitch following reward plus an exhaustion chime.
All tunables are `SessionConfig` fields under "Feedback (HUD and audio)".

**Why/constraints:** feedback must not confound the attribute channels. Colors are pale/neutral (no red/green, nothing in
the blue-to-orange fruit hue family); the burst reuses the fruit's own material, so it adds no new hue. Size and pitch
scaling with reward is optional (`rewardSizeScaling`, `pitchSemitoneRange`): it adds a graded cue to the number and may speed
learning, so it is a parameter to choose per study, not a fixed style.

**Details:** HUD plates and the timer bar are built at runtime (`HudWidgets`) so the scene needs no authored objects. Sounds are
synthesized at startup (`FeedbackAudio`, no audio assets); add cues by extending its `Cue` enum. The player's own clock-driven
animations use scaled time, the score count-up uses unscaled time. Per-fruit sound is triggered by `HarvestManager.OnFruitCollected`,
the chime by the new `OnBushExhausted` event. Skipped on purpose: a timer bar and low-time warning color/pulse, in-world camera/FOV kicks, bout-total banners,
streaks/combos.

---

## Session progression: P, S1–S5, one new concept per step (planned)

**Decision:** the planned sequence is practice → S1 (one linear feature, two
distractors) → S2 (one Gaussian peak) → S3 (two linear features) → S4 (all three
features non-zero, additive, monotonic, at least one inverted) → S5 (an
interacting pair plus one additive feature; details TODO). Sessions lengthen
(≈90 s → 240 s) so that learning takes ~35–50% of the stops. Full table and
numbers: `docs/SCIENCE.md`, "Planned session progression".

**Why:** the 60 s sessions give ~7 stops, too few to learn and then exploit.
Each visited bush is ≈ one clean data point (`rewardStd` 0.3 over 10 fruits), so
session length is set by the number of stops needed, and each session adds a
single concept so a change in learning speed can be attributed to it.

**Rejected / alternatives considered:**
- *S4 as a peak + linear mix, S5 as full complexity.* Not a real stepping stone:
  S4 already combined a new function shape with multi-feature integration. S4 is
  now the first all-three-relevant session and deliberately simple.
- *Two-linear before Gaussian (S2/S3 swapped).* Plausible, but it puts the
  all-linear S4 right after a nonlinear session and splits the build in feature
  count. Gaussian first also tests carry-over of the linear prior from S1.
  Counterbalancing S2/S3 across participants remains an open option.
- *S5 as a fully arbitrary 3D function with interactions.* Probably unlearnable
  in ~25 stops, and a null result could not distinguish "participants failed" from
  "task too hard". Provisional plan is one interacting pair plus one additive
  feature, to be fixed after S4 pilots.
- *Mid-session reward reversal* (non-stationarity) was discussed and not
  adopted; it would need a new reward-switch mechanism.

---

## P–S4 implemented: practice flag, per-session instruction files, feature rotation

**Decision:** the progression above is built as assets `P`, `S1`–`S4` (values in
`docs/SCIENCE.md`). Practice is a `SessionConfig.isPractice` flag (not a special
scene): it changes only the end-screen wording and the "Session x/N" numbering
(N counts non-practice sessions). The instructions shown before a session are a
per-session file (`instructionsFile`, with `{session}`/`{total}` placeholders), and
a session can keep a faint controls reminder on screen (`controlsReminder`,
`controlsReminderOpacity`) and show a one-time pausing message after the first harvest
(`firstHarvestMessage`); P uses both. `session_metadata.json` gained `sessionName`
and `isPractice` at the end (the world file name already encoded the session).

**Why:** the relevant feature rotates (P shape, S1 color, S2 shape peak, S3
color+moisture, S4 all three) so participants cannot carry a feature-specific
rule between sessions; the S2 peak is off-centre (0.65) so it is not just "avoid
extremes". Instruction text lives in files and the config, not code, so it can be
changed per session without recompiling.

**Known concern, not fixed:** with summed weights the blind `nearest` agent
reaches 76% (S3) and 81% (S4) of the `plan_beam` ceiling, so the payoff for
learning the mapping is smallest where learning is hardest. Left as is until
pilots show whether it matters.

---

## Faster play (speed 7.5, 0.25 s per fruit) and a much larger map (`worldHalfExtent` 350)

**Decision:** player speed 5 → 7.5, `fruitHarvestDuration` 0.5 → 0.25 s, and `worldHalfExtent`
200 → 350 (with `terrainMeshResolution` 257 → 449 so vertex density is unchanged), in all of
P, S1–S4. The valley goes from ~264 to ~580 units across and the tree count from ~140 to ~690.

**Why:** the faster pace felt better in play, but with the original ~264-unit valley it was too
easy to walk to one side, hit the mountains, and have to turn back through exhausted bushes;
longer sessions make that worse. A full-harvest stop is now ~5 s, so the longest session covers
roughly 450–570 units of travel; the larger valley lets a participant keep moving through
unharvested ground and keeps the harvested fraction small.

**Notes:** terrain noise is defined per world unit, so the moisture/elevation gradients (and
their spatial autocorrelation) keep the same scale on the bigger map. The mountain band width is
unchanged, so the valley area grew faster (~6×) than the half-extent squared. Performance with
~690 bushes (6,900 runtime fruits) is untested; 350 is a compromise (400 gives ~960 bushes) and is one
config value to change. Agent baselines were not re-run after this change (stale; see SCIENCE).
Session durations have not been retuned to the new stop rate.

---

## Terraced moisture in S3/S4; near-flat terrain in P/S1/S2

**Decision:** in the sessions where moisture is rewarded (S3, S4) the moisture field is terraced: rank-normalised over the
valley, snapped to 4 levels with gentle ramps (`moistureTerraceSharpness` 0.3) and a ±0.1 undulation on plateau tops,
at wavelength ~165 units (`terrainNoiseFrequency` 0.6) and `terrainMaxElevation` 20. In P/S1/S2, where moisture earns nothing, the
valley has little relief (`terrainMaxElevation` initially 3, later raised to 6, then 12, to bring relief back; snow line preserved with `snowLineFraction` 0.693, then 0.65, then 0.564). The terracing lives in
`scripts/world.py` (defaults off) with three new `SessionConfig` fields that are also in the stale-world check.

**Why:** terrain is irrelevant to reward early on, so relief there is just noise for navigation and view; once moisture matters,
large plateaus and valleys holding many bushes make it a learnable regional feature rather than a continuum of small hills.

**Rejected / considered:**
- *Only lowering the noise frequency or raising elevation:* still a smooth continuum, no distinct regions.
- *Steeper ramps (sharpness 0.8–0.5):* previews gave 70° near-cliffs (p99 55°) and the eye height jumped ~6 units in a few
  steps; 0.3 matches the old terrain's steepness (p99 31° vs 27°). Elevation 14 was also previewed and is the fallback.
- *Fully flat plateaus (no residual):* kept a small residual so plateau tops are not perfectly uniform.
- *Clipping the residual at 0/1:* produced spikes of bushes at moisture 0 and 1; levels are inset by the residual amplitude instead.
- *Applying it to S3 only:* both S3 and S4 reward moisture, so both use the same terrain style, changing only reward complexity.

**Consequences / not yet settled:** moisture std over bushes roughly doubles (0.16 → 0.30), the layout is strongly regional
(see SCIENCE "Terrain by session"), and the moisture→height coupling may be adjusted after play-testing (TODO in SCIENCE).
Agent baselines are not re-run (stale).

---

## S3: moisture (terrain) is the highest-weighted feature

**Decision:** S3's weights are swapped to colour 1.5, moisture 3 (was colour 3, moisture 1.5), so the terraced terrain is the dominant
feature in the session that introduces it. S4 is unchanged (colour 3, moisture 1.5, shape inverted 2).

**Why:** to make learning the terrain feature clearer when it first matters; the plateaus then account for about twice the reward
variance of colour in S3 (spread 0.89 vs 0.43). S3's world was regenerated (per-fruit rewards depend on the weights); agent baselines
are stale and were not re-run.

---

## Ambient audio: synthesized in code, strictly uninformative

**Decision:** footsteps, a wind bed and occasional birds are generated at startup in `AmbientAudio` (same approach as `FeedbackAudio`),
identical across sessions, with volumes/timing in `SessionConfig`.

**Why:** a research tool should not carry licensing or provenance questions for its stimuli, and the project already synthesizes its
cues. Ambient sound is passive atmosphere, so it must not become an extra channel about reward or location.

**Rules and rejected alternatives:**
- *No dependence on terrain, moisture, elevation, nearby bushes or time of day* (e.g. footstep timbre per ground type, wind that
  strengthens in valleys, birds that call near bushes would all leak information); constant timbre and random bird timing/pan.
- *Not using `UnityEngine.Random`:* the reward noise is drawn from that global stream, so the audio uses its own `System.Random`.
- *All-synthesized ambience:* tried first. The birds were fine, but the synthesized footsteps sounded like drums and the wind like waves.
  Footsteps now use recorded CC0 grass steps (Kenney "Impact Sounds"; chosen over Fantozzi's CC0 footsteps on OpenGameArt, 12 clips of
  grass/sand/stone, because the pack was checked to ship five grass files with a CC0 licence file). Not used: "footsteps on different
  surfaces" (CC-BY, needs attribution) and paid marketplace packs.
- *Wind bed:* synthesized, then dropped: no CC0 library wind found was a plain gentle breeze (the OpenGameArt CC0 candidates are dungeon-cave
  wind), the synthesized version still sounded awkward, and in a valley where nothing visibly moves wind has no visible cause. A constant
  background that needs no visual referent was wanted instead. Considered and rejected: distant water (nothing visible), a low drone/pad
  (reads as music or machinery).
- *Cricket bed (night):* tried first as the replacement (CC0 "Crickets Ambient Noise – loopable", Wolfgang_ on OpenGameArt, 10 s loop); judged better as a
  daytime sound because sessions run through the sunlit part of the day. Removed from the project.
- *Cicada bed (chosen):* BigSoundBank "Cicadas" (ID 3002, Clarisse, CC0). Chosen over BigSoundBank's single-cicada recordings (s2397/s2399,
  mono, 75–78 s) because a chorus is diffuse and steady, over the field cricket (s1020, one voice), and over "Countryside" (s0097: wind noise in
  the mic and birds). Others not used: sinny's cricket loop (CC-BY-SA), Tim Mortimer's chirp loop (CC-BY), paid libraries. BigSoundBank blocks
  scripted downloads with a bot challenge, so the file was downloaded by hand; only a 579 KB Ogg loop is committed, not the 14 MB WAV.
- *Loop repetition:* the loop is 45.5 s, and two copies at different pitch and offset play together so the pattern does not realign audibly.
  Dense 4-12 kHz insect sound can be fatiguing over long sessions: keep `bedVolume` very low or 0.
- *Steps tied to a timer instead of distance:* distance-based steps stop when walking is blocked by mountains or locked for harvesting.

---

## Interlude: a forced-choice block after each session, in the session's own world (choice mode first)

**Decision:** after every session (including practice) a short forced-choice block reads out the learned reward mapping on controlled
stimuli: two bushes, choose the one that pays more, by turning toward it, walking to it and harvesting it. Each Interlude runs in the probed
session's own world (same terrain, mountains, sun) with only the two trial bushes present. Details, stimulus mix and scoring are in
docs/SCIENCE.md ("Interlude"). It is an ordinary session kind (`SessionConfig.isInterlude`) driven by `InterludeManager`; stimuli and bush
placements come from `scripts/interlude.py`.

**Why:** in the main task performance mixes value learning with exploration and planning, and a participant may know a good rule without
having sampled enough bushes to show it. Fixed, equidistant, single-decision trials remove planning and give many controlled comparisons,
and keeping the world as it was keeps the stimuli as similar to the main sessions as possible.

**Terrain: reuse the session's, place the bushes on it (no Interlude-specific terrain logic).** A bush's moisture and elevation are those of the
terrain where it stands, so the generator searches the session's real terrain (500k random spawn/heading placements) for positions whose moisture
relation fits each trial (same / one plateau level apart / two or more levels apart), then chooses shape and colour freely. The Interlude config
reuses the session's world file by reference (its `worldSeed` equals the session's) and Unity swaps in a small bush table (3-9 KB).
- *Rejected: a purpose-built stage world (one cell per trial, flat plateaus under each bush).* That was built first. It gave full control of moisture,
  but it needed new terrain code (pad plateaus and ramps in Python), looked unlike the sessions (no mountains, a bare plain), and duplicated terrain
  in ~270 KB files; Interludes were meant to look like the session.
- *Rejected: terrain edited at runtime, a purpose-made terrain from the generator (sharper ramps, shorter wavelength), a second world seed.*
  The first needs new C# terrain code; the second makes the terrain differ from the session and adds a ~4 MB file per Interlude; a new seed would
  avoid spatial memory of the session's layout but costs the same storage. The same terrain was chosen; the harvested bushes are gone and the
  pairs straddle elevation boundaries, so familiarity with regions should matter little (a possible confound to keep in mind).
- *Rejected: bushes with a moisture value that disagrees with the ground.* It would break the channel participants learn.
- *Rejected: showing the two bushes one after the other.* It would turn the choice into a memory task.
- *Consequence:* moisture differences are limited by the terrain. Plateau levels change one step at a time, so with bushes 28 apart a two-level difference
  (about 0.5, about 10 units of height) is available at about 0.5% of placements and the extremes (0.8) essentially never; the moisture contrast
  uses the largest available difference and trade-off pairs use one or two levels.
- *Wider bush separation (bushes about 28 apart; was 21 apart):* chosen to make two-level pairs available (0.5% of placements versus 0.04-0.2%). It lengthens
  the walk to about 2 s (the time limit and per-fruit speed are the knobs if this is too slow); offset 17 would raise availability again at the cost of a
  longer turn and bushes near the edge of the view.

**Other design choices:**
- *Session kind in the same scene, not a second scene:* the sun, terrain, bushes, harvesting, instruction/end screens, logging and flow
  already work per session; only the trial logic is new.
- *Lateral offset ≥ harvest range + largest canopy radius:* with a smaller offset a wide canopy comes into range just by walking straight,
  so the harvest selection (smallest bearing) would default to the widest bush and bias choice by shape.
- *Choice by harvesting the whole bush at the main task's per-fruit speed and animation:* same controls and a built-in cost to changing one's
  mind; the choice is the first bush whose last fruit is taken (`interludeHarvestFruits` can be lowered). A shorter earlier version (4 fruits, about
  1 s) was dropped when the Interludes were made to match the sessions; if the 7 s limit is too tight the per-fruit speed can be raised in the
  Interlude assets. Left/right keys were the alternative.
- *Sound in an Interlude:* the exhaustion chime stays on, but each fruit makes a different, neutral pick sound (very short, soft, low, falling pitch)
  instead of the main blip. The main blip's pitch rises with the reward, so even a fixed-pitch version would pair the harvest with the
  low-versus-high-reward cue (an earlier version did exactly that, and was replaced). Popups and the score are hidden. HarvestManager fires its events
  in every session kind and each consumer (HarvestUI, FeedbackAudio, InstructionsPanel) decides what an Interlude shows; suppressing the events at the
  source (the first version) also silenced the sounds. A practice Interlude inherited the practice session's first-harvest message because it is a copy of
  that asset, so the message is blanked in the Interlude assets and also ignored in code.
- *10 s limit with a timeout (was 7 s):* trials never stall; a timeout earns nothing and is logged as choice none. The instruction text reads the number of seconds from `interludeTrialSeconds`.
- *Stimulus types:* of those discussed, contrasts, graded pairs and extrapolation (extreme-valued trade-offs) were kept; matched-reward pairs
  and peak-straddling pairs were dropped for now for time. Extrapolation is a trade-off pair when several features matter, and at most one
  pair when only one does (it would just repeat the contrasts). Contrasts always include one irrelevant feature as an ignored-feature check.
- *Hidden bonus:* +5 per correct choice (ties count, timeouts and practice do not), shown only on the final screen to give feedback on
  performance without teaching. 3 trials in the practice Interlude and 10 in the others keeps the extra time to a few minutes.
- *Prediction mode, analysis and a simulated learner* are deferred.

**Known concerns:** the trial count, the 5-point bonus and the timing (about 2 s walk + 2.5 s harvest in a 7 s window) are untuned; the on-screen
"7 seconds" is not tied to the config; the practice Interlude's terrain is nearly flat; a trial's spawn can be on a plateau ramp.

---

## Interlude length and speed: 20 trials, walking at 15 (2026-11-02)

**Decision (PI):** the S1-S4 Interludes have 20 trials (was 5) and `playerMoveSpeed` 15 (the sessions' 7.5 doubled), as the harvest was already made 4x faster than in sessions; the practice Interlude stays at 3 trials and 7.5. The bush distance stays 22.6: shortening it would leave too little room for the S3/S4 pairs to differ in elevation. **Why:** 5 trials give accuracy a resolution of 0.2 per participant; 20 trials cost about 1 s less walking each. **Not done:** `interludeBonusPerCorrect` (5) was not rescaled, so a perfect Interlude now pays 100 instead of 25 points; decide before payment is fixed. Interlude files regenerated.

## Interlude gap modes: trials spread over reward gap and feature gap (2026-11-02)

**Decision (PI):** new `interludeMode` values `RewardGap`, `FeatureGap`, `Hybrid` choose the 20 trials so that the gap between the two bushes (true reward difference,
perceptual feature distance, or both) is spread evenly from a minimum to the largest the world offers, instead of independent random pairs. S1-S4 are Hybrid.
The stimuli are fixed per session by the world seed, the same for every participant.

**Why:** random pairs are mostly large gaps, so a 20-trial block would be mostly easy; if two bushes are not perceptually distinguishable the choice is hard whatever has been learned, so the
feature gap is a difficulty axis of its own.

**Rejected:** (1) *Decorrelating the two gaps in Hybrid* (tried: a penalty on their correlation brought r from about 1 to 0.3-0.7 at a cost in evenness): not needed, since the reward mapping must be learned either way; removed to keep the code small.
(2) *Keeping the hand-built elevation floor* with the gap modes: it conflicts with the low feature-gap bins (a pair that is nearly identical cannot differ in elevation by 3 units), and spreading the gaps already spreads elevation on average. It remains for Random mode.
(3) *Per-trial rejection sampling into bins*: needs a feasibility model for the hybrid's joint cells (large reward gap with a small feature gap is impossible); choosing from a candidate pool by hill climbing handles both with one code path.
(4) *Equal channel weights* in the feature gap are a placeholder: there are no measured discrimination thresholds for shape, colour and moisture; set `FEATURE_WEIGHTS` when there are.
`interludeBonusPerCorrect` was not rescaled for 20 trials (see the entry above).

**Interlude order is fixed (PI, same day):** the Interlude bushes are part of the environment, so every participant sees the same trials in the same order. The per-participant shuffle in `InterludeManager` is gone; the shuffle that guards against order effects is now in the generator, which keeps the best of 3000 seeded orders (no long runs of one correct side, no alternation, no trend in either gap). Order effects are then constant across participants rather than averaged out: they cannot be separated from the stimuli by analysis, which is the price of a controlled environment.

## S5: two Gaussian bumps over shape x colour plus linear moisture (2026-11-02)

**Decision (PI, from the options below):** `RewardFunction` gains a `bumps` list; a bump is a circular Gaussian over (shape, colour) with centre, width and height, summed with the per-feature terms (S5 uses none of shape and colour's own terms). S5: two bumps (heights 2.8 and 1.8, width 0.2, at least 0.6 apart) and a linear moisture term of weight 1.2; 180 s.

**Why:** the sessions before it are additive, so a feature-by-feature learner suffices. Two bumps need the joint (shape, colour) structure, and the lower bump is a local optimum, so S5 also tests exploration against exploitation. Shape x colour carries the structure because moisture is harder to judge visually; it stays as a plain additive term.

**Rejected:** a product of two features plus an additive third (easiest, an additive learner gets partial credit), a centred product (XOR; no feature alone predicts reward: probably unlearnable in a session), a single 2-D bump (no trap), moisture-gated context (ties difficulty to the terrain layout and is hard to explain).

**Done the same day:** S5 and S5_Interlude are in the `GameManager` list (12 entries; about 7 more minutes of play). **Not done:** server registration (every world file changed, so all must be registered again, and the release is `--sessions 12`), the simulated battery, and any check that the widths suit people.

## Feedback box on the final screen; scoreboard left as a TODO (2026-11-02)

**Decision (PI):** the browser's final screen has an optional free-text feedback box (one row per run in `public.feedback`, a second submit replaces the first, 5000 characters at most, accepted also after the run is finished). The completion code is shown first and the box never gates payment; a Prolific participant returns by a button, not the old 6 s timer, because typing takes longer. A scoreboard (opt-in, ranked, anonymised) is written down in `docs/ONLINE_DATA_PLAN.md` as an optional TODO, not built.

**Rejected:** putting the text in the `append` stream (it needs the run still in progress; the box comes after `run-finish`), a text field per Interlude or session (interrupts the task), keeping the auto-redirect (it would take the page away while someone types).

## Per-fruit harvest time: 0.2 s in sessions, 0.05 s in Interludes

**Decision:** `fruitHarvestDuration` is 0.2 s in P and S1-S4 (was 0.25 s) and 0.05 s in the Interludes. A whole bush now takes 2 s in a session and 0.5 s in an
Interlude, and the harvest progress ring, which is computed from this value each frame, follows without code changes. The fruit-pop and burst animations keep their
own durations (0.15 s, 0.35 s), so at 0.05 s per fruit several overlap.

**Why:** a faster harvest makes sessions and Interludes less slow, and the Interlude's 7 s window was tight with a 2.5 s harvest (about 2 s walk + 2.5 s harvest).
The agent baselines in docs/SCIENCE.md were already stale and were not re-run.

**Equidistance check (Interlude), and the fix:** the two bush centres were exactly equidistant from the spawn point (difference 0.0000; `placementJitter` is only used
when the main world's lattice is generated), but the harvest rules use the canopy edge and canopy radius depends on shape, so the edge distances differed by about 0.7-1.4
units on average (up to 2.2, up to 0.3 s of walking), the wide canopy looked closer and the tall narrow one further, and elevation changed the 3D distance by up to about
4 units. The geometry is now radius-aware: each bush is placed so its canopy edge is `interludeBushDistance` (22.6) from the spawn point and its inner edge is
`interludeBushBearing` (31.5 degrees) off the heading on opposite sides, so the heading bisects the pair and the turn and the walk to start harvesting either bush are
identical by the game's own range and cone rules. The config field `interludeBushOffset` was replaced by `interludeBushBearing`. Rejected: keeping symmetric centres (the
original); shifting only the player (it changes both distances equally). Residual asymmetries that cannot be removed: apparent size, 3D distance on slopes, and a small
change in the moisture at each bush's final position, which the design re-checks (the 'same moisture' relation must still hold at the final positions).

---

## Interlude: terrain must not hide the bushes; 10 s trials; 15 s sessions for testing

**Decision:** (1) `interludeTrialSeconds` is 10 s (was 7 s); the instruction text takes the number from the config (`{trial_seconds}`). (2) The placement search now
rejects any spawn/bush pair where the terrain hides the bush: the ground may not rise and then fall (by more than 0.5 units) on the way from the spawn point to either
bush (`has_hump`, an interior elevation peak above both ends), and the eye line must clear the ground to a point 1 unit above the bush's base (was 3 units). A steady climb or descent,
or a dip, is allowed. In the generated files the worst rise-then-fall is 0.4 units and the smallest eye-line clearance 0.65. (3) TEMPORARY: `sessionDuration` is 15 s on P and S1-S4 so the whole
flow can be tested quickly (design values 60/90/120/120/150; see docs/SCIENCE.md), and the Interlude session caps are 150 s (60 s for the practice one) so ten 10 s trials fit.

**Why:** a hill between the player and a bush hides part of it and makes the two bushes look unequal, on top of the radius effect fixed earlier.

---

## Reward popups: fixed cycle of free slots in a central row

**Decision:** with 0.2 s per fruit about 4 "+X" popups are alive at once, so they now cycle through `popupSlotCount` (5) horizontal slots `popupSlotSpacing` (120 px) apart,
centred on `popupOffset` (order centre, right, left, farther right, farther left). Slots in use are tracked and skipped, so non-overlap does not depend on cadence;
if every slot is busy the next one in the cycle is reused. Tunables are `HarvestUI` Inspector fields (like `popupOffset`), not SessionConfig.

**Why / rejected:** position must carry no information, so the choice is a deterministic cycle, never reward- or bush-dependent. Rejected: random positions (can overlap, and
adds noise); reward-dependent height or side (a new information channel); vertical stacking (leaves the central view and collides with the rise); placing popups at the bush's
screen position (unreadable when the bush is at the edge, the reason for the fixed slot). Assumes slot spacing exceeds the widest popup; raise it if reward scaling grows the text.


## Interlude: per-Interlude score screen (correct x/n and bonus), no per-trial feedback

Decision (user): after each non-practice Interlude the end panel shows "x / n correct" and "Bonus: +y" for that Interlude;
the final screen adds the totals. Timeouts and running totals are not shown. Rejected: final-screen-only (the earlier lean,
for zero feedback between sessions). **Superseded 2026-10-31:** see "Interlude points on the final screen" at the end of this file. The leak risk is judged small because every session has a different reward function and
only counts are shown, not which trials were right. The practice Interlude shows no score (it earns nothing).


## Interlude instruction text: terse, no controls or time limit in the text

**Decision:** the Interlude instructions are short lines in the style of the main sessions' text. The practice Interlude (`instructions_interlude_P.txt`) says only: (first wording; replaced in the 2026-10-31 wording pass) two trees will
appear; choose the one you think pays more, based on what you learned in the last session; no points are shown here, but good choices earn a bonus. The later Interludes
(`instructions_interlude.txt`, numbered with `{interlude}`/`{total}`) say the same minus the practice framing. The controls and the time limit are deliberately not in the text.

**Why:** the controls are the main task's, and the on-screen countdown (upper left) and progress counter (upper right) carry the timing; a longer text was the previous
draft and the user cut it. The number of seconds, if a variant mentions it, comes from `interludeTrialSeconds` through `{trial_seconds}` (so it cannot drift from the config).
The text never describes the reward structure, and mentions the bonus only in general terms.

---

## Python tests: cached Interlude generation and changed-file selection

**Decision:** the full Python suite took 127 s, 123 s of it in the Interlude tests, because each of ~15 tests regenerated the five Interludes (a 500k-placement search, a few seconds each).
The tests now generate each Interlude once per run (a module-level cache), the determinism test uses a smaller search (120k placements, since the property does not depend on its size),
and the export test reuses a cached result (`write_sidecar` was split out of `export`). One redundant test was removed (offsets growing with radius, covered by the equal-edge-and-bearing test).
The suite takes ~22 s. `scripts/run_tests.py` goes further: it compares the working tree with a git ref and runs only the test files the changed files can affect (C#, docs, the scene and
generated world/JSON files affect none; `interlude.py` or an `*_Interlude.asset` affect the Interlude tests; `world.py` or a session asset affect all three), with `--all` before committing.

**Why / not done:** the tests import and call the real generators (`interlude.py`, `world.py`) in memory and write nothing into the project; the generators themselves are manual steps run
when the design or configs change. The tests do not check that the committed generated files are current (see the open question in docs/SCIENCE.md). Rejected: a `slow` marker as the
primary mechanism (the changed-file selection and caching cover it), and Unity-side tests (there are none; see CLAUDE.md).

**Update (suite 213 tests, ~15 s):** a `slow` marker was added after all, as a secondary mechanism on top of the changed-file selection: `run_tests.py --fast` skips the 13 slow cases (committed world and Interlude freshness checks, the brute-force planner test, `test_deterministic`, and the real-world/real-Interlude runs), giving ~7 s. These are the only guards against forgetting to regenerate a stale file, so `--fast` is for iteration and the plain/`--all` run stays the pre-commit check. The three planner-optimality loops were also cut (25 -> 8/10 trials, 4 -> 2 seeds); each checks a different property, so none was deleted.


---

## Sun and sky: the same arc every session; the sky is driven on a runtime material copy

**Decision:** every session plays the same sun/sky arc, from mid-morning (`dayStartFraction` 0.3, sun about 73 degrees) to dusk (low sun, warm sky, dim light at the end), mapped onto the
session's length, so a shorter session simply plays the arc faster and the lighting changes faster (with the temporary 15 s sessions the whole arc takes 15 s). Interludes hold the sun still
(`freezeSun`, at their own `dayStartFraction`) because lighting changes between trials would add noise to visual judgments of canopy shape and ground colour. `SunController` now drives the sky on a
runtime copy of `SkyboxMaterial` (`RenderSettings.skybox` is pointed at it and restored on destroy) instead of writing to the shared asset.

**Why:** in the Editor, edits made to a shared material during Play are saved into the asset, so `SkyboxMaterial.mat` showed a diff after every play (its `_SkyTint` and `_AtmosphereThickness`
ended at whatever the last frame was). It was the only runtime writer to a shared asset: bush canopies, rims, rings and the terrain use per-object material instances, and `RenderSettings`
values are scene state that Unity discards when Play ends. The sky tint and thickness are still computed from the `SessionConfig` palette (`skyColorDawn`, `skyColorNoon`, `sunIntensityDawn/Noon`,
the sun path parameters), so the schedule stays configurable.

**Rejected / not done:** extending the arc into darkness (a night end would reduce the visibility of the moisture and shape channels and conflicts with the earlier decision to start later in the day for
brighter, more neutral light; superseded by the next entry, which ends at 10 degrees); a fixed wall-clock sun speed independent of session length (sessions would end at different times of day);
one day across the whole experiment (P in the morning to S4 at night). The SkyboxMaterial asset itself is left at its last committed values; it no longer changes.


---

## Sun trajectory: a real solar arc from mid-morning to 10 degrees at dusk

**Decision:** the sun now follows a standard solar path instead of `elevation = sin(t*pi) * sunArcHeight` with a 25 degree floor. New `SessionConfig` fields: `sunLatitude` (40), `sunDeclination` (+12),
`sunEndElevation` (10), `sunAzimuthOffset` (0). `dayStartFraction` still places the start (0.3 = mid-morning, 45 degrees); elevation and azimuth come from the usual formulas, with the day mapped onto hour angle so the sun
is at the horizon at sunrise/sunset, peaks about 62 degrees, rises in the east-south-east and sets in the west-north-west, moving fastest near the horizon. The session runs from the start hour angle to
the one at which the elevation equals `sunEndElevation`, mapped onto the session's length. `sunArcHeight` was removed; `minSunElevation` stays as an optional floor, now 0 (off). Interludes still freeze the sun
(at their `dayStartFraction`, 0.5 = noon, sun from the south). The sky palette, light intensity and ambient light keep their old formulas (dawn-to-noon blend of `sin(pi * t)`) and, after a correction, their old clock: `t` runs from `dayStartFraction` to 1 over
the session independently of where the sun is (a first version tied `t` to the new sun's hour angle, 0.3 to 0.93, which changed the colour and intensity timeline; the user preferred the old look, so
direction and light are decoupled). Shadow and ambient behaviour were deliberately **not** changed. Consequence: sky colour, intensity and ambient are identical to the old arc at every point, but the sun is lower
(45 degrees at the start, 10 at the end instead of 73 and 25), so the direct light on level ground is lower: about 20% less overall at the start and near the end (total 1.32 vs 1.65 at the start, 0.43 vs 0.56 at the end,
arbitrary units). If the overall brightness should match the old arc, raise `sunIntensityNoon`/`sunIntensityDawn`; if the end should be darker, the levers are `sunEndElevation`, `sunIntensityDawn` and the
(hardcoded x0.7) ambient factor, which barely changes through the day (ambient is about 75% of the light at dusk).

**Why:** the old arc passed directly overhead (90 degrees, a tropical-only path), started at 73 degrees, and sat pinned at 25 degrees for the last 12% of every session while its direction swept sideways, so it never
approached the horizon or the mountains. Seen from the valley the skyline is 3-22 degrees (median 9, measured on the real terrain), so ending at 10 degrees is just above the ridge from most places.

**Not decided / risks:** the 25 degree floor existed to hide shadow-bias artifacts at low sun and terrain does not self-shadow, so the last part of each session may show artifacts; whether the dusk scene is still readable
for ground colour and canopy shape is for the playtest to judge (options if not: raise `minSunElevation`, fade shadows and intensity near the horizon, keep an ambient floor, or end higher). Rejected earlier: extending the
path into darkness, a fixed wall-clock sun speed, one day across the whole experiment.


---

## Lighting: physics for hue, curves of elevation for brightness, an exposure ramp (SolarHybrid)

**Decision:** a new `SessionConfig.sunLightingModel` (`LegacyClock` | `SolarHybrid`, default SolarHybrid) controls how the sun's colour, intensity, sky and ambient follow the day; the sun's *direction* (the real solar path) is the same in both.
SolarHybrid: (1) **hue from physics**: the sun's colour is its transmittance through the atmosphere, `exp(-tau * airmass)` per channel (Kasten-Young air mass, `sunExtinction` = zenith optical depth (0.10, 0.16, 0.30)),
normalised so only chroma changes and blended with the old warm white by `sunHueStrength` (0.8) as a guard on hue readability; the Unity procedural sky is left to do its own Rayleigh scattering from the sun's direction (neutral
`skyTintNeutral`, constant `skyAtmosphereThickness`) instead of our hand-made orange-to-blue blend; (2) **brightness from curves of the sun's elevation** in `SessionConfig`: `sunIntensityByElevation`, `ambientIntensityByElevation`
(the scene's ambient source is Skybox, and the ambient probe is now rebuilt from the sky every 0.5 s with `DynamicGI.UpdateEnvironment`), `skyExposureByElevation`; (3) **an exposure ramp**: `postExposureByElevation` drives the URP
Color Adjustments post-exposure (stops) on a runtime copy of the Global Volume profile (never the asset), 0 at noon down to -0.6 EV at 10 degrees. Defaults are uncalibrated starting values (curves are piecewise-linear and editable in the Inspector).

**Research findings that shaped it:** engines use the sun as one driver of a chain, not the only one: older ones (Frostbite before 2016, many Unreal projects) authored per-time-of-day keyframes for sun colour, sky, fog and ambient and blended them
(laborious to keep consistent); newer ones derive sun colour and sky from an atmosphere model and capture the sky for ambient light, with artist scales on top (Frostbite/Hillaire, Unreal Sky Atmosphere + Sky Light); brightness is handled with
exposure/eye adaptation and colour with grading LUTs blended by time (BeamNG, CryEngine, Factorio docs). Unity's procedural skybox shader computes sunset reddening from the main light's direction (the light's colour only tints the sun disc), so overriding
its tint and thickness per frame (the old blend) double-counted the sunset colour. Sources are in the conversation record; the Frostbite and Hillaire PDFs were only read through search summaries.

**Discovered while building it (affects earlier analysis):** the scene's ambient source is Skybox, so the old script's `RenderSettings.ambientLight` writes (flat colour) had no effect, and the ambient probe was a fixed bluish value that nothing refreshed. The terrain shader
(`VertexColor.shader`) lights with `0.15 + 0.85 * shadow * N.L` using only the sun's direction (no colour, no intensity) plus `unity_AmbientSky`, which is black in Skybox mode; the fruit shader uses an ambient floor of 0.35 and specular with the light colour; only the canopy
(URP Lit) responds to the sun's colour and intensity. So the earlier "ambient is 75% of the light at dusk" estimates described the script's intent, not the rendered scene, and the hue and intensity curves act on the canopy, sky and ambient probe only. The terrain stays white-lit (good for ground-hue
readability), and its dusk darkness comes from `N.L` (the sun's direction) and the exposure ramp.

**Caveats:** post-exposure also darkens the fruit (a data channel): hue is unchanged but luminance drops, so keep the end value modest. Not done, left as options: making the terrain shader use the sun's colour and intensity (a visual-channel change), fading direct light behind the ridge,
and an authored colour-grading LUT per time of day. (The `LegacyClock` model was later removed; see the cleanup entry at the end of this section.)


---

## Lighting performance: ambient rebuilds in steps, terrain tint uploaded only on change

**Symptom:** a frame-rate drop after the SolarHybrid lighting model. **Suspects found by reading the code (not measured):** (1) `DynamicGI.UpdateEnvironment()` (re-renders the sky into the environment cubemap, with a GPU readback) was called every 0.5 s and
`RenderSettings.ambientMode`/`ambientIntensity` were assigned every frame, which can mark the environment dirty; (2) `TerrainManager.UpdateTerrainLighting` re-uploaded the mesh's vertex colours every frame (reading `mesh.colors` allocates a copy; the mesh is now 201,601
vertices, 3x the size when it was last measured at ~210 fps), although the terrain shader ignores vertex colours. **Changes:** the ambient probe is rebuilt only when `ambientUpdateInterval` (1.5 s) has passed and the sun has moved `ambientUpdateMinDegrees` (2) (and once at the
start; interval 0 = only once; frozen-sun Interludes rebuild once), the ambient mode is set only when it differs, post-exposure is written only when it changes, the terrain tint upload is skipped unless the ambient colour changed by more than 0.002, and a profiler sample
(`SunController.ApplyHybridLighting`) marks the per-frame work. If frames are still low: set `ambientUpdateInterval` to 0, compare with `LegacyClock`, and look at the profiler. The step in ambient intensity between rebuilds is at most about 0.05, which should not be visible.

---

## Lighting cleanup: the LegacyClock model and the terrain vertex tint were removed

Once the SolarHybrid lighting was confirmed good (and the frame rate recovered), the old path was deleted rather than kept for A/B: the `SunLightingModel` enum and `sunLightingModel` field, the dawn/noon palette (`sunIntensityDawn/Noon`, `skyColorDawn/Noon`), `SunController.UpdateSunColorAndIntensity/UpdateSkyAndAmbient/CurrentAmbientColor`, and `TerrainManager.UpdateTerrainLighting` with its wiring (the terrain shader never used vertex colours, so it only cost time).
`SunController.ApplyHybridLighting`/`EvaluateHybrid` were renamed `ApplyLighting`/`EvaluateLighting`. All four lighting assets (SkyboxMaterial, the scene's Global Volume profile, DefaultVolumeProfile, SampleSceneProfile) are still referenced, so none were deleted. `minSunElevation` is kept as an optional floor on the light's elevation (default 0). The earlier entries above stay as history; to recover the old palette use git.

---

## Sun start and end are both elevations

`dayStartFraction` (fraction of the daylight elapsed) was replaced by `sunStartElevation` (30), so the start and the end (`sunEndElevation`) use the same calculation: the hour angle at which the sun reaches that elevation, morning side for the start and afternoon side for the end. Earlier entries mentioning `dayStartFraction` are history. Interludes freeze the sun at solar noon (hour angle 0), independent of both.



---

## Logging redesigned for exact replay: per-frame trajectory, event log, manifest (replaces `movement.csv` / `session_metadata.json`)

**Decision:** `DataLogger` now writes `trajectory.csv` (every rendered frame: `t, x, z, yaw, pitch, keys`), `events.csv` (sparse discrete
events, including every fruit with its index `k`), `harvests.csv` (derived bout summary) and `manifest.json` (full `SessionConfig` via
`JsonUtility.ToJson`, world file sha256, build commit, display and frame statistics, a null `participantId`). No version label: nothing
had been collected in the old schema, so it was replaced outright (`movement.csv`'s `harvesting`/`focus_tree_id` and the per-tree
registry in the metadata are gone; the registry lives in the world file, which is archived by hash in `ForagingData/_worlds/`).

**Why per frame, and state rather than inputs.** `HarvestManager` decides range, bearing cone and fruit timing every rendered frame from
`transform.position` and the camera yaw. A 10 Hz trace cannot reproduce when the cone was entered or left, hence the fruit times.
Logging the state `HarvestManager` reads, in `Update` after it (the logger runs at order 20), makes the outcome a deterministic function
of (trajectory, world), checked by `scripts/replay.py`. Replaying inputs through Unity's physics (sliding along mountains, variable
`dt`) would not be deterministic. The cost is about 750 KB for 150 s at the 120 fps cap (about 375 KB at 60 fps, the size of the old 10 Hz file with its visibility lists).

**Rejected:** (a) keeping `visible_tree_ids/distances`: derived (pose + terrain occlusion), bulky, recomputable offline; (b) a fixed
20-30 Hz log: simpler for agents but cannot reproduce harvest gating exactly (agents resample with `replay.steps` instead); (c) copying the
4 MB world into every session folder (hash + one archive instead); (d) Parquet (CSV is readable and a session is under 1 MB); (e) a
hand-enumerated config block in the metadata (it had silently omitted look sensitivity, sun and harvest-timing parameters; the serialized
asset cannot omit anything).

**Details future-us might "fix":** `t` is a double accumulated from `Time.deltaTime` by the logger itself (it stands still while an
instruction screen sets `timeScale` 0), not `SunController`'s clock, so events and rows share one clock exactly; `harvest_release` events
for bouts the Interlude cancels or the session end closes are not explained by the keys, so the replay takes them from the log and marks
them `forced` (only a release at a `trial_end`'s time or on the session's last frames; any other logged release must be reproduced by the key
rules, or `verify` flags it); a frame gets a trajectory row iff `Time.deltaTime > 0` (not by the current `timeScale`, which an instruction
screen flips mid-frame), `HarvestManager` does nothing on a zero-time frame, and `CameraController` runs at order -5 so the yaw
`HarvestManager` reads is the frame's own; events on a session's last frame may differ by one frame from the replay (it depends on whether the sun clock or the harvest
update ran first), so `verify` ignores that frame. Removing `maxVisibilityDistance`, `movementSampleInterval` and `terrainOcclusionMask`
from `DataLogger` leaves stale serialized values in the scene until it is next saved.


---

## Frame rate capped at 120 (`SessionConfig.targetFrameRate`), vsync off

`GameManager.Awake` sets `QualitySettings.vSyncCount = 0` and `Application.targetFrameRate` from the config (default 120, matching common VR refresh
rates). Reason: the per-frame trajectory log scales with frame rate (an uncapped Interlude ran at ~530 fps, ~24 KB/s). Rejected: vsync alone
(follows each participant's monitor, so 144/240 Hz machines would log more and pacing would differ between participants; Unity also ignores
`targetFrameRate` while vsync is on). Cost: possible tearing on 60 Hz monitors. Game logic uses `deltaTime`, so behaviour does not depend on the rate.


---

## Interludes cut to 5 trials; the time limit removed from the instructions

`interludeTrialCount` is 5 on S1-S4_Interlude (practice stays 3; was 10), and `instructions_interlude.txt` no longer says "You have {trial_seconds} seconds for each choice"
(the on-screen countdown shows it; the placeholder is still supported). Consequence of the shorter block (`trial_mix`): S1-S2 get 2 contrasts (relevant feature + ignored-feature
check), 2 graded, 1 extrapolation; S3-S4 get 2 contrasts, 1 graded, 2 extrapolation. S3 loses its ignored-shape check and S4 (three relevant features) has no moisture contrast, so
moisture is probed only through the extrapolation trade-offs. The mix function was deliberately not changed; revisit it if direct moisture or ignored-feature coverage is wanted back.


---

## Start clearing 31 -> 8; Interlude trials aim the camera at the pair vertically

`startClearingRadius` is 8 on P, S1-S4 and their Interludes (the Interlude assets must match, `scripts/interlude.py` checks it; worlds and Interlude files regenerated). With `treeSpacing` 23 the nearest lattice ring sits
17-23 from the spawn, and 31 removed that whole ring (nearest bush ~36 away); 8 = 31 - 23, one spacing less, brings the ring back (nearest bush 17-23 away, ~1-2 s from harvest range). Any value up to ~17 gives identical worlds, so 8 is
not a tuned number, only "no clearing beyond the spawn point". All worlds changed (bush counts and the attribute/reward draws shift because the lattice has more sites); nothing had been collected on the old ones.

Interlude trials used pitch 0, which showed a lot of sky. `InterludeManager.PitchTowardsPair` sets the pitch at each teleport so the average of the two bushes' `Tree.GetVisibleCenter()` (canopy base + a quarter of its height, the middle of
the visible half-buried ellipsoid) is on the centre line. Rejected: aiming at bush bases (`GetWorldCenter`, the ground-level canopy centre) which would put the visible bushes in the upper half of the view; aiming at the crowns. The yaw is still from the trial file.


---

## Visibility is reconstructed offline (`scripts/visibility.py`), not logged; Interlude freshness test

**Decision:** which bushes the participant could see is derived from trajectory + world + camera, not stored. A bush is visible when any of 11 points on the camera-facing upper surface of its canopy (a half-buried ellipsoid: radius = canopy radius, vertical radius = half the
shape-dependent canopy height) is inside the frustum and a 3-unit-step heightfield march over the world's elevation grid clears the terrain. Output is sparse per step (id, azimuth, elevation, distance, angular size, `visible_fraction`), so resolvability thresholds
(`min_angular_deg`, `max_distance`) are the analyst's choice, not baked into the data. Terrain-only occlusion: bushes do not hide each other (a limitation).

**Why not log it (as the old `movement.csv` did):** it is a deterministic function of what is already logged, and the old rule was poor. It tested a 2-unit box at the bush's *centre*, which sits at ground level (the canopy is half-buried), against a physics ray that ends on the ground
surface. Validated against the old logs (20 debug sessions whose world matches exactly): the game's lists include only ~55% of in-frustum bushes whose terrain line is clear and ~38% of grazing ones, i.e. the ground-level endpoint made the flag nearly a coin flip. The reconstruction
uses points on the canopy surface instead. Validation of the machinery itself against those logs: the world's elevation grid reproduces the registry's bush heights to 0.000, the camera is `terrain + eyeHeight` (median 5.100), 99% of the game's visible bushes pass the frustum test, and bushes my march
blocks by more than 1 unit are in the game's list only 0.6-1.3% of the time (2-5 units: 6.7% of 165). There is no exact ground truth for occlusion; the new logs deliberately do not carry visibility, so this cannot be re-checked against the game.

**Interlude freshness:** `test_committed_interlude_file_is_fresh` regenerates each Interlude and compares it to the committed `.interlude.json` (numbers to 1e-6). Rejected: a parameter echo plus a Unity startup warning (more code for a check the tests already give, since the
person regenerates by script anyway); the session `.world` files keep Unity's existing startup check.


---

## Agents are actor x critic x memory with the percept in the engine (v1 framework)

**Decision:** an agent is `ComposedAgent(actor, critic, memory, percept)` (`scripts/agents.py`), run by `sim.run_episode`.
- **Memory** is the constraint on the other two: it holds dense per-bush records (position, radius, attributes, spent, fruits taken) and a reward *list* per bush (one entry per fruit). The actor may use only that map; the critic learns only from `memory.experiences()`, which is derived from the reward lists, so a forgetful memory limits what is learned without any extra plumbing. `FullKnowledge` is preloaded with the whole map (no rewards), `FullMemory` accumulates what it sees and gets.
- **Critic** = value representation + learning rule: `value(attributes, ids) -> (mean, sd)`, `update(memory)`, `freeze()`. A function of attributes, not bush id, so it can score Interlude bushes; the oracle also accepts world ids (needed because toy test worlds carry values that do not follow from their attributes).
- **Actor** = the policy: `act(view) -> Harvest | Explore | Look | Stop`, `keep_harvesting` (leave/peek), and `choose_between` (Interlude). Value and rate utilities are computed from the critic (`View.values`), so an actor cannot read the true rewards; the choice rule (hard-max or softmax) is part of the actor and returns probabilities so likelihoods can be fit to human choices later. Planning and re-planning live in the planner actor: it plans at the first decision and again only when the map in memory or the critic's version changes, so a full-knowledge oracle plans once. *Superseded (2026-11-16): the Interlude and `choose_between` were removed with the cleanup of 2026-11-14 (tag `pre-cleanup`); an actor now has `act` and `keep_harvesting`.*
- **Percept** is not a component: it is the sensor the engine applies (`ConePercept(angle, distance)`, observed every 5 units of walking and after every look; see the next entry for where it lives). Walking, exploring and looking are actions of the actor with time costs (their costs live in `scripts/costs.py`; see "Motor costs" below). Rejected: percept as a component (the user's call: perception is what the body gets, and the policy decides where to look and walk).

**Interludes for simulated agents** come from `interlude.generate_interlude(..., seed=)` (new `seed` and override arguments): the very generator and trials the game uses, for the same world seed. A reduced simulation-only search was rejected so that what an agent is scored on is what a human sees; if more trials are needed to separate agents, change the human Interludes too. The critic is frozen, the pair is put in a fresh memory (both bushes are in view by construction), and the actor's own utility and choice rule pick `n_samples` times (sampled, not probability-weighted); ties are broken at random in the Interlude (the session keeps the original lowest-index tie rule so results are unchanged). The per-trial result is correct / incorrect against the trial's correct side ("either" always counts), scored overall and by trial type, plus the expected hidden bonus.

**Not modelled / limits:** the cone ignores terrain occlusion (use `visibility.py` to model it later) and vertical extent; attributes are seen exactly; memory never forgets; the planner treats partly harvested bushes as gone when it re-plans; the Interlude evaluation assumes both bushes are in view and ignores its 10 s limit. The old `choose_target` agent protocol and `State` helpers were removed; `NearestAgent`, `GreedyAgent` and `PlannerAgent` are now factory functions that build composed agents, and the planner's attributes (`plan`, `plan_value`, `exact`, `nodes`) are read through the agent.

**Verification of the refactor:** before changing anything, the pre-refactor engine's totals, visit sequences and walk/harvest/idle times were captured for `nearest`, `greedy_rate_15`, `greedy_value_10`, `greedy_rate_5` and `plan_beam` on 6 S1 and 4 S3 worlds (90 s sessions); the composed agents reproduce all 50 runs exactly (not stored in the repo; the 15 tests in `test_sim.py`, including the brute-force planner checks, keep guarding the arithmetic).


---

## Perception belongs to the environment (`scripts/perception.py`), not to the agent

**Decision:** the sensor model (`Observation`, `NullPercept`, `ConePercept`, `percept_from_params`, `percept_for`) lives in `scripts/perception.py` and is resolved by the engine in this order: `agent.percept` (an explicit per-agent override), the run's `percept=` argument (`run_episode`, `run_n`, `compare`, `evaluate_n`, `sim.py --percept ANGLE,DISTANCE`), then the world's own default (`world.percept` if set, else a cone as wide as the session camera's horizontal field of view with no distance limit: 107.5 deg for the game's 75 deg vertical FOV at 16:9, from `camera_field_of_view`).

**Why:** perception models the participant's body and screen (field of view, how far attributes can be resolved, occlusion), which are the same for every agent in a session; agents then differ only in memory, critic and actor, so comparisons are fair by construction and there is one place to tune the constraints as they are calibrated against participants' logged visible sets (`visibility.py`). Resolvability numbers are simulation knobs, not game config, so they are not SessionConfig fields. The per-agent override and per-run argument stay for sensitivity sweeps and deliberately different observers. Rejected: a percept attribute required on every agent (what v1 had: `None` meant "sees nothing", which silently made limited-memory agents blind).

**Detail:** during a harvest walk the engine looks every 5 units from the walk's start but ends at exactly `start + direction * walk`, so oracle agents' results do not depend on the sensor (they are bit-identical to the pre-refactor engine with the default cone, a narrow cone or none; a test and a 40-run comparison against the captured pre-refactor results guard this).


---

## Agent boundaries tightened: a narrow `Body`, explicit grants of world knowledge, the Interlude through the agent

**Decision:** three interface changes so that "the agent only knows what it was told or has seen" is enforced by the interfaces, not by habit.
- **`Body`.** The engine hands an actor a snapshot (`State.body()`: position copy, heading, time left, total reward), not its `State` (which carries the world, the true spent flags and `fruits_taken`). `act(body)`, `keep_harvesting(body, ...)`, `View.body`.
- **Explicit grants.** `begin(task)` replaces `begin(world)` for memory and critic; `Task` gains `n_bushes` (a capacity, no positions). Components that start with the world's own knowledge (`FullKnowledge`, `OracleCritic`) are flagged `omniscient = True` and are the only ones `ComposedAgent` calls `grant(WorldKnowledge)` on (bush table, true values, reward function). The agent keeps no `world` attribute, and base classes store none. A learning critic or limited memory is never handed it. Zero-argument agent factories still work because the grant happens at `begin_session`. The `ids` argument of `Critic.value` stays: a bush id is what a participant also has (it can tell the bushes it has seen apart); the leak was the oracle reading `world.value` implicitly, and that is now a visible grant.
- **Interlude through the agent.** `ComposedAgent.begin_interlude(knowledge)` freezes the critic (carried over), starts a fresh memory for the Interlude's own bushes (the session's bush ids mean nothing there; the session memory is left as it was) and grants omniscient components the Interlude's table. At each trial the evaluator shows the agent both bushes as an observation, at the spawn pose, whatever its sensor, then calls `agent.choose_between(body, ids, rng)`. This removes the `memory.world_ids` flag, `_PairWorld` and the fake state. *Superseded (2026-11-16): `begin_interlude` was removed with the Interlude (tag `pre-cleanup`).*

**Why both bushes are always shown (the PI's call):** the trials are built so both are in view, and the Interlude is meant to test what was learned, not perception. Rejected: applying the percept in the Interlude with an unseen-bush rule (a narrow-cone agent would fail trials a participant could not).

**Unchanged on purpose:** `keep_harvesting` stays a callback during a `Harvest` (a second actor-to-engine channel besides the returned action); an agent-level percept override stays an explicit exception to "the sensor belongs to the environment". `begin_interlude` ends the session for that agent (an oracle's granted table is replaced).

**Verification:** the 40 fast-agent runs and a `plan_beam` world from the pre-refactor capture are bit-identical, and the Interlude scores (oracle and `nearest`, including per-type accuracies) are unchanged. New tests cover the `Body` snapshot, that only flagged components are granted knowledge, that components begin with a `Task` and the agent keeps no world, that every agent sees the pair whatever its sensor, the fresh Interlude memory leaving the session's untouched, the carried-over frozen critic, and an oracle granted the Interlude's table.


---

## Interlude commitment: the first bush harvested is the choice, and the other bush is hidden

**Problem:** the Interlude registered a choice only when a bush reached its full fruit count, so a participant could harvest part of one bush, release Space and switch to the other, which muddies the forced-choice measure.

**Decision:** unless `interludeSwitchPolicy` is Allow, starting a harvest (`HarvestManager.OnHarvestBoutStarted`) commits that bush as the choice and takes the other away; the default policy is **Hide** (the other bush shrinks away over `hideSeconds` = 0.4 s and is deactivated). The participant still holds Space until the chosen bush is finished, and the trial ends then (or on the time limit; a committed trial that times out still counts as that choice, a trial with no commitment still counts as none). `isHarvested` is set on the other bush at once, which `HarvestManager` already skips (no target, highlight or ring), so it cannot be switched to during the fade; no `RefreshTrees` is needed mid-bout.

**Rejected:** Allow-and-log (does not prevent switching; kept as a policy for comparison); Exhaust (reuses the spent look, but in the sessions "spent" means "you emptied it", so an unharvested bush looking spent could read as "that one was empty" and colour later trials; available as a policy); Lock (a visible but dead bush with no explanation, so Space seems to do nothing; available as a policy); committing on the first fruit (the PI chose the start of harvesting); an extra sentence in the Interlude instructions (the PI chose not to announce the rule). The policy is a `SessionConfig` field (order Allow 0, Lock 1, Exhaust 2, Hide 3, stored as a number in the manifest) so it can be compared in a pilot without code changes; it needs no regeneration.

**Data and tooling:** `choice_lock` event (note: `committed`, `locked`, `policy`); `interlude.csv` gains a trailing `locked_at` column. `scripts/replay.py` makes the locked bush unharvestable from the frame after the press that caused the lock (the lock is logged on the press frame), and `scripts/visibility.py` removes the locked bush `HIDE_SECONDS` after the event under Hide (it stays visible under Exhaust and Lock). `HIDE_SECONDS` mirrors the `InterludeManager.hideSeconds` default; change them together. The simulator is unaffected (agents pick between the pair directly).


---

## Motor costs: turning and key presses cost time, and every action must cost some

**Problem:** the simulator charged walking and fruit time only (plus a placeholder cost for `Look`). Turning with the mouse to face a bush and pressing W and Space are not free for a participant, so the agents were optimistic and a loop of zero-cost actions (`Look(0)`, `Explore` into a wall) could hang a whole run.

**Decision:** `scripts/costs.py` holds one set of constants and one function, `approach`, that the engine, `View.travel_times` and `PlannerActor` all call, so what an agent expects an action to cost is what is charged. A walk or a harvest costs turn + key presses + walking: turning to face the bush (`0.17 s + angle / 480 deg/s`, free under a 5 degree deadband when walking; in range it needs only enough turn to bring the bush into the harvest cone), a W press (0.2 s) before a walk, a Space press (0.3 s) before the fruits. `Look` costs the same turn formula. Fitted to the developer's debug logs (91 turns, 58 presses); the W press is a guess; none is participant data, so **recalibrate from real logs**. The decision time between actions (the median wait from releasing Space to pressing W was 0.65 s) is the agent's, not a motor cost, and is not modelled.
- Every action costs time: `Look(0)`, `Explore` of zero or negative distance and a bush id that does not exist are `ValueError`s; an action that still consumed nothing (zeroed constants) is a `RuntimeError`, so a session always advances. An `Explore` blocked at once still costs its turn and W press.
- The engine refuses `Harvest(j)` for a bush the agent's memory has never seen (before, a blind actor could walk to and harvest any id and its critic trained on a placeholder row).
- A wall and the clock cutting the same walking chunk no longer lose the unwalked time; the fruit loop tolerates the 1e-13 drift of repeated subtraction (300 fruits fit a 60 s session of 0.2 s fruits, as the planner predicts).
- `PlannerActor` tracks heading, leaves out bushes the critic values at zero or less (the bound assumed positive values and "exact" was not optimal otherwise), and its plan value again equals what the engine pays.
- `UtilityActor`'s fallback (nothing within `max_walk_time`) goes through the choice rule over `-time`, not a hard argmin, so likelihoods of choices stay defined.
- In an Interlude a non-omniscient critic is given `ids=None` (the session's ids are another table's); `Critic.update` bumps `version` after each refit of a critic that learns (overrides `_fit`), so subclasses cannot forget.

**Rejected:** a flat per-action decision time (not physical, and it would charge the same for a 1 degree and a 180 degree turn); counting a key press only when W was not already down (chained `Explore`s would be free to continue, and the engine would have to track key state); modelling turn speed per angle band (91 episodes support a line, not bands).

**Consequences:** the simulated totals and the Interlude scores change for every agent, so the baselines are stale; the tests run with the motor costs off by default (`scripts/conftest.py`, marker `motor_costs` turns them on) so that their timing is stated in walking and fruit seconds.


---

## The first learner: a delta rule on swappable features, with a swappable prior

**Decision:** `DeltaRuleCritic(features, prior, alpha)` in `scripts/agents.py`. Within a bush the state does not change and nothing is bootstrapped, so TD(0) is the Rescorla-Wagner delta rule: `value(x) = prior + w . phi(x)`, and after each bush `w += alpha * (bush mean reward - value(x_bush)) * phi(x_bush)`.
- **Learns per bush, not per fruit** (PI: a per-fruit timescale is too short for plausible human updating; leave/peek decisions are the fruit-timescale part and belong to the actor, reading `memory.rewards`). `Critic.update_on` ("fruit" by default, so existing critics are unchanged; "bush" here) decides when `ComposedAgent` calls `update`; the engine calls `agent.end_visit(j)` when a harvest bout ends (empty, left, or clock out). The critic learns from `Memory.bush_stats()` (fruits taken, mean, within-bush variance of each bush; only the mean is used for now, the variance is there for later).
- **Features are a swappable object** (`Features`: attributes -> unit-length vector, so `phi . phi'` is a kernel). `RBFFeatures` first: Gaussian bumps per attribute (additive, default) or on the joint grid. SSP features are the planned next implementation; the additive form matches the reward function's structure (a sum of per-attribute terms) and avoids learning 3-D conjunctions from ~10 bushes.
- **The prior is a swappable object** (`Prior`). `NeutralPrior(initial=1.0)`: a small positive number before any bush is done (any positive value gives the same rate-utility ranking), then the mean of the bush means. The features learn deviations from it; where they say nothing the agent falls back to it. So the first bush teaches only the baseline. An optimistic prior would be an exploration mechanism: not built.
- **No uncertainty or novelty in the critic** (`sd = 0`). Novelty, uncertainty bonuses and exploration belong to the actor (PI), computed from memory; the `(mean, sd)` interface is unchanged.

**Known behaviour, not a bug:** with one visit per bush, unit-norm additive features overlap strongly (two bushes that differ in one attribute still have kernel ~0.67), so one pass of the delta rule is order dependent, under-scaled for alpha < 1 and can overshoot at alpha = 1 (with two bushes the poor one can end up above the baseline). It is the floor of the learner ladder on purpose. A one-off check on 8 worlds with the session durations overridden (S1 at 90 s, S4 at 150 s; not a baseline) gave delta_rate_10 333 / 1146 against nearest 261 / 981 and greedy_rate_10 (oracle) 406 / 1290, with the learned values correlating 0.95 / 0.92 with the true ones over all bushes. The agent has no exploring actor yet, so it only visits bushes its sensor has shown it.

**Rejected:** per-bush-id tables (cannot transfer to the Interlude's new bushes); a raw linear critic as the baseline (cannot represent peaked rewards; only worth keeping as a wrong-bias control); a novelty proxy in the delta-rule critic (it measures familiarity, not uncertainty, and exploration is the actor's).


---

## Results database: hash identity, labels at report time

**Decision:** simulated-agent runs go in a SQLite file, `results/results.sqlite` (repo root, flat, gitignored, separate from `ForagingData/`), keyed by fingerprints: a hash of each agent's resolved spec, of the environment (session, resolved session parameters, overrides, percept, kind, motor costs), and of the engine code (plus a separate hash of `agents.py`, the git commit and a dirty flag). Per-seed episode rows make paired comparisons possible and make "look up before running" cheap, so stale results are recognized by hash instead of being re-run or trusted. The conventions and best practices are in CLAUDE.md ("Results database").

**Names:** the PI's reports are written by Claude, so human-readable names carry no weight. Identity is the spec hash; a label is generated at report time from only the fields that differ among the agents in a table; experiments are referred to by a free-text `tag`. This lets the naming convention change later without a migration.

**Rejected naming schemes (brainstormed):** fixed slots (`greedy-rate.delta.rbf.neutral.fullmem`: sweeps give identical names), key-value tokens (long, order drifts), family name plus differences from a default (short, but a name's meaning changes when the default does), a short human-chosen name plus hash (carries no information), policy+learner pairs (hide prior and memory), and slots plus numeric suffix (`...~a0.2`; the best stored-name option, dropped because generated labels are always the minimal distinguishing description).

**Hash of the resolved spec** (defaults written out) rather than of the non-default parameters only: stricter, so adding a parameter to a component rehashes every agent that uses it, handled by a re-hash migration from the stored spec JSON. The alternative (hash only non-defaults) keeps old hashes when a parameter is added but lets a changed default silently change behavior under the same id.

**Not stored (PI's call):** action traces (add a separate table later if behavior analysis needs them), committed summary exports (a session can re-derive them from the file), human data (a separate scheme), and derived metrics (the performance metric is a TODO(PI), so raw scores are stored and the metric is computed at query time).

**Step 1 built (agent specs, no database yet):** `scripts/specs.py` (`Component`, `spec_hash`, `build`, `flatten`, `labels`), with every memory, critic, features, prior, choice rule, actor and percept in `agents.py` / `perception.py` deriving from `Component`; `ComposedAgent.spec()` / `spec_hash()` and `agents.build_agent(spec)`. The constructor arguments are captured automatically (the outermost call, defaults resolved), so a new component needs no spec code; only a class that substitutes a default for `None` (`DeltaRuleCritic`, `UtilityActor`) overrides `params()`. The registry's old names (`nearest`, `greedy_rate_15`...) are unchanged: they are factories, and their specs are derived. Numbers are canonicalized by value (`10` = `10.0` = a numpy float) so the same agent never gets two hashes; a component holding a function or an array has no spec (a `UtilityActor` must name its utility), and the `type` key is reserved. The hash of `nearest` is pinned in `test_specs.py`, so adding a parameter to a component fails loudly until the pin is updated on purpose.

**Step 2 built (fingerprints, `scripts/fingerprint.py`):** the environment hash covers only the SessionConfig fields the simulator reads (`SIM_FIELDS`, 39 of the 110), not the whole asset: hashing everything would give a new "environment" every time the PI tweaks a volume or colour in the Inspector, which is normal churn. The list is not curated by hand: a (slow) test traces which fields a run reads (sessions P, S1, S3, S4, an exploring walk, an Interlude evaluation) through a recording namespace and fails when the code reads a field that is not listed, or a listed one that nothing reads. The world seed is excluded (seeds are the rows of the results), and so is the agent. The environment dict also carries the overrides (readable), the run's percept override, kind (session or Interlude) with `n_samples`, the Interlude asset's own hash, and the motor-cost constants. Code is two hashes, engine (`sim`, `costs`, `perception`, `world`, `interlude`) and agents (`agents`, `specs`), so editing an agent does not make every engine result look stale; both are of file bytes, so a comment edit is a false alarm rather than a missed change. Rejected: a version number kept by hand (forgotten), hashing the whole Python import graph (a test file or a helper unrelated to the engine would count), and recording only the git commit (the tree is usually dirty).

**Step 3 built (`scripts/results.py`, `sim.py --record --tag`):** SQLite at `results/results.sqlite` (gitignored). An episode is unique on (agent, environment, code version, seed); `record_run` looks the seeds up and computes only the missing ones. Choices that are not obvious from the schema:
- **Code versions are keyed by the two hashes only**, not by commit: identical hashes are identical code, so a later run on a clean commit upgrades a dirty record's commit and flag (never the reverse), and results are not recomputed because the commit moved.
- **`run_episodes` links a run to every episode it used, computed or reused**, so a tag finds exactly what that call saw; `episodes.computed_by` says which run paid for it. Rejected: one tag per episode (a re-analysis under a new tag would then have to recompute or lose its seeds).
- **An Interlude episode is the session plus the Interlude** (the Interlude needs the agent's session), stored in one row; `n_samples` is part of the environment, so 5 and 200 samples are different records. Per-trial-type accuracy is in `episode_types` (a table, so a new trial type needs no new column).
- **A cut-short run keeps its episodes** (linked, `seeds` rewritten to what was done, `[interrupted: ...]` in the note) instead of rolling everything back, since a 100-seed sweep stopped at seed 90 is worth keeping; `delete_run` is the only removal and is for runs that never should have been recorded.
- Editing `sim.py` for anything, even the command line, changes the engine hash and so starts new records: the false alarm is the safe error, and a result worth keeping across such an edit is re-derived by running it again.
- `agent_params.value` has no declared column type, so numbers stay numbers (`value >= 0.5` works) and booleans are stored as 0/1.

**Step 4 built (`scripts/analysis.py`, `specs.labels` revised):** the helpers refuse to compare what is not comparable instead of quietly pooling it. `select` demands one environment and one code version per (agent, seed) and raises with what to narrow by; the default is the current engine hash, and a stale or dirty selection carries notes that a report repeats. Paired differences use only the seeds both agents have. `component_effect` matches agents on every spec parameter outside the factor's path and averages the paired differences of each matched group, with the standard error across groups; an unmatched agent (it differs in two things) is not compared, which is the point: a table of unlike agents cannot say which component helped. A factor's level is its whole sub-spec (so `critic.features` compares RBF with SSP whatever their own parameters). Labels (`specs.labels`) now omit the parameters of a component whose `type` differs (the type says it) unless two agents of the same type disagree on them, because listing every differing field made a table of unlike agents unreadable. The metric is chosen at query time; only `gap_closed` is provided, flagged as a convenience, since the performance metric is a TODO(PI).

---

## Interlude random mode (humans and simulation), 50-trial agent Interludes

**Problem:** the designed Interlude (contrast / graded / extrapolation, 5 trials) saturates: in S1 the oracle and the delta-rule learner both score about 1.0 on contrasts and extrapolation, and `nearest` scores above chance on contrasts because the ignored-feature check counts either answer. It cannot tell a good learned value function from a better one.

**Decision (PI):** a `random` mode of the same generator: independent uniform shape and colour for the two bushes, moisture from the terrain at the placement as always (the placement is a random valid site; no moisture-relation search, so the pool is 40 000 placements instead of 500 000 and a world takes about 1 s instead of several), pairs closer than the tie tolerance redrawn (always a correct side), sides balanced, geometry unchanged. Scoring is accuracy only for now; regret, a per-trial table and a normalized measure are deferred to a possible later mode. The stimulus is available to humans too: `SessionConfig.interludeMode` (enum `Designed` 0, `Random` 1, logged in the manifest) is read by `scripts/interlude.py`, not by the game, which only plays the generated file (so the sidecar format is unchanged; random files carry `"mode": "random"`, designed files are byte-identical to before). Only the five Interlude assets got the field (Designed); Python treats an asset without it as designed, and the explicit `mode=` argument (`sim.py --interlude-mode`) overrides the asset.

**Trial count:** 50 for agents via the existing `interlude_trial_count` session override, which is part of the environment hash. This is a deliberate exception to the earlier rule that sim-only Interlude variants are rejected (a person would not sit through 50 trials of about 10 s): the generator, geometry and scoring are the same, only the count differs, and the override is recorded with every result. Human assets keep small counts.

**Plumbing:** `interlude_mode` is a field in `SIM_FIELDS` and, for an Interlude run, an explicit key of the environment (`environment(..., interlude_mode=)`, `record_run(..., interlude_mode=)`, `sim.py --interlude-mode`), so designed and random runs never share a record. The Interlude cache in `sim.get_interlude` now ignores `session_duration` (it cannot change an Interlude), so sessions of different lengths share one Interlude per seed. First timing: 5 seeds x 3 agents with 50 random trials took 8 s in total; in that small sample `nearest` scored 0.46 (chance), the learner 0.92 and the oracle 1.00.

**Per-fruit events for agents (schema v2, `episode_fruits`):** the engine's `Result.fruits` lists `(t, bush, k, reward, running_total)` for every fruit an agent takes, and `record_run` stores them (about 200 rows per 90 s episode), shaped like the human `fruit` rows in `events.csv` (`t`, `tree_id`, `k`, `reward`, `running_total`) so one analysis can read both. `t` is the session time at the moment the fruit is taken, after its harvest interval (the loop subtracts the interval, then pays the reward). Reward rate, cumulative reward and smoothing (binning or low-pass) are computed from these at query time, so no bin width is fixed in the database. Rejected: stored time bins (fix a resolution), and re-simulating on demand (the result would not be keyed to the code and environment it came from). Not stored: positions, headings or any other action (the "no traces for now" call stands; a visit sequence is recoverable from the bush column). Episodes recorded before this schema (engine hash `a616...` and earlier) have no fruits and are stale by hash anyway; opening a v1 file copies it to `<db>.bak-v1` and adds the table.

**Update: the five Interlude assets are set to Random (for human testing):** `interludeMode: 1` on P/S1-S4 `_Interlude`, human trial counts unchanged (3 practice, 5 otherwise), and the committed `*.interlude.json` regenerated (`scripts/interlude.py P_Interlude S1_Interlude ...`). To go back, set the field to Designed and regenerate. Consequences: `sim.py --interlude` without `--interlude-mode` now follows the asset (random); the designed-stimulus tests force `mode="designed"` and the freshness test regenerates with the asset's own mode. Earlier simulation records are unaffected because each Interlude environment records its mode explicitly.

**Reward-rate curves (`analysis.reward_rate_curve`, `plots.plot_reward_rate`):** computed at query time from `episode_fruits`, so the smoothing is a choice of the analysis, not of the record. Two smoothers, both PI-endorsed defaults: fixed bins (rate = reward in the bin over the bin's length, so a shorter last bin is not undercounted) and a zero-phase Gaussian low-pass of the fruit impulse train on a 0.1 s grid, normalized by the filter's response to a constant so the rate does not sag at the session's edges. Rejected: a causal (exponential) filter as the default, because it lags every feature of the curve by about its time constant and the time axis is the point of the plot. The interval is a t-interval of the mean across seeds, unpaired between agents (a paired figure belongs to `table`). Figures use the dataviz palette's first slots in fixed order with the legend plus end markers (aqua is below 3:1 on the light surface, so the legend is the required relief), the footer states the engine hash, environment, dirty flag and tag, and the file goes in `results/` (gitignored).

First 10-seed trial (tag `rate-trial`, S1 at 90 s, dirty tree, engine `9e9e8eac88b6`, not for citation): the oracle greedy agent is flat at about 4.5 reward/s, `nearest` flat at about 3, and the delta-rule learner starts near `nearest` (about 2.5 to 3) and climbs to about 4 by 35 to 40 s, i.e. the expected learner signature. Ten seeds leave wide bands, and the `nearest` curve oscillates with a period of about 15 to 20 s that a 100-seed run will show whether it is real.

**Checkpoint Interludes (learning curve from one session per seed; schema v3):** `run_episode(..., checkpoints=[t, ...])` keeps a deep copy of the agent as it was at each session time, to be scored on the Interlude as if the session had ended there. The copy is taken just before the first thing that changes the agent after time `t` (a reward, or the end of a visit: `_Checkpoints.before_update`), because that is the only way its learned state can change; a time with no later update (the agent stopped, or it is the session's end) gets the final state. Verified against the real thing: the snapshot at `t` has the same critic weights as an agent that ran a session whose length is `t`. This is the PI-endorsed shortcut and it is valid only because a non-planner's behavior up to `t` does not depend on the session's length, so `Actor.deadline_dependent` (True for `PlannerActor`) makes `run_episode` refuse checkpoints; **when a planning or otherwise deadline-aware learner is built, this shortcut is to be abandoned for it and sessions of different lengths run instead** (the cache already ignores `session_duration` so they share an Interlude). The checkpoint times are part of the environment hash (a different set is a different environment), the scores go in `episode_checkpoints(episode_id, t, interlude_trials, interlude_accuracy, interlude_bonus)`, and by-trial-type accuracies are not kept per checkpoint (accuracy only, as decided for the random mode). Rejected: snapshots taken at the next action boundary (a bout of up to ~3 s of learning would leak into the earlier checkpoint) and one session per duration as the only option (10 to 100 times the compute).

First 10-seed trial (tag `learning-trial`, S1 at 90 s, random Interlude with 50 trials and 20 samples per trial, checkpoints 0 to 90 s, dirty tree, not for citation): `nearest` 0.48 at every checkpoint (chance), the oracle 1.00, the delta-rule learner 0.48 at 0 s, 0.54 at 10 s, 0.80 at 20 s, 0.87 at 45 s and 0.92 at 90 s: a clean learning curve that saturates below the oracle.

**Cumulative reward replaces the reward rate as the default trajectory plot (PI):** in the 10-seed trial the rate curves are flat for the oracle and `nearest` and wiggle with the layout of the bushes (the `nearest` oscillation of about 15 to 20 s), which hides the learner's rise; cumulative reward integrates that out and ends at the episode's total, so every curve can be checked against the table. `cumulative_curve` therefore became the default of `analysis.py curve` (`--quantity rate` keeps the rate curve), with an optional paired advantage over a baseline agent (`--baseline`), which turns "the learner's slope increases" into a curve that is flat at zero until it starts beating the baseline and then rises. In the trial the learner tracks `nearest` for about 20 s, then pulls away (advantage about 60 at 90 s, against about 130 for the oracle). The `rate-trial` records were re-recorded after the engine hash moved (the checkpoint change); results identical. Ten seeds, dirty tree: not for citation.

**Reward-rate curves removed (PI):** `analysis.rate_curve` / `reward_rate_curve` (binned and Gaussian low-pass smoothing, `curve --quantity rate`) and the rate branch of the plot are deleted. The curves are too hard to read: the oracle and `nearest` are flat, the learner's rise is a few tenths of a reward per second inside wide bands, and any smoothing choice changes how the wiggle looks without making the learning easier to see. Cumulative reward and the paired advantage over a baseline (`cumulative_curve`) carry the same information and read directly; the Interlude learning curve (`checkpoint_curve`) carries the learning itself. `plots.plot_reward_rate` became `plots.plot_cumulative_reward` and `RateCurves` became `CumulativeCurves`. The earlier entry above describes what was built and why it was dropped. The 100-seed result stands: the learner's cumulative lead over `nearest` is about zero until roughly 28 s and then grows.


---

## Adversarial review: red-team against simplifier, an arbiter for disagreements, mutation testing as the evidence

**Problem:** the red-team review done by hand over several sessions found real defects (a replay that failed on every practice session, an engine that let blind agents harvest, planner results that were not optimal) and many gaps in the tests, but it was a one-off. The simplifier agent pushes the other way (less code). Run alone, each drifts: the red-team toward guards for cases that never occur, the simplifier toward removing the check that mattered.

**Decision:** `/adversarial-review` (the protocol is in `.claude/skills/adversarial-review/SKILL.md`, the arbiter's yardstick in `docs/REVIEW_POLICY.md`) runs the `red-team` and a dry-run `simplifier` in parallel on one diff, lets each answer the other's conflicting items once, and sends what is still disputed to an `arbiter`. Scientific design, the hash or meaning of stored results, and disagreements about goals are escalated to the person. The orchestration lives in a skill because subagents cannot spawn subagents. Nothing is applied until the person agrees.

**Evidence over opinion:** the red-team may report only findings it can demonstrate, and runs `scripts/mutation_check.py`, which mutates the changed lines (flip a comparison, swap + and -, off-by-one a constant, negate a condition, flip a boolean) in a scratch copy of the project and runs the tests that depend on the file; the survivors are leads for it to judge. On the first real run it flagged untested rules in the new motor-cost code (the sign of the turn, the 5 degree deadband), which the hand review had not.

**Rejected:** a hand-written mutant catalog (the patterns rot as soon as the code changes, as the first manual harness did); sending every item to the arbiter (cost, and most items are not in conflict); letting the arbiter decide scientific-design questions (CLAUDE.md reserves them for the person); letting the simplifier apply its small tier during a joint review (the point is that both sides argue before anything changes); a single reviewer with both hats (it argues with itself and always agrees).

**Cost:** two long reviews in parallel plus a short rebuttal each; the arbiter only on conflicts. For a small diff run one agent alone.


---

## An in-range harvest no longer turns the simulated view for free

**Problem (found by the first `/adversarial-review`):** `costs.approach` charged an in-range harvest only the turn needed to bring the bush inside the harvest cone (nothing when it was already inside), but `sim._harvest` still set the heading to the bush's full bearing, and `PlannerActor` copied that. Up to the canopy's angular radius plus `harvestMaxAngle` of turning was therefore free, and the next action measured its turn from a heading the player never took (a harvest at bearing 30 degrees followed by `Explore(0)` charged a 30 degree turn back that never happened). In the game harvesting does not rotate the camera.

**Decision:** `approach` returns the heading after the action: the bush's bearing when there is a walk (movement follows the view), otherwise the old heading turned only by the amount charged (unchanged when the bush was already in the cone). The engine and the planner both use it. Tests: `test_a_harvest_in_range_turns_the_view_only_as_far_as_it_is_charged`, and the planner's start heading and 20-trial plan-value tests.

**Consequences:** engine (`sim.py`, `costs.py`) and agents (`agents.py`) code hashes move, so earlier stored runs are stale by hash; simulated totals change slightly wherever a harvest was followed by a turn. Baselines in `docs/SCIENCE.md` are to be marked stale and re-run only when asked.


---

## Review of the engine-agent boundary (unit A): what changed and what was left

Found by `/adversarial-review --component` on the engine-agent boundary and time model; the reports and the reasoning are in the session's scratchpad, the outcomes here.

**Learning-curve checkpoints inside a visit:** a session that really ends mid-visit still calls `end_visit`, so a per-bush critic (`DeltaRuleCritic`, behind `delta_rate_10`) learns from that bush; the checkpoint copy was taken before that and lagged by up to one bush (10 of 36 checkpoints differed from a real shorter session on S1 at 90 s, Interlude accuracy about 0.4 points lower on average). `_Checkpoints.before_update` now applies `end_visit` to the copy when a visit with fruits is under way. Stored `episode_checkpoints` and the learning curve in SCIENCE.md predate this and are stale by hash.

**Observation after every turn (PI):** the view is now observed after the turn before a walk (an `Explore`, or a `Harvest` that walks) and after the turn of an in-range harvest, as after a `Look`: a human sees the new view at once. Before, a bush that was in the new view but dropped out of the cone within the first 5 units of the walk was never seen. Learner totals move on some seeds (paired difference about -3.5 +- 4.4 on 30 S1 seeds, not significant); oracle agents are unaffected.

**Bush ids are shuffled in the world file (PI):** the lattice enumerates sites in space order, so an id said where a bush was (corr(id, x) = 0.93; consecutive ids 44 units apart against 299 for random pairs), and every memory is sized to the bush count. `generate_world` now shuffles the finished bush table with its own stream (8, appended: the others are unchanged), so each bush keeps its attributes and rewards and only its id changes. The world files were regenerated; all stored results are stale. The Interlude files are unaffected (they use their own bush tables). The memory size still equals the world's bush count (an agent can read how many bushes exist); only the ids' meaning was removed.

**Deferred (PI):** after walking to a bush, floating-point rounding leaves the agent a hair outside its range in about 40% of cases, so harvesting the same bush again (after leaving early) is charged a W press the game would not need. No registry actor leaves a bush early, so no stored number is affected; the fix is one line in `costs.approach` (treat a sub-1e-9 walk as none) when the first such actor is written.

**Simplifications done in the same batch** (they move the hashes whatever is done, so they went in together): unused `State.world`/`State.history`, the empty `end_session` hook, `ComposedAgent.rng`, the no-sensor branch and the redundant position and depleted assignments in `_harvest`, `evaluate_n` (one test used it), the `getattr` guards in `run_episode` (only `ComposedAgent` runs), and the harvest cone's default angle now defined once (`costs.max_angle`). Kept on purpose: `_Walkable` stays lazy (building the terrain at session start would cost every episode, even those that never explore), the `world.percept` override level, and the CLI's non-`--record` comparison.

## The assessment battery (`scripts/battery.py`)

**Decision (PI):** one fixed battery for comparing agents: S1-S4 at their design durations, each with its Interlude, checkpoints at fractions of the session (0, 0.1, 0.2, 0.35, 0.5, 0.75, 1.0) so a learning curve has a common time axis, each agent fresh in every session (no carry-over: the sessions' reward functions differ on purpose; a curriculum variant that carries the critic is a separate battery for later), 10 seeds by default (noisy, scaled up when needed), no ceiling reference defined (scoring picks references from whichever agents ran).

**One pick per Interlude trial (`n_samples` 1):** the earlier default of 20 or 200 repeated picks estimates an agent's choice probabilities; a person gives one answer per trial, and the PI wants the spread over 50 trials to be comparable to human data, so the battery draws one. (Tie-breaking and softmax noise are then part of the measured variance, as they would be for a person.)

**Scores and plots are not defined by the battery.** Everything they need is stored (per-episode totals and times, Interlude accuracy at every checkpoint, per-fruit events), so reward gap closed, final accuracy, area under the learning curve, time or stops to a criterion and the cross-session mean and minimum can be written and changed afterwards without re-running. Two things cannot be recovered without a re-run, because they are measured while the agent is alive: the checkpoint times (their resolution) and the value-function fidelity (the critic's values against the true values on the Interlude's bushes); the PI chose to keep accuracy only and the seven checkpoints for now.

**Parallelism considered and deferred.** Measured per (session, seed): world 0.05 s, Interlude generation about 1.05 s (shared by every agent), session 0.01-0.03 s, seven checkpoint evaluations 0.3-0.45 s at 20 samples (about 0.03 s at one), on a 16-core machine. With one pick per trial the first full population (24 agents x 4 sessions x 10 seeds) is a few minutes serially, so no pool is built yet. If scale demands it: a process pool over (session, seed) tasks (each worker builds the world and Interlude once, runs every agent, returns rows; the parent is the only SQLite writer and checks what is recorded before dispatching), one numpy thread per worker, a test that parallel rows equal serial rows (all randomness derives from the world seed), and optionally an on-disk Interlude cache. Rejected: threads (GIL), one process per agent (repeats the Interlude generation).

**Figure layout: one panel per session, seaborn lines, the lowest agent as the advantage baseline (PI):** every figure is now a grid of panels (2 x 2 for S1-S4) drawn with `seaborn.lineplot` from the per-seed curves (mean and 95% bootstrap interval, `hue` = agent name; `plots.long_form` builds the DataFrame). The interval is therefore seaborn's bootstrap over seeds rather than the t-interval the numeric API (`cumulative_curve`, `checkpoint_curve`) still reports; with 10 seeds the two differ slightly and the bootstrap is a little narrower. The "advantage" baseline is no longer chosen by name: it is the lowest-performing agent of each session (lowest mean total reward), so panels can have different baselines and each panel names its own. A figure holds at most 8 agents (the palette); the 24-agent main population is plotted as five groups (`battery.GROUPS`), each including `nearest`, so colours mean the same thing within a figure and a group answers one question. Rejected: one panel with every agent (unreadable), colours assigned per panel (the same agent would change colour between sessions).

**Interlude pairs: travel times within 10 ms are a tie (`agents.INTERLUDE_TIME_TIE`):** the two bushes of an Interlude trial are built equal in the terms the harvest rules use (canopy-edge distance and inner-edge bearing), but turning to the *centre* of a wider canopy takes about 4 ms longer, and an agent whose utility includes travel time (`nearest`, and any rate-utility agent whose values tie, such as an untrained learner at checkpoint 0) picked the quicker bush every time, i.e. the narrower canopy. Where shape is rewarded the floor agent was therefore not at chance: in the first battery smoke run its Interlude accuracy was 0.71 (S2, shape peak) and 0.27 (S4, shape inverted), against 0.50 where shape is irrelevant, and the narrower canopy was the quicker in 50 of 50 (S2) and 49 of 50 (S4) trials. `View.equalize_times(candidates, tolerance)` now gives an Interlude pair that differ by less than the tolerance one common (mean) travel time, applied in `UtilityActor.choose_between`; values still decide when they differ, and a difference of 40 ms is still a real difference. After the fix `nearest` scores 0.49, 0.48, 0.48, 0.46 on S1 to S4 (before: 0.48, 0.71, 0.51, 0.31; 10 seeds each). Editing `agents.py` changes the agents-code hash, so the whole first battery was re-recorded as `battery-main-10-fixed`; the biased records stay under `battery-main-10` for comparison (do not mix the two tags in one selection).

## One actor default: rate utility within 15 s (PI)

**Evidence (battery `battery-main-10-fixed`, 10 seeds, S1-S4, oracle and learner, windows 6, 15 and 30 s):** the `rate` utility (expected reward remaining over the seconds to harvest it) was at least as good as `value` (expected reward remaining, ignoring distance) in all 24 comparisons. Best case for `value` was the tightest window: oracle 360 / 512 / 693 / 1108 against `rate` 400 / 571 / 818 / 1280 on S1-S4, and learner 291 / 377 / 524 / 997 against 323 / 431 / 598 / 1102 (10 to 15% lower). With 15 s or more, `value` walks across the map for the best-looking bush and falls below the blind `nearest` (learner 155 against 270 on S1 at 15 s, 88 at 30 s). The window hardly mattered to `rate` (identical for the learner at 6, 15 and 30 s; the oracle lost 1 to 2% at 6 s). Time has to enter the policy, and the ratio does it without a tuned threshold. The Interlude score does not depend on the utility (a pair's travel times are tied), so this is a reward question only.

**Decision:** the standard actor is `UtilityActor()` = `rate`, `max_walk_time` 15 s (ring 5 of bushes, in the middle of what was tested), and the window is no longer a factor. Defaults changed in `agents.py`: `UtilityActor`, `GreedyAgent` and `DeltaRuleAgent` default to rate and 15 s (they were value and no window, a trap); `NearestAgent` passes `max_walk_time=None` explicitly so the floor and its hash are unchanged; the registry gains `oracle` (`GreedyAgent()`) and `learner` (`DeltaRuleAgent()`). The main battery population shrinks from 24 to 14 agents (the 12-agent window x utility grid and the value learner are gone; the other parameters, cone against whole map, and choice noise stay), named `oracle`, `learner`, `oracle_cone`, `learner_fullmap`, `learner_alpha*`, `learner_len*`, `learner_joint`, `*_softmax*`.

**Kept, not removed:** the `value` utility and `max_walk_time` options stay in the code (they are used by the old registry entries and are documented negative controls), because a value-only agent with a tight window is a plausible model of participants who ignore distance, which human data may need to test. Removing them (about 60 lines, two parameters, eight tests, every agent hash) is deferred until the human data are in and the exploring actors are designed (a window might matter to an agent choosing among bushes it has not seen). An untried point: a window below 6 s or around 8 to 10 s could bring `value` closer to `rate`; a 50-seed check on the oracle would settle it if that matters.

**Records:** the earlier 24-agent battery stays in the database under the tags `battery-main-10` (before the Interlude tie rule) and `battery-main-10-fixed`; agents whose spec did not change (rate, 15 s) are the same agents under the new names, so a re-run only recomputes because the agents-code hash moved.

**Update (PI): the view cone is the default observer, and the parameter sweeps wait.** The knowledge check in the same battery (oracle and learner, cone against whole map) showed the cone as good as the whole map: oracle 400 / 571 / 818 / 1280 against 403 / 568 / 798 / 1261 on S1-S4, learner within noise (323 / 431 / 598 / 1102 against 330 / 440 / 557 / 1129). The default view cone has no distance limit, so what the agent can see trades off against how far it is willing to walk (the 15 s window) rather than being a separate constraint. All standard agents therefore see through the cone: `NearestAgent` and `GreedyAgent` take `whole_map=False` (the map comes from the sensor, `FullMemory`); `whole_map=True` keeps the full-information variant, and the registry's `greedy_*` entries and the planners remain full-information benchmarks. The standard `nearest` is now the cone version (a new spec hash; the old full-information `nearest` stays in the database under its own hash). The learning-rate, RBF-width, feature-form and choice-noise variants are not part of the main population: PI wants them investigated once the defaults are set, so they are separate populations (`learner-parameters`, `choice-noise`; `knowledge` keeps the cone-against-whole-map check). The main population is `nearest`, `oracle` and `learner` (3 agents), and each population is one figure group.

**The floor stays: cone `nearest` against whole-map `nearest` was noise (30 seeds).** In the 10-seed battery the cone-based `nearest` looked much stronger than the whole-map one on S3 and S4 (636 against 493, 1096 against 990), which would have meant the learner no longer beat the floor. With 30 seeds (0-29) the paired difference (cone minus whole map) is -1 +- 7 (S1), -12 +- 8 (S2), +22 +- 35 (S3) and +16 +- 28 (S4): seeds 0-9 happened to favor the cone (+144 and +107, per-seed sd about 190 and 155) and seeds 10-29 favored the whole map (-39, -29). The two agents choose different bushes (only 42% of the first ten visits coincide) but have the same statistics: visits, walk, turn and press time, hop length (about 20.5 units) and the true reward and moisture of the bushes visited are identical to within noise. So the standard floor is the cone `nearest` and nothing needs changing. A random-bush-within-15-s floor was also tried: it walks three times as far per hop (76 units) and scores 113 / 150 / 215 / 398 on S1-S4, so it measures whether moving efficiently matters, not whether value knowledge does; `nearest` is the right floor for "does learning pay" because it spends time as efficiently as the informed agents do.

**Consequence for the battery:** per-seed spread of total reward is large in S3 and S4 (sd 150 to 200 for `nearest`), so 10 seeds only resolve differences above about 100 reward; S3 and S4 need 50 to 100 seeds before the learner against `nearest` can be called. With 30 seeds the learner leads `nearest` by +44, +65, +9 and +68 on S1-S4 (335 / 421 / 592 / 1137 against 291 / 356 / 583 / 1069); `nearest` reaches 74% (S3) and 86% (S4) of the oracle (793 and 1243). In S3 the learner visits bushes of mean moisture 0.50 (as `nearest`) against 0.78 for the oracle even though its Interlude accuracy is 0.84: a lead for exploring actors and for the 15 s window in the terraced sessions (not yet checked: the learner's critic could be inspected).

## Figure colours: a colour-blind-safe glasbey palette, a linestyle per agent, at most 5 agents per figure (PI)

**Rejected: the dataviz palette and the library defaults.** Measured as the smallest perceptual distance (CAM02-UCS) between any two of the first
five colours under simulated deuteranopia, protanopia and tritanopia (severity 100, the worst case), the old `SERIES` and most library defaults
(seaborn `deep`, matplotlib `tab10`, Tableau 10, Plotly, ggplot2) have a pair that nearly merges (distances of 1 to 4 for some vision type).
Okabe-Ito and Tol bright are better (about 7 to 12) but looked samey to the PI. **Chosen:** `glasbey.create_palette(5, colorblind_safe=True,
cvd_type="deuteranomaly", cvd_severity=100, lightness_bounds=(30, 80), chroma_bounds=(30, 90), grid_size=48)`, extended to 8 with
`glasbey.extend_palette` so the first colours never change (worst pair about 14 for the five). A palette optimised purely for the worst pair
scored about 35 but was rejected on appearance (a scientific-visual choice, the PI's).

**Linestyle as a second channel.** Colour alone separates about five lines for colour-blind readers, so each agent also gets matplotlib's named
linestyles (solid, dashed, dash-dot, dotted, plus a dash-dot-dot); slots 6 to 8 have extra dash patterns. Seaborn's own dash cycle was rejected
(patterns too close to tell apart), as were plotly's long dashes (they break crowded lines into fragments).

**Limit.** `plots.MAX_DISTINCT = 5` warns above five agents per figure (the evidence for a cut-off is indirect: Conover's 5 to 8 colour-coding
ceiling and the category-count effects in Tseng et al. 2023; none is specific to line charts). The palette still holds 8, the hard error. The
`learner-parameters` and `choice-noise` populations have 7 agents and so warn; splitting them is left to the PI.

## Figure size and fonts follow evidence_integration (PI)

`plots.MODES` copies the sizes of the PI's evidence_integration project (`utils/plot_style.py`, `scripts/make_figures.py`): a paper figure is 6.5 in
wide (a letter page's `\textwidth`) with 9 pt text, a presentation figure 10.6 in wide with 15 pt text, so the same figure reads the same next to
that project's. Heights are foraging's own (`panel_height`, `extra_height`), since a 2 x 2 grid is not a single panel. **Not adopted:** SVG output
(foraging keeps PNG), `constrained_layout` (the title, subtitle, legend and footer are placed in inches from the font sizes and `tight_layout` fits
the panels between them; `suptitle` is not used because `tight_layout` reserves room for it), and its `font.size` defaults of the seaborn notebook
context (replaced by the mode's sizes).

## Learner parameter scans: learning rate, RBF width, number of centers (100 seeds, S1-S4, dirty tree, tags `scan-alpha`, `scan-length`, `scan-centers`)

One parameter at a time around the standard learner (alpha 0.5, RBF length 0.3, 8 centers, rate utility within 15 s, view cone); `nearest` and `oracle` are the floor and ceiling. Reward lead over `nearest` (paired mean, se about 3 to 13), Interlude accuracy at the end of the session in brackets, S1 / S2 / S3 / S4:
- **alpha** 0.1: +16 / +27 / +17 / +38; 0.3: +39 / +61 / +26 / +65; 0.5: +50 / +71 / +25 / +82; 0.8: +59 / +65 / +35 / +89. Reward rises with alpha (except S2, which peaks at 0.5; S3 differences are inside the noise), but **the Interlude accuracy and the learning-curve area hardly move above 0.3** (S1 area 0.62 / 0.64 / 0.63 / 0.63): the Interlude measures the ranking of values, and the reward needs their magnitudes, because the rate utility divides the value by time. Under-scaled values (small alpha, broad kernels) let travel time dominate, and the agent drifts toward `nearest`.
- **RBF length** 0.1: +47 / +106 / +59 / +75 (accuracy 0.84 / 0.88 / 0.81 / 0.90); 0.3: +50 / +71 / +25 / +82 (0.91 / 0.78 / 0.87 / 0.94); 0.5: +28 / +38 / +19 / +56; 0.7: +13 / +20 / +11 / +22 (accuracy 0.94 / 0.74 / 0.88 / 0.94). Narrow is best where the reward is a peak (S2) or steps (the S3 terraces), middling in S1 and S4, but narrow is slower to learn (S1 area 0.49 against 0.63; time to 0.8 accuracy 0.61 of the session against 0.29), and broad kernels reach the highest accuracy in S1 and S4 yet give the smallest reward lead. No single width is best in all four sessions.
- **Number of centers** 4 / 8 / 12 / 16: identical within noise (S1 +52 / +50 / +48 / +48, S2 +70 to +73, S3 +25, S4 +80 to +82). At length 0.3 the kernel is already smoother than even 4 centers, so the parameter does not matter there; it may matter for narrow kernels (length 0.1 is below the 8-center spacing of 0.14), untested.
- **S3 stays weak under every setting**: the best learner there (length 0.1) closes 0.26 of the nearest-to-oracle gap, the standard one 0.11. Learning parameters do not fix it, which points at exploration and the window, as suspected.
- Not scanned (PI): feature form, number of passes, choice noise. Follow-ups suggested: a joint scan of alpha {0.5, 0.8, 1.2} and length {0.1, 0.15, 0.2, 0.3}, with centers 8 against 16 at the narrow lengths; the number of centers can otherwise be fixed.

## What a score is for: leads and diagnostics, no normalised ratios (PI)

**Question asked:** if the plots already carry the floor and ceiling lines, does a scalar score tell us anything new, or help optimisation and reasoning about mechanisms? **Answer:** a normalised ratio does not. Dividing every agent's lead by one per-session constant never changes which agent or parameter wins within a session; it matters only when averaging across sessions, and then the choice of aggregator (mean, pooled, minimum) is a value judgment. The per-world version is unusable where the oracle barely beats `nearest` (in about 15% of S3 and S4 worlds the gap is under 50 reward points, sometimes negative, and the per-seed ratio ranges from -1.5 to +2.2), and the oracle is not an upper bound (it is the true-value critic under the standard actor, not an optimal policy). What did help was: (1) the paired lead over `nearest` with its standard error, which plots cannot show (S3: +25 +- 12 looks like a tie in two overlapping bands); (2) two measures per agent, which exposed that reward rises with alpha while Interlude accuracy is flat (ranking against magnitude); (3) diagnostics that say why.

**Decision:** `analysis.gap_closed` and the `gap` column of `battery.scores` are removed. The scores are the paired lead in reward points (per session, with the four-session vector and its minimum for robustness), its exact split into **quality** and **efficiency** (reward = fruits x reward per fruit, so lead = F_floor (q - q_floor) + (F - F_floor) q: better bush choice against more fruits taken), the final Interlude accuracy, and the speed of learning (area under the chance-corrected accuracy curve over normalised time, and time to 0.8 accuracy). Normalised ratios may come back only for two uses: placing a participant in their single world (lead divided by the session's expected oracle lead, a constant) and acceptance thresholds on task design.

**Policy changes and the references (kept for later):** `nearest` is today both the fixed floor and the blind version of the standard actor (with equal values the rate utility ranks by travel time). For a new policy pi (exploration bonus, other window, softmax) the matched references are pi with a constant critic and pi with true values, so a critic's contribution is separable from the policy's; scores must name their reference agents. In the Interlude an exploration bonus should be off (the critic is frozen, nothing can be learned there) while choice noise stays, and the oracle with the same choice rule is the accuracy ceiling. Value fidelity (the critic's values against the truth) and per-trial results were considered and not stored: the decomposition above needs only what the database holds.

## Why the S3 learner knows the ranking and still earns little: the online delta rule under-scales values (40 worlds, standard learner)

**Observation:** the standard learner has Interlude accuracy 0.87 on S3 but a reward lead of only +25 +- 12 (about 11% of the oracle's lead), and its quality gain (+30) is a tenth of the oracle's (+270).

**Not the sampling.** The learner's visited bushes are spread evenly over the four moisture levels (25 / 24 / 27 / 23% dry to wet; `nearest` 24 / 26 / 25 / 25%), while the oracle concentrates on the wet level (65%). So the critic is trained on all four plateaus; exploration of moisture values is not what is missing.

**It is the size of what the critic learned.** Predicted change in value over the attribute range (others at 0.5), true value in brackets: moisture +0.24 (2.70), colour +0.56 (1.35), shape +0.02 (0). The ranking is right, the magnitudes are 9% (moisture) and 41% (colour) of the truth. Interlude accuracy is invariant to a common scale on the values (0.88 on pairs with equal moisture, 0.84 on pairs more than 0.2 apart in moisture), but the actor is not: the rate utility divides value by seconds, so values compressed ten-fold are dominated by travel time and the agent behaves like `nearest` (same moisture shares as `nearest`). This is also why reward rose with alpha in the scan while accuracy did not.

**The data are enough; the learning rule is the limit.** A batch ridge fit of the same features on the same bushes (about 25 in S3) recovers moisture +1.60 and colour +1.05 (S1: colour 2.10 against the online 0.86 and the true 2.70; S4: moisture 0.92 / colour 2.14 against the online 0.12 / 1.22, true 1.35 / 2.70). One pass of unit-norm LMS on spatially ordered samples under-fits by a factor of 2 to 10, worst for moisture (regional, so consecutive samples are correlated and overlapping kernels interfere).

**Consequence:** improving the critic comes first (passes over the experience per update, a batch ridge or Bayesian linear critic, per-attribute feature scaling), before changing the task or the exploration. Whether exploitation of the wet terraces is then limited by the 15 s window or by exploration is open (the oracle reaches the wet level under the same window and cone). Interlude accuracy alone hides calibration: a calibration slope (critic values against true values on the Interlude's bushes: 1 calibrated, 0 uninformative) would show it directly; it is not stored (needs a schema change and a re-run), which is now worth reconsidering.

**Test of "the terraces limit learning": S3 with the terracing removed (100 seeds for rewards, 40 worlds for critic slopes; tags `s3-continuous`, `s3-continuous-fine`; overrides only, no assets changed).** `moisture_terrace_levels=0` keeps the S3 reward function, elevation scale (20) and the long wavelength of its moisture field but makes the values continuous; the second variant also uses the S1/S2 noise frequency (`terrain_noise_frequency` 2.0, wavelength about 50 units). Paired reward lead over `nearest` (quality part), final Interlude accuracy, and the learner's moisture slope as a share of the true change over the range (batch ridge on the same data in brackets):

| | oracle lead | learner lead | learner accuracy | learner moisture slope |
|---|---|---|---|---|
| terraced (S3) | +231 (+270 quality) | +25 +- 12 | 0.87 | 9% (59%) |
| terracing off | +130 | +13 +- 7 | 0.91 | 2% (48%) |
| terracing off, fine field | +83 | +25 +- 4 | 0.91 | 15% (59%) |

- **The hypothesis is not supported:** removing the terraces does not improve the online learner's moisture learning (2% in the coarse continuous field, 15% in the fine one, against 9% terraced), and its reward lead does not grow (+13, +25 against +25). Colour is learned at 42 to 44% in all three. The batch ridge recovers 48 to 59% of moisture and 77 to 80% of colour from the same bushes in every variant, so the data are not the limit; the one-pass delta rule under-scales in all of them.
- **What the terraces do change is the headroom.** The oracle's lead falls from +231 (terraced) to +130 (continuous, coarse) to +83 (continuous, fine): large uniform wet plateaus are what make S3 rich, and reaching them is the job. The learner closes about 10% of the oracle's lead in the two coarse fields and about 30% (25 of 83) in the fine one, like S1 and S4: where good bushes are near, its under-scaled values cost less. So the coarse moisture field is hard for the learner because the reward is in migrating across the map, not because it sees four levels.
- In the continuous coarse field the learner's visited moisture is narrow (middle quartiles 47% / 44%, sd 0.11), against an even spread over the four terraces (sd 0.19): terraces actually give the critic more moisture variation to learn from.
- **Suggested next test (not run):** a `gain` on the critic's learned deviation from its baseline (value = baseline + gain x w.phi). If the reward lead rises with the gain while the ranking is unchanged, calibration is the bottleneck, which would show it causally without changing how the critic learns.

## Gain scan: calibration is a bottleneck in S3, but the best gain differs by session (100 seeds, tag `scan-gain`)

`DeltaRuleCritic(gain=g)` reads out value = baseline + g x (learned deviation); learning is unchanged (same error, same weights for the same data; a test checks this and that the ranking of bushes is unchanged). Reward lead over `nearest` (quality part, efficiency part), S1 / S2 / S3 / S4; final Interlude accuracy is flat in g (0.91 to 0.86, 0.78 to 0.74, 0.87 to 0.85, 0.94 to 0.93; the small drift is because a different gain visits different bushes):

| gain | S1 | S2 | S3 | S4 | mean | min |
|---|---|---|---|---|---|---|
| 1 | +50 (+57, -7) | +71 (+88, -17) | +25 (+30, -5) | +82 (+104, -22) | 57 | 25 |
| 2 | +64 (+84, -20) | +62 (+107, -44) | +70 (+94, -24) | +102 (+160, -58) | 75 | 62 |
| 4 | +62 (+106, -45) | -0.5 (+107, -107) | +97 (+159, -62) | +90 (+229, -139) | 62 | -0.5 |
| 8 | +44 (+120, -76) | -48 (+103, -151) | +128 (+222, -93) | +64 (+299, -235) | 47 | -48 |
| oracle | +110 | +209 | +231 | +178 | | |

- **S3 confirms the calibration hypothesis causally:** with the same learning, the lead rises monotonically with the gain (25, 70, 97, 128; quality 30 to 222 against the oracle's 270) and has not saturated at 8. Under-scaled values, not wrong ones, were what held the S3 learner back.
- **More gain is not better everywhere:** the quality part grows with the gain in S1, S3 and S4 (and the oracle's quality is +176 / +319 / +270 / +300), but the efficiency part falls faster (the agent walks farther for better-looking bushes and takes fewer fruits). The best gain is about 2 for S1 and S4, at least 8 for S3, and 1 for S2, where the quality stops improving at 107 (the learned peak is mis-shaped, accuracy 0.78) while the walking cost keeps growing: amplified errors. By mean lead across sessions gain 2 is best (75 against 57) and also has the best minimum (62 against 25).
- **Interpretation:** a gain above 1 acts as a smaller weight on travel time against reward in the rate utility (a willingness-to-walk parameter), which the oracle gets right for free because its values are calibrated; the learner needs the right scale per session. The principled fix is better scale learning (not applied: PI does not want the learner changed drastically yet); the gain is a diagnostic and a possible actor-side parameter.

**Window test: 15 s against 60 s for the learner (gain 1, 100 seeds, tag `scan-window`).** The results are identical to the digit on S1, S3 and S4 (lead +49.6, +25.3, +81.7 for both windows): the window never binds, because the learner's compressed values never make a bush more than 15 s away worth its travel time under the rate utility (the same finding as the 6/15/30 s grid before). Only S2 differs: +71 +- 6 at 15 s against +56 +- 7 at 60 s (quality equal, efficiency -16 against -30: the mis-shaped peaked function pulls it to far bushes). So at gain 1 a larger window can only hurt. The window may start to matter once values are calibrated (gain above 1), where over-travel is the failure (S4 gain 8: quality +299, efficiency -235); a window by gain 2 x 2 is the follow-up.

**Scratch check (not recorded; 60 worlds per session, session only): a fixed baseline instead of the running mean (PI's hypothesis).** The current `NeutralPrior` is a constant (1.0) only until the first bush is harvested and then the running mean of the bush means, so the learned weights fit residuals around a moving level. With a fixed baseline for ever (a scratch `ConstantPrior`), reward lead over `nearest` S1 / S2 / S3 / S4: running mean +51 / +71 / +25 / +80; constant 0: +20 / +66 / +22 / +19; constant 1: +67 / +93 / +67 / +103; constant 2: +66 / +79 / +59 / +109 (se 4 to 23). So a fixed baseline of 1 or 2 beats the running mean in all four sessions, while 0 is no better. The attribute slopes it learns hardly change (S3 moisture 0.25 -> 0.46 to 0.50 of a true 2.70; colour 0.57 -> 0.65 of 1.35), so this is not the gain mechanism: the level of the values lives in the weights, and unvisited regions revert to the fixed baseline, so bushes resembling rewarded experience are preferred over novel ones. Next: a recorded scan of constant baselines, and their interaction with the gain.

## Baseline scan: a fixed baseline beats the running mean (100 seeds, tag `scan-prior`)

`ConstantPrior(level)` (new component) keeps the baseline fixed for ever; the standard `NeutralPrior` follows the running mean of the bush means. Reward lead over `nearest` S1 / S2 / S3 / S4 (mean over sessions; final Interlude accuracy and learning-curve area in brackets for S3):
- running mean (standard): +50 / +71 / +25 / +82 (57; S3 acc 0.87, area 0.59)
- constant 0.1: +53 / +92 / +64 / +92 (75; S3 acc 0.80, area 0.39, t80 0.98)
- constant 1: +65 / +86 / +63 / +89 (76; S3 acc 0.86, area 0.52)
- constant 2: +62 / +75 / +64 / +94 (74; S3 acc 0.90, area 0.64, t80 0.29)
- A fixed baseline raises the reward lead in every session (S3 from +25 to about +64) and the minimum across sessions from 25 to 53 to 63. Constants 1 and 2 also learn faster (S1 area 0.67 / 0.69 against 0.63; S2 0.53 / 0.47 against 0.44; S3 0.52 / 0.64 against 0.59) while 0.1 gets its reward at the price of knowledge (slower, lower accuracy: S3 0.80, area 0.39), so about 1 to 2 looks best on both measures. The learned attribute slopes grow little (the scratch check), so the mechanism is the level living in the weights and unvisited regions reverting to the fixed baseline, not a larger scale of deviations.
- The earlier scratch check had a constant 0 doing badly (S1 +20, S4 +19); 0.1 does not. With a baseline of exactly 0 every unseen bush has utility 0, the rate utility ties, and the actor picks by bush id instead of by travel time; a small positive baseline keeps the nearest-first ordering. (I had predicted 0.1 would behave like 0: wrong.)
- S3 remains the weak session (+64 against the oracle's +231, a 28% share).
- Not applied: the default prior is unchanged (`NeutralPrior`); candidates are `ConstantPrior(1)` or `(2)`, possibly with a gain of about 2, not yet crossed.

## The learner's default prior is a fixed 0.1 (PI), and a 10-seed check of the new default

**Decision (PI):** `DeltaRuleCritic` defaults to `ConstantPrior(0.1)` instead of the running-mean `NeutralPrior` (which stays available). Reason: the scan showed any fixed baseline raises the reward lead (S3 from +25 to about +64), but larger constants (1, 2) act as an optimism bonus, i.e. a curiosity or exploration mechanism, which is to be reserved for the actor; 0.1 is small and positive, so the rate utility still ranks unseen bushes by travel time (a baseline of exactly 0 would tie them). The cost is slower, slightly less accurate Interlude learning (S3 accuracy 0.80, area 0.39 in the scan). The standard `learner` is now this agent (new spec hash); the old running-mean learner is `learner_meanprior` in the `scan-prior` population, and records made before the change stay in the database under the old spec.

**Minimal check (3 agents, seeds 0-9, tags `min-std`, `min-long`; noisy by design):** on the standard durations the new learner leads `nearest` by +40 +- 16 / +78 +- 14 / -6 +- 43 / +71 +- 39 (S1-S4), final accuracy 0.88 / 0.82 / 0.83 / 0.88, learning-curve area 0.50 / 0.53 / 0.41 / 0.54. On the same ten seeds the earlier running-mean learner scored 323 / 431 / 598 / 1102 and the new one 324 / 444 / 630 / 1168 (+1, +13, +32, +66), the direction of the 100-seed scan, and accuracy and area match the scan's 0.1 learner. Seeds 0-9 are a hard subset for the learner in S3 (`nearest` scores 636 on them against 567 over 100 seeds), so S3 needs 50 to 100 seeds before it can be called. With the longer sessions (S1 120, S2 120, S3 180, S4 180) the lead on the same seeds is +74 +- 21 (S1; +40 at 90 s), +78 (S2, identical to the 120 s run, as it must be), +6 +- 65 (S3; +33 quality gain against +6 at 120 s) and +76 +- 34 (S4; oracle +204). The S3 patch-size test and the 100-seed long-session run were cancelled as too long; the partial `long-main/S1` records stay in the database.

## S3 patch size: smaller terraces make S3 learnable (100 seeds, S3 at 180 s, terraces kept, new default learner; tags `s3patch-freq0.6/1/1.5/2`)

`terrain_noise_frequency` set the patch size of the moisture field (0.6 is the S3 asset: wavelength about 165 units); the terraces (4 levels), the reward function and the value distribution were unchanged (top-decile excess 1.61 to 1.63 and the value sd are the same at every frequency; overrides only, no asset changed). What the frequency changed in the world (20 worlds): the correlation of bush values 30 to 60 units apart fell from +0.53 (0.6) to +0.25 (1.0), -0.01 (1.5) and -0.09 (2.0); at 0 to 30 units from +0.72 to +0.62, +0.42, +0.26; the local spread over the global spread rose from 0.86 to 0.95, 0.98, 0.99.

Reward lead over `nearest` (868 / 849 / 851 / 860 in the four worlds), 0.6 / 1.0 / 1.5 / 2.0:
- oracle +312 +- 21 / +291 +- 14 / +271 +- 10 / +223 +- 8 (quality 374 / 368 / 368 / 345, efficiency -62 / -77 / -97 / -122)
- learner +98 +- 22 / +132 +- 16 / +150 +- 12 / +145 +- 10 (quality 117 / 158 / 181 / 182), a share of the oracle's lead of 0.31 / 0.45 / 0.55 / 0.65
- learner final Interlude accuracy 0.85 / 0.86 / 0.84 / 0.85 and learning-curve area 0.48 / 0.48 / 0.46 / 0.47: what it knows does not change with the patch size; what changes is how much of it pays.

**Reading:** the long, uniform patches were what kept the learner from using what it knew: with persistent moisture the good bushes are a migration away and the successive samples it takes are nearly the same level; with smaller patches (correlation gone beyond about 40 units) the best bushes are within a hop or two and the learner's quality gain rises from +117 to +182 against the oracle's +345 to +374. The oracle's lead falls (312 to 223) because its efficiency cost grows (it walks farther for the best bushes) while its quality is stable. The learner's gain levels off between 1.5 and 2.0, so about 1.5 (wavelength about 66 units) is enough; at 1.5 the share (0.55) is in line with S1 and S4 and the oracle still leads by +271 (32% of `nearest`'s 851). The longer session alone (0.6 at 180 s: share 0.31, learner +98) gave about the same share as 120 s (0.28), growing the lead in proportion to time.

**Not applied:** S3's asset is unchanged. A smaller patch size changes the look of the terraces (ground colour and height tiers) that participants see, which is a visual-channel change to be judged in the Editor and decided by the PI; if adopted, the world file must be regenerated (`scripts/world.py S3 --unity`) and S3's Interlude regenerated. S4 uses the same terrace parameters (moisture weight 1.5) and has not been tested.

**S3 set to frequency 2 and elevation 12 for a playtest (PI, 2026-10-26; temporary):** `terrainNoiseFrequency` 0.6 to 2 and `terrainMaxElevation` 20 to 12 on S3 and S3_Interlude (Unity CLI, then the S3 `.world` and `.interlude.json` regenerated; 372 tests pass, including the freshness checks). The elevation was lowered because at frequency 2 and elevation 20 the valley's median slope was 12.4 deg (99th percentile 63 deg) and 82% of the bushes within 150 units were hidden from the start by terrain (0.6 and 20: 4.6 deg, 37 deg, 41%). At 2 and 12 it is 7.7 deg, 50 deg and 68%: better, still steeper and more occluded than the design, and steeper than S1 and S2 (continuous moisture, no terrace ramps). The simulator's cone ignores terrain, so agent results do not include occlusion; the agent results for frequency 2 (S3 patch-size entry) used elevation 20 and are unaffected by the elevation (the simulator did not use it outside the Interlude placement checks; the opt-in `OccludedConePercept`, built later, reads it for line of sight, and the default cone still ignores it). A lower elevation (about 8) would bring the slopes nearer the design if the playtest finds them too steep.

**Adopted (PI, 2026-10-26): S3 and S4 use terrain noise frequency 2 and elevation 12.** After a playtest the PI judged S3 at frequency 2 and elevation 12 good (smaller terraces and the steeper terrain) and made it the default, with the same change for S4. `terrainNoiseFrequency` 0.6 to 2 and `terrainMaxElevation` 20 to 12 on S3, S3_Interlude, S4 and S4_Interlude (Unity CLI); the `S3_seed3.world`, `S4_seed4.world` and both Interlude files regenerated; 372 tests pass (the freshness checks included). The earlier "temporary playtest" status is gone. S4's world: 701 bushes, 175 to 179 per moisture level, valley slope median 7.6 deg (99th percentile 48.8), 65% of the bushes within 150 units hidden from the start. **Consequences:** every S3 and S4 result in the database made before this change was computed on the old terrain (frequency 0.6, elevation 20) and has a different environment hash, so new battery runs are new records and are not comparable with the old S3 and S4 numbers; the S3 patch-size test covers the sim effect at 0.6 to 2 (elevation does not matter to the simulator), but the effect on S4 and the whole battery on the new terrain have not been recorded yet. The simulator's view cone ignores terrain occlusion, which at this setting hides about two thirds of the nearby bushes from a person: an occlusion percept (the repo's `visibility.py` reconstructs what humans saw) is the way to model it (built since as the opt-in `OccludedConePercept`).

**Bush occlusion in `scripts/visibility.py` (PI request; terrain occlusion was already there):** `visible_bushes(..., bush_occlusion=True)` (default; `--no-bush-occlusion` on the command line) now also hides a canopy sample point when the line from the eye to it passes through another bush's canopy: an opaque half-ellipsoid centred on the ground at the bush's (x, z) with horizontal radius the canopy radius and vertical radius half the canopy height (the shape `Tree.ApplyAttributes` builds and the module already samples), the part of the ray inside it counting only above the ground. Only bushes that exist at that moment can hide another (in an Interlude only the trial's pair); the target's own canopy is skipped; a bush behind the target hides nothing. `visible_fraction` therefore drops for partly hidden bushes. Not modelled: translucent canopy edges, fruit, and a camera inside a canopy. Not hashed (`visibility.py` is not an engine file), so no result records are affected. Effect on a simulated person (25 random spots and headings in the S3 world of seed 3, bushes within 150 units in the 107 deg view): about 45 in the cone; terrain hides 10.8 (24%) on the old terrain (frequency 0.6, elevation 20) and 15.9 (35%) on the current one (frequency 2, elevation 12); other bushes hide a further 1.8 and 1.6 (about 4%); so about 33 and 28 are seen. The earlier "68% hidden from the start" counted all bushes within 150 units in every direction from the start point only, not the ones in view, and overstates the typical loss. The simulator's own view cone (`perception.py`) still ignores terrain and bushes; an occlusion percept built on this geometry was the next step (built since as `OccludedConePercept`, see below).


**`OccludedConePercept` in `scripts/perception.py` (PI request; opt-in, not the default):** the view cone plus line-of-sight occlusion with the geometry of `visibility.py`: a bush is seen when at least one of the 11 canopy sample points facing the eye lies in the horizontal cone and the line from the eye (session `eye_height` above the terrain's elevation grid) clears the terrain and every other bush's opaque half-ellipsoid canopy. The shared geometry (`SURFACE_RINGS`, `unit_directions`, `canopy_height_of`, `sample_grid`, `hidden_by_terrain`, `hidden_by_bushes`) moved from `visibility.py` into `perception.py` so that the simulator's observer and the reconstruction of what a person saw cannot drift apart; `visibility.py` imports it. Pass it as `percept=` (it is part of the environment hash through its spec); `ConePercept` stays the default observer, so the standard battery and every earlier record are unchanged. Not modelled: pitch (no vertical field of view), translucent edges, fruit. **Cost:** about 27 ms per look against 0.04 ms for the cone, because the 107 deg cone with no distance limit holds about 200 bushes (of which about 78 are seen on the S3 terrain), so occlusion runs are roughly an order of magnitude slower. `canopy_height_range` is read from the session parameters but is not in `fingerprint.SIM_FIELDS` (adding it would change every environment hash); an occluded run records the percept's spec but not that range, so a change to the range alone would not be seen by the hash (the default cone does not read it). Tests: `test_sim.py` (open ground equals the cone; a big bush hides a small one behind but not beside it; a ridge hides; never more than the cone in the real S3 world).

**Interlude elevation floor, `interludeMinElevationDifference` (PI, 2026-10-26; S3 and S4 at 3 units):** in the random mode a trial's two bushes must stand on ground that differs in elevation by at least this many world units, so the terrain difference is noticeable. A SessionConfig field (default 0 = off), read only by `scripts/interlude.py` (a placement mask `apart` on the pool's nominal moisture difference times `terrainMaxElevation`, then a check on the final bush positions, which shift with the canopy radii); the game plays the generated file and needs no code. **Why:** sampled on the new terrain, two bushes at the Interlude's 28-unit separation differ by 3.8 elevation units on average and 15% almost not at all, and that does not depend on the bush distance (the terrain is already independent at 28 units; the mean moisture difference is 0.29 at 25 units and about 0.34 from 60 to 200). **Why 3 and all pairs:** 3 is about one terrace step (0.27 moisture = 3.2 units) and discards 43% of random placements (2 units: 30%, 4 units: 56%, nearly the same for any terrain variant tried); applying it to every pair, not only pairs on terraces, was the PI's choice, and S1/S2 are left alone because moisture does not affect their reward. **Rejected here:** longer walks or wider bush spacing (no effect); regional terracing (a smooth mask blending the continuous field into terraces) as the way to get larger differences: in a prototype (10 seeds, S3 settings) it changed neither the pair differences (0.325 to 0.328 for all variants, the same as the terraced field) nor the moisture spread, only the look and the steepness (median slope 11 to 13 degrees against 9 for the terraced field, which would need a lower elevation to keep the playtested feel); kept as an open option, together with uneven terrace levels. **Consequences:** every Interlude result for S3 and S4 is on a different pair distribution (the Interlude hash changes through `SIM_FIELDS`, which gained `interlude_min_elevation_difference`, so every environment hash changes, and the engine hash changes with `interlude.py`): S3/S4 Interlude baselines have to be recorded again, and the previous battery's S3/S4 accuracy is not comparable. The 100-seed `newterrain-long-100` results are of the unconstrained pairs.

**Range tolerance in `costs.approach` and `Memory.reward_rate` (PI request, first two engine prerequisites of the exploration policies):** `approach` now treats a bush within `RANGE_TOL` (1e-6 world units) of its harvest range as in range. After the engine walked an agent to `reach` from the bush the leftover `dist - reach` was a rounding error of about 1e-13 in 47% of walks (measured on 20,000 random placements), so a second visit to a bush the agent had left early was charged a walk's turn and W press the game would not charge; no actor left a bush early before, now peek-and-leave will. Pinned by two `motor_costs` tests (the arithmetic on random positions, and an engine run that returns to a bush left after one fruit and must pay only the Space press), both of which fail without the fix. `Memory.reward_rate(elapsed)` (and `View.average_rate()`) give the average reward per second so far from the rewards the memory holds (a forgetful memory would report the rate it remembers), for rules that compare a bush with the average rate; it needs the clock, so the actor passes the time elapsed. Hash consequences: `costs.py` and `agents.py` moved, so every record made before is stale for lookup (the simulated trajectories themselves change only where a walk used to end a rounding error short; agents that never revisit a bush are unaffected in behaviour). The known-and-deferred item about this in `docs/REVIEW_POLICY.md` is now fixed and can be removed.

**Decided and implemented (PI, 2026-10-26):** the Interlude evaluation of the new exploration actors is greedy: `choose_between` takes the argmax of the critic's value (random ties), whatever the actor's choice rule, so exploration noise never enters the Interlude and there is no history dependence to resimulate. This changes the Interlude accuracy of the existing Softmax agents (the `choice-noise` population), whose earlier records then differ. Curiosity bonuses are in units of a fraction of the running mean value. Area-restricted search is the adaptive-radius variant in attribute space, kept simple (a plain radius that grows with misses), because a richer rule would amount to a hand-built uncertainty-reduction mechanism.

**Exploration policies, step 4: the GP critic and the UCB, Thompson and hybrid actors (PI request; `scripts/agents.py`):** `GPCritic` is Gaussian-process regression of a bush's mean reward per fruit on its attributes, with a swappable `Kernel` (`RBFKernel(length_scale, additive)`: additive, the default, is the mean of one 1-D Gaussian kernel per attribute, matching the additive reward function and the delta-rule learner's features; joint is Wu et al.'s isotropic 3-D kernel). Each bush is one observation (the mean of its fruits, noise variance sigma^2 / n). **Everything the prior and noise need is estimated from the memory (PI):** prior mean = mean of the bush means so far (`prior_mean` fixes it), prior sd = the spread of the bush means beyond what the noise explains (at least `min_std` 0.1; needs three bushes), sigma^2 = the within-bush variance pooled over bushes with two or more fruits (at least 1e-4, Wu's value); before they can be estimated it falls back to `initial_mean` 0.1 (the delta-rule learner's baseline), `initial_std` 1.0 and `initial_noise_std` 0.3 (placeholders that do not read the task's `rewardStd`). Its uncertainty is the posterior sd of the function, not of a fruit, so the per-fruit reward noise is not mistaken for something to explore. Actors (all rate utility within the 15 s window; the Interlude is greedy, see above): `PosteriorActor(beta 0.5, temperature 0.05)` (UCB; registry `gp_ucb`) = rate of `mean + beta * sd`, chosen by a `RelativeSoftmax` (utilities divided by the best one, so the temperature means the same in every session; Wu et al.'s softmax on raw values is not scale-free); `PosteriorActor(beta 0, sample=True)` (Thompson sampling; `gp_thompson`) = **one posterior draw of the whole value function per decision** (a joint draw over the bushes in the walking window, via an eigen-decomposition of the posterior covariance, so neighbouring bushes move together), hard max; `PosteriorActor(beta 0.5, sample=True)` (the hybrid; `gp_hybrid`) = that draw plus `beta * sd`, hard max (Gershman 2018). Registry: `gp_mean` (the GP critic with the standard actor: no exploration), `gp_ucb`, `gp_thompson`, `gp_hybrid`; battery population `explore-posterior` (with the delta-rule learner, the floor and the oracle); the three posterior actors were first three classes and are one `PosteriorActor` since the review (Thompson sampling is exactly the hybrid at beta 0). Horizon-dependent temperature, the curiosity bonus, peek-and-leave and area-restricted search came next (below). **First impression (6 seeds, not recorded, standard 120 s S1 and 180 s S3 durations; reward lead over `nearest`):** the GP critic with no exploration beats the delta-rule learner (S1 +149 vs +84, S3 +208 vs +178), and each exploration actor earns less than that (S1 +100 to +104, S3 +115 to +171), as expected for a bonus whose payoff is learning, which the reward lead does not show: the Interlude accuracy and its learning curve are where they have to be judged. Hash consequence: `agents.py` moved again, so records of every agent made before are stale for lookup.

**Exploration policies, steps 1 to 3 and 5: softmax with a horizon, curiosity, peek-and-leave, area-restricted search (PI request; `scripts/agents.py`, all with the standard delta-rule critic so only the policy differs):** (1) `SoftmaxActor(temperature 0.05, horizon)`: the rate actor with a `RelativeSoftmax`; with `horizon` the temperature is `temperature * time left / session length` (floored at 1e-3), so choices are loose early and greedy at the end (Wilson et al. 2014); a horizon actor is `deadline_dependent`, and its checkpoints are within-session curves (below). (2) `CuriousActor(beta 0.3, kernel)`: a bonus `beta * m / sqrt(1 + n)` added to each bush's value before the rate utility, `m` the mean reward per fruit so far (`Memory.mean_reward`, so `beta` is a fraction of the running mean value) and `n` the sum of an `RBFKernel` between the bush and every harvested bush (attribute space only, no spatial novelty: PI decision). (3) The hedge is the same class with `peek_fruits` (the first version let the agent walk straight back to the bush it had left, because standing in its range it cost only a key press; the review found it and a bush left early is now excluded for the rest of the session, so every earlier peek result was of that loop) (default None = harvest to empty): after that many fruits it leaves a bush whose own rate (mean reward per fruit over the fruit time) is below `margin` times the average rate so far (`Memory.reward_rate`), the marginal-value rule; `beta=0` with `peek_fruits=2` is peek-and-leave alone. With 0.2 s per fruit against several seconds of walking, staying almost always beats the average rate, so the rule only releases the poorest bushes. (5) `AreaRestrictedActor(radius 0.5, growth 2)`: the adaptive-radius variant the PI chose: after each bush, a mean reward per fruit above the mean so far is a hit and anchors the search (restricts the next choices to bushes within `radius` of it in attribute space, Euclidean on [0, 1]^3); a miss multiplies the radius by `growth`; if no bush in the walking window is inside the radius the restriction is dropped for that choice. **Defaults were picked from a 16-seed scan (long durations, reward lead over `nearest`, not recorded), because first guesses were bad:** a softmax temperature of 0.1 (relative utilities) cost 50 to 100 points against the learner (S1 +21 against +73, S4 -19 against +79), 0.05 about 10 to 25, 0.02 almost nothing; a horizon softmax at 0.2 was worse still (S4 -109), at 0.05 to 0.1 roughly equal to the learner; area-restricted search at radius 0.3 with growth 1.5 was far worse than the learner (S3 -138, S4 -265, because it walks 108 s instead of 77 s: attribute neighbours are not spatial neighbours), at radius 0.5 with growth 2 still behind it on S3 and S4 (+76 against +152, +7 against +79), at 0.8 about level; the curiosity bonus at 0.1 to 1.0 left reward level with the learner on all four sessions (within +/-15), so whether it helps has to be judged in the Interlude, not in reward. These are first defaults to sweep, not results. Hash: `agents.py` moved again.

**Checkpoints of deadline-dependent agents are allowed (PI decision, 2026-10-26):** `run_episode(checkpoints=)` and `run_battery` no longer refuse an actor with `deadline_dependent = True` (the planners, the horizon softmax). A checkpoint is a deep copy of the agent at session time t, scored on the Interlude; for an agent that does not depend on the session's length that equals a shorter session, and for one that does it is the agent as it stood at time t of a session of the full length, which is the state a participant has at that moment and the only thing the Interlude at the end of a human session can be compared with. The curves of such agents therefore must not be read as "what a shorter session would have given" (run sessions of different lengths for that). Why it was safe to relax: the Interlude evaluation is greedy for every actor (above), so scoring a copy never replays exploration or depends on the history of the session. The refusal protected a claim, not a measurement, so the claim in the docs changed instead. No stored result changes meaning (these agents were refused before). `softmax_horizon` is in the `explore-noise` population. The flag stays, as documentation of which curves are within-session. *Superseded (2026-11-16): the checkpoints and the Interlude evaluation are gone (tag `pre-cleanup`); `deadline_dependent` no longer matters for them.*

**Matched critics: what makes the GP better than the delta rule (PI request; 30 seeds, long battery, tags `r30b-critic-ladder`, `r30b-scan-matched-noise`, and `r30-scan-alpha` for the delta rule's learning rate):** the GP critic got three options that switch its estimates off (`prior_std`, `noise_std`, `weight_by_count=False`) and a `FeatureKernel` (`phi(x) . phi(x')` of the delta rule's own RBF features, which makes the GP exactly Bayesian linear regression on those features). `weight_by_count=False` treats every bush as the mean of a full bush's fruits (noise variance sigma^2 / fruit count); a first version gave every bush the full per-fruit variance, which also made the fit about ten times more regularised and confounded the rung (its results, tag `r30-critic-ladder`, are superseded). **Ladder (lead / final accuracy / learning-curve area, S1 to S4):** learner +77/0.90/0.60, +88/0.83/0.55, +156/0.86/0.49, +106/0.89/0.51; `gp_mean` +128/0.94/0.74, +159/0.97/0.73, +192/0.92/0.69, +162/0.98/0.81; fixing the reversion value at 0.1 (`gp_fixmean`), weighting every bush alike (`gp_equalw`) and fixing the prior spread 1.0 and noise sd 0.3 (`gp_fixhyper`) each changed nothing resolvable (equal weights are identical to fixed mean because nearly every bush is harvested to ten fruits); with the delta rule's features as the kernel (`gp_matched`) +130/0.93/0.74, +158/0.97/0.72, +201/0.88/0.66, +159/0.97/0.79. **Reading:** with the same features, the same 0.1 baseline, equal weights and fixed hyperparameters, the exact fit still beats the online delta rule by about +53, +70, +45 and +53 reward points and 0.14 to 0.28 in learning-curve area, and almost the whole lead gap between `gp_mean` and the learner is that update rule; representation (the Gaussian kernel against the feature kernel: S3 accuracy 0.93 against 0.88, the one visible difference), the reversion value, the count weighting and the estimated hyperparameters are second order. The matched GP's noise sd (0.1, 0.3, 1, 3): 0.1 is slightly more accurate than 0.3 (S1 0.96, S2 0.98, S3 0.90, S4 0.98) and 3 is clearly worse (S1 0.92, S2 0.89, S3 0.84), so stronger regularisation hurts monotonically; the delta rule behaves like an under-fitted version (its learning rate 0.1, 0.3, 0.5, 0.8 gives S1 lead +46, +74, +77, +92 and learning-curve area 0.46, 0.57, 0.60, 0.63, still rising at 0.8 and below the matched GP). **Not done (PI skipped it):** a replay or multi-pass delta rule, which would test whether the gap is convergence alone. Dirty-tree runs; the tree should be committed and the runs repeated on a clean tree before the numbers go into SCIENCE.md.

**Replay in the delta-rule critic: a swappable `Replay` component (PI request; during the session; 30 seeds, long battery, tag `r30c-scan-replay-*`):** `DeltaRuleCritic(replay=None)` takes a `Replay` policy that says which stored bushes to learn from again after each finished bush: `FullSweeps(epochs)` (extra passes over everything stored, in bush-id order, which the world shuffles), `SampledReplay(steps, seed)` (uniform with replacement from its own seeded stream, restarted each session) and `PrioritizedReplay(steps)` (the largest current errors first). A critic without replay has no `replay` entry in its spec, so the standard learner keeps its identity. Recency-weighted replay is not built: it needs the memory to record the order of visits. **Result (lead / final accuracy / learning-curve area, S1 to S4; learner +77/0.90/0.60, +88/0.83/0.55, +156/0.86/0.49, +106/0.89/0.51; `gp_matched` +130/0.93/0.74, +158/0.97/0.72, +201/0.88/0.66, +159/0.97/0.79):** with one extra pass +113/0.93/0.71, +131/0.93/0.64, +203/0.84/0.59, +155/0.93/0.71; five passes +126/0.92/0.72, +149/0.96/0.69, +191/0.86/0.63, +149/0.96/0.76; 100 passes +128/0.94/0.73, +149/0.98/0.74, +191/0.88/0.67, +160/0.98/0.79, level with `gp_matched` on all three. So the whole gap between the delta rule and the exact fit of the same features was convergence: one pass per bush underfits, and a few passes (5 to 20) are enough to close it; the fixed-step online rule with enough replay is the least-squares fit (tested: 400 sweeps reproduce the exact feature-kernel GP). Sampled replay (20 or 100 steps per bush) and prioritised replay (5 or 20) close most of the lead gap too (+117 to +127 on S1) but are a little less accurate than full sweeps on S2 (0.91 to 0.96 against 0.96 to 0.98). Consequences: replay amount is a natural free parameter for fitting people (a trial-by-trial learner between no replay and the exact fit), and the Bayesian GP is not needed to explain the gain; it remains the way to get uncertainty. Dirty-tree runs; repeat on a clean tree before SCIENCE.md.

**The delta rule's read-out `gain` was removed, and the replay delta rule matches the exact GP (PI decisions; 100 seeds, long battery, tag `r100-two`):** `DeltaRuleCritic(gain=)` is gone (parameter, spec entry, read-out, its test and the `scan-gain` population; the standard learner's spec hash changes, so earlier delta-rule records are stale). The head-to-head the PI asked for, with the representation as similar as possible: `replay_len0_5` (delta rule, additive RBF features of width 0.5 with 8 centres, baseline 0.1, alpha 0.5, 100 replay sweeps after each finished bush) against `gp_matched_len0_5` (a GP on the same features through `FeatureKernel`, prior mean 0.1, equal weights, prior sd 1.0, noise sd 0.1; the noise sd came from the earlier four-value scan on seeds 0 to 29, which these seeds include). Paired differences (replay minus GP), per session S1 to S4: reward +0.9 ± 2.3, -4.1 ± 3.9, +3.3 ± 3.0, +7.3 ± 3.7; final accuracy +0.000 ± 0.004, -0.006 ± 0.005, -0.002 ± 0.005, -0.009 ± 0.002; learning-curve area +0.009 ± 0.004, -0.024 ± 0.007, -0.013 ± 0.006, -0.002 ± 0.003. Mean reward 511/510, 484/488, 1076/1073, 1443/1435 and final accuracy 0.955/0.955, 0.943/0.949, 0.898/0.900, 0.961/0.970. So the two are equivalent for reward and for final accuracy to within about one percent, and the replay delta rule is slightly slower early on S2 and S3 (accuracy 0.81 against 0.84 at 35% of S2). The critic gap between the delta rule and the GP was therefore convergence, as the replay scan at width 0.3 had indicated. Dirty-tree run: repeat on a clean tree before SCIENCE.md.

---

## Online data collection: one row-oriented schema, uploaded to Supabase (PI decisions, 2026-10-29)

Build plan and protocol: `docs/ONLINE_DATA_PLAN.md`. This entry holds the reasons and the rejected alternatives. It supersedes "Data output: `ForagingData/`..." above and the "paths and columns are fixed" rule in CLAUDE.md for the *first* real format: no dev or participant data exists, so the log is redesigned once now, for the server, and is frozen after the first participant.

**Decision.**
- **The online database is the default; local files are a developer mirror.** Each log stream is a table (`runs`, `sessions`, `events`, `trajectory`, `interlude_plan`, `interlude_trials`, `pid_registry`). The Editor and standalone builds can write the same rows to local files so offline work and replay keep working; online builds POST them to a separate Supabase project (not the `evidence_integration` one: RLS, quotas and deletes stay apart). Access is deny-all RLS plus Edge Functions with a per-run token, as in `evidence_integration`.
- **Mid-session resume, not session-boundary resume.** A participant who reloads or drops out continues the session from the last uploaded state. The server returns that state computed from the rows: session index and clock `t`, last pose, fruits taken per bush (count of `fruit` events per `tree_id`; the k-th fruit pays the pre-drawn `fruit_reward[bush][k]`), running score, Interlude progress and its planned order. Nothing else is needed because the world is a pure function of its seed, there is no regrowth and the sun runs on session time. A harvest bout in progress restarts and is marked in the `resume` event; the real-time gap is logged. Resume limits (maximum gap, number of resumes) are deferred; the data to apply them later is in the events.
- **The Interlude's full shuffled trial order is logged at the start** (`interlude_plan`), for resume and for tracking. (It was an unseeded `System.Random`, so the order of trials not yet shown was never recorded.)
- **Reward-relevant events upload within about a second; trajectory every 5 s.** A reload then never re-offers a fruit the participant took; the pose is at most 5 s stale and the gap is logged.
- **The game pauses until the database has acknowledged the data.** The client keeps a queue of unacknowledged rows; when a send fails or an acknowledgement is overdue (after a short grace window, a `SessionConfig` field) it stops the session clock behind an overlay like the instruction screens and resumes when the backlog is acknowledged. Complete data over uninterrupted play.
- **Trajectory is kept per frame, quantized, delta-coded, compressed and stored as chunk blobs.** One row per chunk (`run_id, session, first_seq, n_frames, t_start, t_end, data bytea`); `seq` is the frame index within the session, which makes uploads idempotent and gives resume its `t_end`. Quantization: **time 1 microsecond** (not the 1 ms first proposed: see below), x and z 0.01 world units (the harvest range gap is 7), yaw and pitch 0.02 degrees (`lookDegreesPerCount` is 0.022). **First measurement on the largest debug trajectory (37 s, 19.8k frames at about 530 fps in the Editor, time at 1 ms): CSV 888 KB (44.8 B/frame), CSV gzip 194 KB, quantized delta varint + deflate 14 KB (0.7 B/frame).** Phase 1 then checked the replay: `replay.verify` re-derives the fruit events from the trajectory, and the fruit timer sums frame times, so a rounded time can move a borderline frame. **At 1 ms the verification failed on 4 real debug logs (8 mismatches; a fruit one frame late); at 0.1 ms on 3 of them; at 10 us and 1 us none, with x, z, yaw quantized as above.** The time column is the noisy one (frame-time jitter), so 1 us costs about 2.8 B/frame instead of 0.9 (over 76 usable debug logs 3.55 B/frame at 1 us, and 0 of them verified worse than the unquantized originals). A whole run is then well under 1 MB; bandwidth is still not a constraint, and exact replay is kept. The chunk header carries a CRC32 of the uncompressed bytes (DEFLATE has no checksum, and a flipped bit in a body can decode to different valid numbers).
- **`harvests` is not stored.** It was a summary of the events plus the bush's attributes; the ingest step and `replay.py` derive bouts from `events` and the world file. The `note` column becomes a jsonb `payload`.
- **World files are not uploaded.** Their sha256 hashes are registered at release; `run-start` rejects a build whose world hash or commit is unknown, and flags a dirty build.
- **Prolific ID lives only in `pid_registry`;** every analysis table carries the pseudonymous `run_id`.

**Rejected alternatives.**
- *Adopting the Unity Experiment Framework (UXF).* It is built around Session/Block/Trial and per-trial files; this task is one continuous session with a per-frame log, an event stream and a manifest, and `replay.py` and `visibility.py` read exactly those semantics. UXF would mean remapping the task onto trials or running it beside our logger. What it offers (a data-handler abstraction, an HTTP POST handler, a DynamoDB WebGL handler) is a small piece of code here; it solves none of chunking, idempotent retry, resume, identity or Prolific. Its docs were last updated 2020 and I could not confirm Unity 6 / new Input System support. Kept only the idea of a sink interface.
- *Session-boundary resume.* Restarting an interrupted session replays a world whose reward mapping the participant has already learned, which corrupts the learning analysis (PI).
- *Raw files as blobs (events and trials too).* Keeps the old CSVs unchanged, but needs a second ingest step before anything can be queried or validated and forces a server-side parser for every format change. Kept only for trajectory, where SQL has no use and arrays compress.
- *Per-row trajectory.* Tens of millions of rows for a pilot cohort, and every row repeats `run_id` and `session`; the chunk table is smaller and queries (in Python) are as easy.
- *Downsampling the trajectory (for example 30 Hz).* Saves little once frames are delta-coded and compressed, loses the frame-exact replay and `HarvestManager` mirroring, and cannot be undone; a lower rate can be applied at analysis time.
- *Logging inputs instead of state and re-simulating.* Needs Unity's physics to be reproducible across machines and frame rates (existing decision: log state, not inputs).
- *Fire-and-forget upload.* Silent data loss; `evidence_integration` already warns after two consecutive failures, and here missing rows break resume as well, hence pause-until-acknowledged.
- *Reusing the `evidence_integration` Supabase project.* Separate quotas, RLS and clean deletion.

**Phase 2: the server (built 2026-10-29).**
- **Logic in SQL functions of an unexposed `server` schema, called by thin Edge Functions over a direct database connection** (`SUPABASE_DB_URL`, `npm:postgres`), not supabase-js and not PostgREST RPC. Reasons: the idempotent inserts, gap checks and resume state are then atomic and testable in Postgres alone; functions in `public` would be reachable by `anon` through the REST API (the `server` schema is not exposed and every grant is revoked); and there is no Docker here, so the Supabase local stack cannot run, while a real PostgreSQL (`pgserver`) plus the real functions under Deno can. The cost: the direct connection from an Edge Function is unverified on a real project (its `Db` interface is one file to swap).
- **A 200 from `append` means the rows are stored**; everything in a request commits or nothing does, so the client can drop rows from its queue on success and the pause-until-acknowledged rule has a clear meaning. Sequence conflicts are 409s: the client re-syncs through `run-start`, which returns the `*_next` numbers.
- **The server derives, never trusts:** a chunk's `first_seq`, frame count, time span and last frame come from decoding it (TypeScript decoder, tested against the Python golden chunk); the resume pose is the last decoded frame stored with the chunk.
- **A returning Prolific ID gets a fresh token and the old one stops working** (so a second tab cannot keep writing into a resumed session). The Prolific ID alone authenticates the return, as in `evidence_integration`: anyone who knows another participant's ID could take over their run; accepted because the data is not sensitive and the ID is the participant's own.
- **Dirty builds are accepted and flagged** (`runs.build_dirty`); an unregistered commit, or a world or Interlude hash not in `worlds`, is refused (403) so that data can always be tied to registered code and worlds. A resume on a newer commit is allowed and recorded (`build_commits`).
- **Rejected:** a `completed`-only check at finish without per-session checks (a participant who left early would pass); letting later appends change a session's config, world or name (immutable after the first append); a Python or Deno-free server for tests (it would not exercise the deployed code).

**Phase 3: the Unity client (built 2026-10-29).**
- **`DataLogger` keeps its name, scene wiring and per-frame/event hooks; everything after the rows is new** (`DataPipeline`, sinks, `TrajectoryCodec`). The scene needed no edit: the pipeline is a `DontDestroyOnLoad` object created on first use and the gate's UI is built at runtime, like `HudWidgets`.
- **The uploader must outlive scene reloads** (a session's last batch is still in flight when the next scene loads), hence the persistent `DataPipeline`; leaving a session and quitting wait for the queue to drain (`TryLeave`, `wantsToQuit`, 15 s cap on quit).
- **`PauseGate` is the only writer of `Time.timeScale`** (an instruction screen and the data gate can both hold the game; one releasing must not un-pause the other). `pause` events carry the reason in their payload instead of separate `upload_pause` events.
- **Local copy always, even online:** a participant's computer keeps a backup of what was uploaded, and an offline run is complete on its own. The local folder is named by the server's run id when online.
- **A 4xx from `append` stops uploading and shows a message; only network errors, timeouts, 408, 429 and 5xx are retried** (a bad token, unknown world or sequence gap cannot be fixed by retrying, and retrying forever would hold the participant at a black screen with no explanation).
- **`online.json` holds the URL and the publishable key and is committed with `enabled: false`;** the key is public by design. A participant build flips `enabled`. Rejected: putting the URL in `SessionConfig` (ten assets would have to agree, and it is not a session parameter) and an environment variable (a participant's machine).
- **Unity's player stops updating when its window is unfocused** (`runInBackground` is false): upload and the gate stand still then too. Observed driving a build on Xvfb without focusing its window. Not changed here; it matters for a participant who switches windows mid-session (the existing `focus_lost` events record it).
- **Removed:** `harvests.csv` (derived), `manifest.json` (replaced by the session row), `interlude.csv` (now `interlude_trials`), the `note` strings (JSON payloads), `SessionDataPath`. The old `ForagingData/` debug folders (661 of them) were deleted as the PI approved; `ForagingData/_worlds/` (56 MB of archived debug-time worlds) was left.

**Phase 4: resume (built 2026-10-30).**
- **Resume is keyed by the Prolific ID**, not by a stored token: an ID is the only identity the participant brings, it works on any computer and in a browser, and it is what Prolific supplies. A run with no ID cannot be resumed. Rejected for now: a token kept in local storage (a lab computer restarted for the next participant would resume the previous one's run).
- **The scene is reloaded for the session to continue**, because the first scene starts as session 0 before the server answers (the pipeline's start is asynchronous and the scene's objects initialise at load). The old scene's logger is told its data is superseded (`SceneSuperseded`) so nothing it recorded is sent. Rejected: making the whole scene wait for the server (the components initialise in `Awake`/`Start`, which cannot wait; a bootstrap scene would be a scene edit).
- **Sequence numbers are assigned when rows are flushed, not when they are logged**, because rows logged while the scene starts (a focus event, the Interlude's first trial) precede the point where the resume state is known.
- **`session_resume` is a new event type** (not the existing `resume`, which is the end of a pause). The clock continues from `clock`, the later of the last stored frame and the last stored event, so `t` stays monotone even though the last 5 s of frames may not have been uploaded; the fruits of that gap are in the events and not derivable from frames, which `replay.py` accepts by taking the counts from the log.
- **What is restored is what the data holds:** pose, clock, score, fruits taken per bush, the Interlude's order and finished trials. Not restored: the open bout and fruit progress (they start over, and the event names the bush), which individual fruits were taken (the first n are removed), the trial in progress. Alternatives that would restore more (logging per-fruit identities, bout progress) change the data format for little scientific gain.
- **The server's resume state is flat JSON** (arrays of small objects, -1 for none) because Unity's JsonUtility cannot read dictionaries or nulls; the alternative was a small JSON parser in the client.
- **`run-finish` is called from the client** after the last session's data is acknowledged, and when a resume finds every session complete; a failure other than a network error ends the attempt rather than holding the participant (the researcher can finish a run from the database).
- **An abandoned session still logs `session_end` with `completed` false**; a resumed session's events therefore continue after it. Kept because `run-finish` checks for the event and the participant's last data is flushed by it.

**Phase 5: the WebGL port (built 2026-10-30).**
- **A `Boot` scene preloads StreamingAssets into memory** (`StreamingData`), and the game reads files through it everywhere. Rejected: copying the worlds into `Resources/` (a second 20 MB copy in the repository, and every build, to avoid one scene), making `GameManager.Awake` asynchronous (every component initialises from what it loads), and starting the game scene and reloading it once the files arrive (components would initialise on missing data). The scene costs one hop on desktop; playing `SampleScene` in the Editor bypasses it, and `StreamingData` falls back to reading files, so the development loop is unchanged. The file list is generated (`streaming_files.txt`) because a browser cannot list a directory.
- **The click that starts the game is the gesture the browser needs** for pointer lock, audio and fullscreen; the Boot scene waits for it. After that, whenever the capture is released (Escape) the game holds still behind "Click to continue" (`PointerLockGuard`, a third reason in `PauseGate`), so looking never fails silently. Not verifiable headless: needs a real browser.
- **A browser build has no local copy and needs the server:** without `online.json` enabled it shows a message and does not play. The server is the only record, which the pause-until-acknowledged rule already assumed.
- **Server and participant ID come from the address:** `?PROLIFIC_PID=` always; `?onlineUrl=&onlineKey=` only in a development build (a link must not be able to redirect a participant's data). `?fullscreen=0` skips forced fullscreen (testing).
- **UnityWebRequest.timeout is not honoured in a browser, so every request is aborted by the client after its own timeout** (`HttpSink.Send`); an aborted request is a connection error and is retried.
- **IL2CPP/WebGL builds here use `ExplicitlyThrownExceptionsOnly`, so a null reference does not throw:** `_file.Write` on a null sink ran with a null `this` and failed later with a misleading "path1 is null" (found in the browser, fixed with `?.`). Code that is skipped on a platform has to be null-safe by hand.
- **GitHub Pages sends no `Content-Encoding`, so the build uses Brotli with Unity's decompression fallback** (`Player Settings > Publishing`; files become `.unityweb`); the fallback is slower than the browser's own decoder, a cost taken for a host the PI already knows. Rejected: uncompressed output (wasm and data several times larger to download) and a host that can set headers (a different workflow to learn). **This changed `ProjectSettings/ProjectSettings.asset` (`webGLDecompressionFallback`, and WebGL platform entries from switching target) and `ProjectSettings/EditorBuildSettings.asset` (the scene list: `Boot` first), which CLAUDE.md says not to touch unasked; they are needed by the port and listed here so the diff is expected.**
- **Deploys are one fresh commit in a separate repository** (`scripts/deploy_webgl.sh`), not part of this repository's history and not built in CI (Unity needs a licence), which keeps each deploy from adding tens of megabytes to a history that cannot delta them. It never pushes.
- **No unload flush for now:** a `pagehide` post with the unsent rows (a jslib plus `fetch(keepalive)`) would save the last second of events and five seconds of frames when a tab is closed, but resume already recovers the session and the plugin can only be tested in a real browser. Left out; revisit if real tab closures lose more than that matters.

**Phase 5 follow-up: no code-driven fullscreen (2026-10-30).** The first real-browser test showed black screens (with the game's sound still playing) around the switch to fullscreen, and a headless run reproduced a garbled canvas only when `Screen.fullScreen = true` was called after the click. The Boot scene no longer requests fullscreen; the canvas keeps the page's size and the participant may use the page's own button. Whether any change of canvas size breaks the drawing (window resize, F11) is not known. The more robust design, not built: size the canvas once in the page's own HTML before Unity starts, put the start and "click to continue" prompts in the page (an HTML overlay cannot go black with the canvas), a permanent "reload; progress is saved" note, a lost-graphics-context message, and an optional page-level fullscreen request before the canvas is sized.

**Phase 5 follow-up: a fixed drawing buffer, scaled by the page (2026-10-30).** Even without a fullscreen request, the page's own fullscreen button left the game black and it did not recover when fullscreen was left (PI's real-browser test, Chrome on Linux): any change of the canvas size breaks the drawing. `scripts/patch_webgl_page.py` (run by `deploy_webgl.sh` on the copy it publishes, so `Builds/web` stays as Unity wrote it) sets `matchWebGLToCanvasSize = false`, a fixed 1280x720 canvas buffer and CSS `object-fit: contain` at the window's size, and hides Unity's footer and fullscreen button: Unity never sees a size change (resize, F11, zoom), and every participant gets the same 16:9 picture whatever the window (field of view and resolution no longer depend on the display; the session row's `display` is 1280x720). The cost is a softer picture on large screens; the size is an argument of the script (a bigger buffer costs frame rate on weak GPUs). Checked headless only: the buffer stays 1280x720 across window sizes and the start screen still draws; the game scenes and browser fullscreen (F11) need the PI's browser. A custom WebGL template (a folder under Assets, chosen in Player Settings) would do the same without patching but changes ProjectSettings; the script fails loudly if a Unity upgrade changes the page it patches. Pointer-lock deltas are raw device movement, so letterboxing does not change the look sensitivity; UI clicks would be offset by letterboxing (the game only uses "click anywhere").

**Phase 5 follow-up: Escape pauses, the cursor shows, and trials record their pauses (2026-10-30).** Unity's `Cursor.lockState` does not notice the browser releasing the mouse capture (Escape, switching tab or window): across all browser runs no pause with reason `pointer` was ever logged, so the guard never engaged. `Plugins/WebGL/PointerLock.jslib` reads `document.pointerLockElement` and `PointerLockGuard` pauses on its absence (after a 0.5 s grace after a click, because the browser grants a request a few frames late): the clock stops (`PauseGate`, reason `pointer`), the sound is muted (`AudioListener.pause`), the system cursor is shown so the participant can click away or switch tabs, and a click recaptures and resumes. Chrome ignores a capture request made within about a second of an Escape, so the first click may need repeating. The overlay stays opaque ("Paused"), so a pause does not show the world. **Scientific side effect:** a participant can now pause for as long as they like, in any session, and the Interlude's trial clock stops while paused, so a pause inside a timed trial is free thinking time. The browser cannot be stopped from releasing the capture, so each Interlude trial records `paused_seconds` (real seconds held still while the trial was live; `interlude_trials`, added at the end) so analyses can flag or exclude such trials; pauses between trials and during instruction screens are not counted. Not built, to decide with the data: a maximum pause, or restarting a trial that was paused. The drawing buffer is now 1920x1080 (`patch_webgl_page.py` default; about 2.25 times the pixels of 1280x720: weak GPUs will show it in the logged frame statistics).


**Consent and participant-ID screen, in Unity (2026-10-31).** Online builds (`OnlineSettings.Active`) open with `ConsentScreen` (Boot scene, before the click-to-begin step): consent text from `StreamingAssets/consent.txt` (first line `version: <id>`), a participant ID (locked when `?PROLIFIC_PID=` is present), a typed signature, an agreement box. Alternatives: an HTML page before the canvas loads (robust against canvas failure, native text input and scrolling, could test WebGL first) was rejected because a participant whose canvas fails cannot do the study anyway, and a second implementation would be needed for desktop builds; keeping one code path and one look won. Consent is asked on every visit, including a return to resume (simpler, and each is logged). The typed signature is stored (`consents`: run, text version, name, client time) apart from the analysis tables like the Prolific ID. Typed and Prolific IDs share one registry (the same `[A-Za-z0-9_-]{1,64}`); lab IDs should carry a prefix such as `LAB-` so they cannot collide with Prolific IDs. The screen is browser-only: desktop builds and Editor play never show it. The page's canvas is now sized to the picture rather than letterboxed with `object-fit`, because Unity maps mouse positions from the element's box and the screen has buttons. UI text uses one typeface (Inter, OFL, `Assets/Fonts`, `Resources/Fonts/Inter SDF`) and the sizes in `UiStyle`, on canvases that all scale from 1920x1080.


**Participant wording, Prolific completion, desktop without consent (2026-10-31).** Participant-facing text uses one vocabulary: "bushes" (never trees), "points" (never reward or bonus, including the Interlude's hidden points, shown as "+N points" with no count of correct trials, so the end screen says nothing about how the choices went), "session" for every block (an Interlude is still called an Interlude: a friendlier name was considered and rejected for now), "a new area" (not "world"), "features" without hints about which matter, sentence-case headings, and "Press [Enter] to ..." below the text with keys on chips (`UiStyle.Chip`; `[Key]` in an instruction file). Each screen is one centred block (heading in bold, text, prompt) so no element has its own position to collide with another. A Prolific **completion code** comes from the server (`run-finish` returns `completion_code`, the secret `PROLIFIC_COMPLETION_CODE`, a dummy until the study exists) rather than from `online.json`, so it is not in the public build; it is returned even when the run's data have problems, because an incomplete upload is not a reason to withhold payment. The final screen shows it and, if the page address carried `PROLIFIC_PID`, redirects to Prolific's completion URL after six seconds (a same-tab navigation needs no user gesture). Typed-ID participants see the code and "You can close this page." The consent / ID screen is browser-only: desktop builds are for lab use (`-pid`), and a consent screen there would only slow scripted runs; the Editor never uploads. Removed as unused after the wording change: the correct-trial counters in `GameManager` and `NextStageLabel`.

**Review of the online data stack (2026-10-31).** An adversarial review of the server, client recorder and resume code found one data-loss path and removed about 300 lines. `server.start_run` now takes the run's advisory lock (the one `append_batch` takes) before reading the resume state: without it a second tab opening the same ID while the first tab's last upload was committing resumed from a stale state, and its first events were dropped by `on conflict do nothing` while the server answered 200 (`test_a_returning_start_waits_for_an_upload_that_is_still_committing`). A returning ID whose run is already finished gets the completion code from `run-start`, so a participant who closed the tab during the 6 s before the Prolific redirect can still be paid. **Rejected / removed:** resuming an anonymous run by token (`server.resume_run`; no client used it, every browser run has an ID); the client's held-upload buffer (always empty, `Flush` never submits before the run is ready); the C# trajectory decoder (nothing used it; the Python and TypeScript decoders are tested against each other). The five migrations were squashed into two before any real participant (the final schema is identical) and the project's migration history repaired to match.


## Reward scale: best bush 4, `rewardFeedbackMax` 4, `rewardStd` 0.6 (PI, 2026-10-30)

After playtesting, every S3/S4 bush paid well and a few very well, against S1/S2 (best bush 4.3 and 6.2 versus 3.0). Additive weights summing to the best bush's value cannot give S3/S4 as many poor bushes as S1/S2 (a sum of independent features concentrates near its mean: share with R < 0.5 is 4% and 1% versus 13% and 23%; std of R 0.66 and 0.57 versus 0.87), and the alternatives (an offset or a nonlinearity) change the reward system, so the sessions were instead matched on best bush and mean.
- **Max 4, not 3 or 5.** Popup size and pick pitch scale linearly with per-fruit reward over `rewardFeedbackMax` (was 6, so the best fruits used half the range). Whole-number rewards 0-4 are five distinguishable levels, so the best bush pays 4 and the ceiling is 4. Rejected: lowering only `rewardFeedbackMax` to 3.5 (cheaper, no regeneration, but the reward units stay as they were); P, S1, S2 weight 3 -> 4, S3 1.33/2.67, S4 1.2/1.8/0.9 (S4's exact scale-up would put its best bush above 4, and these give means 2.0, 2.0, 2.0, 1.95).
- **`rewardStd` 0.6, not 0.3 or 0.4.** Scaling the noise with the weights (0.4) keeps signal to noise but leaves a bush at a whole-number R paying that number 79% of the time; the PI wanted visible variation after rounding at every R. 0.6 gives 40% (0.4: 21%, 0.3: 10%); the cost is a harder task (a 10-fruit bush mean has standard error about 0.2) and a stronger zero clamp on low bushes.
- **No per-fruit cap.** About 1-3% of fruits in S1/S2 exceed 4 because of the noise (max 6); popup and pitch clamp at 4, the number and the score do not. Capping would lower the mean of the best bushes and break "no normalization".
- Simulated results from before this change are stale; weight-specific test constants (test_world S4, test_interlude extrapolation floor) were left to update with the re-run.

## Review of replay and offline tooling: legacy loader removed, ties, world archive, resumed Interludes (2026-10-31)

An adversarial review of `replay.py`, `rundata.py`, `server_admin.py` and `run_tests.py` (topics 6-7), run against four real browser runs (33 sessions, 2018 fruits) pulled from the database.

- **Legacy loader and `convert_legacy.py` removed.** `replay.py` read two layouts (the DataLogger's `manifest.json`/`harvests.csv`/`note` folders and the online one), with two event parsers and a `SessionLog.online` switch between camelCase and snake_case keys. Nothing writes the old layout and no folder of it exists (the 661 were deleted in phase 3), so the loader, `parse_note`/`fields`, the converter and the tests that built legacy folders are gone; those tests now build sessions with `rundata.write_session`. Also: `rundata.write_session` no longer re-quantizes (it writes what it is given), `Bushes.value`, `rundata.read_run` and dead helpers went, and `run_tests.py` derives dependencies from imports (the hand-kept table had drifted and skipped tests that its modules affect).
- **Frame-time ties are resolved by the log.** Browsers hand Unity whole-millisecond frame times, and `fruitHarvestDuration` is a whole number of milliseconds, so the frames' sum often equals the fruit time exactly. The game's float32 sum fell on either side and the log does not say which; replay's double sum fell on the late side. Before the fix `verify` failed 22 of the 23 browser sessions with fruits: 198 of 2018 fruits (about 98 per 1000, against the 0.1-0.3 per 1000 measured on the debug logs) were one frame late, every one of them at a tie. Within `TIE` = 10 microseconds of the fruit time the logged fruit (same bush and k, within 0.1 ms of this frame) now decides; elsewhere, and for an agent with no log, the plain comparison stands. Rejected: mirroring float32 accumulation (it removed the late fruits but created 59 early ones; the game's exact `deltaTime` is not recoverable from the log). The proof is still not vacuous: moving logged fruits one frame later is caught in 20 of 23 cases, and the other 3 sat on a tie. The session's closing release is accepted on either of the last two frames (the sun's clock reaches the duration on the second-to-last frame, so the bout ends there or one frame later) instead of within 1.5 median frame times of the last row, which missed it whenever the last frame was long.
- **Worlds of a pulled run are archived by `pull_run`.** A browser never archives its world files (only the Editor and standalone builds do), and the working tree's world files are regenerated, so participant data could be replayed only on a machine that had played the same worlds locally. `pull_run` now writes the world and Interlude files its sessions used into `<out>/_worlds/<sha8>_<name>`, from git at the run's `build_commit` when the sha256 matches (a warning otherwise), and replay looks in the `_worlds` folder next to the run folder first.
- **A resumed Interlude's replay carries nothing over.** The game restarts the unfinished trial in a fresh scene with every bush full (`DataLogger` restores fruits taken only for sessions), so the rebuild of the fruits-taken state at a `session_resume` is skipped when the log has trials, and the running total is reset at every resume. No resume exists in real data yet.

**Interlude points on the final screen; practice shows what it would have paid; Escape quits on desktop (2026-10-31).** An Interlude's end screen no longer shows its points, except on the practice Interlude, which shows what its choices would have earned and pays nothing (`InterludeManager.Points` counts what was earned or would have been; the logged `bonus` and `GameManager.InterludeBonus` stay 0 in practice, so no stored column changes meaning). The final screen shows "This interlude: +y points" and the total. Reason: the earlier per-Interlude "+y points" revealed the number of correct choices (y = 5 x correct), contradicting the stated design that no count is shown; the person chose to keep the information to the final screen rather than reword the docs. The Interlude's earlier "x / n correct" screen (entry above) was already replaced by points in the wording pass. A resume inside the practice Interlude restores only paid points, so its practice display restarts at 0 (accepted: rare, and nothing is paid). **Accepted:** on a desktop build the first Escape press quits the game (`QuitHandler`), and the practice controls line still says "Escape: pause", which is true in the browser; desktop builds are for lab use, so the person judged the quit acceptable. **Unchanged placeholders:** `consent.txt` says "about 30 minutes" whereas the design adds up to roughly 15-18; replace it with the approved IRB text.

## S5: equal bump heights (2026-11-02)

**Decision (PI):** both S5 bumps have height 2.8 (centres and width unchanged), replacing 2.8 and 1.8. **Why:** in the first pilot run the lower bump got 9% of the fruits against 24% for the taller one (4 of 113 nearby bushes visited); at reward noise 0.6 per fruit a 1.8 peak is easy to miss, which made S5 mostly a test of finding the taller bump. With equal heights, finding one bump is not enough to be optimal. **Cost:** the S5 world and Interlude were regenerated (worlds must be re-registered); mean S5 reward rises a little.

## Fruit colour ramp: plasma replaces viridis, and speed 11.25 everywhere (PI, 2026-11-04)

**Decision (PI):** the fruit ramp is plasma (blue-purple, magenta, orange, yellow), same 21 equal-OKLab-step stops, generated by `scripts/fruit_ramp.py` (`CHOSEN = "plasma"`). `playerMoveSpeed` is 11.25 in all twelve assets (sessions 7.5 x 1.5; the Interludes were 15 and the practice Interlude 7.5, now the same value as their sessions).

**Why:** a pilot participant (jhl) said the colour range was narrow and hard to remember, and that walking felt slow. Plasma has more hue change and higher contrast against the canopy than viridis (canopy contrast 16 against 9 in the table below, "Fruit colour ramp: viridis").

**Known costs (not fixed):** plasma was weak for protan (2.6) and tritan (3.1) steps against viridis' 4.0 and 5.5 (worst case 2.1 against 2.9), and it passes through pink and coral, so the "no red" part of the earlier constraint no longer holds (the red ripeness association is back, partly masked because the reward direction varies by session). The faster speed halves the walk-time cost relative to the old sessions and lengthens the Interlude walk to a bush (22.6 / 11.25 = 2 s, was 1.5 s at speed 15): a trial still fits `interludeTrialSeconds` 10. `player_move_speed` is in `fingerprint.SIM_FIELDS`, so every recorded simulation environment hash changes and the agent results are stale until re-run (not re-run). Participants before 2026-11-04 saw viridis and speed 7.5, so their data are not comparable on perceptual difficulty or time cost.

**Canopy tint (PI, 2026-11-05):** each bush's canopy is the moss texture times a tint, drawn per bush from its own seed (`fruitSeed ^ 0x1bd1e995`), uniform in [0, 1] and mapped dark conifer (0.55, 0.70, 0.65) at 0, no change at 0.5, light sage (1.30, 1.20, 1.30) at 1 (`SessionConfig.canopyTintDark/Light`, `CanopyTint(u)`; both white switches it off). Purely decorative: independent of shape, colour, moisture, reward and position, the same bush has the same canopy in every run, and `CanopyMaterial.mat` stays white. Why: a darker canopy raises the fruit contrast at mid and high attribute values (OKLab distance about 31 to 35 and 56 to 61), a lighter one raises it at the purple end, so a spread varies contrast per bush instead of fixing one trade-off; the scoring of tints is in the session notes of 2026-11-05 (the weakest point of plasma is its dark purple end, which no canopy tint moves by more than 2 to 4). Cost: a fruit's contrast with its canopy now varies between bushes (the lightest sage lowers the orange and yellow end from about 56 to 44-48). Not in the world files and not read by the simulator.

## Fruit colour ramp: viridis, equal perceptual steps (2026-11-02)

**Decision (PI):** fruit colour follows the viridis ramp (dark purple, blue, teal, green, yellow), stored as 21 evenly spaced stops in `SessionConfig.fruitColorRamp` and generated by `scripts/fruit_ramp.py` (viridis re-spaced so equal steps of the colour attribute are equal perceptual distances, OKLab). This replaces the two-colour blue to orange blend (`fruitColorLow`/`fruitColorHigh`, removed). The hard constraint "blue to orange only, no red/green" is replaced by "no red; generated, not hand-picked". Fruit radius rose from 0.6 to 0.7 (about 17%) for more signal per fruit.

**Why change it:** the old ramp blended blue and orange in RGB, so its middle was a dark dull mauve. Measured in OKLab, steps of 0.1 in the attribute ranged from 4 to 7 (uneven), the smallest step was 0.8 for tritan vision, and the worst case over vision types and lighting was 0.4: mid-range bushes were hard to tell apart for everyone, worse for colour-blind participants. A pilot participant also reported trouble separating mid-range colours.

**Goals used to choose:** even perceptual steps along the whole ramp; steps that survive protan, deutan and tritan simulation (Machado et al. 2009, severity 1) and lighting changes (dim, bright, warm, cool); a mix of hue and lightness rather than lightness alone (fruit are small and lighting moves lightness); contrast with the canopy and ground; and no red.

**What was compared** (`scripts/fruit_ramp.py`; the prototype also built hand-made ramps from OKLCH anchors): the old blend; the same path re-spaced; a violet-bridge ramp; diverging ramps through a pale neutral, lavender-grey, cream or pale yellow; ColorBrewer PuOr; cividis; viridis; plasma; YlGnBu reversed; and three monotone-lightness customs (navy, lilac, sand, gold; a floor-lifted diverging ramp; ink, violet, rose, light yellow). Smallest step between attribute values 0.1 apart, worst over vision and lighting, hue share of the change:

| ramp | normal | protan | deutan | tritan | worst case | hue share | canopy contrast (min) |
|---|---|---|---|---|---|---|---|
| old blend | 4.0 | 3.4 | 3.9 | 0.8 | 0.4 | | |
| viridis | 8.1 | 4.0 | 6.1 | 5.5 | 2.9 | 45% | 9 |
| cividis | 6.4 | 6.1 | 5.8 | 4.0 | 3.4 | 33% | 4 |
| plasma | 9.3 | 2.6 | 5.3 | 3.1 | 2.1 | 51% | 16 |
| PuOr (reversed) | 7.5 | 6.8 | 7.9 | 5.6 | 2.1 | 24% | 11 |

**Why viridis:** the largest steps (8 against 4 to 7) with a large hue share (45%), the smallest step is acceptable for every vision type (4.0 for protan, the weakest), it is a standard colour-vision-safe ramp, and it has no red. The diverging ramps (pale or white middle) solved the dull middle but make mid-value fruit the most conspicuous: contrast with the canopy varied by 40 to 60 percent along the ramp. Plasma is weak for protan and tritan and passes through pink and red. Cividis has the best worst case but a grey-olive middle that disappears on the ground. PuOr and the dark-ended ramps rely on lightness and go nearly black, which vanishes on shaded canopy.

**Known costs (not fixed):**
- The teal and green middle of viridis has low contrast against the green canopy (distance 9 against 16 to 18 for the alternatives). The canopy colour may be retinted away from green if this shows up in play; the canopy is the free parameter.
- Contrast with the canopy varies along the ramp (spread 1.29), so salience is not constant across attribute values. The same holds for every ramp that uses lightness.
- The green-to-yellow part of the ramp keeps a weak ripeness association (low = purple, high = yellow). It is partly masked because reward direction varies by session (linear, inverted, peaks). Counterbalancing the ramp direction across participants would remove it; not done.
- All distances use OKLab as a perceptual model, not a measurement of these participants. The canopy and ground colours used for contrast are approximations. Not yet judged in the game on real monitors.
- No world, Interlude or simulation record changes (colours are not read by the simulator); this changes what participants see, so data collected before it is not comparable on perceptual difficulty.

**Radius:** 0.7 instead of 0.6 (in every session asset; the 0.15 in the code is only a default). Fruits are small spheres on large canopies; a bigger sphere carries more colour signal per glance. No effect on harvest rules (range uses the canopy), replay or visibility.

**Fruit brightness (same day, after the ramp):** in Play the fruit looked much dimmer than the palette. From `FruitUnlit.shader`: the shaded side fell to 30% of the colour, half of the result was a flat colour times a dim ambient term, the painted-plaster texture multiplies the colour, and the sun's post-exposure (about -0.1 EV at the start, -0.6 EV at the end of a session) darkens everything, fruit included, as the sun lowers. Three `SessionConfig` parameters now control it: `fruitShadingFloor` (0.3 before, 0.65 now: the shaded side is 65% of the lit side), `fruitBrightness` (1.2) and `fruitExposureCompensation` (1: `SunController` passes the inverse of the post-exposure to the shader as `_FruitExposureComp`, so fruit keep their brightness through the session, as the unlit-fruit rule always intended). Values are first guesses to be judged in Play; the ramp's perceptual steps are unchanged because brightness is applied equally across the ramp. Rejected: raising `fruitColorPreservation` to 1 (flat discs, no 3D shape) and boosting saturation of the stops (they are already at the ramp's design values; the loss was in shading, not in the colours).

## S5: one bump (2026-11-02)

**Decision (PI):** S5 is a single Gaussian bump over (shape, colour) plus the linear moisture term (height 3.0, width 0.2, a new hidden centre), replacing the two-bump version. **Why:** in two pilot runs (one participant) the two-bump S5 was too hard: the first time the lower bump got 9% of the fruits, the second (both bumps 2.8) the participant found one bump and visited 1 of 129 bushes near the other, reward per fruit stayed at about the world mean for two thirds of the session (1.8 and 1.5 against 1.66) and the Interlude was 11 of 20 (chance is 10). S4 is already three features at once; a single nonlinear peak is a smaller step. **What is lost:** the exploration-against-exploitation test (finding a second optimum after finding the first); it can come back as a later, harder session. **Cost:** S5 world and Interlude regenerated and the worlds re-registered; earlier S5 data are not comparable. The centre is only in the gitignored key file and the assets.


## Downloading participant data for analysis (2026-11-04)

**Decision:** `scripts/human_data.py download` mirrors the database into two forms under `ForagingData/`: the raw per-run layout of `rundata.py` (so `replay.py` and `visibility.py` read a participant like a local log) and `humans.sqlite`, tidy tables for pandas/plots (`participants`, `sessions`, `events`, the view `fruits`, `interlude_trials`). The participant ID (`pid_registry`) and the signed name (`consents`) are in `participants` and `run.json` so a filter such as `load(exclude=["peter"])` can drop the developer's own runs; `token_hash` is never downloaded.
**Why these choices:**
- *The Supabase CLI, not `FORAGING_DB_URL`:* the CLI is already logged in on the dev machine; the connection string was never set up. One query helper (`query`) is the only transport; psycopg could replace it.
- *SQLite plus the layout, not Parquet or CSV only:* no new dependency (pyarrow is not installed), SQL when wanted, and the layout keeps replay working. Trajectory frames stay in the layout (`Humans.trajectory`): in the table they would be millions of rows for no gain.
- *Incremental:* a run is fetched again only when its status, last upload time or session count changed; the whole database is under 1 MB of trajectory per 5 participants, but every run costs about 4 s of CLI calls.
- *Runs cleared from the server are kept* with `on_server = 0`: the participant tables have been cleared before (pilots), and the download may be the only copy.
- *No derived performance metric* (total score, accuracy per participant): the metric is undecided (see the results database notes); the tables hold `final_score`, `n_fruits`, `n_correct`, `bonus` as logged.
- *Not recorded by the game:* the WebGL renderer string, so a software-rendered browser can only be spotted through `mean_frame_ms` in `sessions`.


## Interlude design: trial count, repeats and gap windows (agent test bed, PI, 2026-11-04)

**Decision:** the Interlude of S1 to S5 is 20 trials: 18 distinct pairs spread evenly over a feature-gap window of 0.15 to 0.55 and a reward-gap window of 0.25 to 1.5 spreads of the session's reward, plus 2 exact repeats of earlier pairs (`interludeRepeatCount` 2, at least 8 trials apart). The generator got optional ceilings (`interludeMaxRewardGap`, `interludeMaxFeatureGap`, 0 = none) and the repeat options; four `SessionConfig` fields, set on the five assets; the files were regenerated. Participants who played earlier saw the older 20 distinct pairs.

**How it was chosen:** `scripts/interlude_design.py` is a test bed. A *target* is a learned value function: the critic of `replay_len0_5` (the replay delta rule on RBF 0.5 features) after it learned, through `human_agents.replay_into_agent` in fast mode, from each of 4 participants' sessions S1 to S5 (20 targets), plus 5 synthetic critics (four linear with known weights, one peaked on shape). A design is drawn (trials, repeated share, a similarity range spread evenly: the generator's own `choose_gap_trials` on random attribute pairs, no terrain); the target chooses by a softmax on its value difference (tau times the spread of its values over the session's bushes, greedy picks are separable); a basis is fitted as a preference model (logistic on feature differences, ridge by cross-validated choice log-likelihood) and scored against the target's own function over the session's bushes. 30 seeds per cell, dirty tree, one run each (no standard errors: seeds within a target are not independent samples of participants).

**Results (Pearson of the fitted against the learned function; weight RMSE and sign errors are of the least-squares attribute weights, so read them only for roughly linear targets):**
- *Number of trials* (tau 0.25, all new pairs, 12 000 fits): N = 10 / 20 / 30 / 40 gives 0.79 / 0.85 / 0.87 / 0.88 for a linear basis and 0.82 / 0.90 / 0.94 / 0.96 for quadratic, RBF 0.3 and RBF 0.5; weight RMSE 0.28 to 0.13, sign errors 15% to 3% for the flexible bases. The gain per ten trials is about +0.08 (10 to 20), +0.04 (20 to 30) and +0.02 (30 to 40). Linear-rule sessions (S1, S3, S4) and linear synthetic targets are recovered equally well by every basis (0.93 to 0.97 at N = 20); a linear basis cannot represent S2's peak (0.68 at N = 20, never above 0.72) or the synthetic peak (about 0), where RBF 0.3 is best at every N (0.73 at N = 20, 0.86 at N = 40). S5 (a bump): linear 0.89, flexible 0.95 to 0.96 at N = 40.
- *Repeats and tau* (N = 20, RBF 0.3): the share of the 20 trials that repeat an earlier pair costs recovery, never helps: at tau 0.25 Pearson is 0.91 / 0.91 / 0.88 / 0.85 for 0 / 10 / 30 / 50%; the cost at 50% falls from 0.078 (tau 0.1) to 0.048 (tau 1.0), as noisy pairs gain more from a second look. **Tau is the largest effect:** 0.93 / 0.91 / 0.85 / 0.74 for tau 0.1 / 0.25 / 0.5 / 1.0 (sign errors 3% to 27%; the peak target goes from 0.77 to 0.38).
- *Similarity window* (N = 20, tau 0.25, 10% repeats, RBF 0.3): near-ties and the narrow band of very similar pairs are the worst. Feature gap: floor 0.05 / 0.15 / 0.25 / 0.35 with ceiling 0.7 gives 0.90 / 0.91 / 0.92 / 0.92; a ceiling of 0.25 gives 0.82 with floor 0.05. Reward gap (units of the session's spread, gaps drawn up to 2.5): a ceiling of 0.5 gives 0.67 to 0.77 (31% sign errors), a ceiling of 1.5 gives 0.91 to 0.93, the best window 0.5 to 1.5 or 1 to 1.5; S2 is the most sensitive (0.44 with the ceiling at 0.5). Several windows lie within 0.01 of the best, so the window was chosen from what the geometry allows.
- *The committed hybrid trials* (the 20 distinct pairs of 2026-11-02; reward gaps 0.25 to 3.4 spreads, median 1.5 to 1.9, only 40 to 50% inside 0.25 to 1.5; feature gaps 0.11 to 0.67): Pearson 0.91 (S1 0.92, S2 0.86, S3 0.92, S4 0.94, S5 0.90). The new windows with 18 distinct pairs plus 2 repeats (the repeats swapped in by hand for this check, exact repeats in the files): 0.93 (S1 0.96, S2 0.85, S3 0.96, S4 0.95, S5 0.94), sign errors 3% against 7%; S2's peak stays the weakest.
- *Can the participants' method (`human_analysis.py`, the Interlude logistic regression) recover what an agent learned?* (`scripts/agent_inference.py`): with 200 simulated picks per trial the fitted weights have a cosine of 0.9 or more with the agent's own least-squares weights in every session; with 20 trials and one pick each, tau 0.25 gives a median cosine of 0.97 (90% of fits above 0.9; the cosine to another session's ideal weights is about 0.3), tau 1.0 a median of 0.87 (41% above 0.9); the sign of each weight agrees only about 80 to 87% of the time, so the dominant direction is recovered and the small weights less reliably.

**Why these choices:**
- *N = 20:* the knee of the trial-count curve; ten more trials buy about +0.02 for 100 s of a participant's time. *Basis RBF 0.3 for the sweeps:* never worse than linear, far better where the rule is peaked (S2, S5), small cost where it is linear at N = 10; the weights of a linear basis mean nothing for a peak, so function-level scores are the main metric there.
- *10% repeats (2 of 20):* the cost in recovery is within noise; the purpose is a consistency check on real participants (a repeated pair should get the same answer), which the simulated chooser, with no side bias and no memory of its earlier pick, cannot value. Two agreements out of two is a coarse screen, and an identical scene invites repeating one's own earlier pick (the separation of 8 limits this, not removes it).
- *Exact repeats with bush entries of their own:* the game does not refill a bush between trials, so a repeat that reused the bush ids would find the bush the participant harvested before depleted; a copy of the entries (same position, radius and attributes, fresh pre-drawn rewards that the hidden outcomes make irrelevant) needs no change to the game. Confirmed in a playtest (S1's trial 19 repeats trial 6 and trial 20 repeats trial 1, the logged rows have equal attributes and different bush ids).
- *Rejected: repeats with the sides swapped or at another site.* Moisture is the terrain's at the bush's position, so a swapped or relocated pair does not have the same attributes.
- *Rejected: an adaptive Interlude* (the next pair chosen to be most informative given the fit so far), probably the best recovery per trial, but the trial set must be the same for every participant to be comparable.
- *Rejected: calibrating the choice noise from the participants.* An effective temperature per participant was estimated (`agent_inference.py --noise`: pooled 0.3 to 0.9 with lapse rates 0 to 0.8; S1 picks ran against the critic for two participants), but it mixes choice noise with how far a participant's value function had converged by the Interlude, so it is not trusted; the sweeps use the agents' tau (0.1 to 1.0) and no lapse rate.
- *Not run: the five generator modes at N = 20* (the generator makes one Interlude per session and mode, so there are only five designs per mode and the comparison has no power). The committed hybrid trials already recover as well as the abstract designs (0.91 against 0.91 to 0.93), so the terrain rules do not cost recovery.
- *Window in raw reward units:* the existing minimum is in raw points, so the new ceiling is too; the windows are set per session from the generator's own `scale` (the spread of the reward over typical bushes) and printed in `docs/SCIENCE.md`.
- *A repeat count above half the trials is clamped* (a short Interlude, as the tests use, keeps its pairs).

**Consequences:** `interlude.py` is an engine file, so every earlier simulation is stale by the engine hash, and `fingerprint.SIM_FIELDS` lists the four new fields (every environment hash changes). The agents' Interludes in the battery are generated by the same function, so a session override of the trial count or the repeat count applies to them too. Not yet done: the same function-level recovery for the first-visit choices of a session (`prior_carryover.py`), and a quadratic or bump fit with the participants' own data.

## Custom practice feature set: cube bushes, black-to-white fruit (2026-11-05; REMOVED the same day)

**Removed (PI, 2026-11-05):** replaced by the ABAB double feature sets and a random-reward practice (see "Session structure revised" and the feature-set entries below). The cube canopy (`CanopyForm`), the practice swap (`customPracticeConfigs`, `-customPractice`) and the `P_Cube` assets were deleted; what follows is kept as the record of what was tried: a renderable cube with a random yaw, a black-to-white fruit ramp, and a list swap in `GameManager`.

**Why:** the default practice (P) uses the same shape and colour channels as S1, so what participants learn about the reward mapping there can carry over into S1. A practice set with different features lets S1 start fresh. Practice is not analysed, so the set is a mode, off by default.

**What:** `SessionConfig.canopyForm` (`Ellipsoid` 0, `Cube` 1). A cube is a half-buried unit cube scaled to the canopy width, with a random yaw per bush drawn from the bush's own seed (`fruitSeed ^ 0x2545F491`, independent of the fruit layout); the fruit layout is the usual hemisphere direction pushed radially out to the cube surface; the blocker is a `BoxCollider` on a child of the canopy (so it takes the yaw and the spent shrink). The shape channel is removed by giving the asset equal width and height ranges (the side, 3.5) and a zero shape weight, so `world.py` needs no change (radius comes from the width range). Fruit colour is the `gray` colour map through `fruit_ramp.py --stops --ramp gray` (21 equal OKLab steps, black to white). Assets `P_Cube` / `P_Cube_Interlude` (world seed 100, own world files) are copies of P / P_Interlude; the reward is colour only (linear, weight 4) in place of P's shape-only reward, since the practice needs one attribute that predicts reward.

**Switching:** `GameManager.customPracticeConfigs` holds the two assets; they replace the list's practice session and practice Interlude (matched by kind) when `GameManager.useCustomPractice` is ticked, `customPractice` is true in `online.json`, `-customPractice` is on the command line, or `?customPractice=1` is in a development build's address. Off by default. The session row's `name` (`P_Cube`) and its stored config (`canopyForm`) identify the mode.

**Rejected:** a reference from the practice asset to its custom variant (`JsonUtility` would write it into the logged config as an instance id); a runtime override of the practice asset's fields (the world, hashes and logs would not tell the modes apart).

**Not done:** `perception.py` and `visibility.py` still model every canopy as an ellipsoid, so occlusion of a cube is approximate (practice only; harvest range, which `replay.py` checks, depends on the radius alone). Instruction text is unchanged (it does not mention the different look). The rim-light overlay was not tuned for flat faces.

## Hue-arc colour sets for alternating sessions (2026-11-05)

**Why:** a second colour set lets sessions alternate (ABAB) so what a participant learned about one colour mapping cannot carry over to the next session. The aim was two sets that each change over hue only (lightness fixed, so lightness is never the axis that carries reward in either set) and share few hues.

**What:** `fruit_ramp.py` ARCS: `warm_arc` (OKLab lightness 0.65, hue 20 to 140: red-coral, orange, yellow-olive, green) and `cool_arc` (0.65, hue 215 to 335: teal, blue, violet, magenta), each at 92% of the largest chroma the sRGB gamut allows at that hue, resampled to 21 equal perceptual steps. `./venv/bin/python scripts/fruit_ramp.py --stops --ramp warm_arc` prints the stops. They are 75 degrees of the hue wheel apart at the nearer ends. The machinery to alternate them across sessions, and the assets that use them, are not built yet.

**Measured (lightness 0.65):** smallest 10% step 3.3 (warm_arc) and 3.7 (cool_arc), against 9.3 for plasma; smallest distance between a stop of one and a stop of the other 18.4 normal, and 17.3 / 16.2 / 3.1 under protan / deutan / tritan simulation. Inside a ramp the smallest step for colour-blind simulations is 0.1 to 0.3 (essentially none), so a colour-vision screen or a separate analysis of colour-vision-deficient participants is needed before using hue-only ramps in data collection.

**Rejected:** (a) ramps that vary in lightness as well (internal steps 7 to 8 and colour-blind steps 5 to 6.5), because lightness could then act as the reward axis in both sets; (b) random-search hue paths (they drift through grey and perform worse than arcs); (c) arcs longer than 160 degrees (they leave no gap between the two sets); the 20+120 start for warm_arc was the PI's choice, better than 0+140 in separation from cool_arc (18.4 against 11.2) at a smaller step (3.3 against 4.0).

**How they were found:** scratch scripts (not kept) searched arc start and sweep at lightness 0.55 to 0.80 and scored internal steps, steps under protan/deutan/tritan simulation (Machado et al.) and the smallest distance between the sets.

## Height-only and width-only shape sets (2026-11-05)

**Why:** the shared shape axis scales the canopy's width down while its height goes up, so a participant who learns "tall and narrow pays" in one session can carry it into the next. Two optional alternatives let sessions alternate (ABAB) between ellipsoids that change in one dimension only: a **height-only** set and a **width-only** set (an ABAB machinery is not built yet; this adds the sets and the render rule).

**What:** `scripts/shape_sets.py` `SETS`: `height_only` (width fixed 4, height 4 to 15) and `width_only` (height fixed 4, width 4 to 12; width runs from the range's y to its x, as in the shared axis). They are `SessionConfig` field values only (`canopyWidthRange`, `canopyHeightRange`), so `world.py`, `visibility.py`, the collider and the rim light work as for the shared axis, and a collapsed width range (height-only) gives a constant canopy radius (spacing and harvest range independent of the shape). New fields: `fruitSizeFollows` (Nothing 0, Height 1, Width 2) and `fruitSizeSlope` (0.3), read by `SessionConfig.FruitRadiusFor` and `Tree.ApplyAttributes`: fruit radius = `fruitRadius * (1 + slope * (size - mid) / half)`, linear in the followed dimension, +-30% across its range (0.49 to 0.91 at the base 0.7). Default Nothing: existing assets are unchanged. Render only: nothing to regenerate. `shape_sets.py <set> <asset>` prints the `unity command set_serialized_field` lines that apply a set.

**Chosen from renders** (Python mock-ups at the game's camera: eye height 5.1, 75 degree vertical field of view, 20 and 40 units): the PI preferred the linear scaling to a strictly proportional one, which gives 0.29 to 1.11 (a 3 to 4 times change) and lets the fruit size dominate the picture. The ranges were raised from 1 to 15 / 1 to 6 after the first renders: with a minimum width or height of 1 the fruit (radius 0.7) were as big as the bush and the shape read as a cluster of fruit.

**Known issues, not solved:** (1) both sets grow to the biggest bush at their high end, so a "bigger is better" prior can carry over unless the rewarded end is randomised; (2) absolute height or width depends on viewing distance, unlike the aspect ratio, so judging it needs size constancy; (3) tall bushes are visible from far away, which can change how often they are visited; (4) the slope, ranges and fixed dimensions are provisional ("tweak later" PI, 2026-11-05); (5) no assets use the sets yet.

## Session structure revised (PI, 2026-11-05)

**Decided, not yet built.** The first study's session ladder is replaced (when built) by P (random per-bush reward) and S1 to S7: colour linear, shape peaked, one of two features linear, one of two features peaked, weighted mixture of two, linear-times-Gaussian, and a 2-D Gaussian with a separate centre and width per axis (table in `docs/SCIENCE.md`, "Planned session structure").

**Why:**
- The hypothesis (more features, nonlinearity and interaction make a mapping harder to learn, slower and with a lower ceiling) needs a ladder that adds one thing at a time. The old ladder changed several at once (S1 had two distractors; S3 and S4 mixed a terrain feature with a visual one; S4 to S5 added an interaction and a bump), and a pilot found the two-bump S5 too large a step.
- Moisture as a reward feature was spatially structured and tied to position (regional choices, hidden bushes on terraced terrain, a prior of its own); patch structure and scarcity are better studied in dedicated later experiments, so the first study keeps reward density about uniform and moisture, elevation and ground colour become decoration.
- A practice session with a random reward per bush carries no feature mapping into S1.

**S1 colour, S2 shape:** a peaked mapping is easier to see on shape, whose ends of the spectrum are clear, than on colour, which is a wheel (a peak on a wheel has no ends to compare). Counterbalancing colour against shape across participants is left for later.

**Not decided, left open on purpose:** hints (draft wording per session in the table; they state the class of rule and so change the old principle of never describing the mapping; pilots decide whether to keep them), the matching of reward statistics across sessions (parametric tuning), session durations, the Interlude's trial count for the 2-D sessions and its analysis, the ABAB alternation of feature sets and its counterbalancing.

**Rejected:** keeping moisture as a reward feature in the first study (its spatial structure is a confound for a complexity-and-learnability test; it is kept as machinery for later experiments); two S6-type 2-D sessions as written in the proposal (the second is S7); the two-bump S5 (pilot: too large a step); reporting hints as settled before a pilot.

**What it costs:** a Gaussian with per-axis widths and a product term (C#, `world.py`, mirrors, tests), a random per-bush value for the practice session, "identical" shape and colour as configuration, removing moisture from the Interlude's feature gap, the agents, the human analyses and the battery, redrawn assets and worlds, and about five more minutes of play.

## ABAB feature sets: machinery (2026-11-05)

**What:** two alternating feature sets, `A` (colour `warm_arc`, shape `height_only`) and `B` (colour `cool_arc`, shape `width_only`), in `scripts/feature_sets.py`. A participant has a **start variant** (0 or 1); the practice session (number 0) uses that set and session n uses `LETTERS[(start + n) % 2]`, so S1 already looks different from the practice and every session differs from its neighbours. The variant is a hash of the participant ID (FNV-1a, bit 16, `DesignVariant.ForPid`, mirrored by `feature_sets.variant_for_pid`, pinned by a test), so a participant who returns to an unfinished run gets the same sequence; no ID means A. `-variant A|B`, `?variant=A|B` (development builds only, like `?onlineUrl`) and `GameManager.variantOverride` override it for testing.

**Assets, not runtime overrides:** each (session, set) is an asset, `S1_A`, `S1_B`, with `S1_A_Interlude`, made by `scripts/build_sessions.py` from a template asset by copying it and setting the set's fields (`fruitColorRamp`, the canopy ranges, `fruitSizeFollows`, `fruitSizeSlope`; the Interlude also `interludeFor`). `GameManager.sequenceA` and `sequenceB` hold the two ordered lists and the one for the participant's variant is played; with both empty the old `sessionConfigs` list is played, as before. Which variant a session ran is in its name (`..._A` / `..._B`) and its logged config; **no data column was added** (the server, the session row and the database are unchanged; a server-balanced assignment is left for later).

**Why assets:** the world file, the Interlude file, the results database and the data all key on the asset's name, and a cloned `SessionConfig` would have to touch each of those lookups. The costs: a world file per (session, shape set), about 4 MB each, although only the canopy radius array differs between the two shape sets (the terrain, positions, attributes and per-fruit rewards are the same, from the same seed); sharing the terrain between variants would save most of it and needs the replay and visibility tools to compute the radius from the logged config, so it is not done. The template assets are not played.

**Rejected:** a random start variant per participant (a returning participant could get the other sequence); alternating each channel on its own parity (the two channels change together so a participant always sees one of two complete looks); logging the variant in a new column before the server work.

**Not done:** counterbalancing which feature is relevant in a session; server-side balancing of the two variants (a participant's hash is balanced in the long run, not per recruitment batch).

**Toggle between the two designs (2026-11-05):** `GameManager` has three lists and a `design` setting. `sessionConfigs` is the **default design** (the template assets as they are, no alternation); `sequenceA` and `sequenceB` are the **ABAB design**. `design` (Default or Abab) is the Editor setting; `StreamingAssets/online.json` `"design": "abab"`, `-design abab|default` and `?design=abab|default` (development builds only) override it, in that order of increasing strength. Selecting ABAB with the lists empty logs a warning and plays the default list. `scripts/build_sessions.py <P S1 ... S7> --wire` fills all three lists from the template names in play order (`--wire-only` when the variant assets exist), so adding a session means building its variants and re-wiring. Rejected: one list with a per-session flag (the two designs differ in every asset after the practice, so two lists read more clearly), and choosing the design from the participant ID (the design is a property of the deployment, the variant of the participant).

## New-ladder plumbing: constant features, random bush value, decoration moisture (2026-11-05)

**What:** `SessionConfig.shapeVaries` and `colorVaries` (default true; off gives every bush the middle value 0.5, so identical canopies or one fruit colour; the attribute draws are still made so no other random stream moves), `randomBushValueRange` (a value drawn uniformly per bush from the range and added to the reward function, independent of every attribute; stream 9 of the world seed, drawn only when the range is not (0, 0), so every existing world is unchanged), all read by `world.py` and `interlude.py` and checked in the world file's parameter list (`check_values`; Unity's `FindMismatches` carries the same keys). `world.FIELD_DEFAULTS` gives an older asset file (Unity writes a new field only when the asset is saved) the new fields' defaults.

**Moisture as decoration:** `moisture_matters(params)` is true when the moisture reward weight is not 0. When it is false, moisture is out of `interlude.feature_gap` (`feature_weights`: a channel that does not vary or does not pay has weight 0), out of the ignored-feature check of the designed Interlude, and out of what the simulated agents sense (`agent_moisture`: a constant 0.5, in the world, the Interlude's bush table and the human-agent replay). Sessions where moisture pays (S3 to S5 as they are) are unchanged. The human analyses (`human_analysis.py`, the carry-over scripts) still use the real moisture as a choice regressor: it tests whether the decoration steers choices.

**Interlude with a random reward:** the session's reward function is zero everywhere (the random value is the whole reward), so the Interlude's pairs tie and every trial's correct side is `either`, which the game already handles (`InterludeManager` scores `either` as correct and the practice Interlude awards no bonus). The Random-mode generator no longer redraws tied pairs when the session has a random reward.

**Costs:** `fingerprint.SIM_FIELDS` has the three fields (every environment hash changes; recorded simulator results are stale anyway once the sessions are replaced).

**Not done here:** the terrain configuration (one continuous low-relief setting for every session, an asset setting for the new sessions), the new reward terms for S6 and S7, and the assets.

**Test policy during the new-ladder milestones (PI, 2026-11-05):** `run_tests.py --fast` while building; the full run (`--all`, about 13 minutes: world and Interlude freshness, the fingerprint field check, the simulator, agent, battery and results runs) once at the end, after the last milestone. Checks the slow tests will need to confirm at the end: the fingerprint test (the three new fields were added to `SIM_FIELDS` by hand), the world freshness test (the new fields are written to a world file's parameter list only when they differ from the default, so the committed worlds should be unchanged), and the Interlude freshness tests (P, S1 and S2 Interludes were regenerated after the decoration-moisture change).

## Sessions P, S1, S2 of the new ladder (2026-11-05)

**Built:** `scripts/ladder.py` is the table of the ladder's reward functions and applies it to a template asset and its Interlude (the Unity CLI, an open Editor). P: `randomBushValueRange` (0, 4) and every weight 0 (world seed 200); S1: shape does not vary, colour `Linear` weight 4 (201); S2: colour does not vary, shape `GaussianPeak` weight 4, peak 0.65, width 0.2 (202). Moisture weight 0 everywhere (decoration), terrain as the old P, S1 and S2 (continuous, low relief). New world seeds (200 + the session number) so a participant who played the old sessions meets new worlds. `build_sessions.py` then makes the ABAB variants, generates the worlds and Interludes of the variants and (by default) of the templates themselves, and `--wire` fills `GameManager`'s lists.

**Provisional:** the reward numbers (best bush about 4 per fruit; which end of colour pays more and where the shape peak is are draws, not design), the durations (60, 90, 120 s, the old assets'), the Interlude lengths and modes (practice 3 random trials, S1 and S2 20 hybrid trials, the old assets'), and the instruction texts (the old files; the hint texts in `SCIENCE.md` are drafts). With one varying feature the Interlude's reward gap and feature gap are the same measure (S1 and S2 hybrid trials spread one gap).

**Replaced:** the old P, S1 and S2 assets and their worlds were overwritten; the old S3 to S5 assets and worlds are untouched until milestone 4. Until then the default and the ABAB design both play P, S1 and S2 only.

**Tests under the new ladder (2026-11-05):** the generator tests of `test_interlude.py`, `test_world.py` and `test_feature_flags.py` no longer depend on one session of the ladder: they set `shape_varies` and `color_varies` explicitly (the ladder's S1 and S2 have identical shapes or colours), and a shape-linear reward stands in for the practice session, whose real reward is random and has no designed Interlude (a designed-mode Interlude of a session with no relevant feature is not possible). The participant-replay test skips a run stopped before its first frame (the Editor test plays leave such runs in `ForagingData/`).

## Playtest tweaks to the ABAB sets (PI, 2026-11-05)

After a first playtest of ABAB S1 and S2:
- **`cool_arc` widened** from 120 degrees (215 to 335) to 165 degrees (185 to 350, teal to pink-magenta): the fruit were too hard to tell apart. The smallest 10% step rises from 3.7 to about 4.9; the gap on the hue wheel to `warm_arc` (20 to 140) is 45 and 30 degrees (it was 75 and 45). The protan, deutan and tritan steps stay near 2, 0.2 and 1 (hue-only ramps, see "Hue-arc colour sets").
- **A fixed shape is the set's smallest bush, not the middle of its range.** New `SessionConfig.shapeWhenFixed` and `colorWhenFixed` (default 0.5) give every bush that value when `shapeVaries` or `colorVaries` is off; the shape sets set `shapeWhenFixed` (0 for height-only, 1 for width-only), so S1 (colour varies, shapes identical) shows a 3 x 3 (height-only) or 4 x 4 (width-only) dome instead of a wide 4 x 8. Read by `world.py` and `interlude.py`; in the world file's parameter list only when not 0.5.
- **Height-only is taller and skinnier:** width 3 (was 4) and height 3 to 20 (was 4 to 15); the fruit radius follows the height as before (0.49 to 0.91). Width-only is unchanged (height 4, width 4 to 12).
- **`build_sessions.py` saves the assets before generating** (the generators read them from disk; a field set through the CLI is not on disk until `save_all`, which showed up as a stale world).
- The default design (the template assets and the shared aspect axis) is unchanged.

**Design modes and local quick testing (2026-11-05):** `GameManager.design` is now Default, Abab (ABAB lists, start variant A: the practice session uses set A, S1 set B, S2 set A), Baba (start variant B: S1 set A, S2 set B, to see the other set in each session) or Counterbalanced (the start variant from the participant ID, what a deployment plays); `online.json` `"design"`, `-design default|abab|baba|counterbalanced` and `?design=` (development builds) select the same names. `-variant` still overrides the start variant. **Quick test:** the Editor menu Foraging > Quick test (short sessions) (an EditorPref: per machine, not in the scene, never in a build) or `-quick` on a standalone build makes a practice session 15 s, any other session 30 s and an Interlude play at most its first 5 trials (`GameManager.quick*` fields), on a runtime copy of each session asset (`SessionConfig.QuickCopy`), so no asset changes. Written, compiled, not yet tested by a person.

## Capsule canopies for the ABAB shape sets (PI, 2026-11-05)

**Why:** a stretched ellipsoid sharpens its crown as it gets taller (and flattens it as it gets wider), so a "height-only" or "width-only" set still read as a change of shape, not of size. **What:** `SessionConfig.canopyForm` (Ellipsoid 0, Capsule 1) and `canopyEdgeRadius` (1.5). A capsule canopy is a half-buried cylinder of the canopy's width and height (visible height half the canopy height, as for the ellipsoid) with a top edge rounded by a quarter circle of constant radius: for height-only (width 3) a hemisphere on a cylinder that gets longer, for width-only (height 4) a flat top of growing radius with the same rounded edge. `Tree.cs` builds the mesh from the profile (cached per size, quantized to 0.05, so bushes of one size share a mesh), uses the mesh as the blocker (`MeshCollider` on the canopy, instead of the root capsule collider), places the fruit evenly by area over the top, the rounded edge and the wall, and takes the harvest ring and the visible centre from the visible height. Both shape sets (`shape_sets.py`) set the capsule form; the default design's shared aspect axis stays an ellipsoid. Render only: worlds and Interludes need no regeneration (the radius is half the width as before).

**Known:** `visibility.py` and `perception.py` model every canopy as an ellipsoid, so occlusion of capsule bushes is approximate (a capsule is wider than an ellipsoid of the same size at mid-height); the crown of the rim-light overlay is a 3% enlarged copy of the capsule mesh; written and compiled, not yet looked at in play (the PI tests this pass).

**Capsule canopies: the first version stalled the load and drew inside-out (PI playtest, fixed 2026-11-05).** Three defects: (1) the mesh triangles were wound inwards, so with back-face culling only the far inside of each canopy showed; (2) a `MeshCollider` added to the canopy object, which already has a `MeshFilter`, takes that mesh by itself, so each bush cooked a convex hull of the full canopy mesh (Unity's 256-polygon limit, a hundred "Couldn't create a Convex Mesh" errors and a load of about 20 s); the blocker is now a low-poly convex mesh (12 segments, a few rings, cached per size) on a child object with no `MeshFilter`; (3) the fruit loop's point `t = (attempt + 0.5) / max(count, attempt + 1)` drifts to the ground as attempts grow, so on a long wall every retry of an underground fruit chose the same low spot and ran 5000 attempts; the capsule takes `t` from a golden-ratio sequence with at most 300 attempts. After the fixes the capsule scene runs at the 120 fps cap in the Editor. Unity's built-in capsule primitive was considered: a scaled primitive stretches its hemispheres (the crown would change with the height again) and cannot make the width-only form (a flat top with a rounded edge), so the canopy stays a generated profile mesh.

**Capsule canopies: texture, fruit scatter and the width range (PI playtest, 2026-11-05).**
- **Texture:** the canopy mesh's UVs were scaled by each ring's circumference, which swirls the texture on the dome. They are now the sphere primitive's mapping (u round the bush 0 to 1, v along the outline from the top to the ground 0 to 1), stretched with the bush as the ellipsoid's was.
- **Fruit:** a golden-angle sequence (and a golden-ratio sequence along the profile) shows as a spiral on a long wall. A capsule canopy now scatters its fruit as the ellipsoid's jittered Fibonacci pattern does not on a long surface: points drawn at random by surface area from the bush's own seed, each kept at least 0.8 of the mean spacing from the others (dart throwing; the distance shrinks by 10% every 40 rejections), above the terrain. The ellipsoid's own placement is unchanged.
- **Width-only range:** 2.5 to 8 (was 4 to 12), height fixed at 4; the fixed-shape bush of a session where the shape does not vary is 2.5 x 4. The fruit radius still runs 0.49 to 0.91 across the range. The variant worlds and Interludes of the width-only set were regenerated (the canopy radius changed).

## ABAB is generated and not committed (PI, 2026-11-05)

**Decision:** after playtesting, the PI prefers the default design (the shared aspect axis and plasma ramp on the template sessions) and expects to keep it; the ABAB design stays as code that can be regenerated, and its large generated files are not committed. **What is generated and ignored (`.gitignore`):** the variant session and Interlude assets (`*_A.asset`, `*_B.asset`, `*_A_Interlude.asset`, ...), their world and Interlude files (about 4 MB per world), and `Assets/Resources/AbabSequences.asset`. **What is committed:** the code (`feature_sets.py`, `shape_sets.py`, `build_sessions.py`, `ladder.py`, `DesignVariant.cs`, `AbabSequences.cs`, the capsule canopy form, `fruit_ramp.py`'s arcs) and the default design's templates, worlds and Interludes. **Regenerate with** `./venv/bin/python scripts/build_sessions.py P S1 S2 ... --wire` (an open Editor; add the bases as the ladder grows); `GameManager.design` Abab, Baba or Counterbalanced then plays it.

**The sequence lists moved off the scene:** the ABAB lists are the generated `Resources/AbabSequences` asset (a `ScriptableObject`, loaded with `Resources.Load`, included in a build with the variant assets it references), not fields of `GameManager`, so the committed scene never references an ignored asset; without the asset the ABAB designs are unavailable and `GameManager` logs a warning and plays the default list. The default list (`sessionConfigs`) stays on the scene and `build_sessions.py --wire` still fills it from the templates.

**Archiving later:** if the default design is kept for good, the ABAB code can be moved to an archive branch or folder; nothing else depends on it (the capsule canopy form and the fruit-size rule are `SessionConfig` options that default off).

## ABAB feature sets: the exploration in one place (2026-11-05)

A summary for whoever reads only this; the entries above hold the detail. **Question:** can alternating two complete looks (colour ramp and canopy shape) across sessions keep earlier learning from carrying over? **Path:** (1) the first idea was a different practice look (cube bushes, gray fruit), built and removed the same day when the two-set alternation replaced it; (2) colours: a search for a second ramp found that a hue-only pair (constant lightness, so lightness is never the reward axis) gives steps near 4 to 5 and fails for colour-blind participants, while ramps that also vary in lightness score better but could make lightness a reward cue (hue arcs `warm_arc` 20 to 140 degrees and `cool_arc` 185 to 350 chosen); (3) shapes: aspect-ratio ellipsoids were replaced by height-only and width-only sets after mock-ups, then by a capsule canopy because an ellipsoid's crown sharpens with its height; tussock, lobed and waisted shapes were looked at and not used; (4) machinery: start variants from the participant ID, per-variant assets, Default / Abab / Baba / Counterbalanced designs, a quick-test mode; (5) a playtest of the result: the PI preferred the default design, so the ABAB files are generated on demand and not committed (entry above). **Kept in the repo:** the code and the `SessionConfig` options (`canopyForm`, `canopyEdgeRadius`, `fruitSizeFollows`, `fruitSizeSlope`, `shapeVaries`, `colorVaries`, `shapeWhenFixed`, `colorWhenFixed`, `randomBushValueRange`, which default to the old behaviour), `fruit_ramp.py`'s arcs, and `GameManager`'s design modes. **Not kept:** the variant assets, their worlds and the sequence asset. **If the default design is kept for good**, the ABAB-only code (`feature_sets.py`, `build_sessions.py`' variant steps, `DesignVariant.cs`, `AbabSequences.cs`) can move to an archive branch. See "ABAB feature sets: what was tried" in `docs/SCIENCE.md` for the findings and what reviving it would need.

## Sessions S3, S4, S5 of the new ladder (2026-11-05)

**Built** with `scripts/ladder.py S3 S4 S5 --recreate` (a copy of S2 and S2's Interlude each, then the fields of the ladder table): S3 colour `InvertedLinear` weight 4 with shape varying but not paying (seed 203, 120 s); S4 shape `GaussianPeak` weight 4, peak 0.30, width 0.2, colour varying but not paying (204, 150 s); S5 shape `Linear` 2.4 plus colour `InvertedLinear` 1.6 (205, 180 s). Copying S2 gives them the continuous low-relief terrain (the old S3 and S4 were terraced because moisture paid there; moisture weight is 0 now), the hybrid Interlude and the rest of S2's settings; the durations and instruction files (`SESSION_ONLY`) are the old assets' and the Interlude's own settings stay. **Why this shape:** the plan's contrasts (S1 against S3, S2 against S4) need the same feature and function class with a distractor added, so S3 and S4 repeat S1's and S2's, with the direction (S3) and the peak position (S4) changed so the earlier answer does not carry over; the choice of which feature is relevant, and its counterbalancing, is left to later (PI, 2026-11-05: "we can counterbalance, or run multiple sessions"). **Provisional:** the weights (S5 is 2.4 and 1.6, a 60/40 split; the reward spread across sessions is not matched yet), the durations, the instruction texts. **Not built:** ABAB variants of S3 to S5 (generated on demand), S6 and S7.

**Tests after S3 to S5 were replaced (2026-11-05):** several generator tests (terraced moisture, moisture as a reward feature, extrapolation trade-offs, bumps) had been written against the old S3, S4 and S5. `scripts/legacy_sessions.py` keeps those assets (`scripts/fixtures/legacy_S3.asset` to `legacy_S5.asset`, from git commit d6f3576) and `legacy(name)` gives the overrides that make the S2 template behave like them, so the tests still exercise those generator paths without depending on the shipped sessions.

## Sessions S6 and S7, and the two new reward terms (2026-11-05)

**Reward terms:** (1) `RewardBump.widthColor`: the Gaussian's spread along colour, 0 meaning the same as `width` (a round bump), so the S7 bump has its own spread on each axis (`width` is along shape) and every existing asset behaves as before; (2) `RewardProduct` (a list `products` on the reward function): `height * f(linear feature) * exp(-(g - center)^2 / (2 * width^2))` with `f(x) = x` or `1 - x` and the Gaussian on the other feature. Python mirrors in `world.bush_value`; `check_values` and Unity's `FindMismatches` carry the new fields (a product's, and a bump's colour spread when not 0, are written to the world file only when present, so earlier worlds stay identical, and a config that has them against a file without them is stale). `interlude.relevant_features` counts a product like a bump (both features relevant) and designed-mode Interludes are refused for either (their contrasts assume additive terms).
**Values:** S6 shape up times a colour peak at 0.6 (width 0.25), height 4 (seed 206); S7 a 2-D Gaussian at (shape 0.30, colour 0.70), spreads (0.25, 0.15), height 4 (207). Provisional like the others: the reward spread across sessions is not matched, and S6's best bush needs shape 1 and colour 0.6, so the optimum is at the edge of the shape range; the share of bushes above half the best is 16% for S7 (the old S5's bump had about 17%, found by trial and error in the pilots). The Interlude stays hybrid (20 trials, 2 repeats); whether 20 trials recover an interaction is the later Interlude analysis.
**Not done:** the carry-over scripts (`prior_carryover.py`, `carryover_decay.py`) summarise a session's rules as a count of bumps and do not know products; the agents' critics were not changed (an additive critic cannot represent either interaction; the joint-kernel GP can).

## Terraced terrain with less relief for every session, and new durations (PI, 2026-11-05)

**Terrain:** `ladder.py` `TERRAIN` sets on every template session and its Interlude: `moistureTerraceLevels` 4, `moistureTerraceSharpness` 0.3, `moistureTerraceResidual` 0.1, `terrainNoiseFrequency` 2, `terrainMaxElevation` 6 (the old terraced sessions: 12). Moisture pays in no session, so the terraces are decoration (plateaus of four ground colours and heights). The value 6 is a first guess at "less" and is one number in `TERRAIN`. Positions and attributes of the bushes do not depend on moisture, so a regenerated world differs in its terrain grids, the bushes' moisture and elevation and the Interludes' placements. The generated ABAB variants carry the old terrain until rebuilt (`build_sessions.py`). **Durations:** practice 30 s, S1 and S2 90 s, S3 and S4 120 s, S5 to S7 180 s.

## Spatial evenness of the reward: tile balancing and swaps (PI, 2026-11-05)

**Request:** make harvesting even over the map at several spatial scales (a lucky participant should not find and exhaust a rich cluster), as dedicated methods that can be turned on or off per experiment; compare the improvement over a random draw and over simply choosing a new seed; no simulated foragers in the metric ("too many independent variables"); a mild amount of randomness is wanted and inevitable.
**Built:** `scripts/spatial.py` (metrics, `tile_assignment`, `optimise`, `balance`), `SessionConfig.spatialBalance` (Off 0, Tiles 1, TilesAndSwaps 2; Off by default, in `ladder.py` as `SPATIAL_BALANCE` for every session), the world generator's use of it (stream 10 of the world seed; `world.py` draws the practice session's random value before the balance step so the stream is unchanged when it is off), `spatial_report.py`. The world file's parameter list carries `spatialBalance` only when not 0, so existing worlds are byte-identical; Unity's staleness check treats a missing name as Off.
**Method:** the records are dealt to other positions, so the marginal distribution of shape, colour, the random value and the reward are exactly the independent draw's. Tiles: hierarchical stratified dealing over tiles of 240, 120 and 60 units (the sorted values dealt by stride scheduling with random starting phases, random order within the finest tile), so each tile has an even mix of reward quantiles at every scale. Swaps: random pairs of bushes exchange records when the cost falls, until the target 0.3. **Cost:** the mean over scales and two channels (the reward and its top-decile indicator) of the squared ratio of the disk-mean spread to its random-assignment null (1 for a random world), tracked incrementally with the disks each bush is in. **Why records and not values:** the reward function and the attribute draws stay what they are, and the shape's canopy radius moves with the record.
**Measured** (20 seeds, practice, S2, S5, S7): cost as drawn 1.02 to 1.08; best of 5 random seeds 0.86 to 0.89; tiles 0.55 to 0.57; tiles and swaps 0.30; largest top-decile cluster 4.3 to 5.0 bushes as drawn, 2.8 with tiles, 2.1 to 2.3 with swaps. A seed search is a small part of the gain.
**Limits:** it needs a reward that does not depend on moisture (the moisture stays with the position; `generate_world` refuses otherwise); the 0.3 target and the scales are module constants (`SWAP_STEPS`, `TARGET`, `SCALES`), not config; the metric does not look at the terrain's visibility (hidden bushes) or at the lattice spacing beyond the cluster link; no worlds were regenerated with it on, so every committed world is still the independent draw.

**Spatial balance turned on for the ladder, with finer scales (PI, 2026-11-05).** `SPATIAL_BALANCE` in `ladder.py` is TilesAndSwaps and every session's world and Interlude was regenerated. The PI's reasoning: the large tiles and radii average out on their own, so the scales matter at the foraging scale. Measured on S2 (8 seeds): the spread of disk means in units of the bushes' own spread is 0.69, 0.56, 0.44, 0.31 and 0.15 at 30, 45, 60, 120 and 240 units for a random world, so patchiness a participant meets is at the scale of a few neighbouring bushes. Optimising at 60, 120 and 240 left 0.61 at 30 units; **the scales are now 40, 60 and 120** (disks of at least 2 bushes below 60 units) and the swap target 0.4, giving about 0.56, 0.40, 0.21 and 0.09 at 30, 45, 60 and 120 units and a largest top-decile cluster of 1.8 to 2.0 (random: 4.3 to 5.0). Choosing the best of 5 seeds gives cost 0.91 to 0.94 against 0.40. **The cost of fine scales:** neighbouring bushes become negatively correlated (Moran's I at 15 and 22 units about -0.2 for tiles, -0.4 at target 0.4, -0.6 at target 0.3, against 0 for a random world), a regularity that stronger targets make more visible; the target is the knob (`spatial.TARGET`). Each regenerated world's per-scale numbers are reproduced by `spatial_report.py`; the earlier numbers at scales 60, 120 and 240 are superseded.

## ABAB archived; adversarial review clean-up (PI, 2026-11-06)

**ABAB archived.** After playtesting the PI kept the default design, so the alternating feature-set code left the project: `feature_sets.py`, `shape_sets.py`, `build_sessions.py`, their tests, `DesignVariant.cs` and `AbabSequences.cs` moved to `archive/abab/`; the capsule canopy (`Tree.cs`), `CanopyForm`, `FruitSizeFollows`, `GameManager`'s design toggle, `OnlineSettings` `-design`/`?design=`, the `fruit_ramp.py` hue arcs and the generated variant assets were removed (`archive/abab/removal.patch` reverses the edits). The earlier ABAB entries above stay as the record of why. The worlds do not change (no ABAB field was in a `check_values` key). The default design's world generation is `ladder.py`, `world.py --unity`, `interlude.py` (no `build_sessions.py`).

**The sensor does not read the reward (red-team RT-5).** `agent_moisture` made simulated agents sense a constant moisture when moisture was decoration, which read the hidden reward function in the percept and spared agents a distractor participants see. Removed: agents sense the terrain's moisture in every session (the ladder's critics must learn that it pays nothing, as participants do). The Interlude designer still uses `moisture_matters` (it knows the reward); the Interlude sidecar no longer has a `moistureMatters` key (the Interludes were regenerated). Agent results recorded before this are not comparable (the engine and agents hashes moved).

**Colour constraint relaxed.** Plasma is the default ramp; its orange-to-magenta range includes red hues and its smallest 10% step is 2.6 for the worst vision type. The "no red" and "no green" constraints left CLAUDE.md and `test_fruit_ramp.py` (the step check now needs more than 2.5).

**Review fixes.** `spatial.py` joined `ENGINE_FILES` (balanced worlds depend on it); `human_agents.session_params` takes the logged reward function (pilot S3 to S5 were replayed with another session's); `prior_carryover.py` skips participant sessions whose logged world differs from the current asset of the same name. **Deferred (PI):** the pilot sessions' names (P, S1 to S5) mean other sessions now; rename when the experiment/session structure is introduced, then key sessions by name and world hash (`human_curves.py` pools by name).

## Experiments: a run per (participant, experiment) (PI, 2026-11-06; server side, milestone 1)

**Why:** the game is becoming experiment-centric. A participant logs in once (Prolific ID or name, one signature), sees a menu of experiments (Tutorial, Complex Features, later others), each a progression of sessions with its own rules, and may leave and continue. Experiment titles change from time to time, so a title is data (`experiments.title`) and the code (`TUT`, `CF`, the asset prefix) is the key.

**Decisions:** (1) **One run per (participant, experiment)** (`runs` unique on the pair), not one run per participant with experiment-tagged sessions: a run keeps contiguous session indices 0..n-1, its token, its resume of the latest session and its finish check, so `append`, `resume_state`, `pull`, `replay` and `human_data` work per run unchanged. The rejected alternative (sessions carry an experiment and an experiment-local index inside one run) would have changed the contiguity rule, resume, finish and every reader. (2) **A participant token** from `participant-start` authorizes the menu and starting runs, and feedback for the participant's own runs (so a finished experiment's Completed screen can show its code and take or replace feedback); a run token still authorizes uploads. Logging in with a known ID issues a fresh participant token, as returning with an ID always issued a fresh run token (so anyone who knows an ID can log in as that participant; Prolific IDs are 24 random characters, typed IDs are for testing). (3) **Consent once per participant and consent version**, at login; the server answers `needs_consent` for an ID with none of the client's version on file and creates nothing until the signature arrives. (4) **Prerequisites are enforced by the server** (`experiments.requires`, checked when a run is created; the menu's `unlocked` only shows it). (5) **Completion codes per experiment** in the `experiments` table (not an environment variable per experiment); a finished experiment is not rerun but `run-start` returns its code. Payout settings are stored per experiment (`payout`, not read by the server) and decided later. (6) **A build offers experiments** (`release_experiments`: code and session count), replacing `releases.n_sessions`. Never change an experiment's session list while a participant is mid-run (a run keeps the count of its first build).

**Migration:** existing (debugging) runs become the experiment `legacy`, one participant each, so nothing is lost; `test_server.py` applies the migration to a database holding old rows. **Not deployed** (the PI deploys). **Next:** the client (ExperimentConfig assets, the naming scheme with experiment prefixes, the menu and login screens, DataPipeline per run, per-experiment downloads).

## Experiment assets and the naming scheme (PI, 2026-11-06; milestone 2)

**Names:** every session asset starts with its experiment's code: `TUT_S1` and its Interlude `TUT_I1` (the Tutorial: the old practice session P, random reward, seed 200), and `CF_S1` to `CF_S7` with `CF_I1` to `CF_I7` (Complex Features, the old S1 to S7, seeds 201 to 207). `CF` stands for the experiment's title and can be changed with it (the title is data: `ExperimentConfig.title`, `experiments.title`); the code is the key (asset prefix, folder, database). The experiment's code is read from the asset name (`SessionConfig.ExperimentCode`, `world.experiment_of`): the part before the first underscore, so there is no field to keep in step with the folder. Interludes are `<code>_I<n>`, found from their session by `interludeFor` and by `world.interlude_name`.

**Where things live:** `Assets/ScriptableObjects/Experiments/<code>/` holds `<code>.asset` (`ExperimentConfig`: code, title, `requires`, the ordered session list, `downloadPerSession`) and the session and Interlude assets; `Assets/StreamingAssets/Experiments/<code>/` holds everything the experiment downloads: its instruction texts, worlds and Interlude files (so a per-experiment manifest is a folder listing, milestone 5). `instructionsFile` is now a path under StreamingAssets (`Experiments/CF/instructions_S3.txt`); `consent.txt` and `instructions_resume.txt` stay at the root. The generators and tools follow the layout (`world.unity_world_path`, `replay.find_world_file`, `server_admin register-worlds` and `archive_worlds`, `ladder.py`, `run_tests.py`).

**`GameManager` plays an experiment:** its session list is the experiment's (`GameManager.ActiveExperiment`, set by `BeginExperiment`, which the menu will call), falling back to the `defaultExperiment` field of the scene's GameManager (Complex Features) when the game starts from the scene without a menu. The old `sessionConfigs` list is gone. The "session N of M" numbers already counted over the active list, so they are per experiment now.

**The old names still work** in Python (`world.LEGACY_NAMES`: `P`, `S1` to `S7` and their `_Interlude`s map to the new names) because the tests, the agent battery and the results database call sessions by them; they mean the current sessions, which they already did after the ladder replaced the old ones. Not renamed: the pilot data (logged names are the old ones).

**Done by a headless Editor run** (`unity run` with a temporary editor script, deleted afterwards): `AssetDatabase.MoveAsset` renamed and moved the assets (GUIDs kept, so the scene and the other references survived), and the script set `interludeFor` and `instructionsFile` and made the two `ExperimentConfig` assets and the scene's `defaultExperiment`. All worlds and Interludes were regenerated (their content did not change except where the generators changed). **Renaming a code later** is the same operation by hand: rename the assets and the folders, fix `interludeFor` and `instructionsFile`, regenerate or rename the generated files, and update the database rows (`experiments.code` and the runs' `experiment`); never while a participant is mid-experiment, and past data keeps the old names.

## The experiment menu and login (PI, 2026-11-06; milestone 3, with the client half of milestone 4)

**Built (compiled headless, not played):** `Bootstrap` (the Boot scene, which is the menu: no new scene), `ConsentScreen` split into an ID screen and a consent screen (the agree checkbox is gone: the typed signature is the agreement; a returning participant is not asked again), `MenuScreen`, `ParticipantSession` (login, run-start and feedback calls, the standings), `ExperimentCatalog` (`Resources/ExperimentCatalog.asset`: TUT then CF), the Editor's `Foraging > Experiments` window (`ExperimentPlayer`). `DataPipeline` no longer starts a run itself: it adopts `ParticipantSession.PendingRun`, which the menu got from `run-start` (with the resume state for Continue, handled as before), and at the end of an experiment shows the completion screen (code, feedback, "Back to the menu", and "Return to Prolific" when the address carries a Prolific ID) whose menu button calls `DataPipeline.ReturnToMenu` (destroys the pipeline and resets its statics, then loads Boot). `GameManager.BeginExperiment` resets the session list, index and totals.

**Choices:** (1) The menu is part of the Boot scene, not a scene of its own: one scene already does the preload, the login and the click-to-begin, and the statics (`ParticipantSession`) survive the reloads. (2) After choosing an experiment a browser still shows "Click anywhere to begin" (the pointer lock and audio need the click, and the menu's own click is consumed by the button). (3) The Editor and lab builds with no server offer every experiment, unlocked; `-pid` on a lab build's command line skips the ID screen and asks for no consent, as before. (4) A finished experiment's completion screen can take or replace feedback with the participant token (no run token exists in the menu). (5) A refresh of the menu is a new login (a fresh participant token each time), so a second tab logging in as the same ID makes the first tab's menu calls fail with a message to reload.

**Not built:** per-experiment downloads (milestone 5: the browser still preloads all of StreamingAssets before the login), a scroll for more than six experiments, progress for a Continue beyond "n of N parts", `rename_experiment.py`. **To verify by playing:** login and consent in a browser build with the server, Continue after quitting mid-session, the prerequisite lock, the completion screen and its feedback, the Editor window.

## Session preview in the Editor (PI, 2026-11-06)

**Why:** the game scene builds its world at Start, so the Scene and Game views were empty before Play. `Assets/Editor/SessionPreview.cs` builds the last non-Interlude session of the GameManager's `defaultExperiment` (CF_S7, the richest world, for Complex Features; TUT_S1 for the Tutorial) in edit mode with the game's own components: a `TerrainManager` on a new ground object for the terrain (the session's mountain colours are applied to a copy of the material, because `TerrainManager.Start` would instantiate one, which edit mode reports as an error) and the bush prefab with `Tree.Awake` and `ApplyAttributes` for the 700 bushes. Everything is under one root marked `DontSaveInEditor | DontSaveInBuild`, so it is never written to the scene, and it is cleared when Play starts (the game builds its own world). An `EditorApplication.update` check, once a second, builds it when it is missing (the Editor or scene just opened, a recompile, the end of Play) and rebuilds it when `defaultExperiment` changes (`Foraging > Preview on scene open`, on by default; the menu items also build and clear it by hand). The first version relied on `sceneOpened`, which does not fire for the scene the Editor opens at start, and showed CF_S7 whatever the default was. Checked in the Editor: 700 bushes, no console errors, the Game view shows the session (terrain, fog, bushes with fruit).

**Touched runtime code:** `Tree.cs` calls `Discard` where it called `Destroy` (six places): `Destroy` is an error in edit mode, `DestroyImmediate` is not; the behaviour in play mode is unchanged. **Not verified:** the Scene view framing of the menu command (a capture of the Scene view showed the view unchanged); the preview on a very slow scene open (700 bushes build in a few seconds).

**Fix (same day): the preview left copies behind.** `SessionPreview.Clear` found its root with `FindObjectsByType`, which skips objects that are not saved, so it never removed anything: every rebuild (scene open, a change of `defaultExperiment`, the end of Play) added another copy of the world, the copies were still there during Play (extra bushes, non-interactive) and, once a domain reload had lost the materials made in edit mode, they showed pink. `Clear` now takes the roots from the loaded scenes. The preview is also cleared before a recompile, before the scene is saved and when the Editor quits, so no stale copy survives either. Checked in the Editor: three builds in a row leave one root, Play has none, and after Play one fresh root is rebuilt; no console errors. If objects built in edit mode ever cause trouble again, drop the preview (delete `Assets/Editor/SessionPreview.cs`; `Tree.cs`'s `Discard` can stay).

## Light fog in the ladder's sessions (PI, 2026-11-06)

**What:** fog was off in every session (a Decisions entry above: the scene's 80 to 120 fog hid every bush beyond 120 units, which acts as a view limit). The ladder's sessions and Interludes now have light linear fog: `SessionConfig.fogEnabled` on, `fogStartDistance` 100 and `fogEndDistance` 300 (new fields; `scripts/ladder.py` `FOG`; `GameManager` sets `RenderSettings.fogMode`, start and end from the session). Nothing nearer than 100 units is touched; at 200 units a bush is half fogged; the colour is the scene's fog colour (grey), the mountains take `mountainFogStrength` (0.3) of it. **Why:** far bushes are hard to make out anyway and the fog hides how far away the unreadable ones are, while the preview (which uses the scene's settings) already looked fogged. The PI tunes the distances by hand in the Inspector (the three fields on any session asset); `SessionPreview` follows an Inspector edit of the active experiment's session within a second (it applies the session's fog to the scene's render settings, which the next save keeps).

**Watch:** fog changes what a participant can see at a distance, so pilot data without fog is not directly comparable; the simulator's sensor (`ConePercept` distance) does not model fog (a known gap, `visibility.py` neither), so its distance should be chosen to match the fog once the level is settled. The assets were set with the CLI (only the three fog fields, so Inspector tweaks stay); a future `ladder.py` run sets them with everything else.

**Fog level chosen (PI, 2026-11-06):** after trying the first values (100 to 300) by hand the PI settled on `fogStartDistance` 50, `fogEndDistance` 200 and `mountainFogStrength` 0.15, set on all 16 session and Interlude assets (CLI, only those fields) and in `ladder.py`'s `FOG` (the new fields' defaults are 50 and 200 too). Everything said above about comparability and the simulator's sensor not modelling fog stands, with a closer fog: bushes are half fogged at 125 units.

## A little more light (PI, 2026-11-06)

**What:** the fog dulled the arena, so two new `SessionConfig` knobs brighten it: `sunIntensityScale` (multiplies the sun's intensity curve at every elevation; 1.2) and `postExposureOffset` (stops added to the post-exposure curve at every elevation; +0.3 EV). Both default to "no change" (1 and 0) and are set on the 16 ladder assets (CLI, only those fields) and in `ladder.py`'s `LIGHT`; `SunController.EvaluateLighting` applies them. **Why two:** the sun's intensity acts on the canopy and fruit highlights only (the terrain and fruit shaders ignore it, see "What responds to the sun" in CLAUDE.md), so raising it alone would leave the ground, most of the arena, as dull as before; post-exposure brightens everything on screen, and the fruit undo it (`fruitExposureCompensation` 1), so fruit luminance, a data channel, does not change. The values are a first guess for the PI to tune by hand; the Editor preview cannot show them (the sun runs in play mode only). **Watch:** brighter canopies and ground change the contrast the fruit are seen against, though not the fruit; pilot data from before the fog and the light is not directly comparable.

## Per-experiment downloads (PI, 2026-11-06; milestone 5)

**What:** a browser no longer preloads all of StreamingAssets before the login. `streaming_files.txt` (written by `BuildInfoWriter` before each build) lists only the common files (everything outside `Experiments/`: consent, online.json, build_info, the resume text); the files of an experiment are fetched when the participant chooses it (`StreamingData.Fetch`, with a "Loading <title>... n%" screen in `Bootstrap.Begin`). Which files: `ExperimentConfig.FilesOf(session)` (the session's world, its Interlude file and its instruction text, computed from the assets themselves, so there is no per-experiment manifest to keep in step) and `FilesToStart()` (every session's, or with `downloadPerSession` the first session's only). With `downloadPerSession` the game fetches the next session's files while the current one runs (`GameManager.FetchNextSession`, called from `Awake`); the end screen waits ("Loading the next part...", `NextSessionReady`) rather than load a session whose files are not there, and retries a failed fetch. Desktop and the Editor read the files where they are (nothing is fetched).

**Why this and not per-experiment manifest files:** the session assets already name every file (`WorldData.PathFor`, `InterludePathFor`, `InstructionsFile`), so the list is derived where it is used; a manifest would be a second copy that can go stale. **Checked:** all 40 files the two experiments name exist. **Not verified:** a real browser download (the old `streaming_files.txt` in the working tree is stale until the next build rewrites it); `downloadPerSession` is off in both experiments, so the per-session path has not run. The download size: before this the browser loaded all 32 MB before the login; now the common files (a few KB) first, then one experiment's.

## Analysis tooling and experiments (PI, 2026-11-06; milestone 6)

**Done:** `human_data.py` reads the new schema (the participant through `participant_id`, the signature through the participant's consent, the run's `experiment` and `participant_id`) and writes them: `participants` gains `participant_id` and `experiment` and `sessions` gains `experiment` (columns added at the end; an old `humans.sqlite` gets them by `ALTER TABLE` and the rows fill when downloaded again, `download --all`); `run.json` carries both (`server_admin pull` and `download` write the run row). A session's `block` is now its own name (`CF_S1`), taken from `interludeFor` for an Interlude (`CF_I1` shares `CF_S1`'s block), with the names before experiments (`S1`, `S1_Interlude`) still paired the old way. `human_curves.py` groups by `block` and kind instead of by name, so sessions of different experiments are never pooled; its default sessions are `CF_S1` to `CF_S7`. `server_admin runs` prints the experiment. These need the migration deployed (the queries use `participant_id` and `experiment`); until then `human_data download` fails against the old schema.

**Not ported (the pilot analyses):** `idle_analysis.py` (and `human_gap.py`, `prior_carryover.py`, `carryover_decay.py`, `human_analysis.py`, which import its `MAIN`) still key on the names before experiments (`P`, `S1` to `S5`) and on one run per participant. They were written for the old six-session pilot, whose worlds no longer exist under those names (the worlds are skipped with a warning); porting them is a design of its own (seven sessions, two features, bumps and products, one run per experiment) and waits until there is data from the new ladder. `human_agents` and `replay` work for either naming, since they load the logged session name.

## First browser test of the experiments, checked in the database (2026-11-06)

One participant (peter1) played the Tutorial (TUT, 2 sessions) and Complex Features (CF, 14 sessions, short `?quick=1` lengths) on the development build of `f11e958`. **Checked:** both runs `finished`, build `f11e958` clean, no duplicate runs or participants; every session present, contiguous (event count equals the largest sequence number + 1 in all 16), one `session_end` each, the trajectory ends where the session ends, the final score equals the sum of the fruit rewards and the last running total in all 8 non-Interlude sessions, every world and Interlude hash registered; the 38 Interlude trials have no missing choice or response time (2 timed out); consent was stored once for the participant; and `scripts/replay.py` reproduces every logged harvest of all 16 sessions from the downloaded trajectories. The legacy data (7 runs, 4 finished and 3 in progress, under experiment `legacy`) is intact. **Fixed:** `server_admin.archive_worlds` looked for worlds only in the experiment folders, so downloading the legacy runs warned; it now also tries the flat `Worlds/` folder of the builds before experiments.

## Totals and points in the menu (PI, 2026-11-06)

**What:** (1) The last session's end screen is an ordinary one (its own points, "Press Enter to continue"); the totals are on the experiment's completion screen (`DataPipeline.ShowComplete`: "Points earned: N", then the completion code), not on the last Interlude screen. (2) `ExperimentConfig.countsTowardTotal` (off for the Tutorial): the completion screen shows no total for such an experiment and the menu leaves it out of the total; practice sessions and practice Interludes were already out of `GameManager.SessionScoreTotal` and `InterludeBonus` (they pay nothing), so the Tutorial adds nothing to either. (3) The menu has a Points column (a dash for a practice experiment) and a Total under it. The points come from the server: `server.menu` returns `points` per experiment, the score of its completed non-practice sessions plus the bonus of the trials of its completed non-practice Interludes, the same sum the game shows (new migration `20261107000000_menu_points.sql`, `ExperimentStanding.points`). **Not deployed:** the migration is written and tested locally (32 server tests, one on the points); the live server answers without `points` (the menu shows 0) until it is applied and the build is redeployed.

## Typography and music (PI, 2026-11-06)

**Font:** pair 4 of the candidates (a published comparison): **Nunito ExtraBold** for titles (size 54 and up) and **Nunito Sans** for everything else, **Nunito Sans Bold** for bold runs (HUD readouts, `<b>`; the weight table of the Nunito Sans asset points Bold at the bold asset). The three TTFs are static instances (`wght` 800, 400 and 700) cut with fontTools' `instancer` from the variable fonts in google/fonts, with their OFL licences, in `Assets/Fonts/`; the TextMeshPro font assets (dynamic atlases, 110 characters drawn in advance) are in `Resources/Fonts/`; `UiStyle` chooses by size and the scene's eight text objects were set the same way. Inter stays as the fallback asset. **Music:** synthesized in code (no licences; the CC0 candidates found for the menu loop and the jingle were not quite right and could not be listened to from here), three files in `Resources/Audio/` (`menu_loop` 32 s slow chord pads, `score_cue` a soft felt-piano arpeggio, `score_loop` 20 s quieter pad; no isolated tones, per the PI) played by `UI/Music.cs`: the menu loop from the Boot scene until an experiment starts, the arpeggio and then the score loop at the start of every score screen (sessions, Interludes, the completion screen), nothing during a session. Volume `SessionConfig.musicVolume` (0.3), fades 1.5 s. The generator is not in the repo (the WAVs are the product); regenerate by the same recipe if the loops change. **Not done yet:** the menu's 3D backdrop and the score-screen camera drift, and the wider layout restyle (spacing, alignment, hierarchy of the study's screens).

**Preview fix (2026-11-06, found while taking the mockup backdrop):** the Editor's session preview still turned magenta after a Play. An object marked not-saved survives a scene reload as a scene-less copy that still renders, with the materials the game's code made at runtime unloaded; `Clear` looked only in the loaded scenes, so these copies piled up (and `GameObject.Find` could return one). `Clear` now finds every root in memory (`Resources.FindObjectsOfTypeAll`), the presence check looks at the open scene's own root, the preview's runtime materials and meshes are marked DontSave, and an unhealthy preview (the first bush has lost its material) is rebuilt. Checked: two Play and Stop cycles leave one root and the bushes render with their materials.

## The study screens restyled (PI, 2026-11-06)

**Built from the approved mockups** (a published page, ten screens): `UiStyle` has the shared tokens (Title 72 and Heading 44 in Nunito ExtraBold, Body 38 and Small 28 in Nunito Sans, a spaced accent eyebrow), a generated nine-sliced **rounded sprite** and helpers over it (`Rounded`, `Place` for positions in reference pixels from the centre, `Pill` buttons 88 high, `Eyebrow`, `Backdrop`); one dark-glass panel (radius 28). New or rebuilt screens: `StatusScreen` (Boot: loading with a progress bar, connecting, click to begin, errors), the ID and consent screens, `MenuScreen` (status pills, a progress bar for an experiment under way, the Points column and the total), `CompletionScreen` (title, points, code, feedback, back to the menu and Prolific; replaces `FeedbackScreen`), `InstructionsScreen` and `ScoreScreen` in the game scene, and the HUD (the clock in an upper-left pill, the score in an upper-right pill, numbers only). The scene's own instruction panel, end-of-part panel and their texts are no longer used and stay hidden (the scene was not rewired).

**Parts, not sessions and Interludes:** the study's screens say "Part N of M" with N the position in the experiment's list (`GameManager.PartNumber`, `PartCount`); a session's central instruction is "Find the best fruit", an Interlude's "Choose the best fruit". The instruction files now start with that title line (the old `<b>Session {session} of {total}</b>` line is gone; `{part}` and `{total}` still work in the text) and end with their `Press [Enter] ...` prompt, which the screen shows as a pill; "Interlude complete" and "Choices complete" are gone. The score screen shows the points with no plus sign, in a panel. **Menu backdrop:** a pre-rendered frame of the world (`Resources/Backdrops/menu.jpg`, 215 KB) with a very slow zoom and sway, not a live render of a world in the Boot scene: that would need the terrain, bush prefab, lighting and fog in the Boot scene and a 2 to 4 MB world file in the browser's first download, for no change in how it looks. The score screens do have the real world behind them, with the camera turning at 3.5 degrees a second (`ScoreScreen`). Checked in the Editor with captures of each screen and a short quick-test session (instructions, HUD, score screen), no console errors; **not played in a browser**.

**Fixes after the first browser test (PI, 2026-11-06):** (1) the **prompt is the last line of the box** ("Press Enter to begin", "Click anywhere to begin"), under a rule, on the instruction, score and status screens, with the key in a chip (`UiStyle.Chips`: `[Key]` in any text); the loose pill at the bottom overlapped the Tutorial's controls reminder. (2) Those bottom hints, "Hold Space to harvest" and the controls reminder, are `HintPill`s (a rounded pill as wide as its text, keys as chips) at 140 and 44 pixels from the bottom, so they cannot sit under one another. (3) Instruction boxes are 1380 wide with 36 pixel text so a longer line does not wrap. (4) The completion code shrinks to fit its box. (5) **Music volume halved**, 0.15 on all 16 session assets and as the default. (6) **The backdrop is a still image shared by the Boot scene's screens** (one `BootBackdrop` canvas made once, below them): the jitter between screens was each screen building its own copy of a slowly moving picture, which started from rest, so the "slow zoom and sway" of the first version is gone (`BackdropDrift` deleted).


**After the second browser test (PI, 2026-11-06):** (1) The Boot scene's shared backdrop was empty: `BootBackdrop` set its "exists" flag before `Backdrop` ran, which then returned early (only the game scene's score screen, which builds its own, showed the picture); it builds first now. (2) **Palette kept** (blue slate; six alternatives were mocked up and none chosen). (3) Menu rows: a finished experiment is a full green bar and one under way a partial blue bar, with no "Completed" / "x of y parts done" caption; the pill stays only for not-started and locked rows (it carries the part count or the prerequisite). (4) The begin prompt is "Click to begin". (5) "View code" hides the "Connecting" status box before the translucent completion screen. (6) The welcome-back text lost its line about a harvest or choice starting again. (7) **The instruction box is wide (1640 px) and centred** with left-aligned text, instead of a left-hand panel with the world visible to its right (easier to read than a narrow centred one, consistent with the other centred boxes).

**Third browser test (PI, 2026-11-06):** the menu has no title, "Points" header or "signed in" line (the rows and the total say it); the login screen is "Welcome" (eyebrow) over "Foraging study" with "Enter your name/ID to continue" and no privacy note; the consent text is a one-line placeholder; the first-harvest message is a smaller centred notice box (`InstructionsScreen.Show(..., notice: true)`, no part number); the welcome-back text is two lines. **Stray highlight after a click and Enter:** not reproduced in the Editor; the page's canvas has no focus outline, tap highlight or text selection (`patch_webgl_page.py`), and a `UiStyle.Pill` button drops its selection after a click and has no keyboard navigation, so a later Enter cannot press it again. If it persists in a browser, look at which element is highlighted.

## Review of the experiments work (PI, 2026-11-06)

Adversarial review of everything since `8b25ee0` in the server, the experiment flow and the data tools (red-team and simplifier; full test run 556 passed). **Server (a new migration, `20261108000000_finish_run_checks.sql`; the two earlier ones are applied to production and stay as they are, so the simplifier's proposal to fold the points migration into the experiments one was refused):** (1) `finish_run` returns the **completion code only for a run the database confirms finished** (it used to return it with the problems, so a scripted call with nothing played got the real code), (2) a run whose build no longer lists the experiment is a problem, not a skipped check (it used to be marked finished at any session count, unlocking the next experiment), (3) the points of a run are defined once (`server.run_points`), used by the menu and returned by `finish_run`, and the completion screen shows the server's number instead of the client adding scores up (the client's running totals, `RestoreTotals` and the Interlude bonus static are gone; an offline run shows no points). **Admin:** `register-release --experiment CODE` reads the session count from the experiment asset at the commit (a mistyped count used to leave an experiment unfinishable and its successor locked), the release rows are replaced in one transaction, and `register-experiment` refuses a prerequisite that is not registered. **Client:** a browser build without `consent.txt` fails with a message instead of skipping consent; an experiment played directly (the Editor window, `-experiment`) ends in the menu and does not restart; `downloadPerSession` and the next-session prefetch are removed (never used by either experiment, never exercised; an experiment's files are downloaded when it is chosen); the session-numbering helpers that `{part}` made dead are gone. **Kept on purpose:** `experiments.payout` (payout ratios are decided per experiment, the column waits for them), the second `unknown_build` check in `start_run` (the error label is part of the tests; changing it needs a second copy of that large function). **Deferred:** `Refresh` answering `needs_consent` keeps the old standings silently (only reachable by deleting consent rows by hand); the session-count mismatch when a resume runs on a build with a different session count is not checked (a build is never changed mid-experiment, see the experiments entry); the human data download stamps every run with the participant's latest consent version (one consent text so far); `humans.sqlite` from before the experiments must be deleted and downloaded again (`_add_missing_columns` was removed).

## Experiments split by question (2026-11-06)

**What was decided (PI, with a design discussion; nothing built).** The single Complex Features ladder (CF_S1 to CF_S7) is to be split, and
extended, into experiments that each vary one family of things; the designs are in DECISIONS, "Historical: the planned experiments FN, RW, FI, PL, PA", the summary in `docs/SCIENCE.md`
("Planned experiments"). **Why:** the ladder changes the number of rewarded features, the nonlinearity and the interaction together (S5 goes back
to linear after S4's peaks, S6 adds nonlinearity and interaction at once), and duration, order and practice grow with the session number, so a
difference between two sessions cannot be assigned to one cause; each cell was also a single world with a single draw of weights and centres,
so one participant's S5 curve is one noisy sample. **Repeats:** a session is an instance from a pool (new seed, features, directions,
positions, weights), several per cell, so a per-participant per-condition estimate exists and the instance index is a regressor (practice at the
class is a result, not a confound). The order is an ease-in of the simplest cases, then intermixed in random order, so a participant cannot
assume the next session is harder (for example that three visible features mean three paying ones).

**Rejected or dropped along the way.**
- *Discrete cells for the number of rewarded features (visible and rewarded counts 2 of 3, 2 of 2 and so on).* Replaced by long sessions with
  three visible features and continuously varied weights, so the weak-weight detection threshold is a curve and the two- and one-feature cases
  are its corners (weights of zero). The distribution of the weights stays a TODO.
- *An oblique Gaussian ridge, and XOR (a saddle) or a reversal of one feature's direction across a gate.* The ridge was an unbounded line,
  effectively one feature in a rotated basis, and an axis-aligned 2D Gaussian with different spreads is separable (each feature's peak can be
  found alone); a **tilted, elongated 2D Gaussian** is the non-separable case with a place to find, so it replaced the ridge. XOR is two
  opposite-corner peaks tied by one rule: it overlaps the two-peak sessions of the sparse-rewards experiment and only tests inferring the second
  corner from the first. A gate with a flat off-region and the linear-times-Gaussian session (the old S6) are one family, so the interaction types
  became additive, sigmoid × sigmoid (the product is its shallow limit), sigmoid × Gaussian and the tilted bump. Three of those four are
  products of a function of each feature (additive in the log of the reward), so the analysis fits a multiplicative model besides an additive and
  a joint one; only the tilted bump is non-separable. A continuous mixture between additive and interaction was dropped as too hard as it stands.
- *Sparsity as the width of a bump.* A narrow 2D bump with the same width as a 1D bump is far sparser, so sparsity is defined in feature space
  (the fraction of the interval or plane in the top x% of reward) and matched across types where types are compared.
- *Knowledge of the reward function as a hint (patch experiments).* It is inferred from a participant's choices instead; the reward function is made
  easy to learn (linear in one feature, or additive in two) and redrawn per instance, with long sessions so the explore/exploit transition shows.
- *Time scarcity and patch contrast as experiments of their own.* Scarcity is always on (a session is too short to harvest every tile) and held at a
  fixed ratio; contrast is a variable in both patch experiments (crossed with travel cost in patch leaving; high early and low later in patch
  assessment, which confounds contrast with practice unless a second group runs the reverse or a random order).

**Not done, and the cautions.** The first draft of the patch-leaving hypothesis said the shortfall from the optimum grows with travel cost; that was
the assistant's addition, with no basis in the PI's design or a clean literature prediction, and was removed. `spatialBalance` evens the reward over
the map and conflicts with the patch experiments (off, or inside tiles); a moisture-paying reward conflicts with spatial balancing too, which bears
on FN's third feature; the Interlude's pair choice by reward gap does not cover typed pairs (RW), per-feature pairs (FN) or flat regions (FI). All are
listed as open items in DECISIONS, "Historical: the planned experiments FN, RW, FI, PL, PA".


## Generators split into stages; Designed Interludes removed (2026-11-09)

Phase 0 of building the five planned experiments (DECISIONS, "Historical: the planned experiments FN, RW, FI, PL, PA"). The world generator and the Interlude designer were written for the CF ladder: one lattice
placement, three attributes, a reward summed from per-bush terms, an Interlude built from three designed trial kinds.

- **Three stages in `world.py`: layout, assignment, reward.** Each is a table of functions chosen per session (`layout`, `assignment`, `rewardStage` in `SessionConfig`; empty = the lattice, the independent draw, the summed terms, which is
  what every session so far used). The random streams stayed numbered by use, not by stage, so every shipped world regenerates byte-identically. Spatial balance is an
  assignment (it needs the reward of the records it deals); the patch experiments will add a tile layout and a tile-mean assignment instead of using it, because their patch means are the design.
  Rejected: one `generate_world` with a branch per experiment (each experiment would edit shared code); a class hierarchy for stages (three small tables are enough).
- **Declared features.** `world.session_features(params)` says which features are visible and which are rewarded, and each reward stage reports its own relevance, so the Interlude designer, the instruction texts and the analysis read one source
  and a new reward term needs no edit to them. Moisture is declared only if it pays or the asset says `moistureVaries` (not yet a `SessionConfig` field: FN adds it with flat terrain), so a decoration moisture is not a channel of the feature gap, as before.
- **Designed Interludes removed.** They searched placements for moisture relations that only the old terraced S3/S4 needed, and their trial mix assumed additive terms. The default is Hybrid, which already
  serves the continuous-terrain ladder. `interludeMode` 0 is kept as `RetiredDesigned` so the numbers in logged manifests do not move, and the generator refuses it. `TRIAL_KINDS` is an empty registry:
  each experiment adds the kinds its analysis needs (RW's global/local/median/valley trials, FN's per-feature trials, FI's trials along and across a tilted axis), recreated when that session is implemented, not carried ahead of need.
  For a session where moisture pays the Interlude may need rethinking (PI, 2026-11-09); nothing is assumed now.
- **Experiments are built from a design module.** `scripts/design/<code>.py` lists the instances of an experiment (fields, hint arm, durations); `scripts/build_experiment.py` makes the assets through `Assets/Editor/ExperimentBuilder.cs`,
  writes the instruction texts and generates the worlds and Interludes. An instance's `design` dict is stored as JSON in the asset's `designJson`, so the logged `SessionConfig` carries it and the session row needs no new column
  (rejected: a `design` column, which would have needed a database migration for no extra information). `ladder.py` stays for the CF ladder until CF is deleted.
- The edits moved the engine-code hash and added fields to `SIM_FIELDS`, so every recorded simulation result is now "stale" by hash (none is wrong).


## FN built on the new generators (2026-11-09)

- **Moisture is FN's third feature.** `SessionConfig.moistureVaries` / `moistureWhenFixed` give a flat, single-coloured valley where moisture is not visible (the baselines with one or two visible features), `moistureIsFeature` declares a visible moisture that
  pays nothing so the Interlude's feature gap counts it, and moisture pays through the ordinary linear component. The FN assets set `moistureTerraceLevels` 0: plateaus would make a linear mapping a four-level one.
  Rejected: a separate "visible" switch per reward stage; leaving moisture decoration and using only shape and colour (it would cap FN at two features).
- **Spatial balance with a moisture term.** The swap step takes an `offset` (what the site adds to the record it holds, here the moisture term) and evens the totals; the top bushes are those in the top decile of the total at the start. With no offset it is
  exactly the old code (all shipped worlds are byte-identical). The tile step still deals the records by value only; the swaps correct it. The refusal ("spatialBalance needs a reward that does not depend on moisture") is gone.
- **No new reward stage for FN.** A linear or inverted-linear component per feature with weight 4 x its share (the best bush pays about 4, as before) is the existing `terms` stage.
- **Per-feature Interlude trials** (`interludeFeatureTrials`, `TRIAL_KINDS["per_feature"]`): for each visible feature that pays enough to show (it must be able to make a reward gap of at least 0.15, three tie tolerances, so a feature that pays nothing, or the r = 0.1 weak ones, get none) a pair that differs in that feature only (others equal; moisture matched within 0.03 where it comes from the terrain), the true reward gap spread
  geometrically from 0.5 to at most 3 noise units (`rewardStd`), capped by what the feature can produce. They are taken out of `interludeTrialCount`, before the Hybrid trials, so the other sessions' stimuli do not move. The gap is a design value, not a threshold: the detection curve in the analysis estimates the threshold.
- **Provisional design numbers** (all in `design/FN.py`): weak weights from the family (1, r, r^2) with r in 1, 0.7, 0.5, 0.35, 0.2, 0.1 over a random ranking of the features (a stand-in for the open TODO), baselines of 60, 75 and 90 s with 8 Interlude trials, weighted sessions of
  150 s with 24 trials (2 repeats, 2 per-feature trials per feature). The weak weights at r = 0.1 are below one noise unit: they are deliberately beyond detection.
- **FN hints name the features (PI, 2026-11-09).** The baselines' hint says which features the answer is among ("The bush shape determines how many points a fruit gives", "Either the ... or the ... does", "One of the bush shape, the fruit color or the ground moisture does"), since
  hints are about structure and this is true; the weighted sessions say all three matter but some more than others. One text per baseline (the named features differ per instance), one shared text for the weighted sessions. The hypothesis on weak features changed
  from a detection threshold to "the probability of learning a rewarded feature is proportional to its weight relative to the others and the noise".


## FN progression: a grid of baseline cells (PI, 2026-11-09)

FN's first design was three baselines (V = 1, 2, 3 visible, one paying) and six weighted sessions. It became a grid of cells with R rewarded features out of V visible, R <= V: row 1 (1,1), (2,1), (3,1), row 2 (2,2), (3,2), each played three times, then six weighted (3,3) sessions, 21 in all.
- **Why:** the (2,2) and (3,2) cells separate "more features visible" from "more features rewarded", which the weighted sessions (always 3,3) cannot, and the repeats give within-participant estimates per cell. Rejected: only more iterations of row 1 (leaves R = 2 unmeasured); a cell (2,2) with random weights (equal weights keep the cell about the number of features, not the breakdown).
- **Order:** one pass through row 1, row 2, then the first weighted session; everything else shuffled across the whole set, so early sessions are simple and later ones are mixed (no confound of cell with time after the first pass).
- **Counterbalancing within a cell:** each feature pays once (R = 1), is the idle one once (R = 2, V = 3), each visible pair appears once (V = 2).
- **Durations:** 60 s at (1,1) plus 15 s per extra visible feature and 30 s per extra rewarded feature (PI, revised: 60, 75, 90, 105, 120 s and 150 s for (3,3); the first rule, 30 s per row or column, gave 180 s). A stand-in until Interlude timing is measured. Total play about 37 minutes plus Interludes.
- **Interlude trials (PI):** 5, 10 and 20 for R = 1, 2, 3 (the weighted ones keep 2 repeats and 2 per-feature trials per feature).
- **Screens count sessions (PI):** "Session n of 21 · Part A" on the instruction and score screens, Part B for the Interlude; the Interlude no longer counts as a numbered part.
- **Hints:** (2,2) "Both the X and the Y determine how many points a fruit gives."; (3,2) "Two of the three features determine ..." (PI's wording).
- **Not done:** drawing the per-participant instances from a pool (to cover the weight space beyond six points and balance feature identity across participants; touches run-start, resume and the server's session count); the tiling of the weight space.


## Tests state a configuration (PI, 2026-11-09)

The tests had grown around the CF ladder: sessions called by name (`S1`, `S3_Interlude`, ...), assertions about what a particular shipped session pays or varies, and old terraced or bump sessions reached through overrides on a live asset. Deleting CF, or building FN, would have broken or silently changed them.
- **Generator tests** build their session from a stated configuration (`scripts/synthetic.py`) on the tutorial's asset, and `test_realization.py` asks whether the intended variance appears in the generated worlds and Interludes (which features vary, what each pays, the noise, what an Interlude pair differs in), for several configurations and for every built design. These are the tests that say a design does what it claims.
- **Engine-level tests** (simulator, agents, battery, results, analysis, fingerprint, replay) need an arbitrary environment, not a particular one. They keep their `S1`-style names, which now resolve to frozen copies in `scripts/fixtures/sessions/` under the `frozen_sessions` marker, so they test the engine and not the current design. Rewriting them around synthetic sessions was rejected: it would change tests of the engine for no gain in what they check.
- **Not converted:** `test_ladder.py` (about `ladder.py` and the CF assets; retired with CF) and the freshness tests, which are about the live files and now loop over every session and Interlude asset instead of a list of names.


## CF removed (PI, 2026-11-09)

FN replaces the CF ladder as the game's experiment (RW, FI, PL and PA will replace the rest). The CF assets, world files and Interlude files are deleted from the build and the catalog (they are in git history), `scripts/ladder.py` and its test moved to `archive/cf_ladder/`, and the scene's default experiment is FN.
The old aliases `P`, `S1` to `S7` (and their Interludes) that the simulator, the agent battery, the results database and the engine tests use now name frozen copies of those sessions in `scripts/fixtures/sessions/`, so the environments recorded results were made in are unchanged and the battery keeps running on them until it is redefined on the new experiments' sessions.
Participant data from CF, if any is ever collected, would carry its own experiment code in the database; none exists.


## Publishing is one command (2026-11-09)

Deploying FN needed three manual registrations (experiment, worlds, release), each with an argument that could be mistyped (the commit, the session counts), and a database connection string exported in the person's shell. Now `server_admin.py publish --build <dir>` derives all of it: the experiments and their order and prerequisites from the catalog and the experiment assets, the commit from the build's `build_info.json`, the session counts from git at that commit, the files from the build itself. The connection string is read from `FORAGING_DB_URL` or from `~/.config/foraging/db_url`, refused unless only its owner can read it, so nothing has to be exported and an automated session can run the command (the string never enters the repository or a transcript).
`register_experiment` keeps an existing completion code and payout when none is given (it used to blank them, which a repeated registration would have done to a real Prolific code). Rejected: registering from the Unity side or from an Edge Function (the database password would then live in the game or in a function secret that the game can reach); a registration step per experiment in `build_experiment.py` (a build and a registration are different moments: the registration names a commit that exists).


## Terrace modes without a level count; FN's ground is diffusion (PI, 2026-11-09)

The ladder's terraces were n evenly spaced plateau levels. The wish was a naturalistic ground: plateaus of various sizes and elevations from the ordinary wavy field, a continuum of moistures and heights, larger regions of consistent value, and a control over coarseness. `SessionConfig.moistureTerraceMode` now has three modes: **Levels** (the smooth field or n levels, evenly or unevenly spaced: the old behaviour, every existing world byte-identical), **Staircase** and **Diffusion**.
- **Research** (procedural terrain tools: Houdini's Terrace node, Hesiod, World Creator, World Machine, a few forum answers and papers): the standard method is a remapping of elevation into steps with smoothed ramps, usually with a fade back to the original and masks for where it applies; naturalism comes from noise that shifts where the levels fall, from region masks, and from light blurring or erosion afterwards. Edge-preserving diffusion is known for denoising heightfields (its "staircasing" artifact is exactly a plateau) but is not sold as a terracing tool.
- **Staircase**: the field's rank (uniform over the valley) is shifted by a low-frequency noise (`terracePhaseShift`, about 0.4 to have an effect; at 0.07 to 0.16 it did almost nothing), put through a random staircase (`terraceMeanWidth` and `terraceWidthSpread` draw the plateau bands, `terraceMaxBand` caps one, `terraceMinStep` merges neighbours that are too alike; the number of plateaus is whatever comes out), and mixed with the smooth rank by `terraceStrength`.
- **Diffusion**: Perona-Malik diffusion of the rank field on a grid over the valley (`terraceDiffusionIterations`, `terraceDiffusionEdge`: a quantile of the field's slopes as the edge threshold; lower keeps more edges), rescaled **linearly** to 0..1, mixed by `terraceStrength`, read by bilinear interpolation. **Not rank-equalised**: a first prototype did equalise by per-pixel rank, which turns the tiny differences on a flat plateau into a slope and made diffusion look noisy and weak (it was dismissed wrongly for a while).
- **FN uses Diffusion** with an edge threshold of 0.1 and 500 iterations, noise frequency 0.8 (regions of several bushes; the CF ladder used 2, wavelength about 50 units, where a plateau held about 5 bushes) and a small top undulation (0.03). The Staircase mode stays available. An earlier agent study found larger patches harder for a learner to use (a 0.31 against 0.65 share of the oracle's lead at frequency 0.6 against 2): not measured for FN's moisture feature.
- **Tools**: `Foraging > Terrain preview` edits a throwaway `<code>_PREVIEW` copy of a session (git-ignored), regenerates its world through `world.py` and rebuilds the preview in the scene, so values can be tuned in 3D before they go into the design table.
- **Known and not fixed**: the base noise has lattice-aligned straight strips (a long straight edge along a border, parallel strips) that terracing turns into long straight plateaus. `moistureTerraceUnevenness` (uneven levels in the Levels mode) was an intermediate step and is kept, unused.


## Reward balancing leaks which feature pays; each feature is balanced on its own instead (PI, 2026-11-09)

`spatialBalance` (spatial.py: tiles at several scales, then swaps of whole (shape, colour) records, to even the reward over the map) was found, while practising FN, to leave large patches with very even colour or shape. Measured on the FN worlds (local spread of 60-unit disk means against chance, 1 = chance; Moran's I of neighbours):
- **The rewarded feature is conspicuously regular.** Balanced: 0.44 to 0.58 with Moran about -0.2 (neighbours deliberately unlike); the unrewarded features about 1.0; with balancing off every feature is at chance. That is a layout-only cue to which feature pays, and to where good bushes are.
- **The moisture offset I added (balancing the totals, including a moisture term) made it worse:** it coupled shape and colour to the moisture patches, correlations up to +0.66 (FN_S7, shape) and between -0.26 and +0.37 in the other weighted sessions, against about 0 unbalanced. A test of the totals' evenness did not look at the features' independence; it should have.
- **Why no balancing of the reward can avoid it:** evening the reward constrains the relevant features' local distribution and nothing else, so the relevant feature always differs from the irrelevant ones, unless the irrelevant ones are constrained the same way.
- **Rejected:** large scales only (the patches noticed were at 120 units), a partial strength (the cue shrinks, with no point where it vanishes), balancing positions instead of features (high-value bushes spaced apart: the same cue), changing the reward function (a scientific change), and choosing the most even of N world seeds (natural statistics but a small gain: patchiness 0.87 for the best of 30 against 1.01 for a random world and 0.47 balanced). Turning balancing off entirely was the fallback.
- **Adopted: `featureBalance`** (Off, Tiles, TilesAndSwaps; `featureBalanceTarget`, `featureBalanceScales`; assignment `balanced_features`). Each visible feature (shape, colour, and the practice session's hidden random value) is balanced over space on its own, with its own random stream, at scales 40, 60, 120 and 240, until the evenness cost reaches the target (0.7). They are dealt separately, so they stay independent of each other and of moisture, and no feature is treated differently from another whether or not it pays. It uses no reward and no moisture offset. Reward evenness then follows from the weights being on shape and colour, and not when moisture carries them; moisture keeps the terrain's own patchiness.
- **Measured on the FN worlds:** rewarded features 0.81, unrewarded 0.79 (local ratio at 60 units; chance is 1.0, the old reward balancing gave 0.44 against 1.0); moisture's correlation with shape and colour within 0.06 of 0 everywhere; reward patchiness cost 0.71 to 0.82 where shape and colour carry the reward (1.0 unbalanced), unchanged where moisture does. The balanced layout is still more even than chance for every visible feature; whether that looks natural is for the PI to judge in the Editor (the target is the control).
- `spatialBalance` is kept for the frozen sessions of the engine tests and cannot be combined with `featureBalance`. The FN design uses `featureBalance` and `spatialBalance` Off.

## World files: quantized and compressed grids, format version 2 (PI, 2026-11-10)
A world file was 4.03 MB, 97% of it five float32 grids of 449 x 449 (moisture, elevation, rock, snow, ramp; the bush table is 108 KB). The 21 FN worlds were 84 MB: it made the development build 211 MB, whose GitHub Pages deploy timed out three times (the release build of 110 MB and a 173 MB development build had deployed), and every participant downloaded all 84 MB when choosing FN. Version 2 stores each grid as unsigned codes between its own minimum and maximum (16 bits for moisture and elevation: a step of about 0.001 world units of height; 8 bits for the three 0-1 masks: a step of 0.004) in one gzip stream: about 0.8 MB per world, the FN folder 17 MB. Version 1 files still load (the loader and `read_unity_world` accept both).
- **Only the terrain grids are quantized.** The bush table (positions, attributes, values, fruit rewards) stays full precision, so what a bush pays and shows is exact; the ground's colour and the height under the feet move by at most half a step. `read_unity_world` (replay, visibility) and `WorldData.Load` decode with the same arithmetic (checked: minimum, maximum, mean and a sampled cell agree between Unity and Python on FN_S10).
- **The freshness test compares decoded content, not bytes** (the compressed bytes depend on the zlib that wrote them).
- **Rejected:** deriving elevation and the masks in C# from moisture and the mountain parameters (about 9 MB for FN, but elevation is not a clean function of moisture, differing by up to 0.76 in the valley, and it would duplicate the generator in C#); a lower grid resolution (a visual, hence scientific, change); 8-bit elevation (a step of 0.15 units would show as stair-steps).
- Every world hash changed, so the worlds were regenerated and the new files must be registered (`server_admin.py publish`). No participant data existed yet.

## The menu row is one line; the introduction explains the pay (PI, 2026-11-10)
Each experiment is one row of the menu (name, length, prerequisite, button, under a header line) instead of a two-line block, so that more columns can be added as participants need more information to decide whether an experiment is worth their time. The length is the session count and an estimated time ("21 sessions · ~90 min"; a started one shows "9 of 21 · ~51 min left" and a bar, a finished one "Completed" and a full bar). `ExperimentConfig` holds `estimatedMinutes` (0 = worked out from the sessions: durations plus each Interlude's trials at their time limit plus 20 s of instructions per part, to 5 minutes; an upper bound, to be replaced by the measured median) and `typicalPoints` (what an average participant earns; **a placeholder** (FN 600) that the menu does not show for now: a "Points (typical)" column was built and removed the same day, with the points earned per experiment that shared it; the total points row and its (i) went later the same day: the menu shows no points at all). The prerequisite column names the experiments to finish first ("-" for none; orange when unmet).
- **No money on the menu.** The pay is explained in the introduction (a fixed payment through Prolific plus a bonus per point, and the points-to-money rate), never as amounts per experiment: the amounts will change as the timing and the pay are tuned. A "Pay" column with dollar amounts was built first and removed the same day.
- **The introduction** (`IntroScreen`, `StreamingAssets/introduction.txt`: a title, then sections of a heading line and its text; the text now is one placeholder sentence each on payment, timing and pauses, sound) is shown once after the login of an online build, before the menu, and from a button near the bottom of the menu at any time; the consent form can be read again from a button beside it (`ConsentScreen.ShowView`, nothing to sign). Both buttons end the menu with a `ChosenCode` that is not an experiment (`MenuScreen.IntroductionCode`, `ConsentCode`), and `Bootstrap` shows the page and then the menu again. A returning participant sees the introduction once per page load, not once ever (the server keeps nothing about it).
- The completion code is a read-only input field (a click selects all of it) with a Copy button (`Clipboard`: `navigator.clipboard` with a textarea fallback in a browser, `GUIUtility.systemCopyBuffer` elsewhere); the browser path is untested in a real browser (a browser may refuse the write outside a user gesture, Safari most strictly), the code stays selectable either way.

## Hints bold their essential words (PI, 2026-11-10)
In the instruction texts a phrase between `**` is shown in bold teal (`UiStyle.Chips`, `UiStyle.Emphasis` #6FD3D0), with the `[Key]` chips. What is emphasised: in a baseline FN hint the quantifier (Both, Either, One, Two) and the features it names ("bush shape", "fruit color", "elevation"; "three features" in the two-of-three hint); in the weighted hint "All three features"; in the tutorial's session text "points", "time" and "Different bushes"; in the Interlude texts (FN and tutorial) nothing. One colour for every phrase: teal is neither an interface colour (accent blue, "completed" green) nor on the fruit colour ramp (a ramp colour could hint at which feature pays), and a colour per feature would say it outright. Tried and set aside the same day: bold alone (not clear enough), a softer teal, regular weight in teal, and fewer emphasised words (the quantifier alone, or the feature alone in a single-feature hint). The markers are written by `scripts/design/FN.py` (`baseline_hint`, `HINT_WEIGHTED`, `INTERLUDE_TEXT`) and by hand in the tutorial's text files; `test_fn_design.py` checks them.

## Reduced runs: `short` and `repeats` (PI, 2026-11-10)
Two independent knobs for development (`RunModes`) so that the whole path (the sessions and Interludes, the finish screen, the round trip to the menu, the loading bar) can be tested in minutes, or pilots run on friends and labmates in a fraction of the time. **`short`** (0 to 1) makes every session that fraction of its length (at least 10 s) and every Interlude play that fraction of its trials (at least 3), proportionally so that FN's timing steps between cells stay (a factor of 0.33 gives 20 s for the 1-visible, 1-rewarded cell and 50 s for the 3, 3 cell). **`repeats`** (1 or more) plays a cell's sessions only up to that iteration, each with its Interlude, read from the `iteration` in each session's design record (a session without one, the tutorial, always plays; more than any iteration that exists = everything): `repeats = 1` is the first pass, five baseline cells and one weighted session, six sessions of the 21. The weighted sessions count as iterations 1 to 6 in their order of appearance.
- **Where they are set:** the Editor's Foraging > Experiments window (two fields, EditorPrefs, kept between runs), `?short=0.3&repeats=1` in the address of a browser development build, `-short 0.3 -repeats 1` on a standalone development build. A release build ignores all of it (a link must not shorten a participant's run). They replace the old Quick test (the Editor menu item, `-quick`, `?quick=1`, GameManager's quick* fields, `SessionConfig.QuickCopy`), which used one fixed length for every session.
- **A reduced run must still finish**, so that the finish screen, the completion code and the menu can be tested. The game declares the run's session count at run-start (`expected_sessions`: sessions and Interludes alike; sent only when `repeats` drops sessions, since `short` alone leaves the count unchanged); the server (migration `20261110000000_reduced_runs.sql`) stores it in `runs.expected_sessions`, checks it in `finish_run` instead of the release's count, and shows it as the menu's `n_sessions`. **Only a release registered as a development release may declare one** (`releases.development`, set by `server_admin.py publish` from the `development` flag `BuildInfoWriter` writes into build_info.json for a development build); anything else gets 403 `reduced_run_not_allowed`, as does a count above the experiment's. A returning participant must use the same knobs (a resume that declares none finds the full count again). A reduced run that finishes counts as finishing the experiment (it unlocks dependents and shows the experiment's completion code): use pilot IDs and leave them out of the analysis, as for `peter`.
- **Logged:** a `run_modes` event (`{"short", "repeats"}`) after each session's start when either knob is on; the stored session config shows the shortened duration. The loading bar still loads the whole experiment's files, as a participant's would.
- **The menu** counts sessions without their Interludes ("12 of 21", with the bar following the parts done) and shows the reduced run's own session count and time. It used to print the server's `sessions_done` (completed sessions and Interludes alike) against the session count ("24 of 21").
- Rejected: a separate experiment for the one-of-each run (two knobs would need four variants, and it cannot shorten sessions); truncating the list without telling the server (the run never finishes and the code is withheld, or, with only `short`, the real code is handed out).


## Deploy commit messages come from the build, and the release keeps the record (PI, 2026-11-10)
The Pages repository holds one commit (`deploy_webgl.sh` makes an orphan commit and the deploy force-pushes it), so a hand-typed message is seen only until the next deploy, and GitHub's Actions list shows its own "pages build and deployment" for every run whatever the message. The message is now made from the build (`server_admin.py describe --build <dir> [--reason ...]`: "Development build d2edc3c (dirty): 146 MB, parts TUT 2, FN 42", then the reason, the full commit of this repository, what the build holds and when), so it is never typed and always says what is live; the optional argument of `deploy_webgl.sh` is the reason. The permanent record is the registered release: `publish --build` registers it with the same subject line (and `--note`, the reason) as `releases.note`, next to its commit, development flag and registration time. Rejected: a changelog file (the main repository's log and the releases table already are one), and a custom Pages workflow to name the runs (it would replace the built-in deploy for a label).


## Font atlas churn does not make a build dirty (PI, 2026-11-10)
The Nunito TextMeshPro assets are dynamic fonts (three files of 3.6 to 5.4 MB of YAML): the Editor rewrites their atlas data whenever it renders a glyph it has not drawn before, which showed up as modified files after most Play sessions (ten commits touched them in two weeks, one with 150,000 changed lines) and, because `BuildInfoWriter` counts anything under `Assets/Resources`, as a dirty flag on every build. Committing them does not stop it (they changed again within the hour). They change no behaviour, so `BuildInfoWriter.IsIgnored` now skips `Assets/Resources/Fonts/`; the files are still committed when someone commits them, and any other change under `Assets/Resources` still makes a build dirty. Not done: baking a static atlas of the characters in use (it would stop the churn and the glyph hitches of a dynamic atlas in a browser, but it is an asset change to test first).


## The moisture feature is called "elevation" in the hints (PI, 2026-11-10)
FN's hints named the third feature "ground moisture", which a participant sees as a texture and a colour of the ground; they now say **"elevation"** (`FN.NAMES["moisture"]`), the height of the ground, which is easier to read and is also in the channel: the valley's height is `(1 - moisture) * terrainMaxElevation`, and the terraced FN ground makes it plateaus. "Elevation" rather than "ground height" because the mountains at the edge of the map hold no bushes, so there is no ambiguity about which ground is meant. Consequences: the feature is still `moisture` everywhere in the code, the worlds and the data (nothing but the participant-facing word changed, and no world is regenerated); the direction is inverted in the name, so "high moisture pays" is "low ground pays" (the per-feature direction draws are independent of the word); the name steers participants towards the height cue and away from the texture and colour cue, which are perfectly correlated with it and carry the same information, a change in what the hint draws attention to that the analysis should know about; whether a height of 6 units reads clearly in the first-person view of the early sessions was not checked.


## RW peak model (PI, 2026-11-10)
`scripts/rw_peaks.py` (phase 2 of the RW build plan, DECISIONS, "Historical: the planned experiments FN, RW, FI, PL, PA"): an instance's reward is one Gaussian peak or two over the one or two features that pay, a `bump` of the existing reward function (a one-feature peak is a bump with a spread of 1000 along the other axis, which then does not change the reward). Choices made: **the margin** is the operationalisation of "a noticeable decline between the peak and the extreme": a peak's centre is at least sqrt(2 ln 3) = 1.48 spreads from each end, so the reward at the nearer extreme is at most a third of the peak's height; **the least separation** of two peaks is 3 spreads (nearer, and the two hills merge into one for most height ratios: `draw_peaks` refuses what is not two hills along the line through them); **the height ratio** is the ratio of the bumps' heights, and the realised ratio (the maxima of the sum) differs by a little (under 0.03 at 3 spreads apart, tested), as does the realised separation (about 0.1 spreads nearer at 3 apart, the hills pull each other inward); **sparsity** at x = 10, 20 and 30 is measured on a grid over the interval or plane (the top x% of the reward range from its minimum to its maximum), with a closed form for a single peak (`spread_for_sparsity`) to put one-feature and two-feature instances on one scale.
- **The margin caps the sparsity** that a single peak can have: the spread is below 1 / (2 * 1.48) = 0.337, which allows at most 0.31 of an interval and 0.075 of a plane at x = 10 (0.57 and 0.25 at x = 30). So the "dense" end of the sparsity range is limited by the margin, not by the model, and a plane instance cannot be as dense as an interval one at the same x. The ranges of the pool (phase 4, screening with the simulated agents) have to be chosen inside these caps.
- The global peak's height is 4, as in every built experiment (REWARD_SCALE), and `rewardStd` is constant (0.6) for now. Plane coverage of the bushes, the minimum bushes in the narrowest peak and the typed Interlude trials are the next phases.


## RW plane coverage (PI, 2026-11-10)
Phase 3 of the RW build plan: `world.assign_plane`, selected by the new session field `featureCoverage` (Off, Plane; C# `FeatureCoverage`, written into the world's check values when on, so Unity warns when a world is stale) and exclusive with `featureBalance` and `spatialBalance`. A narrow peak of the reward needs bushes on it, spread over the map, and neither existing way of dealing the features gives that: per-feature balancing evens each feature alone (the pairing stays random), and reward-based balancing leaks which feature pays. **How it works:** the (shape, color) pairs are a scrambled Halton sequence over the unit square (a stretch of consecutive points covers the square evenly however it is cut); the map is cut into square tiles of about 16 bushes (`PLANE_TILE_BUSHES`); each tile takes a consecutive stretch of the sequence (the tiles in a random order, so no spatial pattern follows the sequence) and deals it to its bushes in a random order; the roles of shape and color are swapped by a coin toss per world (the two axes of the sequence are slightly differently regular, bases 2 and 3). The reward is not used, both features are treated alike, both must vary. A new random stream (16) was added with `spawn(17)`, which gives the same first 16 children as `spawn(16)`: no world that exists moved (checked: FN_S1, FN_S10 and TUT_S1 regenerate identically, and a test pins the property).
- **Measured** on 100 worlds (about 695 bushes each): the pairs fill the 10 x 10 cells of the plane with a standard deviation of 1.1 bushes against 2.6 for independent draws (the fewest in a cell 4 against 2); a peak expected to hold 8 bushes in its top-10% region held at least 5 (2D) or 6 (1D) in 300 placements, against 1 or 2 for an independent draw; at 10 expected, at least 7 against 2 or 3; the shape-color correlation, and the correlations with position, are about 0.00 to 0.02; the correlation of a bush's feature with its six neighbours' mean is -0.16 for the first axis and -0.11 for the other (slightly regular, equally so for the two features after the coin toss and not noticeable; independent draws: 0.00). The in-peak bushes are spread over the map about as evenly as chance at the scale of a tile (about 0.9 expected per tile for a 6% peak) and more evenly at larger scales.
- **The guarantee:** every peak of a built world holds at least `MIN_PEAK_BUSHES` = 5 bushes in its top-10% region (`rw_peaks.check_peak_bushes`, which the design module will call on each built world, trying another world seed if it fails), and the narrowest peak is expected to hold `NARROWEST_EXPECTED` = 10 (`narrowest_spread`): 0.016 for a one-feature peak, 0.147 for a two-feature peak at 700 bushes. The one-feature figure is narrower than neighbouring feature values can be told apart, so the perceptual bound on the width (phase 4) binds there, not the bush count.
- Rejected: swapping pairs between tiles to even a criterion (needs a vector criterion and slow swaps; the sequence's own balance does it in one pass), a jittered grid or Latin hypercube (they even the marginals or one scale, not any stretch), and one global assignment along a space-filling curve (consecutive Halton points alternate in the first coordinate, a visible regularity along the curve).


## RW screening (PI, 2026-11-10)
Phase 4 of the RW build plan: `scripts/rw_screen.py` plays simulated agents on many instances of every possible parameter combination and records how often and when they reach the peaks and what they score. **Built and tested; the sweep has not been run** (it waits for the PI's approval). Decisions: **the agents** are `nearest`, `learner`, `softmax` and `curious` (the greedy ones, a random-exploration one and a novelty-seeking one); **the session length is a scanned parameter**, 60 to 240 s in 30 s steps (7 lengths), read for free from one 240 s episode per agent and instance (equal to a session of that length for an agent whose choices do not depend on the session's length, which all four are; tested for each agent at 60 and 120 s; the horizon softmax and the planners are refused); **30 worlds per cell**; **found and settled are read from the scores** at each length (the script also stores the first-fruit time and the fruit count for each peak's top-10% and top-30% regions, and the whole fruit log, so a definition can change without a re-run).
- **The grid:** 39 cells, 1,170 instances, 4,680 episodes. Spread levels are three per type, geometrically spaced between the narrowest that holds the guaranteed bushes and the widest possible (one peak: the margin's cap, 0.9 of it; two peaks: the widest at which two peaks at the least separation fit); separations 3, 4.5 and 6 spreads and height ratios 0.4, 0.6 and 0.8 for two peaks, only where they fit. Terrain from the FN_S1 asset, flat moisture, `rewardStd` 0.6, the plane-coverage assignment, which feature pays drawn per one-feature instance, a world seed replaced by the next when a peak lacks its 5 bushes.
- **The possible region is small for some types** (the finding that `plan` prints): at about 695 bushes, a two-feature peak that holds the guaranteed bushes has a spread of at least 0.147, and two such peaks fit in the box only up to a spread of 0.197 at 3 spreads apart, so a two-feature, two-peak instance can vary the spread only from 0.147 to 0.197 and the separation only over 3 and 4.5 spreads (6 does not fit); a one-feature, two-peak instance reaches a spread of 0.168 only at the least separation. If that range is too narrow to learn from, the options are a smaller margin, fewer guaranteed bushes, or more bushes in the world (the lattice spacing), each a change to take deliberately after the screen shows what matters.
- **Outputs** are three flat files in results/ per tag (instances, episodes, fruit log), outside the results database (it keys a run to one environment, and every instance here has its own reward function). The run resumes: instances already in the files are skipped.

### RW screening: the first sweep (rw1) was invalid; rw2 replaces it (2026-11-10)
The PI asked for a finer grid and more crossing (12 spread levels, 11 separations, 9 height ratios, fully crossed, 30 worlds per cell, 4 agents, the lengths 60 to 240 s read from one 240 s episode) to run unattended. rw1 (1,302 cells, 39,060 instances) took 19.6 minutes (0.6 core-seconds per instance on 14 workers) and **8.7% of its instances failed**, which makes it unusable (the failures were exactly the hardest cells). Two causes, both in the code written for it: (1) `draw_peaks` placed the first peak anywhere and tried a random direction for the second, which almost never succeeds when the separation is nearly the largest that fits (2,694 failures; the same cells at every spread level near the limit); (2) the grid listed pairs that are not two hills (a height ratio of 0.15 at 3 spreads apart is a shoulder of the global peak, 720 failures, correctly refused by the model). A third fault hid the first two: the instances file took its columns from the first row written, which was an error row, so the file was malformed. **Fixes:** `_place_two` draws a direction weighted by the room it leaves and then the first centre in that room (uniform over all valid pairs, never fails; a test places pairs at 0.5 to 1.0 of the largest distance that fits, in one and two features); `rw_peaks.separable` removes the pairs that merge from the grid (1,278 cells remain); the files have fixed columns; an instance that failed is played again on a rerun; and a run now stops, saying why, when more than 5% of its instances (after the first 200) fail. The corrected sweep is tag rw2; rw1's files stay in results/ and are not to be reported.


### RW screening results (rw2, 2026-11-10)
1,278 cells, 38,340 instances (30 worlds per cell; none needed a replacement seed, so the plane-coverage guarantee held every time), 4 agents, session lengths 60 to 240 s read from one 240 s episode; 21 minutes on 14 workers. Files: results/rw_screen_rw2_*; the questions asked are in `scripts/rw_screen_analysis.py`. "Found" = a fruit from a bush in the peak's top-30% region; "trapped" = found the local peak and not the global one by the length; "settled on local" = more of the last third's fruits from the local region than from the global one. **First-pass findings (the agents are not people: they bound what is discoverable, they do not give human rates):**
- **The three learners are indistinguishable; only value learning matters.** At 240 s the mean score is 550 for `nearest` and 654 to 665 for `learner`, `softmax` and `curious`; the fraction that found the global peak is 0.95 to 0.97 for all four. The exploration variants (softmax temperature 0.05, the curiosity bonus) change neither finding nor trapping, so this panel cannot tell an exploring agent from a greedy one; what differs is `nearest`, which ignores values (it settles on the local and the global peak alike, 37% against 36% of late fruits at 240 s), against the learners (55% to 75% settled on the global peak, 18% to 28% on the local one).
- **Time to discover is set by sparsity, and one-feature peaks are much slower than two-feature peaks of the same sparsity** (all agents pooled): a one-feature, one-peak instance at sparsity(x = 20) 0.024 has a median time to the first fruit from the global peak of 65 s, an 80th percentile of 160 s, and 9% never find it in 240 s; at 0.041, 51 s, 87 s and 1%; at 0.07, 22 s and 52 s; at 0.12, 18 s and 30 s; at 0.33, 5 s and 10 s. A two-feature, one-peak instance at 0.032 has a median of 34 s (80th percentile 62 s) and at 0.116 13 s: the narrowest two-feature peak that is possible (spread 0.147, set by the bushes it must hold) is found within a minute by most. Session lengths follow: the sparsest one-feature sessions need 180 to 240 s, one-feature sessions at sparsity above 0.04 about 120 s, two-feature sessions 60 to 90 s unless the world has more bushes so that a narrower peak is possible.
- **Which peak is found first is a coin flip** (0.50 of two-peak instances where both were found, in every cell, whatever the height ratio and the separation): the structure that matters happens after the first find.
- **Persistent trapping exists for the learners in two-feature, two-peak instances and depends strongly on the parameters:** trapped by 240 s in 42% of the hardest corner (height ratio at least 0.75, separation at least 4.5 spreads) and 0.1% of the easiest (ratio at most 0.35, separation at most 3.5), `nearest` 3% and 2%; by 120 s the learners' grid runs from 3% to 41%, increasing with both the height ratio and the separation (the higher the local peak and the farther from the global one, the more it holds the agent). The cost is real: the mean score at 240 s of the trapped is 566 against 717 for those that found the global peak (-21%).
- **For one feature, trapping is mostly transient:** across the grid 17% are trapped at 60 s, 8% at 120 s and 2% to 3% at 240 s, with weak dependence on separation and height ratio (at 120 s 5% to 18%); a trapped instance scores 375 against 615 (-39%). So one-feature, two-peak sessions test how long the first find holds an agent, and need short lengths (120 s or less) to show trapping at all.
- **What this suggests (to decide, nothing changed):** (1) put the trapping contrast in two-feature instances, with separation and height ratio as the factors and the spread nearly fixed (it can only vary from 0.147 to 0.197); (2) use one-feature instances for discovery time (spread and length) rather than trapping; (3) add stronger local-commitment agents (`ars`, `peek`, `gp_mean`, `gp_ucb`, `gp_thompson`) on a reduced grid before concluding anything about exploration styles, since the three learners here behave alike; (4) to make two-feature peaks as sparse as one-feature ones, the world needs more bushes (the lattice spacing), so that a narrower peak still holds the guaranteed bushes. Caveat: an instance's sparsity measured at x = 20 counts both peaks when the local one is at least 80% of the global one, so for two peaks the spread, not that number, is the clean axis.


## RW built: Interlude trials, margin, ground (PI, 2026-11-10 and 11)
- **Typed trials, not an even reward-gap spread.** The FN hybrid mode (pairs spread evenly over the reward and feature gaps) was tried on the T worlds by sampling random bush pairs: of 18 spread pairs, 8 to 13 were flank-against-off, 0 to 2 global-against-local. Peak cores are a small share of the plane, and at a height ratio of 0.5 the global-minus-local gap equals the local-minus-off gap, so a gap alone cannot separate the classes. The pair type is chosen explicitly and the gap is spread within it.
- **20 trials in every session, 17 + 3 repeats** (PI): the count is the same for all sessions, as it was not for FN's baseline (5 and 10), so it gives nothing away. Two peaks: 6/6/5 with one repeat per type; one peak: all peak-against-off (PI chose this over a mix with FN-style per-feature and hybrid trials, for simplicity). Rejected: all repeats on global-against-local (the proposal), which would have left the other types without a consistency check.
- **A peak bush is 70% of its peak, not 90%.** At 90% the region is so small that the same-looking bush appeared in many trials (4 to 17 look-alike pairs of trials per two-peak Interlude; the PI saw identical bushes in the last trials of a test). 70% is the sparsity definition. Even so, global-against-off pairs are always easy (gap at least about 1.8), since off is at most 25% of a peak.
- **Margin 0.7 spreads.** The old 1.48 confined a one-peak centre at 15% sparsity to about 0.38 to 0.62 of a feature, and 1.0 confined T to 0.26 to 0.74: the PI could discount every extreme feature value. Worst realised sparsity relative to the untruncated peak over 600 draws per cell: 0.95 at 0.75, 0.92 at 0.7, 0.89 at 0.65, 0.84 at 0.6, 0.79 at 0.55; at 0 it falls to 0.35 to 0.53. The PI's rule was a change of at most 10% in any session, hence 0.7.
- **The valley varies.** `moistureVaries` False makes the ground one flat colour (and the elevation flat with it). The screens used that on purpose and the first RW build copied it; now the ground varies but pays nothing and is no feature. The screens and power analyses were not re-run.
- **`pick_repeats(..., by_group)`** is off by default, so FN's Interlude files are unchanged.
- **`server_admin.py pull`** fails partway through a long run with `DuplicatePreparedStatement` when the connection string is the transaction-mode pooler (port 6543): psycopg 3 prepares statements and the pooler hands the queries to different server connections. Fixed (2026-11-11) with `prepare_threshold=None` in the connect call (the connection string keeps the pooler; the session-mode port 5432 or the direct connection would also avoid it); a pull of a 7-session run then completed.


## FI: three Gaussians, not sigmoid and saddle rules (PI, 2026-11-11)
FI was first designed as sum / product / sigmoid x Gaussian / tilted bump at two sigmoid steepnesses (21 sessions). Agent screens (60 worlds per cell, sparsity 0.20 at the top 40% of the reward range) and a long exploration of what "feature interaction" is replaced it with one Gaussian in three kinds: **corner, middle, rotated and elongated**, 3 / 3 / 6 iterations. What was tried and why it was dropped:
- **Steepness** is smoothness, not separability. It cost the product 0.20 of the oracle's score, the sigmoid x Gaussian 0.12 and the sum 0.01, so it is a gradient effect (a steep product pays nothing outside its high region); the PI dropped it.
- **Additive against multiplicative** cannot be told apart by choices. A positive product f(x)g(y) = exp(log f + log g) ranks bushes exactly as an additive rule in log features does, so any flexible separable learner treats them alike; the argmax of the marginals finds the optimum (a 2 x 2 table check: the additive fit orders the four cells identically, tau 1.00, interaction share 0.03 to 0.13). They differ in partial credit (a blend of the two gave learner gaps of 17, 48 and 66 points), which is a gradient effect again, and cardinally. Interaction that defeats a separable learner needs non-monotone structure.
- **Strictly monotone rules cap their interaction.** A step AND (reward only when both features exceed t) has an interaction share t / (2 - t): 0.38 at 20% sparsity and 0.52 at 10%; a constant-elasticity family (additive q = 1, multiplicative q = 0, soft weakest link q = -8) stayed at 0.01 to 0.18.
- **Saddles.** The symmetric signed product has the highest interaction (0.88) but two equal optima (trapping) and, rectified, half the plane pays zero; the linear one is nearly trivial in points (additive learner 0.84, `nearest` 0.86, gap +7). A smooth off-centre saddle (one global, one local optimum) had an interaction share of 0.26 to 0.55 yet the additive learner scored 0.92 and 0.91 against the ramp's 0.93 (z -0.6 and -1.6): its main effects point at the global corner, so the interaction is not decision-relevant.
- **Rings, bananas, two-optimum layouts.** A ring is not separable in any basis but the joint critic cannot resolve its thin crescent (gap about 0); a banana (rotated parabola) washes out into an egg at 30% sparsity and, where its curve shows (curvature 1.5, sparsity 0.20 or below), is no harder than the ridge for either learner (additive 0.70 against 0.68, gap +72 against +96). Two optima add trapping (RW's factor); the aligned against diagonal effect did not replicate (gap +66 against +74 in the second test, +58 against +107 in the first), the X-cross and the checkerboard are rotated pluses (additive in the 45-degree basis). Separability is basis-relative: xy = (u^2 - v^2) / 2 in coordinates turned 45 degrees.
- **The learner gap** (joint minus additive learner) is the interaction cost, but it also contains a peak-localisation benefit: the exactly additive plus rule had +58 with the 3-attribute additive learner. The pair therefore became the **same-prior twins** (`fi_screen.AdditiveShapeColor` and `JointShapeColor`: the same 1-D bumps over shape and colour, summed against multiplied); the earlier joint critic spent 512 centres on moisture. With the twins: ramp -25, plus +23, blob +58, ridge 45 degrees +84, parabola +56 points.
- **The Gaussian family** (80 worlds per cell): corner +10 +- 8, middle +65 +- 7, axis-aligned elongated +7 +- 7, rotated 45 degrees +89 +- 9. Corner to middle +55 (z 5.4), middle to rotated +23 (z 2.1) in the gap and -0.17 (z -13) in the additive learner's share; **rotation alone** (aligned against rotated, same width, elongation and sparsity) +82 points (z 6.8). The aligned Gaussian crosses the whole range of one feature, so it is nearly a one-feature rule: harder than the round one for both learners, no joint advantage. The corner Gaussian is close to, not exactly, separable (a ramp with curved contours); a linear ramp replaces it if that becomes a concern.
- **Iterations 3 / 3 / 6** (PI): the rotated Gaussian is the hardest and the most variable cell, so it gets the most sessions. The first iteration of each cell has the hint (one best **combination**, only that word bold).


## The ranking Interlude replaces the forced-choice pair (PI, 2026-11-12)
A binary pair is at most one bit and mostly confirms what the participant already believes (pairs far apart in reward are nearly always right); only near-boundary and reversal pairs are diagnostic. Alternatives were brainstormed (ranking, best-worst of 4, pick-the-top-m, value and confidence ratings, "build the best bush" on a plane, adaptive pairs, reaction time as a free signal, tier sorting). The PI chose **ranking** for now, with "build the best bush" and ratings kept as optional later additions for specific experiments (they depart more from the normal controls and hint at which features matter).
- **Format.** A set of k bushes (4 to 6, default 6) stands on an arc in front of the player, all in view on entry, all with the same distance from the spawn point to the canopy's edge; the player harvests them in best-to-worst order. **No walking**: the harvest range is infinite (the bush the crosshair is on is the one harvested), so nothing hides anything. Bushes stay and look spent; a rank number replaces the progress ring. The last pick stays manual. 30 s per set, about 3 sets (the PI: "~3 ranking trials to fully map the area"). Test-retest repeats are dropped: a ranking is always transitive, so a repeat would be the only consistency check, and the PI judged it not worth a set. Position bias is not controlled beyond a random slot permutation per set (the best bush of one set does not repeat another's slot).
- **Replaces the pair mode** (a pair is k = 2 on the same code), after the Unity side exists. Until then `interlude.py` and the pair path are untouched, and `ranking.py` is a parallel generator.
- **A flat stage, one world.** The stage is the centre of a single flat world (`moistureVaries` off: one ground colour, zero relief), shared by every Interlude, so there is no terrain search, no line-of-sight or hump check and no reuse of the probed session's world. Moisture is a constant, so only shape and colour can vary or pay (a reward on moisture is refused). Designs that pay on moisture or elevation must be redesigned to shape and colour (a later task).
- **Geometry.** Slots are evenly spread in bearing over `arc_span` (72 degrees), which at a 4:3 window (horizontal field of view about 91 degrees at the fixed 75 degree vertical one) leaves the outermost canopy 4 degrees inside the view; neighbouring canopies at the widest radius keep 2 degrees. Canopy radius is 0.5 to 3, so at 22.6 (the pair's distance) six canopies overlap (0.9 degrees apart); **the ranking distance is 30**, giving 4 degrees. `check_arc` refuses an arc that does not fit.
- **Set design.** The sets of an Interlude are chosen together: a ladder of set_count x set_size true values between the 2% and 99.5% quantiles of the candidates, dealt round-robin so each set spans the range and the union fills it; a swap search lowers the ladder error, penalises neighbours closer than the tie gap (`interludeMinRewardGap`, 0.25), and repels bushes in the (shape, colour) plane (more within a set); `taken` keeps a later Interlude off the points of earlier ones. Per-experiment composition (peak classes, FI's high / middle / low and along / across) is added case by case on this core.
- **Scores are not part of a run.** Raw orders and true values are stored; `ranking.py` has `pair_scores` (the implied pairs, picked above unpicked, ties under 0.05 not counted; the old accuracy is the k = 2 case), `kendall_tau` (= 2 x pair accuracy - 1), `first_pick_regret`, `rank_gain` (discounted gain, 0 worst to 1 best), and a Plackett-Luce fit is the model-based choice. Reaction time comes from the engine's own clock and events (per pick: bout start and completion on the set clock; yaw and presses are in the trajectory); analysis later.
- **Agents.** An agent ranks greedily by sequential argmax (`choose_between` on the bushes left), so `agents.py` is untouched; `sim.evaluate_ranking` returns the orders and the four scores. `ranking.py` is in `fingerprint.ENGINE_FILES`. *Superseded (2026-11-16): `sim.evaluate_ranking` and the Interlude were removed; the simulator models no ranking breaks, and `ranking.py` left `ENGINE_FILES` (commit 35681b3).*
- **Pairs against rankings** (`scripts/ranking_design.py`, 7 targets of 5 reward kinds learned exactly or flawed, 8 seeds, a softmax / Plackett-Luce target of temperature 0.15, 0.3, 0.6; Pearson of the fitted function with the target's, joint-grid basis that can hold a peak): pairs 20 0.86 / 0.84 / 0.82; **3 sets of 6 (18 harvests) 0.93 / 0.90 / 0.85**; 4 x 6 0.93 / 0.91 / 0.86; 4 x 4 0.91 / 0.89 / 0.83; 6 sets of 3 0.89 / 0.89 / 0.86; 10 pairs 0.81 / 0.80 / 0.76. With a linear basis (wrong for the peaks) every design is about 0.6. At matched harvests the ranking recovers more, and in the game it also saves each pair's walk and fade, which this comparison does not credit. It says nothing about a participant's own noise or position effects; those come with data.

### The ranking Interlude in the game (2026-11-12)
- **Selected by `SessionConfig.interludeFormat`** (Pairs 0, Ranking 1; Pairs stays the default and the pair path is untouched until every experiment's Interludes are ranking ones). The Interlude file carries `format: "ranking"`, and `InterludeManager` refuses a file that does not match the asset.
- **Stage.** A ranking Interlude plays on `StreamingAssets/stage_seed<interludeStageSeed>.world` (`scripts/ranking.py stage`: one moisture, no relief, the mountain band as the border), a common file at the root so a browser build fetches it with the others. `GameManager` skips the stale-world check for it, since no asset's terrain fields describe the shared file.
- **Aim, not range.** `HarvestManager.SetAimMode(true, interludeAimTolerance)`: any bush whose canopy edge is within `interludeAimTolerance` degrees (1.5) of the crosshair can be harvested at any distance, the glow marks the target, the progress ring is off. `PlayerController.SetStationary` keeps the player in place (looking stays free; the harvest lock cannot do it because a bout ending releases that). `replay.py` mirrors the rule from the session config (`interludeFormat`, `interludeAimTolerance`) and takes a set's bushes from the `trial_start` payload's `bushes`; `visibility.py` takes the same list.
- **A rank is the order of finishing**, not of starting: a bush gets its number (above the crown, in place of the ring) when its last fruit is taken and it goes spent, and a participant may leave a bush part-harvested and return (the fruits already taken stay taken). Rejected: committing to the bush started (as the pair does), which would need a lock that replay and visibility also mirror, and gives nothing the log's per-fruit events do not. The set ends when every bush is ranked or the time is up; the unfinished are unranked.
- **Logging for now is events, not tables:** `trial_start` (payload `bushes`), a `pick` event per finished bush (`rank`, `set_time`), `trial_end` (`picked`, `pick_times`, `correct_pairs`, `total_pairs`, `first_harvest_time`, `timed_out`, `paused_seconds`, `bonus`). The `interlude_trials` row is not written for a set, so **a resumed ranking Interlude starts again from its first set** until the set and pick tables exist (the next phase). The hidden bonus is `interludeBonusPerPair` (2) per correct non-tied implied pair, provisional.
- **Not verified in the Editor:** compiled and the console is clean, the file generates, and the Python tests pass; a Play-mode run of `RKT_I1` is for the PI (see the temporary RKT experiment).

### Ranking Interlude after the first look (PI, 2026-11-12)
- **Five bushes, 16 units, 84 degrees** (was six, 30, 72). The view rule is now that **at least half of each bush shows without turning**: the outermost bush centres stay inside the horizontal view of a 4:3 window (about 91 degrees, so +- 42 with 3.7 to spare), not the whole canopy (`ranking.check_arc`, `FOV_MARGIN` 1 degree). Neighbouring canopies at the widest radius (3) keep at least 2 degrees (2.8 now). Five canopies of radius 3 need an edge distance of about 14 or more; six of about 25 (the old 30 was margin the new rule does not ask for).
- **What is selected** (a bush aimed at is the only one marked): a bigger, brighter halo (`interludeRimScale` 1.15 times the canopy, `interludeRimBoost` 3 times the rim intensity; the main task's 1.03 and 1 are too thin at distance), the progress ring back on the aimed or harvested bush (the rank number replaces it when the bush is finished), and a **centre crosshair** (`AimCrosshair`: four bars with an open centre, white, selection-coloured and larger on a bush, larger still while harvesting; hidden whenever the game is held still). The distance glow of the main task is off in aim mode: it lit every bush within 25 degrees of the view centre, which at the stage's distance meant most of the arc.
- **Rejected for now:** dimming the other bushes or scaling the selected one (both change the visual channels), snapping selection to the nearest bush by bearing and A/D stepping through the set (rule changes that replay and visibility would mirror); kept as options if aiming is still fiddly.
- **Second look (PI, 2026-11-12): bush size, distance and highlight are good.** The crosshair never showed because `AimCrosshair` switched off the object that runs its own `Update` while the game was held (the instruction screen), so it could not switch itself back on; the bars now live in a child. The ring and the rank number sit `interludeMarkerLift` (0.75) ring diameters higher (the halo and the canopy's slope hid the old spot at 16 units), and the rank number is `interludeRankScale` (3) times larger (its digits were about 1.2 degrees tall, 3.5 now).
- **Instruction text (PI, 2026-11-12):** title "Harvest the bushes in order from most to least points", body "Based on what you learned in the last part."; nothing else is stated (the controls, the crosshair, finishing a bush before the next and the timer are left to be obvious). Tested in the temporary RKT file. The practice Interlude's text and its controls reminder (still "W / S: walk" on `TUT_I1`) are not done.
- **TODO: assigning points.** The built rule (`interludeBonusPerPair`, 2 points per correct non-tied implied pair) is a placeholder. Options laid out: equal-weight pairs (recommended: transparent, the old accuracy's meaning), gap-weighted pairs, discounted gain, top-m only; and a `interludeMaxPoints` split over the sets in place of a per-pair value, with the scale taken from a typical session's points (not known yet). Decide later; raw orders and true values are stored, so the rule can change without losing data.
- **Instruction text format (PI, 2026-11-12):** " // " in a title line is a line break (to choose where it wraps, not a title/body split); the title block now measures its height, so two or more lines fit. The RKT text is the one line "Harvest the bushes in order from most to least points // based on what you learned in the last part". **No walking in the ranking Interlude:** the stationary player ignores W/S entirely (the input is zeroed, so no walking key is read or logged as held), as well as not moving.

### The ranking Interlude's data (PI, 2026-11-12)
- **A set is one row of `interlude_trials`, not a new pair of tables.** The proposal was a set table and a pick table. Rejected after reading the plumbing: the trial stream already carries the sequence numbers, the gap check, the resume tally and the points sums (`finish_run` and the menu sum `bonus`), all of which work unchanged for a row per set, whereas two new streams would touch the logger, both sinks, the Edge Function, the resume state and four readers. Four columns are **appended** (nullable; the pair columns stay empty in a set's row): `set_size`, `correct_pairs`, `total_pairs`, and `bushes` (jsonb, one object per bush in slot order: `id, slot, shape, color, moisture, value, rank` (null if not finished), `start_time`, `finish_time` (set clock), `fruits`). The set's `response_time` is the time to the last finish (or the limit), `first_harvest_time` the first bout start, `bonus` the provisional points, `type` is `ranking`.
- **The long form is a view, not a table:** `public.interlude_picks` (Postgres, security invoker, revoked from the public roles), the same name in `humans.sqlite`, and `human_data.Humans.picks()`. In the local CSV the `bushes` cell is quoted JSON (`rundata.py` reads and writes it); a CSV written before the columns existed (the old header) still reads, the new fields None.
- **Resume works for a ranking Interlude** (the finished sets are rows, so the tally and the first set to play follow from them); the events (`trial_start` with its `bushes`, `pick`, `trial_end`) are logged as before.
- **Not deployed.** The migration `20261112000000_ranking_sets.sql` is checked on a real PostgreSQL (all migrations applied, a set uploaded through `server.append_batch`, the view and the resume tally read, `anon` denied) but not applied to the Supabase project, and no backup was taken. **It must be applied (after `db_backup.py`) before any ranking data is collected**: an older server ignores the unknown keys of a row, so the sets would be stored without their bushes. The Edge Functions need no change; `test_server.py` (which needs deno, absent here) has a test for it that has not run.
- **Commitment (PI, 2026-11-12): a harvest started is finished.** In the ranking Interlude, pressing Space on the bush aimed at harvests it to its last fruit whatever the key and the crosshair do afterwards (about 0.5 s at 0.05 s a fruit); no other bush can be started meanwhile (one bout at a time), and the view is not held to the bush. The rank of a bush is therefore the order of starting and of finishing alike, and a bush is never left part-harvested (except by the set's time running out, when the bout is cut). Rejected: hold to harvest with a lock to the started bush (a second mirrored rule, the main task's semantics kept), ranking by the first fruit, a confirm step. A stray tap commits; the aim tolerance (1.5 degrees) and the halo limit it. `HarvestManager` (no release branch, cone forced in aim mode) and `replay.py` (`aim`: no release, no pause) change together; `test_replay.py` has three tests.
- **Instruction layout (PI, 2026-11-12):** the `//` in the PI's text was the line between the title and the body, not a line break inside the title (putting the whole text on the title line set it all in the title size). The RKT file is the title line, the body line ("Based on what you learned in the last part.") and the prompt, as the other instruction files are. " // " in a title (a break inside it) is still supported but unused.

### First online test of the ranking Interlude (PI, 2026-11-12)
- **Only `FN_I1` is a ranking.** FN rewards moisture ("elevation") in most of its sessions, and the stage is flat with one moisture, so `ranking.py` refuses those; `FN.RANKING_INTERLUDES = (1,)` (FN_S1 pays shape or colour) and the other 20 Interludes are still pairs until the design moves off moisture. `scripts/design/FN.py` sets `RANKING_INTERLUDE` fields on it (format, 30 s, 5 bushes, 3 sets, arc 84, distance 16) and its text `instructions_ranking.txt` ("Ranking phase" / "Harvest the bushes in order from most to least points, based on what you learned in the last part."); `build_experiment.py` generates a ranking file for such an Interlude (`ranking.export`) and `test_fn_design`'s freshness test dispatches on the format. All 21 FN Interlude assets were re-saved with the new fields (formats 0 except FN_I1).
- **Deployed (2026-11-12):** `db_backup.py --label ranking` (45 runs, 37 527 rows, in `ForagingData/_db_backup_ranking_20261112T172713Z`), then the migration `20261112000000_ranking_sets` applied to the production project with `supabase db push --remote` (columns and the `interlude_picks` view read back, `anon` denied); a WebGL **development** build of commit 0186fa9 (dirty tree, 178 MB), registered with `server_admin.py publish --build Builds/web` and pushed to foraging-web (live and showing the dirty development build). The release is registered at HEAD while the ranking code and the FN_I1 changes are uncommitted: **data from this build is attributed to a commit that does not contain the code that made it**; commit the work and rebuild before any real collection. `register_worlds` now also registers the stage world (a common file beside `Experiments/`, which the server checks by hash). The temporary RKT experiment was removed first. The ranking Interlude's end-to-end path through the real Edge Functions has not been run (no deno here, and no smoke run, which would create a run on production).

### FOR: one experiment in a world of tiles (PI, 2026-11-12; prototype, phases 1 and 2)
- **The five experiments (FN, RW, FI, PL, PA) become one,** `FOR`: the reward function's complexity (number, form and sparsity of the features) and the spatial arrangement (tile value, distance, heterogeneity) vary together from session to session, in a more naturalistic world, with a ranking Interlude injected periodically (not built yet). Reason (PI and PI's advisor): five single-variable experiments cost too much, and each would have to produce a result of its own. FN, RW and FI stay as built assets and generators (`rw_peaks.py`, `fi_terms.py`, FN's weights are the reward side of the new design).
- **Both pay:** harvested fruit earns the main points and the rankings add a bonus per correct pair, as now. Considered and not chosen: only the rankings pay (the patches would then only change how people gather information, and the marginal-value questions would weaken).
- **The tiles are terrain, built in Python** (`scripts/tiles.py`; the world file already carries the grids and the bush table, so Unity needed only the new `SessionConfig` numbers and their staleness check): a hexagonal lattice, each tile a plateau at a ground level (a moisture value: colour and height), a logistic ramp across each edge (`tileRampWidth`; the weights of the nearest tile and its six neighbours fall as exp(-distance from the bisector / tau), so the ground is continuous everywhere, vertices included), a cluster in the middle (`tileBushes` within `tileClusterRadius`, a minimum spacing by pushing too-close pairs apart: plain rejection jams at 9 bushes in a disc of 22 with spacing 12). Defaults: tile radius 70 (neighbouring centres 121 apart), cluster radius 22, so the walk from an edge to the nearest bush is at least about 38 units (3.4 s at 11.25).
- **The ground level never depends on the tile's value** (its own stream; neighbours get different levels from four, with a repair pass). A later option may make the colour a cue; it is not one now.
- **The features are generated tile by tile, in two layers that compose (PI, 2026-11-12).** A BETWEEN mode gives each tile a centre in the (shape, colour) plane (`none`: all at the middle, `random`, `graded`: the reward at the centres spread evenly from the 5th to the 95th percentile, `bimodal`: a share `tileGoodFraction` of tiles good, centres at least 70% of the best, the rest at most 30%; `tileSmoothness` passes of neighbour averaging on the random field that ranks the tiles make neighbouring tiles alike, for graded and bimodal); a WITHIN mode gives each bush its features from its tile's centre and its place in the cluster (`pool`: a scrambled Halton draw of the whole plane dealt in random order, ignoring the centres; `scatter`: centre plus a normal scatter of `tileSpread`, 0 = identical bushes; `gradient`: a line across the cluster by `tileGradient` along a direction of the plane, plus scatter). "No pattern" is a setting of each layer (none and pool), so a session can have no pattern anywhere, a pattern between tiles only, the same pattern inside every tile (none and gradient), or both. A mode is a table entry, so more (rich cores, tiles in a chain, ...) are added without touching the rest.
- **The default is `none` and `pool` (PI, 2026-11-12):** no pattern anywhere, so the bushes of a tile vary a lot and the tiles are about equally valuable (the tile means differ only as nine bushes' means do: a contrast of about 0.3, within-tile reward SD about 0.8 of a reward range of 0 to 4). An empty `tileValueMode` or `tileWithinMode` therefore means these, not random and scatter as in the first version; no result or world file depended on the old meaning (only the prototype FOR, which names its modes).
- **Generated per tile, not dealt from a global pool.** Considered: generate all the bushes' features globally (even coverage of the feature plane, as `featureCoverage` does) and deal them to tiles, so that sparsity and spatial pattern are independent factors. Rejected as the default: even coverage of the pool means little when a participant reaches only a few tiles (roughly 6 to 10 in 180 s: about 11 s between tiles and 18 s to harvest nine bushes), and a pool gives no direct control over what a tile holds or how tiles relate. The pool survives as the `pool` within mode. **Costs accepted:** the guarantees (a peak has bushes) are checks on the finished world, not construction, so they are redrawn or seed-searched; the two sparsities are coupled when both are measured on bushes (the share of good bushes is the good-tile share times the share within a good tile, so the share of good bushes cannot exceed the good-tile share): the design crosses the good-tile fraction with the within-tile share and reports the realised bush share as a covariate; and difficulty varies more between worlds, so a world's realised statistics (`tiles.stats`: tile contrast, within-tile reward SD, good-tile share, good-bush share, neighbourhood coverage, start spread) are recorded with the instance.
- **Checks that redraw the assignment** (up to 200 attempts, each from its own generator drawn from stream 19; off at 0): `tileCoverageMin` (every tile with all six neighbours, together with them, has bushes in at least this share of the plane, cut 4 x 4: a neighbourhood must span a large region) and `tileStartSpreadMin` (the tiles around the start differ in mean reward by at least this share of the reward's range over the plane: the first tiles someone reaches shape early learning, so the start's luck is a nuisance variable). An unsatisfiable setting is an error.
- **Heterogeneity in reward units:** `tiles.spread_for_reward_sd` solves the scatter (feature units) for a target mean within-tile reward SD, for the session's reward function; the scatter alone would give a different SD under each reward function.
- **The start is just inside the edge between two tiles,** the same in every world, so the first walk to a cluster is the same. Tiles whose cluster would reach the mountain band are left out (about 19 tiles, 170 bushes, where the lattice worlds have 700).
- **The streams 17 to 19 (the grid, the clusters, the centres and scatter) were added at the end,** so no existing world moves; `tiles.py` is in `fingerprint.ENGINE_FILES` and the tile numbers are in `SIM_FIELDS`, hashed only for a tiles layout (an environment of another layout keeps its hash).
- **Not done:** the experiment's parameter spec and sampler (phase 3), the simulator and agents on tile worlds (the percept's occlusion by the ramps, an oracle that follows the marginal value theorem), the parameter spec and the sampler, the injected rankings, the tutorial. The prototype experiment `FOR` (`design/FOR.py`) has four instances, one per combination of a between and a within mode (random and scatter, bimodal smooth and scatter, none and gradient, none and pool), and no Interludes.

### FOR: is leaving a tile early the right policy? (calibration, PI, 2026-11-12)
- **`scripts/tile_calibration.py`** runs a forager that knows every bush's value through the simulator (whole map, whole-bush harvesting, the engine's exact times) under three policy families: top-k per tile (k = the tile's bushes is "exhaust"), thr-q (harvest the bushes worth at least the q-th percentile of the world's values, leave when none is left: a fixed-cut-off marginal-value rule), the greedy rate actor, and, only with `--plan`, the beam planner. The verdict asks the two conditions of the PI: the best partial policy beats exhaust (at least 3% and 2 standard errors, paired over worlds) and it takes 2 to 5 bushes per tile visit. Top-k alone was the wrong family for layouts whose tiles differ (it forces leaving a rich tile early), which is why thr-q was added; the planner is a reference only (at beam widths of 60 to 100 it scored 2 to 18% below exhaust in bimodal worlds, so its search failed there, and the script warns).
- **Results (8 seeds, 180 s, FOR_S1's tile numbers except those named; standard errors 1 to 3% of exhaust).** *Default layout (none and pool, tile contrast about 0.2):* a partial policy beats exhaust at every radius, by 10% (radius 45, 4.3 bushes per visit: FEW GOOD), 6% (55, 6.5), 7% (70, 5.9), 10% (90, 6.8), and by 15% at radius 36 (5 bushes) and 8% at 45 in the first, top-k only, run; the best number of bushes per visit rises with the spacing. *Bimodal tiles (25% good, neighbours alike), scatter 0.06 and 0.2, radii 45 to 90:* exhaust is best (gain 0 to 0.5%): a session reaches only 4 to 5 of 20 to 50 tiles, there are enough good ones, and even a good tile's worst bush beats the world's average rate, so the decision is which tile next, not when to leave. *Graded tiles (the tiles' values spread evenly, random order), radii 55 and 70:* the gain grows as the within-tile scatter grows (contrast 1.95, 1.09, 0.68 at scatters 0.15, 0.25, 0.35): 3, 4, 8.5% at radius 55; 1, 3, 5% at 70; "a few" (at most 5 per visit) is not reached in any of them.
- **Reading.** What gives leaving a tile early an incentive is the within-tile decline (bushes sorted best first) relative to the differences between tiles, the patch contrast of EXPERIMENTS.md (tile value SD over within-tile SD, `tiles.stats`' `contrast`): near 0 (none and pool) leaving pays by skipping a tile's poor bushes; above about 2 it never pays; the useful range is below about 1. The radius sets the walk between clusters (gap = 1.73 radius - 44 units: 34 at 45, 51 at 55, 77 at 70, 112 at 90, i.e. 3, 4.5, 7, 10 s at 11.25) and with it the best number of bushes per visit; radius 36 (a gap of 1.6 s) is too close to the "noticeable walk" requirement. The gain over exhaust is modest everywhere (5 to 10%), so a participant's departure from the ideal is a small part of the score unless the layout is tuned for a stronger incentive.
- **Not tried yet:** more bushes per tile (so that a few good ones are a small part of a tile), the good-tile fraction and scatter jointly at a contrast near 1, longer sessions, and a learner (before the critic is known) instead of the oracle.

### FOR: tentative tile radius and bushes per tile (PI, 2026-11-13)
**Picked, to be revisited with the other modes:** `none` + `pool`, tile radius **45** (walk gap about 34 units between a tile's edge and the next cluster), **9 bushes per tile** (`k` = 9 is exhaust). In the calibration (oracle forager, 8 seeds, 180 s) the best partial policy is "harvest bushes at or above the 60th percentile of world values" (about 4.3 bushes per tile visit, +10.1% +- 1.9% over exhausting every tile): the only setting where a few good bushes per visit is favoured. **STALE (2026-11-17, review item A-1):** `tile_calibration.py FOR_S1 --seeds 0-7 --set session_duration=180` now gives, at the commit before the value-map change, thr-40 / 6.1 bushes per visit / +9.2% and, with the wide corner Gaussian reward, thr-50 / 5.3 bushes / +8.6%, both verdict TOO MANY; the numbers above no longer reproduce and the radius has not been re-opened. Radius 55 / 70 / 90 prefer 6 to 7 bushes per visit (+6 to +10%): leaving still pays, but the optimum is "most of the tile". Radius 36 was dropped as too short a walk. Caveats: the optimum is flat (top-6 to top-9 differ by a few percent), the forager is an oracle (a learner will need the critic first), and other modes (graded, bimodal) do not yet give a clear few-good optimum. `FOR.py` now sets `tileRadius` 45; its world was regenerated.
Same day, after the first playtest: `tileClusterRadius` 15 and `tileClusterSpacing` 10 (were 22 and 12; 18 and 12 in between), `terrainMaxElevation` 9 (was 6). Packing: 9 bushes at spacing 10 fit down to radius 14 (12 does not fit below 18), so 15 is near the floor; edge-to-edge gaps between neighbours are spacing minus the two canopy radii (canopy radius 0.5 to 3), about 6 on average, 4 at worst. The tighter cluster lengthens the walk between clusters (tile pitch minus two cluster radii: about 48 at radius 45). Calibration at 8 seeds: best partial policy thr-50, 5.2 bushes per visit, +11.5% +- 0.7%, just over the 5-bush "few" limit. Occlusion from afar was not measured (a script was started and stopped as too slow); to be judged in the Editor.

### FOR: ranking breaks inside the session (PI, 2026-11-13)
**Decision.** The ranking Interlude is not a separate phase in FOR: it is a *break* played in place, so people stay in the foraging stage. Alternatives brainstormed and set aside: the old full switch (pause, load the flat stage, instructions, return: too much overhead); opt-in ranking stations in the world (timing becomes a choice, the rankings are unevenly spaced); ranking the real bushes of the cluster (they are known from experience, and they compete with harvesting); a fixed timer interval (patch switches are the natural break in foraging).
- **Trigger:** every `rankingBreakEvery` patch switches (a settled crossing into another tile; default 1), with a cooldown of `rankingBreakCooldown` foraging seconds and none in the last seconds of the session. `rankingBreakSets` sets per break (default 1), `rankingBreakSeconds` (20) each, a second countdown under the main clock while the main clock is frozen. The log's `t` keeps running through a break; break windows are logged and foraging time is `t` minus them.
- **Look:** the real bushes shrink away and the ranking bushes grow on the arc (5 bushes, 16 units, 84 degrees, the Interlude's rules: stationary player, infinite harvest range, a started harvest is finished), on the terrain the player stands on, in front of the player. Scale only, no material fading (shared materials are never written at runtime). The arc is placed once the ground under it is flat (a wait with a cap, **not built yet**: it may need tuning).
- **Step 1 built (Python and data):** a tiles world file carries `tileCentres`, `tileRadius`, `tileRamp` so the game can find a player's tile without mirroring the hex geometry; `ranking.py pool <session>` writes `<session>_seed<N>.ranking.json`, a pool of `rankingBreakPoolSets` (12) sets of the session's own reward function (the pool is used in order, since the number of breaks is not known); `SessionConfig` has the `rankingBreak*` fields; FOR_S1 sets them. `generate_ranking` shares its core with the pool (`_build_sets`; the Interlude files are unchanged). Not built: the game side (patch switch counter, in-place arc, clock freeze and countdown), replay and visibility gaps, resume of the switch counter and the pool position, agents on the same schedule.
- **Step 2 built (the game side; compiles, not play-tested):** `RankingBreak` (created at runtime by `GameManager` when `rankingBreakEvery` > 0, the world has tiles and the pool file exists: no scene wiring). A patch switch counts when the player is past half the ramp on the new side of the edge (`WorldData.DepthIntoTile`); a break starts when `rankingBreakEvery` switches are due, `rankingBreakCooldown` foraging seconds have passed since the last break (or the start), more than `rankingBreakLastSeconds` of the session is left and no harvest is under way. The session clock is held by `SunController.ClockHeld`; the log's `t` runs on. Real bushes shrink (scale only) and are deactivated, the set's bushes (ids `world.TreeCount + pool id`, zero fruit rewards, so the score does not move) are made by `TreeGenerator.CreateTree` on the arc turned to the player's yaw, and are destroyed afterwards; the player's pitch is restored. `HarvestUI`, `FeedbackAudio` and `InstructionsPanel` hide outcomes while `RankingBreak.Active`. Events: `rank_break_start` / `rank_break_end` (break number) and the Interlude's `trial_start`, `pick`, `trial_end` carrying a `break` number; one `interlude_trials` row per set (`RankingSets.RowCells`, position = sets played so far in the session), bonus `interludeBonusPerPair` per correct pair (0 for a practice session). **Not built:** the wait for flat ground, `replay.py` / `visibility.py` gaps for break windows, resume of the switch counter and pool position, the hidden bonus on the session's end screen, the pool file in a browser build's preload list, and agents on the same schedule.
- **After the first playtest (PI, 2026-11-13):** the break came late, in the middle of the next patch's harvest, because a switch made during the cooldown stayed counted and fired when the cooldown ended. Now a switch inside the cooldown (default 10 s, was 20) or in the last seconds is ignored, and the first break has no cooldown, so a break starts right after the settled crossing. Harvesting ranking bushes is quick: `rankingBreakFruitSeconds` 0.05 s per fruit (a bush 0.5 s, like the ranking Interlude's `fruitHarvestDuration`), applied by `HarvestManager.SetFruitSeconds` for the break only. `replay.py` mirrors the per-fruit time, so its break-window handling (step 3) must use this value.
- **Decided after the playtest (PI, 2026-11-13):** no wait for flat ground under the arc (the popup and arc look fine on the ramps as they are), so that part of the plan is dropped, not deferred. **Deferred idea:** a schedule of which patch transitions ask for a ranking (for example after the 1st, 2nd, 4th and 8th) in place of every `rankingBreakEvery`-th one; not built.
- **Step 3 built (replay, visibility, resume, points; PI plan 2026-11-13):**
  - **Replay and visibility.** `RankingBreak` logs `rank_set` (the set's bush table: id, x, z, canopy radius, shape, fruits) when the arc is placed and `rank_go` when a set goes live, beside `rank_break_start`, `rank_break_end` and the break's `trial_start` / `pick` / `trial_end` (all carry `break`). No pool hash or schema column: the break's bushes are in the events. `replay.py` appends each set's bushes to the table (`with_ranking_bushes`; a pool wrap can repeat ids, so a set's bushes are rows of their own and events carry the logged id) and, inside a break window, replays with the aim rule, the Interlude's tolerance and `rankingBreakFruitSeconds` a fruit; presses are discarded from `rank_break_start` and each set's `trial_end` up to the next `rank_go` or the break's end; the real bushes are inactive in the window. `steps()` gains a `ranking` column. `visibility.py` shows only the current set's bushes in a window (the 0.4 s shrink and the fade after a set are not modelled).
  - **Resume.** The log's `t` keeps running, the session clock does not, so the foraging clock to continue from is `clock - held_seconds`. `server.resume_state` (migration `20261113000000_ranking_breaks_resume.sql`, **not applied: apply it after `db_backup.py` with the ranking-sets migration, before any data is collected**) returns `held_seconds` (breaks' durations from the `rank_break_*` events; a break the data stops inside counts until the last thing heard), `breaks`, `sets_played` and `break_bonus`; the game restores the numbering, the pool position and the end screen's bonus. An unfinished break is not resumed and the patch switch count starts again. The same migration makes `server.run_points` count the sets' bonus of a completed non-practice session whether or not it is an Interlude (the sets are rows of `interlude_trials` of the foraging session). `scripts/test_resume_breaks.py` checks the SQL on a real PostgreSQL.
  - **End screen and browser.** The session's end screen shows the points plus `RankingBreak.Points` (the hidden bonus of its sets); the pool file is in `ExperimentConfig.FilesOf`, so a browser build fetches it with the experiment's files. **Not built:** agents on the same schedule, and the experiment's length estimate does not include the breaks.
- **Start at a corner of three tiles; no ranking before a bush is harvested (PI, 2026-11-13).** The start (0, 0), the middle of the world, is now the corner where three tiles meet (the lattice origin is `-(a + b) / 3`: the centre of the triangle of three neighbouring tile centres), so the three nearest clusters are one circumradius away (45 at the default radius) in every world; it was just inside the edge of one tile. `TileSet.start` and the `tileStartSpreadMin` check are the three tiles that meet there. The ground at the corner is the blend of the three plateaus. A patch switch counts toward a break only after at least `rankingBreakMinBushes` (default 1) different bushes have had a fruit taken, so the first leave from the start corner, and anything before the first harvest, never triggers a ranking (the tile the game thinks the player is in at the corner is arbitrary; the gate makes that harmless). Calibration at the new start, 8 seeds: best partial policy thr-40, 6.1 bushes per visit, +9.2% +- 1.1%, against thr-50, 5.2, +11.5% before: the optimum is flat, within noise of the old numbers.
- **Movement is released the moment the last ranking bush is done (PI, 2026-11-13).** The awkward pause came from waiting for the set to shrink and the world to regrow before giving control back. After a break's last set the player can move at once and the view returns to the pre-break pitch; the set's bushes shrink and the real bushes regrow around them, and harvesting, the aim rule and the session clock come back when that is done (`rank_break_end`, so replay and `held_seconds` are unchanged: they depend on the harvest block, not on movement). Between the sets of a multi-set break nothing changes.
- **Clock visuals and a held walking key (PI, 2026-11-13).** While a break holds the session clock the main clock plate dims (half opacity, grey digits), a pause mark and "Paused" show beside it (`SessionTimerUI.SetPaused`), and the rank countdown plate under it has a red border (the live clock). Hue is not the only cue (dimming, the pause mark, the border and the plate's place), and the red is on a HUD plate, not on the scene. Rejected for now: swapping the clocks' places, a ring and pulse, audio cues, an edge glow. `PlayerController` keeps the raw movement keys (`_rawMove`) while the player is stationary and applies them when `SetStationary(false)` ends it, so a W held through the end of a ranking (or pressed just before the last bush shrinks) walks at once instead of needing a fresh press; the trajectory's key column still shows no walking while stationary. The harvest key is unchanged: a Space held through the block still needs a fresh press (replay mirrors the rule).
- **Clock visuals, trimmed (PI, 2026-11-13):** the main clock only goes grey while a break holds it (no pause mark or caption). The rank countdown keeps a red outline only: a hollow ring sprite (`UiStyle.RoundedRingSprite`) over the plate, because the first version, a UI `Outline` on the translucent plate, showed red through the fill. The line and the countdown now appear with each set's bushes (set to the full 20 s first, then faded in over the growth; faded out as the set goes), so they never show 00:00 or the previous set's value.
- **Highlight and ring wait for the growth (PI, 2026-11-13):** a ranking set's bushes are created marked harvested (`Tree.isHarvested`, which `HarvestManager` skips for focus, highlight and ring) and are made aimable only when they have finished growing; they are marked again as the set ends, so nothing is highlighted while they shrink away.
- **No forced camera angle, no red outline (PI, 2026-11-13):** a break never sets the view: the arc is placed along the current yaw and the pitch is whatever the player has (the pitch that looked at the set, and its restore afterwards, are gone). The rank countdown has no red outline (the ring sprite was removed with it); the main clock still goes grey while it is held.

### The crosshair harvest rule (PI, 2026-11-13)
**Problem.** The main task's harvest needed the bush within range and within 35 degrees of yaw of straight ahead, so looking well above or below it still started and kept a harvest, and the ranking's 1.5 degree tolerance was yaw only as well. **Decision.** One rule for main sessions and rankings: a bush can be harvested only while a hidden circle of `crosshairRadius` (Z, degrees of view angle, default 3; 1.5 at first, doubled after the first look, PI 2026-11-13) around the centre of the screen touches its canopy, and (main sessions, and pair Interludes) it is within the harvest range; a ranking has no range. "Touches" is the view ray against the canopy's ellipsoid (horizontal radius, half the height vertically, centred on the ground) grown by distance x tan(Z), so pitch counts and a tall bush is aimed higher up than a squat one. Of several bushes on the circle the nearest by canopy edge is the target. A harvest in progress in a main session keeps going while the circle grown by `crosshairReleaseScale` (2) still touches the bush, so tremor at the edge does not pause it; rankings still finish a started harvest. A thin grey crosshair is always drawn (`crosshairAlpha`, default 0.25, 0 = hidden) and brightens in the selection colour on a bush that can be harvested; `AimCrosshair` is built by `GameManager` for every session. `crosshairRadius` 0 restores the old cone (a log without the field replays under it). **Unchanged:** the approach glow (still yaw-based, 25 to 45 degrees), the camera's optional yaw resistance, and the simulator's agents (they aim perfectly; Z is a human-precision parameter). The progress ring now shows on the aimed bush only. `replay.py` mirrors the rule (`_aimed`) from the logged yaw, pitch and eye height (terrain sample plus `eyeHeight`, as `visibility.py` does); a hit within about a hundredth of a degree of the circle's edge could differ from the game's, which uses the camera's exact position. Rejected: a bearing-only fix (a pitch cone beside the yaw cone), which keeps two thresholds and needs the canopy's height anyway; a fixed-size screen circle (the bush's apparent size changes with distance, the ellipsoid grown by the angle does not).
- **A changed field default does not reach assets already loaded in the Editor (2026-11-13):** doubling `crosshairRadius`'s default to 3 left the open Editor's session assets at their in-memory 1.5, so the hit circle felt no larger than the drawn crosshair (about 1 degree across). `FOR_S1` now has 3 set explicitly (and `design/FOR.py` sets it); other assets get the new default after an Editor restart (the field is in no asset file), or by setting it in the Inspector.
- **Hit circle 7 degrees (PI, 2026-11-13):** at 3 degrees it still felt tied to the drawn crosshair, whose bars reach about 17 reference pixels from the centre (1.4 degrees at the 75 degree vertical field of view, 1080 px high). The hit circle is now 5 times that, about 7 degrees (`crosshairRadius` 7 in the default, in `FOR_S1` and in `design/FOR.py`); a harvest in progress releases at 2 times (14 degrees; `crosshairReleaseScale`).
- **The world's bushes fade to grayscale instead of shrinking (PI, 2026-11-13, an experiment):** at a break the real bushes stay where they are, marked not aimable, and fade to grey over `rankingBreakGraySeconds` (0.25 s), then the set grows; at the end they fade back while the set shrinks and the player already moves. `Tree.SetGray`: the canopy tint goes to its luminance smoothly and the canopy texture steps through five desaturated copies (`CanopyGrayscale`, made once at half size; the canopy is URP/Lit, which has no saturation control and must stay as it is), the fruit shader has a `_Gray` property set per renderer through a property block (no shared material is written). Replay is unchanged (the real bushes are not harvestable in a window either way); `visibility.py` now keeps them in a window, since they are still there to hide each other. Not modelled: the grey itself.
- **Does the arc land on real bushes? (measured 2026-11-13; with the bushes staying, it shows).** For every crossing between neighbouring tiles of the default world (arc 5 bushes at 16 units, canopies counted at the largest radius 3, headings straight and 20 degrees either side), the arc overlapped a real bush in **93%** of crossings when the break starts 7 units past the edge (tile radius 45, the half-ramp settle depth), in 8% when it starts at the edge itself, and in none from tile radius 55 (clearance 5th percentile 1.3 units at depth 7, 8.2 at depth 0), 60 (6.0 and 12.9) or 70. The walk speed does not enter: the break starts within a frame of the settle depth. At radius 45 the nearest cluster is 17 to 20 units from where the player stands, exactly where the arc lands.
- **Break starts at the edge (PI, 2026-11-13):** the settle depth, how far past the edge between tiles a crossing counts as a patch switch, is now `rankingBreakSettleDepth`, default 0 (it was half the ramp, 7 units), so the arc appears as far from the next cluster as it can be. Tile radius stays 45; by the measurement above the arc still overlaps a real bush in about 8% of crossings (clearance median 2.4 units, 5th percentile -0.2), accepted for now. Raising the settle depth, or the tile radius, trades that against the early start and the calibration. Along-the-edge walking can now count several switches; the cooldown and the harvest gate limit it.

### Cleanup: everything is FOR (PI plan 2026-11-13, done 2026-11-14)
**Decision.** One experiment, `FOR` (foraging in hexagonal tiles); a session is foraging with ranking sets played in place (ranking breaks). The old tutorial and experiments
(TUT, FN, RW, FI), the Interlude as a session kind (a forced choice or a ranking played apart, in a flat stage or in the probed session's world), the simulator's Interlude
evaluation and every tool that only served them were deleted. Git has all of it (tag `pre-cleanup` is the last commit before). The tutorial is redesigned later, on the prototype; until then
FOR_S1 is the only session and no practice session exists.

**What was kept, and why.** The tiles generator, the simulator and the agents (`sim.py`, `agents.py`, `battery.py`, `results.py`, ...: sessions only; `tile_calibration.py` runs on them), the frozen
fixture sessions `FIX_S0`-`FIX_S7` (the engine tests' arbitrary environments; the non-tiles world generator stays for now, which replacing them with a tiles environment would let go), and every
data-format rule (columns only appended once real data exists; none had been collected, so this cleanup could rename).

**Rejected.** Keeping the old names for the data (`interlude_trials`) for stability: no participant data existed, and a table called interlude_trials holding ranking sets would have kept
the old concept alive in every query. Keeping `RankingBreak` as `RankingPhase`: "ranking break" is the term the experiment's text and docs already use; fields lost the word "Break".

**Glossary, old to new.**

| Old | New |
|---|---|
| `isInterlude`, `interludeFor`, `interludeFormat`, `interludeMode`, trial and gap fields | removed |
| `rankingBreakEvery`, `rankingBreakSets`, `...Seconds`, `...Cooldown`, `...SettleDepth`, `...PoolSets`, `...FadeSeconds`, `...GraySeconds`, `...FruitSeconds`, `...LastSeconds`, `...MinBushes`, `...Text` | `rankingEvery`, `rankingSets`, `rankingSeconds`, `rankingCooldown`, `rankingSettleDepth`, `rankingPoolSets`, `rankingFadeSeconds`, `rankingGraySeconds`, `rankingFruitSeconds`, `rankingLastSeconds`, `rankingMinBushes`, `rankingText` |
| `interludeSetSize`, `interludeArcSpan`, `interludeRankingDistance`, `interludeMinRewardGap` | `rankingSetSize`, `rankingArcSpan`, `rankingDistance`, `rankingTieGap` |
| `interludeRimScale`, `...RimBoost`, `...MarkerLift`, `...RankScale`, `...BonusPerPair`, `...AimTolerance` | `rankingRimScale`, `rankingRimBoost`, `rankingMarkerLift`, `rankingRankScale`, `rankingBonusPerPair`, `rankingAimTolerance` |
| `InterludeManager`, `InterludePick` (sound), `HarvestUI.SetProgressText` | removed; `RankingPick` |
| events `trial_start`, `pick`, `trial_end`, `choice_lock`, `trial_go`; payload key `trial` | `rank_set_start`, `rank_pick`, `rank_set_end`; removed; `set` |
| table `interlude_trials`, files `interlude_trials.csv`, `interlude_plan.json`, table `interlude_plan`, view `interlude_picks` | `ranking_sets` (pair columns dropped: columns `set_index`, `pool_index`, `start_x`, `start_z`, `timed_out`, `response_time`, `first_harvest_time`, `bonus`, `paused_seconds`, `set_size`, `correct_pairs`, `total_pairs`, `bushes`), `ranking_sets.csv`, removed, `ranking_picks` |
| `sessions.is_interlude`, `interlude_file`, `interlude_sha256` | dropped |
| upload `trials`, `plan`; reply `trials_next`; error `gap_trials` | `sets`; removed; `sets_next`; `gap_sets` |
| `ranking.py` `generate_ranking`, `export`, `stage`, `generate_break_pool`; pool format `ranking-break`, key `trials` | `generate_pool`; format `ranking-pool`, key `sets` |
| `Humans.interlude_trials` and the tidy sessions' `block`, `kind`, `n_trials`, `n_correct` | `Humans.ranking_sets`; `n_sets`, `n_correct_pairs`, `n_total_pairs` |
| "Session 3 of 21 - Part A", the instruction placeholder `{trial_seconds}` | "Session 3 of 4"; removed |

**Migration.** `supabase/migrations/20261114000000_ranking_rename.sql` (with the two before it, 20261112 and 20261113) renames and drops as above; apply after `scripts/db_backup.py`. The database held
only development runs (48 runs when backed up, `ForagingData/_db_backup_precleanup_*`); an old `humans.sqlite` is rebuilt by the next `human_data.py download`.


**Addendum (2026-11-13): tiles is the only world, one frozen fixture.** The fixtures `FIX_S0`-`FIX_S7`, `legacy_S3-S5`, the aliases `P` and `S1`-`S7` (`world.LEGACY_NAMES`) and `legacy_sessions.py` are
replaced by one frozen tiles session, `scripts/fixtures/sessions/FIX_T0.asset` (a copy of `FOR_S1` with a 60 s duration, `rankingEvery` 0 and no `designJson`; never regenerated from a design). The
engine tests get several worlds through the world seed; the battery's S1-S4 became the labels T1-T4 of `FIX_T0` at four durations, on world seeds shifted by 100 per label. The non-tiles generator (jittered
lattice placement, the terrace modes, `spatialBalance`, `featureBalance`, `featureCoverage` and `scripts/spatial.py`, `spatial_report.py`, `test_spatial.py`) was deleted, with the tests of the old-ladder
features (terraced moisture, bump and product sessions via the legacy fixtures, lattice rules). `FOR_S1`'s world and ranking pool regenerate byte for byte as before. The terrace fields are still echoed into
a world file's header because the game compares them. `test_realization.py` keeps its first three checks and the declared-features check, now on tiles worlds (`synthetic.TILES` states the tile fields); its
balancing test and the every-built-design check were deleted (the design check returns when `design/FOR.py` states `visible`, `weights` and `direction`).

**Addendum (2026-11-14, C# fields).** The `SessionConfig` fields only the removed generator used are deleted (`treeSpacing`, `placementJitter`, `startClearingRadius`, `spatialBalance`, `featureBalance*`, `featureCoverage`, `terrainNoise*`, `moistureTerrace*`, the nine `terrace*`, and the enums `SpatialBalance`, `FeatureCoverage`, `MoistureTerraceMode`), with their staleness checks in `WorldData` and the world file's header echo (`CHECK_KEYS` in `world.py`); `design/FOR.py` no longer writes them. FOR_S1's world was regenerated (its header lost those names; same bushes and terrain). A leftover preview asset `FOR_PREVIEW.asset` and its world (git-ignored, made by the terrain preview window) still carry the old fields and are harmless.

### Ranking payout: all pairs count, an unranked bush is wrong (PI, 2026-11-14)
**Decision.** Research (Kendall tau distance and Spearman's footrule are equivalent up to a factor of 2; top-weighted variants such as weighted tau, RBO and NDCG weight the best items) gave pairwise agreement as the payout: unweighted, because the sets are full ladders (no ties, evenly spaced values, so a gap-weighted or footrule score would rank participants almost identically) and the study wants the whole learned value function, not only its top. **Timeouts:** a pair is correct only when both of its bushes were ranked in the right order; every pair with an unranked bush is incorrect, and the total is every non-tied pair of the set (10 for 5 bushes). Before, a timed-out set counted ranked-above-unranked pairs as right and ignored the unranked-against-unranked ones, which made leaving bushes unranked free. **Value:** `rankingBonusPerPair` 2 to 4 (a full set is worth 40; 12 sets at most 480 against about 1000 from harvesting in the tentative settings; provisional).
- **Not chance-corrected on purpose.** Paying correct minus wrong pairs (tau) would make random play worth 0 but a negative total would reward stalling and skipping; tau and the other measures are computed at analysis time from the raw picks (`ranking.py`: `implied_pair_scores`, `kendall_tau`, `rank_gain`, `first_pick_regret`; a Plackett-Luce or Bradley-Terry fit of the picks is the sensitive analysis).
- **Rejected:** top-weighted or gap-weighted payouts (no difference for ladders), a chance-corrected payout, partial credit for unranked pairs.
- **Meaning of `total_pairs` changed:** it is now every non-tied pair of the set, not only the pairs the picks imply (no data existed). `ranking.py` `pair_scores` is the payout rule (the same as `RankingSets.ScorePairs`); `implied_pair_scores` is the old rule, for analysis.

### Ranking feedback is sealed; the end screen splits the points (PI, 2026-11-14)
**Decision.** After a ranking set the HUD shows a **sealed "+???"**: the harvest popup's motion and colour, a punch of the score plate, and a chime of its own (`RankingDone`, a soft rising C-E-G triad), identical whatever the set earned (`RankingBreak.OnSetScored` carries no value). **Why sealed:** a "+N" after a set would tell the participant which orders were right, so rankings would teach the value function and later sets would measure a mix of foraging and feedback. **Rejected:** full per-set numbers (a possible manipulated condition later: `rankingFeedback none | sealed | points`), a flat "recorded" tick with no bounce, coarse good/ok/poor tiers (still informative), a second plate for the ranking tally. **End screen:** the combined points large in the middle, "foraging" and "ranking" smaller on the left and right; the screen opens with the foraging score alone, then the ranking part counts up from 0 and the total from the foraging score together, and the total punches (a session without rankings shows the single number as before). Not built: the two parts as separate fields of the stored session row (only `final_score` and the `ranking_sets` bonuses are stored; the parts are recomputed from them).


### Session points are two parts, foraging and ranking (PI, 2026-11-14; renames, no behaviour change)
A session's points are the harvest points and the points its ranking sets paid, and the data now says so. Names, edited in place in the still-unapplied migration `20261114000000_ranking_rename.sql`:
- `sessions.final_score` -> `foraging_points` (the harvest points); new `sessions.ranking_points` (the sum of the session's sets' `points`; 0 in a practice session, so it is not `RankingBreak.Points`, which also counts a practice session's would-have-paid for the end screen; `RankingBreak.PaidPoints` is the paid sum). Both are written at the session's end (null in the start row). The total is `foraging_points + ranking_points`, computed, not stored. The migration backfills `ranking_points` of completed sessions from their sets.
- `ranking_sets.bonus` -> `points` (also the CSV column, `SetRow.Columns`, `rundata.RANKING_COLUMNS`, the tidy `ranking_sets` and `sessions.points`, the `rank_set_end` payload key and `RankingSets.RowCells`).
- `session_end` event payload: `foraging_points` and `ranking_points` (the `running_total` column is unchanged).
- Resume: `break_bonus` -> `ranking_points` (the sum of the in-progress session's sets' points), `final_score` -> `foraging_points`, and each `previous` entry has `foraging_points` and `ranking_points` instead of `score`. `server.run_points` (menu, `run-finish`) sums both over completed, non-practice sessions.
- `human_data.download` drops and rebuilds an old `humans.sqlite` whose `sessions` has `final_score`. `replay.py` reads `foraging_points`, and the old `final_score` of a log made before the rename. `RankingBreak.Create` now resets the static `Points` also for a session without breaks (it used to keep the previous session's value).

### The tutorial: one practice session with action-triggered hints (PI, 2026-11-14)
**Decision.** The old tutorial (a practice session followed by an Interlude) is replaced by one practice session, `FOR_T1`, played before the real sessions of FOR: the same tiles world in its own seed (6001), `isPractice`, 240 s, ranking breaks on, and popups that appear as the participant acts instead of replaying many configurations. **World:** the real sessions' tile geometry (radius 45, 9 bushes per cluster); the knobs for what the clusters hold are `TUTORIAL_TILES`, `TUTORIAL_BETWEEN`/`TUTORIAL_WITHIN` and `TUTORIAL_REWARD` in `design/FOR.py`. The reward pays through **colour alone** (shape 0), so the practice does not teach the real session's rule (shape and colour equally); change it there. **Mechanism:** `UI/TutorialHints.cs`, created by `GameManager` when `SessionConfig.hintsFile` is set; the hints are a StreamingAssets text file of `@trigger [n]` blocks (title, text, prompt as in the instruction files, `{points}` for the fruit or harvest that fired it), shown once each as a pause popup (the first-harvest message's mechanism: `PauseGate.Instructions`, Enter to continue), queued when several fire together, logged as `hint_shown` / `hint_dismissed` events (id, trigger, n). **Triggers:** `harvest_available`, `harvest_paused`, `fruit n`, `bout n`, `exhausted n`, `patch_switch n` (nearest tile changes and the player is 3 units into the new one), `ranking_start n`, `ranking_end n`, `seconds n` (foraging seconds), `idle n` (seconds standing still without harvesting). Foraging triggers are ignored during a ranking break. **Not built, on purpose:** the text of the instructions and hints (placeholders now), non-modal hints (a pill) and conditions on more than the nth occurrence (for example 'after three fruits from one bush'), a resume that remembers which hints were shown (built later: since 2026-11-16 a resumed session skips the hints already shown). **Open:** the end-screen label says "Session 1 of 2" for the practice session (the count does not skip practice yet), and the practice session's points are not paid (`run_points` skips practice).

**Addendum (PI, 2026-11-14): the tutorial is its own experiment.** `TUT` (title "Tutorial", `design/TUT.py`) is one practice session, `TUT_S1`, that must be finished before FOR unlocks (`FOR.REQUIRES = ("TUT",)`, enforced by the server; `countsTowardTotal` false), not a first session of FOR (`FOR_T1` was built and removed the same day). Every instruction screen and hint popup of it opens with a small blue "Tutorial" line (`SessionConfig.sessionLabel`, shown in place of "Session n of m", also on the end screen); the first instruction page is titled "Controls". The catalog order is TUT, FOR. The world and the colour-only reward are as described above.

**Addendum (PI, 2026-11-14): no hints yet.** The placeholder hints (one per trigger) were removed after the mechanism was tried; `hints_S1.txt` holds only the format as comments, so the tutorial shows its first instruction page and nothing else until the PI chooses the triggers and texts.

**Addendum (PI, 2026-11-14): the tutorial pays on both features.** The colour-only reward is replaced by shape 1/4 and colour 3/4 (`TUTORIAL_REWARD` in `design/TUT.py`; FOR_S1 is 1/2 and 1/2), because the second hint tells participants that a bush's "**shape** and/or **color**" determine its points, which would have been false for a colour-only world. The mix still differs from FOR's so the practice does not teach FOR's rule exactly. The world and ranking pool were regenerated.

**Addendum (PI, 2026-11-14): relative hint trigger.** `@after <trigger>:<n> <seconds>` fires that many foraging seconds (the session clock, which a ranking break holds) after the named hint was shown; the tutorial's Scoring hint is `@after ranking_start:1 30`, so it comes 30 seconds of foraging after the first ranking note. It never fires if the hint it follows is never shown (a participant who never leaves a patch). (Removed 2026-11-16, see "Seven unused hint triggers removed".)


### The harvest ring is the crosshair (PI, 2026-11-16)
**Decision.** The clock-style progress ring that floated above each bush in harvest range is removed. When the crosshair is on a harvestable bush its four bars fade (about 0.15 s) into a ring of the same size (`harvestRingSizeDeg` of the camera's field of view, about 100 px at 1080 p) that shows the fraction left of that bush (`HarvestManager.FocusFill`), erased clockwise from 12 o'clock with the erased part a faint track. **Why:** the world-space ring went out of view when the pitch was steep or the bush short, and it showed the fill of every bush in range, which asked the participant to look away from the one they were harvesting. **An interrupted harvest keeps its fill** (the bush's `PartialProgress` already did). The ranking breaks use the same ring for the focused bush; the rank markers above the bushes are unchanged. `Tree.SetRing`, its material field and the TreeGenerator wiring were deleted; the `HarvestRing` shader and material were deleted the same day (nothing referenced them but the scene's orphaned `ringMaterial` value, dropped by a re-save; ProjectSettings never listed the shader). **Rejected for now:** curling the bars into the ring (a fade first), keeping both rings. The fill of the bushes that are not in focus is no longer visible; if participants need it, a smaller ring or a number per bush in range would bring it back. *Correction (2026-11-16): the ring's size field is `crosshairRingSizeDeg` (3.5 degrees, see "a smaller harvest ring" below); `harvestRingSizeDeg` sizes the rank numbers above a ranking set's bushes.*

**Addendum (PI, 2026-11-16): the tutorial's reward differs from FOR's in direction and weights.** The tutorial pays shape 3/4 **inverted** (`InvertedLinear`: a lower shape value pays more) and colour 1/4 (higher pays more), where FOR_S1 pays both 1/2 and both increasing. So a participant who carries the tutorial's rule into FOR (heavy weight on shape, low shape good) is wrong there, and the hints ("shape and/or color determine how many points you get") stay true. `TUTORIAL_REWARD` and `TUTORIAL_INVERTED` in `design/TUT.py`; the world and ranking pool were regenerated.

### The tutorial as built, and the popup and end-screen polish (PI, 2026-11-16)
**Supersedes** the addendum "no hints yet" above: the tutorial now has six texts (the Controls screen, four hint popups and a timed Scoring popup) and a captioned end screen; the full wording is the table in `docs/SCIENCE.md` ("The tutorial"). Decisions that are easy to undo by accident:
- **The payment line is on the end screen, not in a popup.** "**Payment** is based on total points earned" is `SessionConfig.scoreNote`, shown centred under the total of the tutorial's end screen with two captions ("points earned from harvesting bushes", "points earned from ranking bushes") under the foraging and ranking numbers (`scoreCaptionForaging`, `scoreCaptionRanking`). A session that sets none of them shows none (FOR's end screen has no captions). The central "points" label under the total was removed.
- **The ranking popup waits 0.25 s after the first set's bushes have grown** (`TutorialHints.RankingHintDelay`), so the participant sees what the text describes; the set's countdown runs during that quarter second and the popup then pauses it (the pause is the set's `paused_seconds`), so the participant loses 0.25 s of the set's `rankingSeconds` and a response time includes it; accepted by the PI (starting the countdown only after the popup closes would avoid it). The `ranking_end` popup appears as the break ends.
- **A clock-timed popup never interrupts a harvest** (`@seconds`, `@after`): it waits for the harvest to end. Popups tied to events (a harvest ending, a break starting or ending) need no such rule.
- **Popups appear and disappear softly.** Every instruction popup, the end screen included, fades in over 0.25 s while rising 20 px and growing from 96% to full size (the text in three steps, 0.08 s apart); it fades out over 0.2 s, and the game resumes at the moment Enter is pressed, not when the fade ends. A quiet pip (`FeedbackAudio` cue `PopupOpen`) plays as a popup opens. The first instruction screen of any session waits 1 s with the game held and the world visible. **Rejected for now:** easing the time scale (`PauseGate` is the only writer and the replay depends on its timing), a popup that collapses into the bottom pill, curling the crosshair bars into the ring.
- **The ranking's sealed "+???" is centred and larger** (1.6x, the title font, a thicker outline), with no slot spread, so its size and place carry no information.
- **The reward differs from FOR_S1** (shape inverted, 3:1), recorded in the addendum above.
- **Housekeeping:** the three Nunito font atlas assets (and `Inter SDF`) are marked `git update-index --skip-worktree`, because Unity repopulates their dynamic atlases whenever text renders and the 60k-line diffs hid real changes; undo with `--no-skip-worktree` when a font is changed on purpose. The test runner's `PerformanceTestRun*.json` files are in `.gitignore`.

**Addendum (PI, 2026-11-16): 180 s and the Scoring popup on patch leaving 3.** The tutorial lasts 180 s like FOR_S1 (both are 180 s for now). The Scoring popup fires at the third patch leaving (`@patch_switch 3`), not 30 foraging seconds after the first ranking note, so it no longer depends on a ranking having happened. A queued popup other than the ranking ones waits while a ranking break is running.

### Rankings at patch leavings 1, 2, 4 and 8 (PI, 2026-11-16)
**Decision.** A ranking break comes after the 1st, 2nd, 4th and 8th patch leaving of a session (`SessionConfig.rankingLeavings` = 1, 2, 4, 8 in FOR and TUT; `rankingEvery` > 0 still switches rankings on, and with an empty list the old every-`rankingEvery`-th-switch rule applies). **Leavings are counted as qualifying ones only**, by the old test (a settled move into another tile; at least `rankingMinBushes` bushes harvested; not inside `rankingCooldown` after a ranking; not in the last `rankingLastSeconds`), numbered from 1 through the whole session and never reset. A leaving that does not qualify is not counted. **Consequences:** how many rankings a participant gets depends on how fast they leave patches (the 8th leaving needs roughly 20 s per patch in 180 s, so most will see three or four), and the later rankings come later in learning. **Rejected:** counting every tile change (the Nth leaving could fall in the cooldown or the last seconds and its ranking be skipped). **Data (additive):** a `rank_leaving` event (`n`, `tile`, `due`) at every qualifying leaving, and `leaving` at the end of the `rank_break_start` payload; `validate_run.py` checks the break numbers against the schedule ("scheduled leavings"). **Resume** counts on from the schedule number of the last break; the leavings made since are lost. **The tutorial's `patch_switch n` hint trigger uses the same counter** (`RankingBreak.OnLeaving`), so "leaving 3" is the same event for the Scoring popup and the rankings (leaving 3 is not a ranking leaving, so the popup never lands on a break); it needs a session with rankings.

### A reload inside a ranking plays that ranking again (PI, 2026-11-16)
**Decision.** A participant who reloads the page while a ranking break is open continues in a fresh try of the unscored set (option A), not where they stopped. After the welcome screen the break starts again at the stored pose and view (the arc stands where it did), with a full countdown; sets of the break already scored keep their points; the picks of the interrupted try are not kept. **Why:** with the 1, 2, 4, 8 schedule an abandoned break loses a scheduled ranking (the old rule counted the break as done); a fresh try is cleaner to score than a half-done one. **Rejected: restoring the picks and the remaining countdown (option B):** the log can miss the last second of picks (uploads run behind), so the arc would show fewer picks than the participant remembers; it needs a set's events and the replay's harvest state to span a resume; and a shortened countdown on return is odd for the participant. **The cost** is that the participant has seen the bushes once (no values are ever shown, so nothing about rewards is learned) and that a participant could reload to look again; each try is in the log and only the finished one is scored; no cap is set. **Data (additive, no existing meaning changed):** `session_resume` is followed by a `rank_break_end` with `aborted` true; the new `rank_break_start` has `resumed` true and the same `break` and `leaving`; the aborted end keeps the starts and ends paired, so the server's held-clock sum (it pairs them in order) is right, and the resumed foraging clock is unchanged. **Server:** `server.resume_state` (migration `20261116000000_open_break_resume.sql`) returns `open_break`, `open_break_leaving`, `open_break_sets_done`, and `breaks` is the number of the last break begun; old clients ignore the new fields, and a new client against an old server (all three zero) behaves as before. The pool now continues from the number of scored sets (`sets_next`), not from the sets shown. Tutorial hints repeat after a reload (the existing gap). Verified in SQL by `scripts/test_resume_sql.py`; the Unity side by reloading during a set (to do). *Superseded (2026-11-16): a resume skips the hints already shown (since 22e5902). The function `resume_state` is redefined in later migrations (latest: `20261116000400_open_break_twice.sql`, which also treats a trailing aborted end as an open break and counts the sets done across two reloads).*

### The scene's old instruction and end panels are gone (PI, 2026-11-16)
The scene-built leftovers of the first UI (`/HarvestCanvas/InstructionPanel` with its `BodyText` and `SessionLabel`, `SessionEndPanel` with its three texts, the loose `HintText`) were hidden at start-up and not used; the old instruction panel flashed, empty and dark, before the game's first frame in a browser. They are deleted from the scene with the serialized fields that pointed at them (`InstructionsPanel.panel` / `bodyText`, `SessionTimerUI.sessionEndPanel` and the three texts, `HarvestUI.hintText`) and the two unused font-size fields. Every instruction page (a session's, the welcome-back page after a resume, a tutorial hint) is an `InstructionsScreen` popup; the bottom hint pill is parented to the harvest canvas through `HarvestUI.canvas`, and the controls reminder pill gets a canvas of its own (sorting order 50: above the HUD, below every popup). **`SessionConfig.firstHarvestMessage`** (a one-time message after the first harvest, with `{points}`) is removed with its code: the tutorial's hints replaced it and no session set it; the frozen test fixture `FIX_T0.asset` still carries the field, which Python ignores.

### A smaller hit circle in the rankings (PI, 2026-11-16)
**Decision.** During a ranking the crosshair's hidden hit circle is `SessionConfig.rankingCrosshairRadius` = 1 degree (0 = `crosshairRadius`, 7 degrees), not the 7 degrees of foraging. **Why:** the bushes of a set stand 2 to 5 degrees apart in the view (`ranking.ANGLE_MARGIN` = 2 between the widest canopies), so a 7 degree circle touched several at once and the game took the nearest by canopy edge, which on an arc (every bush at the same edge distance) is the first in the table, not the one aimed at; a participant could pick a wrong bush with the crosshair on the right one. A circle of at most 1 degree grown on each side cannot touch two canopies that are at least 2 degrees apart. The ray must now meet the canopy itself (within a degree), which the bushes' size (1 to 6 units wide at 16) allows. **Mirrored:** `HarvestManager.AimRadius` and `replay.py` (`ranking_crosshair`, read from the log; a log without the field, or with 0, replays with `crosshairRadius`). The old cone rule (`crosshairRadius` 0) is unchanged. Earlier logs are unaffected; no existing column changed (the value is in the session row's config). **Not changed:** the drawn ring and bars, and the foraging hit circle.

**Addendum (PI, 2026-11-16): the "Paused" screen no longer flashes as a session loads.** `PointerLockGuard`'s 0.5 s grace for the browser to grant the mouse capture was counted from when the guard was created (the start of the Boot scene), so it was long over when the participant clicked "Click to begin" and the capture arrived a few frames later: the pause screen showed for those frames, more visibly since the overlays fade. The grace now opens again when the guard stops being suspended (that click) and on every scene load (a session loading after another, a reload for a resume).

### Sessions of 120 s, a smaller harvest ring, a resume that remembers what was shown (PI, 2026-11-16)
- **TUT and FOR last 120 s** (was 180; `design/TUT.py` and `design/FOR.py` SECONDS). With the 1, 2, 4, 8 schedule a session of 120 s will rarely reach the 8th patch leaving; that is accepted.
- **The crosshair's harvest ring is half its size:** `SessionConfig.crosshairRingSizeDeg` = 3.5 degrees of view (7 before), its own field now; `harvestRingSizeDeg` (7) stays as the size reference of the rank numbers over the bushes of a ranking set, which must not shrink. The hit circles (`crosshairRadius`, `rankingCrosshairRadius`) are unchanged.
- **The menu's bar counts the time in a session too** (a server field, `session_progress`; see ONLINE_DATA_PLAN, "Resume"): 60 s into a 120 s tutorial reads 50%. The "min left" text follows it.
- **A resumed session shows the welcome-back page, never the session's instruction page, and no tutorial hint that was already shown.** This also fixes a bug of 2026-11-16: the 1 s wait before the first page made `InstructionsPanel` read the resume state after it was cleared, so a resumed session showed its Controls page again instead of "Welcome back". The page is now chosen at the scene's start, and a resumed session shows its page at once (no wait). Hints carry their trigger counts on from the shown ones. The pages shown are logged (`instructions_shown`, `instructions_dismissed`).
- **No more jump on a resume:** the first rendered frames of the scene showed the start of the world before `ApplyResume` put the player back (a couple of frames, long in a browser); the world is now covered, full black, until the pose is back and then fades out (`DataLogger`, `OverlayFade.Prepare`).

### Every popup is centred; a reload keeps the patch-leaving count (PI, 2026-11-16)
- **All instruction pages, hints, the welcome-back page and notices are centred** (label, title in the display font at the heading size, text, rule, prompt), so FOR's intro page and future sessions look like the tutorial's popups; `InstructionsScreen.Show` lost its `notice` flag. **Rejected:** left-aligned text (the wide panel puts it far from the middle of the view), kept as the look of FOR's page until now.
- **A reload no longer restarts the 1, 2, 4, 8 count.** The resumed count used to restart from the schedule number of the last break, and the leavings since were lost, so a participant who reloaded went through the schedule again (and the tutorial's `patch_switch` hints counted again from zero). `resume_state` (migration `20261116000200_leavings_resume.sql`) now returns `leavings`, the last `rank_leaving` number (every qualifying leaving is logged), and `leaving_due`, whether that leaving made a ranking due that had not begun; `RankingBreak` continues from them and a due ranking still comes after the welcome screen, and `TutorialHints` seeds its `patch_switch` count from `leavings`. A leaving made in the last second before the reload may be missing from the log (uploads run behind), so the count can be one low.

**Addendum (PI, 2026-11-16): the foraging task's name and page.** FOR's display name is "Foraging task" (the menu, the Boot screens, the completion screen and the page's title); the experiment code `FOR` is unchanged. Its instruction page reads: "Foraging task / Harvest bushes to collect **points** / **Rank** bushes when prompted / Note: this is a **new** area with new **rules**" (`design/common.instruction_page`, shared by future sessions; it names no feature and says nothing about which rule pays). A one-line popup sentence ends without a period (the tutorial's Controls line and the "Harvesting this bush earned {points} points" lines lost theirs).

**Addendum (PI, 2026-11-23): the page now stresses pay.** It reads "Foraging task / Harvest and rank bushes to collect **points** / The more points you earn, the more **money** you earn". The note that the area is new with new rules was dropped, and the page says "money" although the vocabulary rule avoids "reward" and "bonus". Pilot data collected before this date saw the earlier wording.

### The ranking stage: a prototype of the rankings on a floating disc (PI, 2026-11-16)
**Decision (prototype, `SessionConfig.rankingStage`, on in the FOR and TUT designs, the old on-terrain ranking kept as the off setting; the "kept as the off setting" part is superseded: see "The on-terrain ranking is removed" below).** A ranking set stands on a small bumpy oval of terrain, a little bigger than the arc (`rankingStageMargin` 4 units beyond the outermost canopies), whose surface lies `rankingStageDrop` (3) units below the player's ground, so the player looks down onto the bushes at about 16 degrees. **The camera is never moved:** a participant who looks level has to look down to select (PI). The disc uses the terrain's own shader with one fixed texture per break, arid, grassland or swamp, chosen at random from the world seed and the break number (`RankingDisc`, logged as `disc_texture`; the shader's moisture 0, 0.5, 1). **The world behind** stays in view and greys further: the world's bushes fade fully as before and the terrain fades `rankingStageWorldGray` (0.6) of the way (`VertexColor.shader` `_GrayAmount`, `TerrainManager.SetGray`). **How it is drawn:** the disc is below the real ground, which would hide it, so a second (overlay) camera draws an unnamed layer (20: `ProjectSettings` is not touched) over the world after clearing depth; the main camera skips that layer for the break. The bushes of the set are created on that layer with their ground height from the disc (`TreeGenerator.CreateTree(..., groundY)`, `Tree.groundYOverride`). **Data (additive):** each bush of the `rank_set` payload carries `y` (its ground height), and the payload `stage` and `disc_texture`; `replay.py` (`bush_ground`) and `visibility.py` use the logged `y` instead of the terrain's, a log without it uses the terrain. **Rejected:** a cloud bed (the bumpy disc is enough), a cloud-swirl sky replacing the world, easing the camera down, one texture for a whole session, a post-processing grey-out (it would grey the overlay too).
**Known limits:** `visibility.py` still applies terrain and bush occlusion to a stage's bushes, which the overlay draws over the world (they are never hidden in the game), so visibility under-reports them; the stage is not play-tested (the overlay camera, the disc's look and shadows, the drop and the margin are first guesses); the disc is made and destroyed per set; the sky is not greyed.

**Addendum (PI, 2026-11-16): the stage's depth mask.** Tall bushes near the edge of the disc stuck out through its thin underside (a bush is a half-buried ellipsoid, as deep below its ground as the canopy's half-height, up to about 7.5 units, and no terrain hides that half on the stage; the disc is 0.6 units thick at the rim). Each disc now carries a flat plane just under its surface and wider than it (1.7 times the larger half size) with `Shaders/StageMask.shader`, which writes depth and no colour (`Assets/Resources/StageMask.mat`, loaded by `RankingDisc`; in `Resources`, so the shader is in builds without a change to `ProjectSettings`). The plane is drawn first, so the buried halves and the disc's underside fail the depth test: seen from above the disc is a plate and the bushes keep their real shape, half above the surface (the visual channels are unchanged and replay's hit geometry is the same). **Rejected:** a thick, deep underside (a heavy dark island silhouette), a bulge under each tall bush, lifting the bushes so the whole ellipsoid shows (it doubles their height above the ground: a change of the shape channel). **Limit:** a canopy that hangs over the rim shows a flat cut at the surface level.

**Addendum (PI, 2026-11-16): the swamp disc was grey, and the disc has an edge.** The disc's mesh had no third UV channel; the terrain shader reads the mountain weights (rock, snow) from it, and the missing channel was not zero, so the swamp disc (moisture 1) was mixed with the grey mountain rock; the disc now sets it to zero explicitly (`RankingDisc`). Measured on the disc in a test view, the swamp's mean colour went from neutral grey (72, 72, 69) to brown (93, 67, 52). The stage's depth mask now lies `MaskDepth` (0.6) units under the disc's surface instead of 0.01, so the disc keeps a visible edge that thick (its dark underside shows down to the plane, nothing below it), at the price that the part of a bush buried less than 0.6 units can show at the rim.

**Addendum (PI, 2026-11-16): the tutorial's controls bar.** The tutorial keeps a bar at the bottom of the screen for the whole session, "[Mouse] look  [W / S] walk  [Space] hold to harvest" (`SessionConfig.controlsReminder`, set by `design/TUT.py` `CONTROLS_REMINDER`; drawn by `InstructionsPanel` on its own canvas under every popup). The new tutorial design had not set it, so the bar was absent after the rebuild; FOR sets none.

**Addendum (PI, 2026-11-16): the menu's "time left".** For an experiment in progress the menu said the experiment's estimate (rounded to 5 minutes, at least 5) times the share not yet done, so the tutorial read "5 min left" at every point. It now adds up what is left, in seconds (`ExperimentConfig.SecondsLeft`): for each session not finished, its instruction page (20 s), its length (`sessionDuration`, or the reduced length of a development run) and its rankings at their longest (every ranking on the schedule at its full countdown: the 1, 2, 4, 8 schedule, 20 s a set, 80 s); for the session under way, less its page and the share done (`session_progress`, the foraging clock over its length, taken to be the share of the rankings done as well). It is shown to the nearest minute ("~2 min left", "under a minute left" below 45 s). A tutorial that is not begun is 220 s, half done 100 s, 90% done 20 s. It is an upper bound (people finish rankings early, a patch leaving may never come), and the length quoted before a start still uses the estimate (`estimatedMinutes`, else the sessions, rounded to 5 minutes).

**Addendum (PI, 2026-11-16): the web build's ambient occlusion no longer runs at half resolution.** Faint thin vertical outlines along the outer edge of the bushes (against the terrain behind them) showed only in the browser. The Editor and standalone builds use the "PC" quality level and its renderer; WebGL uses the "Web" level and `Assets/Settings/Web_Renderer.asset`, whose only difference from the PC renderer is that its screen-space ambient occlusion feature had `Downsample` on (computed at half resolution and upsampled, which leaves halos at depth edges). It is now off, as in the PC renderer. The cost is SSAO at full resolution in the browser; if the frame rate suffers, the alternatives are a smaller `Radius` or `Intensity`, or turning the feature off for the web only (it also darkens the web view differently from the Editor's: the "dimmer" look reported earlier may have had the same cause).

**Addendum (PI, 2026-11-16): the stage camera stays in the stack.** A brief black flash of the whole screen after a ranking ended, in the browser only. The data of a run on that build ruled out the simple causes: no frame lasted more than 26 ms around the three break ends (the median frame was 10 ms) and the only pauses logged were the tutorial's popups, so it was neither a hitch nor one of the pause overlays ("Saving your data", "Paused"), which log a pause. What remained was the stage's second camera, which `RankingBreak` added to the main camera's stack at the start of a break and removed and destroyed at its end (a change of the camera stack on WebGL). The camera is now made once, in the session's first frames (`EnsureStageCamera`), stays in the stack and renders nothing between rankings (it draws only layer 20, which holds only a stage), and the main camera never draws that layer; it is removed only when the scene is torn down. **Cost:** one extra, nearly empty camera pass per frame in a session that has rankings. **Not verified:** whether this was the cause; check in the browser, and if the flash remains look at the browser's console and at the end of `RunBreak` (the real bushes' regrowth and `SetGray`).

**Addendum (PI, 2026-11-16): a reload keeps the end screen's ranking score in a practice session.** The score screen shows what the ranking sets were worth (`RankingBreak.Points`), which in a practice session (the tutorial) is not what was paid (0). A resume restored `Points` from the paid points, so a tutorial reloaded after its last ranking ended with a ranking score of 0. `resume_state` now also returns `ranking_pairs` (the correct pairs of the sets so far; migration `20261116000300_ranking_worth.sql`) and `RankingBreak` restores `Points` as pairs times `rankingBonusPerPair` (never below the paid points). A new client on a server without the field falls back to the paid points, as before.

**Decision (PI, 2026-11-16): `validate_run.py` no longer reads old log formats.** It used to downgrade logs from before the ranking breaks, the old Interlude sessions, the early prototype's breaks (no `rank_set_start`, no `ranking_sets` rows) and the old `final_score` spelling to WARN or SKIP. No such data is worth keeping (`ForagingData/` holds only debugging output), so each now FAILs with one "unsupported log format: ..." line (an old column layout the same, at load); `replay.SessionLog.foraging_points` lost the `final_score` fallback too. Code at git b7e1895 if an old log must ever be read. A session with no ranking at all (`rankingEvery` 0) is still valid and skips the ranking checks.

### Seven unused hint triggers removed (PI, 2026-11-16)
`TutorialHints` kept only the four triggers the tutorial's hints file uses: `bout`, `patch_switch`, `ranking_start`, `ranking_end`. Removed: `harvest_available`, `harvest_paused`, `fruit`, `exhausted`, `seconds`, `idle` and `@after <trigger>:<n> <seconds>`, with their parsing, the clock and idle polling, the `shownAt` bookkeeping and the player and sun references they needed (`TutorialHints.Create` now takes the config and the logger). No `SessionConfig` field was read only by them, so none was removed. **Why:** nothing used them (no hints file, no design text), and each unused trigger was code to keep in step with `HarvestManager`, the pause gate and resume. An unknown trigger in a hints file is now a `LogError` naming it (it still never fires). **The hint id format is unchanged** (`bout:1`, `patch_switch:3`; the server's `hints_shown` keys it). `patch_switch` takes its number from `RankingBreak.OnLeaving` (which continues across a resume from the log), not from a counter of its own. **To get them back:** `git show b7e1895:Assets/Scripts/UI/TutorialHints.cs` (and the `after` addendum above for the design). A resume skips shown hints and carries counts on from them (since 22e5902), so earlier statements that a resume shows hints again are out of date.

### The on-terrain ranking is removed; the stage is the only way a set is shown (PI, 2026-11-16)
`SessionConfig.rankingStage` is gone, with the branches that placed a set's bushes on the real terrain around the player (`RankingBreak`: the `_disc != null` forks, the `BuildDisc` null fallback, the `NaN` ground, the two `rank_set` payload variants, the `RankingStage` guards of `EnsureStageCamera` and `GrayTerrain`). Why: both live sessions (FOR, TUT) and both real runs of 2026-11-16 used the stage, the off setting was never played, and a switch nobody uses doubles what has to be tested and mirrored in `replay.py`. The old code is in git at commit `b7e1895`. **Kept:** every key of the logged `rank_set` payload (`stage` is now always true, `disc_texture`, each bush's `y`); the readers' fallback to the terrain's height for a bush without `y` (`replay.bush_ground` serves the world's own bushes with it, and the two fixtures in `scripts/fixtures/runs/` predate the stage and have no `y`); `Tree.groundYOverride`, `TreeGenerator.CreateTree(groundY)`, `TerrainManager.SetGray` and the world greying, which the stage uses. The reward systems (bumps, products, factors) are untouched on purpose. An asset that still holds `rankingStage` in its YAML ignores it.

### Notes added by the review of 2026-11-16 (why, for whoever reads the data or the code next)
- **Two numberings of a ranking set's bushes.** The id logged for a ranking bush (`rank_set` payload, the events of its harvest) is `TreeCount + pool id` (the world's bush count plus the id in the pool file, `RankingBreak.RunSet`); the bushes `replay.with_ranking_bushes` appends are numbered `n0 + row index` of the set's table. They differ (a pool wrap can even give two sets the same ids, so each set's bushes are rows of their own); `replay.with_ranking_bushes` returns `ids`, the logged id of every row, and a reader must go through it, not assume a row index is an id. A miscount of the two once made replay bump the wrong row (RT-B4).
- **The hint id (`trigger:n`) is a stored key.** The server's `hints_shown` and the resumed counts of `TutorialHints` are keyed by it; renaming a hint, or renumbering the `@trigger n` blocks of `hints_S1.txt`, makes a run under way show the hint again or skip the wrong one after a reload. Change a hint's text freely; change its trigger or n only when no run is unfinished.
- **The simulator models no ranking breaks.** `sim.py` plays the foraging only, and its `total` is the human session's `foraging_points` (the ranking points are a separate column), so a human-versus-agent comparison is on `foraging_points`. The breaks hold the session clock, so the foraging seconds of a human and of an agent are the same length.
- **Known limit, `visibility.py` and the stage (RT-B3).** The occluders of `visibility.py` are the real terrain and bushes, and a ranking set stands on the stage's disc above or beside the terrain, so stage bushes are hidden when real terrain rises between the eye and them. In run `521651ec` about 46% of the stage sightings were lost that way. Per-view counts of the stage bushes are therefore lower bounds; a fix would split the occluders (SM-B15). The docstring of `visibility.py` says so.
- **The owner's decisions of 2026-11-16 on the review:** the unused reward terms (bumps, products, factors) and the unused tile modes are kept as alternatives (SM-C1, SM-C2, SM-C3 declined); the on-terrain ranking is removed (above).

**Addendum (PI, 2026-11-16): an experiment's time is its foraging time plus 20 s per ranking; the menu's bar and time left are measured against it.** `ExperimentConfig.SessionSecondsAtMost` = a session's foraging time (`sessionDuration`, or a development run's reduced length) + its rankings at their longest (`RankingSecondsAtMost`: the rankings of the schedule, 4 in FOR and TUT, each `rankingSets` x `rankingSeconds` = 20 s); the instruction page's 20 s allowance is gone, and the length quoted before a start (`MinutesOf`, rounded to the nearest minute, at least 1; it was rounded to 5 minutes, which read "~5 min" for a 200 s tutorial) uses the same sum. A run's bar is the share of that maximum behind it (`ExperimentConfig.Progress`: finished sessions in full, the one under way as its foraging seconds, at most its length, plus 20 s for each ranking ended), and "time left" (`SecondsLeft`) is the rest of the maximum. The server gives the two numbers (`session_foraging_seconds`, `session_rankings`, `server.session_standing`, migration `20261116000500_menu_time`); `session_progress` stays for older clients. A ranking counts when it ends, an interrupted one never. The tutorial reads 200 s at the start (120 + 4 x 20), so "~3 min" before it and "~3 min left" at the start of a run in progress; it is an upper bound (people finish rankings early, a patch leaving may never come), and a session that ends with fewer rankings than the schedule still reads as complete.

**Fix (2026-11-16, review RT-A3): the frames of a resume before the pose is back logged the origin.** `DataLogger` wrote the scene's start (0, 0) for the two or three frames between the scene loading and `ApplyResume` putting the player back, an out and back jump of about 80 m in every resumed run's trajectory (both runs of 22:27 and 22:30 on build 35681b3 show it). Those frames now log the restored pose (`_poseRestored`); a session whose resume reply has no pose is unchanged.

## Reward complexity ladder: one Gaussian primitive (PI, 2026-11-17)

**Decision.** A reward function is a value map over (shape, colour) and its complexity is a position on a three-rung ladder, all made from one placeable, stretchable, rotatable **Gaussian bump** (`scripts/value_maps.py`): **additive** = a wide corner Gaussian (the additive proxy; the exact two-ramp map was kept as `ramps` at first and removed the same day with the ramp components, see "Reward function: the Gaussian bump is the only term"), **multiplicative** = axis-aligned and stretched, **non-separable** = rotated and stretched. Rotation alone separates the last two (the "rotation alone" effect of the FI screens, +60 to +80 points). The numbers, the figure and the measurement are in `docs/SCIENCE.md` ("Reward complexity ladder").

**Why a corner Gaussian for additive (PI's question).** Measured with the interaction descriptor (1 - R^2 of an additive fit): a narrow corner Gaussian is not additive (interaction 0.31 at spread 0.3, 0.58 at 0.15), but a wide one is (0.06 at 0.6, below 0.03 once the spreads are about 0.5 or more, with a shape share settable from 0.25 to 0.87 through unequal spreads), at the price of a smaller range (3.3 to 3.6 for a peak of 4) and a Gini (0.22 to 0.28) close to that of two ramps (0.24 to 0.27). A Gaussian wide along an edge is exactly additive but a one-feature rule (shape share 0.93 to 0.97), a different rung. So the family is continuous toward additive and the descriptors say how far along a map is.

**Rejected or removed.**
- *A product of sigmoid factors as the multiplicative rung* (built first, from the plan's labels without reading the earlier work; removed the same day). A product of monotone factors ranks bushes exactly as an additive rule in the log does, so choices cannot tell it from additive, and strictly monotone rules cap their interaction (see "FI: three Gaussians" above); its interaction (0.21) came from curvature, not from a different kind of learning problem. The engine's `RewardFactors` term and `world.py`'s `factors` evaluation were left at first (a removal moves the engine hash) and removed the same day, see "Reward function: the Gaussian bump is the only term".
- *A rotated parabola* (banana), proposed 2026-11-11: tested with the twins (+56 points), no harder than the ridge, washes out into an egg at 30 percent sparsity; replaced by the rotated Gaussian (see "FI" above). Not built here.
- *The raw interaction alone as the separability measure.* A product of functions of each feature is not additive in the value (a round Gaussian in the middle has interaction 0.19), so the raw descriptor cannot separate multiplicative from non-separable; `log_interaction` (the same fit to log R) is exactly 0 for any axis-aligned Gaussian and rises with rotation (aspect 3: 0.37, 0.66, 0.82 at 15, 30, 45 degrees).

**Known entanglement, not solved.** Width and aspect set separability and sparsity together (the aligned Gaussian in the middle: Gini 0.54 to 0.29 for width 0.15 to 0.25; stretching lowers the raw interaction), and the three reference examples have different Ginis (0.24, 0.63, 0.50). Matching sparsity while holding a rung's separability class is the sparsity step of the calibration (`docs/SESSION_FACTORS_PLAN.md`, 7.3).

## Reward function: the Gaussian bump is the only term (PI, 2026-11-17)

**Decision.** The reward function is a sum of Gaussian bumps over (shape, colour) and nothing else: the value map of `scripts/value_maps.py`, whose one primitive is the bump (`RewardBump`: centre, a spread along each axis, an angle, a height). This reverses the owner's decision of 2026-11-16 (review item SM-C1) to keep the unused terms as alternatives, and follows the reward complexity ladder above: every rung, additive included, is a position in the bump's parameters.

**Removed.**
- C#: `RewardComponent` (the per-feature Linear, InvertedLinear, GaussianPeak, InvertedGaussian and Constant functions of shape, colour and moisture), `BasisFunctionType`, `RewardProduct`, `RewardFactors` (with `RewardFactor`, `FactorKind`, `FactorCombine`), the fields `randomBushValueRange` (a random per-bush value on top of the map) and `moistureIsFeature`, and their entries in `WorldData`'s stale check (`reward.shape.*`, `reward.color.*`, `reward.moisture.*`, `reward.product*`, `reward.factor*`, `randomBushValueRange.*`). `RewardFunction` holds the `bumps` array only; `Evaluate` sums them over shape and colour.
- Python: `world._basis`, `BASIS_NAMES`, `factor_value`, the component, product and factor branches of `bush_value`, `terms_relevance`, `RELEVANCE`, `session_features` (it declared which features pay from the per-feature weights; its only reader was the ranking pool's refusal of a reward on moisture, which cannot happen now), the random value's stream use (stream 9 is unused), `fingerprint._reward_without_new_defaults` and `random_bush_value_range` in `SIM_FIELDS`. `bush_value(reward_function, shape, color)` takes no moisture: moisture never pays. `value_maps` lost `Ramp` and `ramps`; `ValueMap.bumps` replaces `terms`.
- Tests: the ramp-slope, moisture-pays, declared-features, random-value, factor and product tests and the hash-of-new-defaults test; added: moisture pays nothing, a bump peaks where told, `ValueMap.fields()`.

**Consequence: FOR_S1 and TUT_S1 pay a Gaussian now.** Both were linear ramps. FOR_S1 is the additive rung in the corner where both features pay more when higher, both alike (centre (1, 1), spreads 0.7, peak 4); TUT_S1 the additive rung in the corner where shape pays more when lower and colour when higher, shape carrying about 0.71 of the slope (asked for 3/4, measured; centre (0, 1), spreads 0.5319 along shape and 0.9213 along colour, peak 4), so the practice still does not teach FOR's rule. Their worlds and ranking pools were regenerated (`build_experiment.py`), and each session's `designJson` now carries its value map and its descriptors (no data column changes). No participant data existed. `scripts/design/FOR.py` and `TUT.py` build their rewards through `value_maps` (`ValueMap.fields()`), `synthetic.py` likewise (`synthetic.feature_only` for a reward on one feature).

**FIX_T0 was re-frozen** by replacing its reward block (a text fixture that only Python reads) with FOR_S1's bump; the 60 s duration and the absence of rankings are unchanged. This is the one exception to "never regenerated from a design", because the fixture could not keep a reward function the engine no longer reads.

**Hashes.** `world.py` and `tiles.py` (ENGINE_FILES) and `agents.py` (AGENT_FILES: one call without the moisture argument) changed, so the engine and agent hashes moved once and every stored simulation result is stale (as after the cleanup of 2026-11-14); the environment hashes of the sessions moved with the reward function.

**Left as it was.** The `reward_stage` machinery (`REWARDS`, one entry) stays for path B of `docs/SESSION_FACTORS_PLAN.md`; the ranking pool file still records each bush's moisture; `moistureVaries` / `moistureWhenFixed` (the ground) are unchanged. Saving the assets through the Editor dropped the old serialized fields (and `rankingStage`, removed earlier) from the session assets.

**Review of this change (2026-11-17, DECISIONS, "Historical: adversarial review 2026-11-17"): applied and declined.** Applied: the stale comments and tooltips, `synthetic.py` without its unused parameters (`DEFAULT_MAP`, `feature_only(feature, high)`), two duplicate tests deleted, `generate_world` refuses a reward function with no bumps (a session saved before the change would otherwise give an all-zero world), a fast test that every committed ranking pool pays its session's value map (`test_ranking.py`; before it nothing noticed a pool made for an older reward), Unity's stale-world check also flags a bump the world file has none of (a config bump added at angle 0 and widthColor 0 was missed), `ValueMap.describe()` (was `design/FOR.py`'s `value_map_design`), `gaussian()`'s `width` renamed `across` (it is the short axis; `Bump.width` is the long one), `test_reward_terms.py` renamed `test_bump.py` with the bump-formula tests collected there, and the wording "about 0.71 of the slope" for the tutorial (the quarter-power recipe of `wide_corner` measures 0.71 for a request of 0.75). **Declined, so that future-us is not tempted:** (SM-1) `ValueMap(bumps, sd)` in place of the `noise` and `equaliser` dicts: the dicts hold the planned slots (noise as a second map, the equaliser as a transform, `docs/SESSION_FACTORS_PLAN.md` 7.3) and are one type each only until M3; (SM-2) removing the reward-stage table (`REWARDS` and `reward_stage`): it is the hook for path B (a `map` stage); (SM-3) the symmetric stale check (always write every header field): the one-clause fix covers the gap without changing the world header. Left to taste: SM-7 (rename the stage key "terms"), SM-8 (`design/FOR.py`'s constants and nested spread). Marked stale: the tile-radius calibration (above, A-1).

## Reward scale per session: equalise the points earnable, no cap, the feedback follows the points (PI, 2026-11-17)

**Decision.** The old rule "never normalize the reward function output" (DECISIONS "Reward function: weighted basis functions, no normalization", whose original reasons are not recorded; its recorded effects were no per-fruit cap and raw points) is loosened in one way: a session's map may carry a **gain chosen at design time** so that the points earnable are comparable across sessions. Inside a session nothing is rescaled or capped; a fruit's value is its raw points, and there is no per-fruit maximum (a bush can be worth any number of points, as noise already lets a fruit exceed 4). Payment stays on raw points.

**Equalise the points earned, not the mean bush value.** The target is what a forager can earn, and no single number is that: sessions differ in difficulty (a sparse map is harder to profit from), so the equalisation is an attempt checked in several ways, not an exact normalisation. Proxies to compute and compare, each at query time and from a stated policy: (1) the mean and the median bush value of the map and of a generated world; (2) the mean per-fruit pay `E[max(0, round(N(R, sd)))]` (differs from the bush value below about 0.5 because of the rounding and the clamp at 0); (3) the points a reference policy earns in a session (the simulator's `oracle`, `nearest`, and a learner); (4) the value near the top (a high quantile of the bush values), what a good forager collects; (5) the points a patch-visiting policy earns at the session's travel time. Report them side by side per session and equalise on the one the PI chooses (provisionally (3)).

**The feedback follows the points, per session.** `rewardFeedbackMax` differs per session and stays directly tied to points: popup size and brightness (and the pick sound's pitch) are a function of the fruit's points up to that maximum. Raising it for a richer or sparser session means more levels to tell apart, so **the pitch must keep one distinguishable tone per integer up to the maximum**: with the present mapping (a fixed 7-semitone range over 0 to the maximum) a maximum of 8 would halve the step between neighbouring points to under a semitone. The mapping therefore needs a pitch step per point that does not shrink with the maximum (a `pitchSemitoneRange` that grows with it, or a pitch step per point). Not built yet; the design of the tone ladder is open (equal semitone steps, or the degrees of a scale).

**The pick sound's tone ladder (PI, 2026-11-17, after listening to clips for maxima 5, 8 and 12).** Equal semitone steps per point over **one fixed octave** (`pitchSemitoneRange` 12), from 440 Hz for a fruit worth nothing to 880 Hz at the session's `rewardFeedbackMax`, in every session: the lowest and the highest tone sound the same whatever the maximum, so a point's tone differs between sessions (intended, no carry-over of the point-to-pitch mapping), with one distinguishable step per integer while the maximum is at most 12 (a step of 1 semitone at 12; above that steps are under a semitone and neighbouring points merge). A fruit worth more than the maximum takes the top tone; **no jackpot cue**. Rejected: two octaves (880 to 1760 Hz: too high and shrill to be comfortable); scale ladders (pentatonic, major) with one degree per point, which the PI did not prefer to equal steps; the old 7 semitones from 660 Hz (under one semitone per point from a maximum of 8 on). Not tested: whether adjacent points at 1 semitone (maximum 12) are told apart in the game. `pitchSemitoneRange` and `rewardFeedbackMax` are set in `scripts/design/FOR.py` (`FEEDBACK_FIELDS`; the maximum is the map's peak, 4 today); the fruit-pick synthesis is at 440 Hz (`FeedbackAudio.PickToneHz`). The blip is played by changing the clip's playback speed, so the top tone is also half as long as the bottom one, as the old mapping did at its top.

**First measurement of the anchors (2026-11-17, `docs/SESSION_FACTORS_PLAN.md` M3 step 3).** With the mean per-fruit pay held at 2.2 by the gain, the `nearest` policy earns 703 to 753 points in a 120 s session across the additive, multiplicative, non-separable and a sparse aligned map (within 7 percent), but the `oracle` policy earns 795 to 1645 (a factor of two): equalising a map-level proxy equalises what a naive forager earns and not the headroom above it, which grows with sparsity and complexity. The peak bush value then runs from 4 to about 11, so `rewardFeedbackMax` does too. The anchor (the PI's choice) is still open.

**The anchor is the naive forager's points (PI, 2026-11-17).** The gain keeps equal across sessions the points the `nearest` policy earns in a session (`factors.policy_points("...", "nearest")`; provisionally 700 points in 120 s, the value of the additive reference map at gain 1), not the mean bush value and not what the `oracle` earns: the skilled headroom above it may differ between sessions (it grows with sparsity and complexity: 795 to 1645 `oracle` points for equal `nearest` points), which is part of the sessions' inherent difficulty. The mean per-fruit pay and the other map-level proxies are reported beside it as checks, not targets. The anchor depends on the layout (travel time and the tile modes change the points), so the gain is solved with the final layout in place.

## The anchor is a mid-quality learner; every fruit stays in 0 to 9; the worst sparsity cells go (PI, 2026-11-17)

**Decision.** Three changes to "The anchor is the naive forager's points" above. (1) The gain holds equal across sessions the points a **mid-quality learner** earns, not the `nearest` policy's: the registry `learner` agent (`factors.ANCHOR_AGENT`), 750 points in a 120 s session (`factors.ANCHOR_POINTS`: its points on the reference, FOR_S1 as built, the additive map at gain 1, 754 ± 7 on 40 worlds; `nearest` 723, `oracle` 812 there). Its parameters are the thing to tune over time, toward the human data, so that the anchor becomes the points of a typical participant. (2) **The per-fruit range of every session, the tutorial included, is 0 to 9** (`factors.FRUIT_CAP`): the best bush is worth at most 8 (`factors.MAX_PEAK`), so that with the noise (SD 0.6) a fruit stays at or below 9; `realize` refuses a session whose gain would put the best bush above it. (3) Where the cap cannot be held with the anchor, **the cell is inaccessible** (the PI accepts losing the sparsest region; no baseline mechanism, no compressive transform, no change of fruit count): the Gini range is restricted to what the data show reachable.

**Why.** With the naive anchor the gain had to follow the headroom (the skilled forager's advantage), and a sparse session needed a gain of 3 to 5: the best bush was worth 12 on average and up to 21 (26 percent of the sessions over 9). Held on a policy between naive and perfect the peaks fall (estimated from the stored sessions with the mean of `nearest` and `oracle`: 4.4, 5.9 and 8.0 at Gini 0.2 to 0.4, 0.4 to 0.6 and 0.6 to 0.8, 5 percent over 9), with the easy sessions left as they are (peak about 4.4: five or so integer levels).

**Considered and not taken now.** The `oracle` as the anchor (the best attainable points equal; the naive forager earns far less in the sparse sessions); capping the peak and letting the hard sessions pay less; a saturating equaliser instead of a gain (it compresses the top of the map and changes its descriptors); more fruit per bush in a session (it changes the harvest time and when a bush runs out); a lower anchor for every session (the easy sessions' peak shrinks to about 2.6); a pay rate that differs per session (not transparent). Calibrating on human pilots replaces the agent anchor when data exist.

**Gini 0.3 to 0.7, the additive rung on a corner, a more interactive multiplicative (PI, 2026-11-17).** The sparsity range of the design is 0.3 to 0.7 (0.2 is too undifferentiated to learn from; near 0.7 the most interactive maps may be unreachable, which is accepted). The additive rung is a Gaussian centred exactly on a corner of the plane (`calibrate_map(..., "corner")`: both features then pay monotonically, like a ramp), its two widths solved for the Gini and the interaction left at its smallest (0.03 at Gini 0.3, 0.08 at 0.5, 0.17 at 0.7 when both features pay, shape share 0.3 to 0.7). That is not less interactive than the earlier free-centred additive, which reached 0.05 up to Gini 0.6 only by lying along an edge, almost a function of one feature; the corner version is the cleaner additive and costs interaction at high Gini. The multiplicative rung asks for 90 percent of the interaction an axis-aligned Gaussian of that Gini can reach (was 60). Result (plan, M4 second round): 40 of 40 sessions realised, the learner anchor at 753 ± 18, the classes separated (interaction 0.02 to 0.12, 0.08 to 0.26 and 0.15 to 0.63); the cap of 8 on the best bush is exceeded by 11 of 40, so it is enforced per session.

## Sessions from knob settings live in a new experiment, FORX; each session's world is searched for (2026-11-17)

**Decision.** The sessions made from knob settings (`docs/SESSION_FACTORS_PLAN.md`, M5) are an experiment of their own, code `FORX` ("Foraging task (sessions from knobs)", requires TUT), built from a table of cells (`design/tables/FORX.json`) through a file of realised cells (`design/realized/FORX.json`, written by `cells.py realize`), so that FOR and TUT are not touched and `build_experiment.py` stays fast and deterministic (realising a cell takes minutes of simulation, building does not). Each cell is realised with up to six nuisance draws (an additive map's corner, the seed of the search that places the other maps' bumps), the first that holds the cap on the best bush and the anchor, and a cell none holds is recorded as inaccessible with the reasons. The logged design of a session (`designJson`) carries the knobs asked, the draw, the world seed, the map and its descriptors, the anchor and what the session earned for it, and the version of the recipe (`cells.CALIBRATOR`). The six cells in the table now are examples, not a design; FORX is not built into the project or the catalog until the PI asks (a build lists every experiment of the catalog in its menu).

**Why the world is searched for.** The points of one world are far from the points averaged over worlds: on forty candidate worlds of a cell the learner earned 53 to 1614 points (a standard deviation of a quarter to a half of the anchor), because with tile centres over the whole plane and a high contrast between patches the neighbourhood of the start decides much. The gain equalises the points over worlds, not on the world a participant plays; so the loader chooses, among 40 seeds, the world where the learner earns the points nearest the anchor (within 4 percent for all six example cells; with 8 candidates two cells were 11 to 13 percent off). That makes the learner's points equal on the played world, not a person's.

## The anchor is a rate; FORX sessions are 180 s; the world is chosen on two criteria (PI, 2026-11-17)

**Decision.** (1) The anchor of the gain is the learner's points **per second over a whole session, averaged over many worlds** (`factors.ANCHOR_RATE` 6.25: 750 points in 120 s on the reference, 1125 in 180 s), not points at a fixed length: the learner's points grow about in proportion to the time (1.5 to 1.65 times from 120 to 180 s), so a session of any length has its own anchor, and the length is free to change. The anchor stays the learner's and not the oracle's: the oracle is an upper bound on a whole session (the learner's rate is 0.72 to 0.84 of it) and the learner is probably optimistic relative to people; both are recorded side by side, and the pilots replace them. (2) The FORX sessions are 180 s (the PI: overkill for simple rules, but the time lets participants improve at harvesting efficiency; a session is then 180 s of foraging plus 20 s per ranking, about 4.3 minutes with four rankings); FOR and TUT stay at 120 s until the PI says otherwise. (3) A session's world is chosen among 100 seeds so that the learner's points are near the anchor and the oracle's points near their average over the check worlds, the larger relative gap minimised: the oracle's whole-session points are the steadiest measure of how good a world is (a spread of 9 to 27 percent over worlds against the learner's 18 to 41), and the learner's late-session rate, which the PI proposed, is steadier than its early rate (20 to 60 percent against 37 to 73) but not steadier than its whole-session rate, so the whole-session rate is the anchor.

**Considered.** The learner's late-session rate as the anchor (a more learned state, but no steadier across worlds and it ignores the learning itself); the oracle's late-window rate (not a bound: the oracle uses the best bushes up early); a total at a fixed length (path-dependent and tied to one length). Not done: more worlds in the gain's check (100 for 3 percent); the check uses 40 common worlds, which fixes the gain to about 5 to 10 percent in expectation.


## The additive rung is a corner Gaussian stretched 1:1, 2:1 or 3:1; FOR is 180 s, TUT 120 s (PI, 2026-11-17)

**Decision.** (1) The additive rung is a Gaussian centred exactly on a corner, **round, or stretched 2:1 or 3:1 along shape or along colour** (`value_maps.CORNER_STRETCHES`, `corner_aspect`); the stretch and its axis are nuisances drawn per cell and draw like the corner (`cells.aspect_of`, `independence.design`). Gini fixes the one width left (`calibrate_map(..., "corner", aspect=)`, a one-dimensional root); the interaction and the shape share are what that gives, no longer minimised. (2) **FOR is 180 s** (`design/FOR.py` `SECONDS`), its gain re-solved on the learner's rate anchor (1125 points); **TUT stays 120 s**. (3) The gain's check stays at 40 common worlds (about 5 to 10 percent in expectation).

**Why.** Minimising the interaction pushed every additive map to the share bound (shape 0.75), so "additive" meant colour-dominated, an edge-like map. A fixed set of stretches is simple to state (one Gaussian in a corner, round or stretched), and the cost in interaction is small: at Gini 0.3 / 0.5 / 0.7 the round corner has interaction 0.06 / 0.16 / 0.29, 2:1 gives 0.02 / 0.07 / 0.20 and 3:1 gives 0.005 / 0.02 / 0.10, with the shape share 0.50, about 0.25 or 0.75, about 0.15 or 0.85. The round corner is no longer near-additive at Gini 0.7 (0.29), which is accepted; the matrix of the independence test was not rerun for this change (PI: skip), so the previous results (m4d) describe the old additive maps.

**Not done.** Minimising the interaction (the share ends at the bound); a continuous aspect (a knob with little meaning to explain); 100 check worlds (3 percent).

**FOR and TUT rebuilt on the tools (PI, 2026-11-17).** Both are now realised cells of the additive rung at one baseline (Gini 0.4, travel time 8 s, diversity 0.5, round corner Gaussian): FOR 180 s, gain 1.50, best bush 6.0 (feedback maximum 6), world 9130; TUT 120 s, gain 1.79, best bush 7.2 (feedback maximum 8), world 9191, corner flipped on shape. Before: Gini 0.23, travel time 4.3 s, diversity 0.86, best bush 4. The learner earns 1158 (anchor 1125) and 774 (750) on the 40 check worlds. The old world and pool files were deleted. `FOR.py`'s `VALUE_MAP` and `TILE_FIELDS` remain only as the template for `_fields`.

## Bush generation: a pool of bushes, then a placement; only random placement for now (PI, 2026-11-18)

**Decision.** The bushes' features of a tiles world come in two steps (`tiles.py`). (1) The **pool**: as many points of the (shape, colour) plane as there are bush sites, an even cover (scrambled Halton), so every region of the value map is sampled and the world's distribution of bush values is the map's own. (2) A **placement** deals the pool to the sites of the tiles (`PLACEMENTS`, `SessionConfig.tilePlacement`); a placement is a permutation of the pool and never changes which bushes exist. Only `random` is implemented. The between modes (`none`, `random`, `graded`, `bimodal`), the within modes (`pool`, `scatter`, `gradient`), and their fields (`tileValueMode`, `tileWithinMode`, `tileSpread`, `tileGoodFraction`, `tileSmoothness`, `tileGradient`, `tileGradientAngle`) were deleted; `tile_value_mode`/`tile_within_mode` are gone from the world headers, the fingerprint and the designs. They are to be recreated as placements later (ideas: sorted by value, a mix with one number for the share of the value variance that lies between patches, a smooth spatial field of patch means, a gradient inside a patch). **The within-patch diversity is no longer a knob** (`factors.diversity_settings` and `tiles.spread_for_reward_sd` removed; `realize`, `cells`, `independence` have three knobs: Gini, complexity, travel time); it is measured, and is the map's own under random placement.

**Why.** With patch centres drawn and bushes scattered around them, within-patch diversity and between-patch contrast were two sides of one budget (contrast² + diversity² about the map's variance), and the scatter width solved for a diversity target left patches uneven (TUT 2026-11-17: patch SD 0.89, within SD 0.84). Starting from a fixed pool makes the split a property of the placement. Random placement gives equal expected patch means with the largest diversity.

**Consequences.** Engine hash changed (`tiles.py`): stored simulation results are stale. Every world file is regenerated; the realised cells of FOR and TUT were redone; `design/realized/FORX.json` was deleted (stale settings; FORX realises again when asked). The independence matrix `m4d` and the rate table describe the old layouts.

**The search among worlds is removed (PI, 2026-11-18).** `cells.choose_world`, `WORLD_CANDIDATES`, a cell's `world_candidates`, `cells.py reseed` and `factors.points_on_world` are deleted. A cell's world is its `world_seed` if the table gives one, else `FIRST_WORLD_SEED + 100 * id`; nothing about the world is recorded as chosen. Measured on the pool layout with random placement, the learner's points across candidate worlds vary 9 to 11 percent of the anchor (100 worlds of FOR, 10 of TUT; before the restructure 24 to 56 percent) and the oracle's 7 percent (before 9 to 27), so a single world is close without a search. A placement is specific to its method, and a redraw or a search that one needs belongs to that placement (a TODO with the advanced placements), not to the world. FOR (seed 9182) and TUT (9102) keep the worlds the earlier search found and you played: their tables now state those seeds, so a new realisation reproduces them. The records of the earlier entries ("the world is chosen on two criteria", "each session's world is searched for") are history.

## One database script, a pasted secret (PI, 2026-11-18)

**Decision.** Every operation that needs the database owner's connection string goes through one script, `scripts/database.py` (renamed from `server_admin.py`; `db.py` was the first name, but `db` is the fixture's name in the tests). The string is pasted at a hidden prompt every time and held in that process's memory only: no environment variable, no `~/.config/foraging/db_url`, nothing in argv or the shell history. The script refuses to run unless stdin and stdout are a terminal (so nothing pipes a secret in, and no one but the PI can run it), never prints the string (errors and the log are scrubbed of it and its password), refuses a string for another project than `online.json`'s, reads in a read-only transaction, and for a write names the project and waits for its ref to be typed, then writes in one transaction. Each run leaves `results/db_<operation>_<time>.log` (what was done and the outcome, no secrets), so Claude learns the result from the log and never holds the string. Claude edits and tests the script against a local PostgreSQL (`test_publish_db.py`, no secret) and tells the PI when and how to run it.

**Phase 1 (done).** The core and `publish`, `register-experiment`, `register-release`, `register-worlds`, `runs`, `pull` and the offline `describe`; the lookup of `FORAGING_DB_URL` and `db_url` is deleted. **Phase 2 (done, 2026-11-18):** `download` (`human_data.download` now takes a query function; `database.py` passes one over its read-only connection, wrapping each query in `to_jsonb` so rows look as the CLI gave them) and `backup` (moved from `db_backup.py`, deleted); `human_data.py` keeps the tables, `load` and `list`. A `download` run logs counts only: its progress lines name participants and stay on the terminal. Tested against a real PostgreSQL with one run. **Phases 3 to 5 (done, 2026-11-18):** `migrate` (the files of `supabase/migrations/` not in `supabase_migrations.schema_migrations`, all in one transaction with their records; a failure applies nothing; the record's `statements` hold the file as one text, where the CLI stores split statements; each run prints the pending files and, when there are none, asks for no confirmation), `cleanup --commit NAME` (deletes the runs under a throwaway build name, the participants of those runs with no other run, and the release; a git-hash-like name is refused), `set-secret --name N` and `deploy-functions` with the Supabase access token pasted at a second hidden prompt. They connect to no database. `set-secret` posts to the Management API (`POST /v1/projects/<ref>/secrets`; the token in a header, the value in the body); `FORAGING_POOLER_URL` is built from the database password on the transaction pooler's port 6543, other names ask their value. `deploy-functions` runs the CLI (`functions deploy <the five functions> --no-verify-jwt --use-api`, since the publishable key is not a JWT) as a child whose environment alone holds the token, its output scrubbed. The cost of the child: the token is visible in that process's environment while it runs (the same user only). Tests use a local PostgreSQL, a fake API opener and a fake CLI runner; nothing here was run against Supabase's API or CLI in the session that built it. `rotate_secrets.sh` is to be deleted (it writes the file), rotation being a documented manual step. `server_smoke.py`, `load_test.py` and `server_client.py` stay out: they send only the publishable key.

**Rejected.** A stored file outside git (plaintext at rest, readable by any process of the user, Claude included; the permission rules that would hide it are best-effort); an environment variable (inherited by child processes, in `/proc/<pid>/environ`); a keyring or password manager (a good later option, more setup); the Supabase CLI's stored login (a second credential on disk with account-level power). A restricted database role that can only write the registration tables is still recommended: the script works with it unchanged and fails clearly on anything else.

## Ranking points: a mode, and the mean value of the pair (PI, 2026-11-18)

**Decision.** How a correct pair is paid is a mode, `SessionConfig.rankingPointsMode` (`pair`, the default and the old rule, or `pair_mean_value`), computed by one function, `ranking.rankings_to_points(picked, all, bonus, mode)`, mirrored by `RankingSets.ScorePairs` / `PairWeight` (C#) and recomputed by `validate_run.py` from the picks. A new way of paying is a new mode in those three places. FOR and TUT use `pair_mean_value`: a correct pair pays `rankingBonusPerPair` (4) times the mean of its two bushes' true values, not normalised, so the ranking is worth more (the PI wants that).

**Why.** The sets are evenly spaced ladders (neighbours about 1.28 apart, top rung 5.4 to 6.65, the map's peak, bottom rung 0.25 to 1.4), so every pair is equally easy to tell apart, and the old payout counted a miss among the best bushes the same as one among the poor ones. The PI expects participants to care about telling the best bushes apart and not about small differences among poor ones. On a ladder the mean-value weight makes a miss between the top two bushes worth about 5 times a miss between the bottom two. This is location weighting, which the 2026-11-14 rejection of "top-weighted or gap-weighted payouts" did not consider (it argued that gap weights do nothing on a ladder).

**Effect on the pilot.** The PI's FOR run (29 of 30 pairs right, 116 points under `pair`) would pay 342.2 of a possible 351.7; the TUT run's three sets would be worth 265.2 (practice pays 0). Against 1378 foraging points the ranking part goes from 8 to 20 percent of the total. Per second of ranking (18.5 s for the three sets) that is 18.5 points against 7.7 for foraging, so ranking now pays more per second than harvesting; the bonus per pair is the lever if that is too much.

**Costs and open points.** The stored columns keep their meaning (`correct_pairs` and `total_pairs` are counts; `points` is the paid amount, now not always a multiple of the bonus); the unweighted accuracy stays computable from the raw picks. A resumed practice session shows the unweighted pairs times the bonus as its ranking figure on the end screen (the server stores only the pair count; paid points are exact). The instruction and tutorial text ("You earn points for ranking bushes correctly") stays as it is (PI, 2026-11-18): participants are not told how the ranking is scored, so the weighting shapes their payout but is not part of the instructions. Sessions already run (builds before this change) were paid by `pair`; the validator reads each log's own mode.

## The patch-leaving shape check in the session pipeline (PI, 2026-11-18)

**Decision.** Every realised session is checked for whether harvesting more or less per patch pays, on the same worlds as the anchor check (`factors.check` calls `tile_calibration.leaving_summary`; `cells.py show` prints it; `independence.py` counts it). The policies are the oracle's top-1 to top-n (n the tile's bushes) and thr-10 to thr-90. For each family the check finds the best by mean points and the paired loss of every other policy against it (a share of the best's mean, with its standard error over the worlds); the shape is OK when the best is not an end of the family and both ends (top-1 and top-n; thr-90 and thr-10) lose at least 5 percent of the best by 2 standard errors. It also lists the policies within 3 percent of the best (the plateau). It is a warning in the realised record, not a gate: a session whose shape fails is still realised.

**Why this and not the old verdict alone.** The old verdict compared the best partial policy with exhaust and asked for 2 to 5 bushes per visit; it did not say whether harvesting too little loses too, and the PI wanted both ends of the spectrum clearly worse (too much walking at top-1, too long in poor bushes at top-n) with the best in between. The best policy is the best of the heuristics, a lower bound on the optimum: **the beam planner is dropped** (it could fall below the simple policies in uneven worlds, so it was no reference). thr-q is kept beside top-k: top-k forces the same number of bushes in every tile, thr-q lets rich tiles be stayed in and poor ones left, so its best is usually higher; the check applies to both and the pipeline reports both.

**Measured (20 seeds).** FOR_S1: best top-5 (top-1 loses 42%, top-9 13%), best thr-60 (thr-90 loses 33%, thr-10 11%). TUT_S1: best top-4 (35%, 17%), best thr-70 (24%, 17%). Both OK. Thresholds (5 percent, 2 standard errors, 3 percent plateau) are working values from these two sessions: a placement method that changes the shape may want others. Not in the realised files of FOR and TUT until they are realised again (the cells are not re-realised for this).

**Second mode: the planner on the realised world (PI, 2026-11-18, the same day).** The beam planner is back, as `tile_calibration.planner_check` and only on one world, the cell's own (`cells.realize_cell` records it as `planner`; `tile_calibration.py <session> --planner`): how many bushes it takes per tile visit, with the histogram of visit sizes; a mean within 1 bush of 1 or of the tile's bushes (so below 2 or above 8 of 9) is a warning (`--edge`). **Measured:** FOR_S1 7.0 to 7.2 bushes per visit (78 to 80% of a visited tile), TUT_S1 6.0 to 6.4; neither is flagged. **Caution it carries:** the planner is not an optimum. At the old beam width of 100 it scored 4 to 7 percent below the best simple policy on four of five FOR worlds and on TUT; the check says so (`weak`, with the best simple policy's name and points) and the route should then not be read. The default beam is now 300 (about 20 s a world, within 3 percent on FOR); 1000 (68 s) gained 0.5 percent more and the same 7.2 per visit, so the width is not the cause of its taste for large visits. On TUT even 300 stays 5 percent below top-4 (947 against 993). **Reading it with the families:** the policy families put the best at 4 to 5 bushes per visit (top-1 and top-9 clearly worse) and the optimum is flat between about 4 and 7, so the planner's 7 sits on the plateau's upper side, at the exhaust end of what the families call equally good. Neither check is a gate; the planner's count is the noisier of the two (it moved from 7.0 to 7.2 with the beam and the world).

**The planner on the cell's own world is the default check (PI, 2026-11-18).** The PI judged the planner good enough as an approximate upper bound, so the default patch-leaving check of a realised cell is `tile_calibration.planner_check` on its single world: the planner's bushes per tile visit (a warning within one bush of 1 or of the tile's bushes) and the points of every top-k and thr-q policy as a share of the planner's (`shares`); an end of a family (top-1, top-n, thr-90, thr-10) that reaches 95 percent of the planner's points is a warning, since that extreme is then not clearly worse in this world. A single world is deterministic, so there is no standard error: the numbers are exact for that world and say nothing about other worlds. The 40-world families check stays available (`factors.check(leaving=True)`, `tile_calibration.py`) and is off by default, so a realised record holds one verdict. **Where the planner is not an upper bound** (a simple policy beats it by more than 3 percent: TUT_S1, where top-4 reaches 105 percent of it at beam 300) the record says CAUTION; the shares are then against a floor that a simple policy exceeds. **Cost:** about 21 s (FOR_S1) to 34 s (TUT_S1) a cell at beam 300 on this machine, the planner being nearly all of it (the 19 simple policies and the world take a few seconds).


## The `balanced` placement: equal patch totals (PI, 2026-11-18)

**Decision.** `tiles.PLACEMENTS` has a second entry, `balanced`: the pool's bushes in bands of one per tile, best first, each to the tile with the least total so far (the greedy rule of balanced number partitioning), plus `SessionConfig.tileSumTol` (points after the gain, 0 = off) as a redraw check. Patch value is the sum of the 9 bushes; the target for the foreseeable future is near-zero contrast between patches and similar within-patch variance, patch contrasts and levels of variance being left to later studies.
**Why this one.** The pool is fixed, so the within-patch variance and the variance of the patch means share a budget (within plus between equals the pool's variance): equal patch totals means every patch gets about the pool's whole spread, and no second target is needed. The greedy deal is O(n log n) and has no tuning.
**Rejected for now.** Rejection sampling of random placements (fails exponentially in the number of tiles); Karmarkar-Karp / CKK (equalises sums only, no better than the greedy deal at this size); swap-based local search and anticlustering (k-plus), the answer if the greedy deal ever misses `tileSumTol`; CP-SAT, an offline checker of the achievable frontier; template matching; a per-tile Halton pool (breaks "a placement never changes which bushes exist").
**Check (40 worlds each).** FOR_S1 and TUT_S1: largest tile-total deviation 0.22 and 0.18 points (at most 1% of the mean tile total, random: 45 to 56% median); contrast 0.005. Top-bush value per patch is not equalised (left for later). **Adopted by FOR and TUT (PI, 2026-11-18)** as the default for the foreseeable future: `tilePlacement` balanced and `tileSumTol` 1.0 in `TILE_FIELDS`, `factors.PLACEMENT` for realised cells; both cells were re-realised (gain, anchor and planner checks changed a little: FOR 1.663 to 1.65, TUT 1.38 to 1.48; the planner warns that a simple policy beats its beam search on both worlds).

## A ranking after every patch transition (PI, 2026-11-18)

**Decision.** FOR and TUT ask for a ranking at every qualifying patch leaving: `rankingEvery` 1, no `rankingLeavings` schedule (it was 1, 2, 4, 8), `rankingCooldown` 0, `rankingPoolSets` 30 (the pool wraps, so a participant who makes many transitions would otherwise see sets again). **Why:** the density of ranking data is the same however long a participant stays in a patch, and a patch transition has a constant added cost of one ranking, which keeps travel time a single quantity. **The harvest rule is per interval:** a leaving counts only after at least `rankingMinBushes` (1) different bushes have been harvested since the last ranking ended (`RankingBreak._bushesSinceBreak`; before: the bushes ever harvested in the session, which is always satisfied after the first). A crossing that fails it is ignored, not deferred, as before. **Resume:** the bushes harvested since the last ranking are not restored (the server returns fruits per bush for the whole session; a field for it, with a migration, was rejected as not worth a deploy): after a resume the next ranking waits for one more bush, a rare case the validator reports as a warning. **Length:** the number of rankings is no longer fixed, so the menu's length and progress used `SessionConfig.rankingEstimate` (8), removed 2026-11-19 (see the addendum at the end); a session now takes about 20 s per transition longer and the ranking points grow with the count (not re-balanced: the gain equalises foraging points). **Not changed:** `rankingLastSeconds` (no ranking in the last 10 s), the validator's cooldown check (it passes at 0). **Tutorial:** its Scoring hint moved from the third patch leaving to `@time_left 60` (a new trigger: the first moment 60 foraging seconds are left, never during a ranking) because a leaving is now a ranking; the session clock pulses yellow (`SessionTimerUI.SetPulse`, unscaled time) while it is up. `validate_run.py` checks `rankingMinBushes` between every pair of breaks (name "bushes between breaks").

## Pilot experiments: three sessions of one knob (PI, 2026-11-18)

**Decision.** Short pilot experiments calibrate what participants can tell apart along one knob: PCX "Pilot: Complexity" (the ladder class at one Gini and travel time), PSP "Pilot: Sparsity" (the Gini) and PSC "Pilot: Spacing" (the travel time between patches: the participants are not told what varies, so the name does not say it; first called PEF, "Efficiency", renamed 2026-11-19 because it named an outcome and clashed with the agents' efficiency). Each is three sessions of the foraging task, low, medium and high of the knob, **in that fixed order** (a first-order confound with practice, accepted for a short pilot), after TUT, 180 s with rankings as in FOR, corner and stretch of the map held fixed within a pilot, a world seed per session. Built like FORX (`design/tabled.py`) from `design/tables/<code>.json` (drafts). **Tool:** `scripts/pilot_report.py` draws the maps and reports the metrics (Gini, interaction, log interaction, nonlinearity, shape share, share above half peak, peak, gain; travel time, bush Gini, mean bush value, diversity, contrast, patch total deviation; the agents' points on the cell's own world, one world, no 40 world check) and checks **span and hold**: the knob must rise from the first to the last session by a least span, the rest stay within a tolerance (`PILOTS`). `preview` needs no simulation: the gain that holds the mean bush value at 2.2 (the independence runs held the anchor within about 12 percent of that over every class and Gini) stands in for the anchor gain, which `cells.py realize` solves.

**The cap on the best bush is 9 (PI, 2026-11-18).** `factors.MAX_PEAK` was 8 so that, with the per-fruit noise (SD 0.6), a fruit of the best bush stayed within the per-fruit range 0 to 9. The aim was only to avoid double-digit fruit pays, so the bush cap is 9 (the pilot designs found a stretched additive corner map at Gini 0.55 peaking at 8.1). A fruit of the best bushes can then pay 10 or more: the world's `share_fruit_over_cap` and `max_fruit` are measured and shown in `pilot_report.py`; no reward is capped inside a session.

## Patch-foraging benchmarks replace the beam planner as the upper bound (PI, 2026-11-18)

**Decision.** The beam planner (`PlannerAgent`, 300 wide) scored 25 to 35 percent below the best simple policy on the PCX worlds at 5 s travel (and 3 percent or more on FOR and TUT), so it is no approximate upper bound; its warnings are no longer reported (`pilot_report.py` lists agents' points instead; `tile_calibration.planner_check` and the planner records of earlier realised cells stay). Its score, reward so far plus a fractional-knapsack bound that ignores the travel between patches, probably keeps greedy-looking fragments (not tested). **`scripts/patch_foraging.py`** has four agents with global knowledge of every bush's value and tile and **average costs** of walking, turning and key presses (`average_costs`: the step in a patch from the pairs of a tile's bushes, `costs.approach`; the step between patches from neighbouring tiles; the harvest of a whole bush): `dp_finite` (optimal stopping by backward induction on the session clock; a fresh patch is a tile of the world with equal chances), `dp_average` (relative value iteration, the optimal long-run rate `rho`) , `mvt` (the marginal value theorem: leave when the next bush's rate falls below `rho`) and `mvt_running` (the rule at the rate the agent has experienced, with a prior of 30 s at the rate of an average bush; average-reward accounts of patch leaving, Constantino and Daw 2015). With bushes sorted and the same cost for a bush in a patch, `mvt` at the optimal rate takes what `dp_average` takes (identical totals in the tests and the pilots). **The step between patches is calibrated from one rollout** of the agent itself (`make_agent`, `rounds`): the analytic nearest-neighbour step (5.2 s) is too short, because the next patch depends on which are left and the first bush of a patch is the best, not the nearest (6.2 to 6.9 s measured); with it the model's predicted rate is within 2 to 4 percent of what the agent earns, without it 17 to 20 percent over and the agents leave too early (about 1.95 bushes per patch, 3 to 4 percent below the best threshold policy). **Result (PCX, 20 worlds a cell):** the four agents are within about 1 percent of the best simple threshold policy (thr-70) and take 2.4 to 2.9 bushes of 9 per patch; the finite horizon gains under 1 percent over the stationary rate. **Rejected for now:** a mixed-integer or orienteering solver (no heading-dependent turning, a new dependency), the per-tile Held-Karp menu with a Lagrangian bound (more code than the question needs), vision and memory for these agents (a later step).

**The five-agent table (PI, 2026-11-18).** `scripts/agent_benchmark.py` runs nearest, the delta-rule learner, the best top-k and the best thr-q of each world (chosen with hindsight: an empirical ceiling of the family) and `mvt` (no tuning) on 20 worlds of each realised session and writes points and bushes per patch as a Markdown table (`docs/pilots/agents.md`) and a CSV. `mvt` is a strong, principled reference and not a proven upper bound: it was 0.4 to 1.7 percent below the hindsight-tuned policies (PCX 1346, 1470, 1681 against 1357, 1479, 1688; FOR 1259 against 1281; TUT 904 against 918), and takes 2.4 to 3.2 bushes per patch where the tuned ones take 2.7 to 3.7. The nearest forager and the learner take 5.7 to 8.8 bushes per patch (they harvest nearly whole patches) and earn 18 to 35 percent less.

## The menu's time counts foraging time only (PI, 2026-11-19)

**Decision.** The length the menu quotes, its progress bar and its "time left" are measured against the sessions' foraging time (`sessionDuration`) alone; ranking time is no longer added. `ExperimentConfig.SessionSecondsAtMost`, `RankingSecondsAtMost` and the `rankings` argument of `Progress` / `SecondsLeft` are gone, and so is `SessionConfig.rankingEstimate` (nothing else read it). **Why:** with a ranking at every patch leaving, the count depends on how often the participant leaves and on how fast they rank (a PCX run at 3 s travel had 8 to 12 rankings of 5.8 to 8.5 s each, the mvt benchmark would make 15 to 17), too variable to estimate; the quote undershoots the true time a little, which is acceptable for an estimate. **Rejected:** raising the estimate from 8 to 12 (still a guess that moves with travel time). This supersedes the 2026-11-16 addendum above ("foraging time plus 20 s per ranking").

## Pilot Spacing (PSC): fixed gain, fixed world size (PI, 2026-11-19)

**Decision.** The travel-time pilot is PSC, "Pilot: Spacing" (first called PEF, "Efficiency": that named an outcome, clashed with the agents' efficiency, and the title must not say what varies). Three sessions at 3, 6 and 9 s on one additive map (Gini 0.55, aspect 2.0, the corner where shape pays more when higher and colour when lower: unlike PCX S1 and TUT, so no learned rule transfers), **the gain fixed at the 3 s cell's** (`gain_of` in the table; 1.43), so the points fall with travel: learner 1152, 919, 717 and mvt 1380, 1045, 939 on the cell worlds, 2.0, 2.55 and 3.0 bushes per patch. **Rejected:** re-solving the gain at each travel time to hold the anchor (it would hide the cost of travel and rescale the ranking rewards). **World size stays constant** (`worldHalfExtent` 350): the longer tile radius leaves 76, 34 and 18 tiles (684, 306, 162 bushes). **The check (2026-11-19):** mvt on the PSC worlds (the cell's world and seven more each) never revisits a tile and never idles; at 9 s it uses 8.8 of 17 tiles and half of the best 10 percent of bushes, the mean value of the bushes it takes falls from 4.03 (3 s) to 3.43 (9 s), and within a route it falls only about 3 percent. With the half-extent raised to 625 at the 9 s radius (79 tiles, 710 bushes, same tile size and mesh resolution) mvt behaved the same (9.0 patches, 26.8 bushes, value 3.49, 929 points against 924), so a larger world adds bushes it never reaches. **Not measured:** whether a less selective forager (the learner takes 6 to 8 bushes per patch) runs low on fresh patches at 9 s in the small world, and the realised walk between patches late in a route; a larger world would also coarsen the terrain mesh (cells 2.8 units instead of 1.6) and need fog, mountain-band and start-region checks. Revisit if pilot data show participants exhausting the world at 9 s.


**Superseded (2026-11-23)** for the map, the gain and the durations by "Pilot Spacing (PSC): a fresh round bump per session, longer sessions, per-session gains"; the world-size reasoning above still stands.

## The gain is clamped at the peak cap (PI, 2026-11-19)

**Decision.** `factors.realize` solves the gain for the anchor (the learner's 1125 points); when that puts the best bush over `MAX_PEAK` (9) it now takes the gain that puts it exactly at 9 and keeps the cell if the learner's points are still within the tolerance (5 percent) of the anchor; it refuses the cell only when they are not. **Why:** at the baseline travel time of 5 s the Gini 0.6 sparsity map needed gain 2.28 (peak 9.1) and was refused, though a gain of 2.25 (peak 9.0) costs about 1 percent of the anchor. The maps (Gini 0.4, 0.5, 0.6, round Gaussians at their own centres) are unchanged; only their scale moves with the travel time, because the gain is solved for the anchor and a longer walk earns fewer fruits per second. **Rejected:** raising the cap to 9.1 (the cap is there to avoid double-digit rewards), moving the Gini to 0.58 (spoils the 0.2 span). The baseline travel time of the pilots is 5 s, as in TUT (PSC varies it: 3, 6, 9 s at a fixed gain); FOR, no longer in the menu, stays at 8 s.


## WebGL frame pacing: the browser's own refresh rate, not a 120 fps timer (PI, 2026-11-19)

**Decision.** In a browser build `GameManager` sets `Application.targetFrameRate` to -1 (frames follow `requestAnimationFrame`, the display's refresh rate) instead of `SessionConfig.targetFrameRate` (120, still used by the Editor and standalone builds). The session row's `display` JSON gains `refreshHz` (`Screen.currentResolution.refreshRateRatio`, at its end; it may be 0 in a browser that does not report it).

**Why.** Measured with `scripts/perf_browser.mjs` on a development build in headless Chromium on the RTX 4060 Ti at 1920x1080 (3 runs of 60 s per variant, `results/perf/baseline1`, the fixed autopilot route): with the 120 fps target the mean frame was 10.7 ms (p95 19, p99 21, uneven), with -1 it was 4.1 ms (p99 8). Unity's WebGL player paces any target other than -1 with a timer (`setTimeout`), so frames were about 11 ms long and uneven although the work took 4 ms. Real browser runs of 2026-11-13 showed the same 11-12 ms means. The aim is to remove the unpredictable stutter reported in play.

**Consequences, accepted.** (1) The trajectory has one row per rendered frame, so a participant's rows per second are their display's refresh rate (60, 144 or 240 Hz): about 38, 90 or 150 KB for a 180 s session, no storage concern (about 3.5 B/frame). (2) Participants are no longer sampled at the same rate: the crosshair's aim rule and the fruit timer run once per frame, so their granularity differs (16.7 ms at 60 Hz, 4 ms at 240 Hz). Game logic uses `deltaTime`, so behaviour should be equivalent, but any per-frame analysis needs `display.refreshHz` (or the measured `frame_stats.meanMs`) as a covariate; `replay.steps` and `visibility.py` resample to a stated `dt` and are unaffected. (3) The 2026-10 decision "Frame rate capped at 120" rejected following the monitor for exactly this reason (comparability across participants); it is reversed for browsers on purpose.

**Not yet verified.** `replay.verify` / `validate_run.py` on sessions logged at the new pacing (60 Hz and 144 Hz or more), in particular the fruit-timer ties (browsers give whole-millisecond frame times). Do this before trusting the first data.

**Rejected / open:** a cap implemented by skipping frames at 120 (it would restore the old uniformity, at the cost of code that fights the browser's pacing); not tested.

## The browser's Web quality level uses the PC render pipeline asset (PI, 2026-11-19)

**Decision.** `ProjectSettings/QualitySettings.asset`: the `Web` level (the WebGL default) points at `Assets/Settings/PC_RPAsset.asset`, so the browser renders with the Editor's settings. Against the old Web asset that means shadow distance 150 to 300, shadow cascades 2 to 4 and the opaque texture on, for every participant.
**Why kept.** The frame-pacing measurements (see the entry above) were taken with it; the PI kept it after the review (RT-6). **Caveat.** Measured only on an RTX 4060 Ti, vsync off; slower GPUs may pay for the longer shadow range. If participants report stutter, `shadowDistance=150&shadowCascades=2` is the variant to try first (`perf_browser.mjs --variant`). `Web_RPAsset` stays unused.

## The menu's time quote is set by hand (PI, 2026-11-19)

The quote is `ExperimentConfig.estimatedMinutes` when it is above 0 (the Inspector or `set_serialized_field`; a rebuild with `build_experiment.py` leaves it alone), else the foraging seconds of the sessions. Set for now: TUT 4 min, the three pilots 12 min each. Reason: the foraging-only sum undershoots by 26 to 57 percent per session once ranking breaks are counted (8 to 12 breaks of 6 to 8.5 s in a 180 s session at 3 s travel), more than "a little". Replace the numbers by the measured medians once pilot data exist.

## Removed (adversarial review, 2026-11-19)

`scripts/travel_scan.py` (a travel-time sweep nothing referenced; PSC and `agent_benchmark` cover it). `cells.realize_cell` no longer runs the retired beam planner (25 to 35 s per cell; the `planner` key of old realised records stays, `cells.py show` no longer prints it).

## The introduction page and its menu button are gone (PI, 2026-11-19)

`IntroScreen` and `StreamingAssets/introduction.txt` (a placeholder sentence under a few headings: pay, timing, sound) said nothing a participant needs; the page after the login and the "Introduction" button of the menu were removed, the consent button stays (centred). The pay is explained on Prolific's page; if text is needed before the menu again, put it in the consent form or an experiment's first instruction screen rather than reviving a page of its own. This supersedes the introduction part of "The menu row is one line; the introduction explains the pay" (2026-11-10).

## The mouse is captured by the menu click; Escape is taught once, in the tutorial (PI, 2026-11-19)

**Decision.** In a browser the click on Start / Continue captures the mouse (`Bootstrap.Begin`) and the "Ready ... [Click] to begin" screen is gone: the loading screen is followed by the game. The explanation of Escape moved from that screen to one tutorial popup, `@time_left 30` "Pausing" in `design/TUT.py`, whose prompt "Press [Escape] to pause" asks for the key: it ends when the participant has paused and clicked back in (browser: the capture was released, then held again; elsewhere: the key itself, and `QuitHandler` leaves Escape alone while the hint is up). Every ask for a click is written `[Click]`, the key-chip style (the pause screen).
**Trigger.** `@time_left 30` (the PI tried 120, which fires at the first frame over the Controls screen, then 60, which is Scoring's moment; 30 keeps the two apart). **Risks accepted.** A participant who forgets Escape still meets "Paused: [Click] to continue", which explains itself; a browser that refuses the capture request made at the menu click (it needs a user gesture; Unity defers the request to the next input event) shows that pause screen during loading and a click fixes it. **Not verified:** all of this in a browser (only the Editor compile has been checked); the hint's browser path (release, then click back) needs a development WebGL build.

## The tutorial replay was built and removed (PI, 2026-11-19)

**Tried.** A finished practice experiment (TUT) showed "Replay" on the menu and played again with no run (`DataPipeline.Replay`: no `run-start`, no upload, no local copy), Enter at the end and Escape on the pause screen returned to the menu.
**Removed the same day.** Leaving a replay left state behind: a second and third replay and starting another experiment all failed (the first failure was a new pipeline created by the scene being left, "No experiment was started"; the others were not traced). A replay needs its own mode in the pipeline, the menu, the pause screen and the Boot flow, each fix costs a browser build to check, and the benefit is small (the tutorial is practice nobody analyses; a participant can reload the page to try it again). **Rejected for now:** a replay that records nothing (this), a replay recorded as new runs (a server change). **If it returns,** make it a fresh Boot scene load with every static reset (`DataPipeline`, `GameManager`, `ResumeInfo`, `ParticipantSession.PendingRun`) rather than a flag.
**What stayed.** The menu row of a finished practice experiment reads "Done" (disabled; there is no code to view), and `DataPipeline.IsOnline`, `IsReady` and `Submit` leave a missing pipeline alone (a scene being left cannot recreate it).

## `database.py` no longer asks for the project ref to be typed (PI, 2026-11-19)

A write used to stop and wait for the project ref to be typed. It now prints (and logs) the project it writes to and goes on. The safety that remains: the database password is pasted at a hidden prompt every run and a connection string for another project than online.json's is refused, and a write still prints what it will do first (`--dry-run` stops there). Tests of the typed confirmation were replaced by one of the log line; the stale FOR fixtures of `test_publish*.py` now use PCX.

## The pause screen is an instruction screen; the menu click asks for the capture itself (PI, 2026-11-19)

The browser's "Paused: [Click] to continue" is now an `InstructionsScreen` (the popups' panel, fonts and sizes: the title "Paused", the prompt "[Click] to continue", the part label above it in a session); "The timer is stopped" is gone. The game used to open on that screen after Start: Unity's `Cursor.lockState` request waits for the next input event, and the menu click had already passed. `PointerLockGuard.Request()` (called in the Start/Continue click's frame) now also asks the page directly (`PointerLock.jslib`: `canvas.requestPointerLock()`, valid while the click is a few seconds old), so the loading screen is followed by the game. Not verified in a browser. The ranking-end hint says the hidden points are added "at the end of the session".

## A practice experiment shows no completion code (PI, 2026-11-19)

The completion screen of an experiment that does not count toward the total (TUT) has no code box, no Copy button and no "Return to Prolific" (`CompletionScreen.Show(..., showCode, ...)`; the server's code for TUT was a placeholder). Leaving the since-removed replay mid-session threw "No experiment was started": the scene being left still held a logger, whose last flush asked `DataPipeline.IsReady` / `Submit`, which created a new pipeline after `ReturnToMenu` had destroyed it, and that one found no run. `IsOnline`, `IsReady` and `Submit` now leave a missing pipeline alone (a batch for a closed pipeline is dropped, which is what a replay wants). Not verified in a browser.


## Pilot Spacing (PSC): a fresh round bump per session, longer sessions, per-session gains (PI, 2026-11-23)

**Decision.** PSC keeps its manipulation (travel 3, 6 and 9 s, so 79, 33 and 18 tiles at the same world size) and changes three things around it. (1) **A different round bump in each session**: Gini 0.5, the statistics of PSP S2 (interaction 0.13 to 0.15, nonlinearity 0.38 to 0.41), centred at (0.712, 0.712), (0.21, 0.578) and (0.578, 0.21), a triangle of radius 0.3 around the middle rotated 60 degrees from PSP's, so each session needs fresh learning (about 0.26 from the nearest PSP centre, about 0.5 from each other). (2) **Longer sessions for the longer travel**: 180, 200 and 220 s (`duration` of a cell in the table; `cells.py` realises each cell at its own length). (3) **Per-session gains** that equalise the learner: 1.31 (calibrated for the anchor), 1.42 and 1.51 (explicit `gain` in the table, no `gain_of`), peak bush 5.2, 5.7 and 6.0. The worlds (seeds 9610, 9714, 9805) were picked from 20 candidates per session by the optimal bushes per patch (a small search, about 2 s a world), so that the progression is even.

**Why.** The first pre-pilot (four people, 2026-11-20 to 23; the database was cleared first) showed: (a) the one additive map used in all three sessions was learned within the first ranking (pairs correct 0.9 to 1.0 from the first set; the best one-feature rule scores 0.78 to 0.86 on the same sets), so the ranking could not show a learning curve, and the same map in a fixed order let learning transfer between sessions; (b) bushes harvested fell with travel (the simulated learner 45, 41, 38; one participant 64, 59, 47), which makes less learning a confound of the spacing; (c) the points fell 30 percent. The optimal rule hardly depends on the time left in an abundant world (dp_finite and dp_average took 2.0, 2.45, 3.0 and 2.0, 2.55, 3.0 bushes per patch; the policy differs only in the last 20 to 30 s), so lengthening the sessions does not change what the informed agent does; for a learner the exploration incentive depends on the decisions left, which the longer sessions keep about equal (the learner makes 47 bushes in every session). On 20 unselected worlds at each session's own length: learner 1133, 1131, 1134 points and 46.6, 47.8, 47.7 bushes; mvt 1423, 1382, 1346 points at 2.56, 2.90, 3.30 bushes per patch.

**Rejected or open.** *Centres:* near the middle (radius 0.12 to 0.2) give the nonlinearity of PSP S2 (0.6 to 0.8) but sit on PSP's centres (0.12 to 0.17 away; a bump is 0.23 wide, so a participant who did PSP first transfers); far centres (the first trial, radius about 0.4) gave nonlinearity 0.35. Radius 0.3 was chosen after looking at the maps; **nonlinearity 0.4, not 0.7, is the cost** (a bump cut off by the edge of the square is a ramp). On random pairs a single feature ranks 0.67 to 0.77 for such bumps (0.52 for a bump in the exact middle). *Lower Gini* (0.4) makes the optimal stay about 50 percent more sensitive to travel but leaves PSP S2's statistics. *Handling time that differs by session* (0.5 times in S3, 1.5 times in S1: span 2.4 bushes per patch) is a second manipulation and was not tried. *Per-session gain by the benchmark's points* (not the learner's) was an option; the benchmark's points still fall 5 percent. *Shorter travel in S1* (below 3 s) would need about 170 tiles and is heavy for the browser.

**Agent costs.** People take 0.8 to 1.1 s from one bush of a patch to the next (median of two participants), the engine's agents 1.7 s; between patches people take 4.8 to 11.0 s against the model's 5.3, 7.8 and 10.9 s (matches). `patch_foraging.HUMAN_C_IN` (1.0 s) and the `--human-steps` flag of `agent_benchmark.py` and `pilot_report.py` let the benchmark believe the faster step (2.89, 3.08, 3.62 bushes per patch instead of 2.56, 2.90, 3.30); its points are still charged at the engine's costs. **Rejected:** recalibrating `costs.py` (the turn and key-press constants, which its docstring calls provisional): it moves the engine hash of every stored result and the learner's points, so the gain anchors of PCX, PSP and PSC would all be re-realised. Do it as one batched change when the agents are next recalibrated from participants' logs.

**Consequences.** `pilot_report.py` flags the mean bush value (1.75, 1.87, 1.98, spread 0.127 against 0.1): it rises with the gain by design. The first pre-pilot's PSC data (the earlier design) is not comparable and stays in the local `humans.sqlite` only. The ranking measure cannot tell learning of the 2D function from a one-feature rule on the corner maps (one participant ranked 0.91 to 0.96 in PSC while the harvested bushes were barely better than random within a patch); a pool that defeats one-feature rules, or a baseline ranking before any harvest, is open (`docs/REVIEW_POLICY.md` has no entry yet). The `PSC_layout.png` figure shows the earlier worlds.

**Superseded:** the entry "Pilot Spacing (PSC): fixed gain, fixed world size" (2026-11-19) for the map, the gain and the durations; its world-size reasoning still stands.


<!-- Ready to append to docs/DECISIONS.md. Moved from docs/SCIENCE.md on 2026-11-19; the text is the original, lightly edited to stand alone. -->

## Historical: the Interlude, the between-session forced choice (old S1-S7 ladder) (moved from SCIENCE.md, 2026-11-19)

**Superseded by:** the cleanup of 2026-11-14 (everything is FOR, no Interlude: DECISIONS, "Cleanup: everything is FOR") and, as the readout of learning, by the ranking breaks inside a foraging session (DECISIONS, "The ranking Interlude replaces the forced-choice pair", "Ranking breaks inside the session"). The text below is the Interlude as it stood on 2026-11-14; its code (`interlude.py`, `InterludeManager`, the Interlude assets) is gone (git tag `pre-cleanup`).



> **Ranking format, in development (2026-11-12).** The forced-choice pair below is to be replaced by a ranking: sets of 4 to 6 bushes in view at once, harvested from best to worst without walking, about 3 sets, on a flat stage with one moisture (only shape and colour can vary or pay). A pair is the k = 2 case. So far only the Python side exists (`scripts/ranking.py`, the simulator's `evaluate_ranking` (removed with the Interlude, 2026-11-14), and a pairs-against-rankings comparison in `scripts/ranking_design.py`: 3 sets of 6 recovered a learned value function better than 20 pairs at matched harvests); the game, the data tables and the experiments' set designs are not built. The rationale, geometry and scores are in `docs/DECISIONS.md` ("The ranking Interlude replaces the forced-choice pair"); this section still describes what the shipped Interludes do.

> **Generator changes, 2026-11-09 (Phase 0 of building the planned experiments).** The Designed mode (contrast, graded and extrapolation trials) and everything
> built for it were removed from `scripts/interlude.py`: the stimulus types, the moisture placement relations (*same*, *one level apart*, *two or more levels apart*,
> and the 500 000-placement search for them) and the elevation floor `interludeMinElevationDifference` (the field still exists in `SessionConfig` and is ignored). The default mode is
> Hybrid, over the features the session declares visible (`world.session_features`, removed 2026-11-17); a moisture that pays nothing is not a feature of the gap unless the asset declares it. An experiment that needs
> a designed kind adds it to `TRIAL_KINDS` (none yet). The shipped Interlude files were unchanged by this (they are all Hybrid or Random). The bullets below that describe Designed mode,
> the stimulus types, the moisture relations or the elevation floor describe the removed generator and are kept as the record of what past data saw.

A short block after every session that reads out what the participant learned, separated from how well they
explored and planned. Flow: P → Interlude (practice) → S1 → Interlude 1 → … → S7 → Interlude 7 → final screen (16 entries in all, 7 sessions analyzed). The practice session's reward is a random value per bush that no
feature predicts, so its Interlude has no correct side (every trial's `correct` is "either"; no bonus is awarded).

- **It looks like the session.** An Interlude runs in the probed session's own world: the same terrain (plateaus,
  ground colour, mountains), sun and fog, loaded from that session's world file. Only two bushes are present at a
  time, so there are only two choices; the participant is teleported to a different part of the valley for each trial.
- **Trial:** the two bushes are on opposite sides of the starting heading, equal in the terms the harvest rules use
  (see Geometry): the same distance from the spawn point to each canopy's edge, and the same bearing of each canopy's
  inner edge from the heading. The participant turns toward the bush they think pays more, walks to it and harvests it: same
  fruit-pop animation as the main task but a faster per-fruit speed (0.05 s, versus 0.2 s in sessions), whole bush
  (10 fruits, `interludeHarvestFruits`), so the harvest takes about 0.5 s on top of a walk of about 2 s. **Commitment:** the bush whose harvest the participant starts is the choice from that
  moment, and the other bush shrinks away (`interludeSwitchPolicy`, default Hide; Exhaust gives it the spent look, Lock leaves it untouched but unharvestable,
  Allow keeps the old behavior where the bush whose last fruit is taken first is the choice), so there is no switching. The participant still holds Space until the
  chosen bush is finished and the trial ends then; releasing mid-bush just pauses on that bush. No instruction sentence announces the rule.
  Controls are the main task's. No outcome is shown: no +X popups and no score (the score slot shows trial progress).
  The exhaustion chime still plays. Each fruit makes a different, neutral pick sound (a very short, soft, low falling
  "bloop") instead of the main task's pick blip, whose pitch rises with the reward: reusing that blip, even at a fixed
  pitch, would pair the harvest with the low-versus-high-reward cue. The reward is still logged. The practice session's
  "Harvesting this bush earned X points" message never appears in an Interlude.
- **Timer and progress:** a 10 s countdown (`interludeTrialSeconds`, was 7 s) in the upper left (the session-timer slot); when it runs out the trial ends
  with no choice. Progress "X/n" sits in the upper right (the score slot). Trials are separated by a short fade to black.
  Every participant sees the trials in the file's order (since 2026-11-02; the order was shuffled per participant before, and is still logged in `interlude_plan`); each trial's placement, and so which bush is on which side, is fixed
  in the file, with the correct side balanced across trials.
- **View at each trial start:** the player is placed at the stage spawn facing the pair (yaw from the trial file) with the pitch
  set at run time so the middle of the two bushes' visible canopies (a quarter of each canopy's height above its base, averaged)
  is on the view's horizontal centre line, instead of looking level at the horizon (which showed mostly sky). Pitch is clamped to
  `lookPitchLimit`; the teleport event in `events.csv` records it.
- **Length:** 3 trials in the practice Interlude, 20 in each of the seven others (hybrid mode with 2 repeats; was 5, 10 before that). The sessions' Interludes walk at `playerMoveSpeed` 15 (the sessions' own speed is 11.25 since 2026-11-04); the bush distance stays 22.6. The feature gap of a pair counts only the channels that vary and pay (a feature that does not vary, or moisture when it is decoration, is left out).
- **Stimulus types** (generated by `scripts/interlude.py` from the probed session's reward function; the same set
  for every participant):

  | Type | What it is | S1–S2 (one relevant feature) | S3–S4 (several) |
  |---|---|---|---|
  | contrast | two bushes differing in one feature, others equal | 3: every relevant feature (cycled) plus one ignored-feature check | 3: one per feature (S3 includes the irrelevant shape) |
  | graded | two bushes with a chosen true-reward difference (0.15–1.2 × the spread of R across typical bushes, geometric steps) | 6 | 4 |
  | extrapolation | extreme-valued bushes: with several relevant features a genuine trade-off (each bush wins a feature by ≥ 20% of its weight) with a moderate reward difference; with one, opposed tails | 1 | 3 |

  The table's counts are for 10 trials. At the current 5 trials the mix is S1–S2: 2 contrasts (the relevant feature plus the
  ignored-feature check), 2 graded, 1 extrapolation; S3–S4: 2 contrasts, 1 graded, 2 extrapolation. So S3 (relevant color +
  moisture) loses its ignored-shape check, and S4 (all three relevant) has no moisture contrast (shape and color only).
  Moisture still enters through the extrapolation trade-offs.

  The practice Interlude has 2 easy contrasts on the relevant feature and 1 large graded pair. Which exact stimuli to
  show per session is still to be refined.
- **Gap modes** (`interludeMode: RewardGap`, `FeatureGap`, `Hybrid`; **S1_Interlude to S4_Interlude are set to Hybrid since 2026-11-02**, the
  practice Interlude stays Random). Random pairs are mostly easy (the reward gap of two independent bushes is triangular: many large gaps,
  few near zero), so a gap mode chooses the 20 trials to be spread evenly over how different the two bushes are. Two measures: the **reward
  gap** `|R_left - R_right|` (true points per fruit) and the **feature gap**, the root mean square of the shape, colour and moisture
  differences each on its 0-1 scale (0 identical, 1 opposite ends of every channel; all three channels count whether or not they pay, because the
  participant sees them all; `interlude.feature_gap`, with equal channel weights since no discrimination thresholds are measured). The generator draws
  `GAP_PAIRS` (150) random pairs on each of `GAP_SITES` (60) placements in view, drops those in the tie tolerance, and picks 20 on distinct placements
  (half with the left bush better) by hill climbing so that the sorted gaps on the mode's axis (both axes in Hybrid, jointly) are as close as possible to
  20 evenly spaced values from the minimum (`interludeMinRewardGap` 0.25 points, about one standard error of a 10-fruit harvest mean;
  `interludeMinFeatureGap` 0.1) to the 98th percentile of the candidates' gaps (the largest the world offers: about 3.5 points in S1, 2.6 in S3, 2.2 in S4; feature gap about 0.6 to 0.65).
  The achieved spread is within 5% of the range of the even targets. Reward gap and feature gap rise together (r about 1 in the Hybrid trials) because reward is a function of the features; that is accepted, since the reward mapping still has
  to be learned. **The stimuli are the same for every participant** (a function of the world seed), **and so is their order**. The order is one seeded shuffle, the best of 3000 for the gap modes: no more than 3 trials in a row with the same correct side, no strict left-right alternation, and no trend or lag-1 autocorrelation in either gap (so no run of ever-harder or ever-easier pairs); the achieved trends and autocorrelations are within about 0.1. The elevation floor is not
  used: moisture is one of the feature channels and a reward feature in S3/S4, so spreading the gaps spreads the elevation differences too (in S3
  reward-gap mode about 8 of 20 pairs differ by 5 or more world units of elevation, in S4 about 5), but not per pair: a pair can differ greatly in
  reward through colour alone. Each trial records `rewardGap` and `featureGap` in the `.interlude.json` (not in `interlude_trials.csv`; recompute from the bush table), the file records `gapSpan`, and the trial `type` in the data is the mode name.
  Generation takes about 3 s per world (the line-of-sight check, the slow part, runs only on the 20 chosen pairs).
- **Hybrid design since 2026-11-04 (S1_Interlude to S5_Interlude; chosen with the agent test bed `scripts/interlude_design.py`, numbers in `docs/DECISIONS.md`,
  "Interlude design: trial count, repeats and gap windows").** The 20 trials are **18 distinct pairs plus 2 exact repeats**. The distinct pairs are spread evenly over
  two windows: feature gap 0.15 to 0.55 (`interludeMinFeatureGap`, `interludeMaxFeatureGap`) and reward gap 0.25 to 1.5 spreads of the session's reward over typical bushes
  (`interludeMinRewardGap`, `interludeMaxRewardGap`, in raw points per fruit and so different per session: S1 0.286 to 1.713, S2 0.358 to 2.148, S3 0.214 to 1.283, S4 0.179 to 1.077, S5 0.227 to 1.362). Pairs
  that are close to ties are left out (little information about the value function when choices are noisy) and so are the very easiest (the generator no longer spreads up to the 98th percentile of
  what the world offers). A repeat (`interludeRepeatCount` 2, at least `interludeRepeatSeparation` 8 trials apart) is the same place, spawn point, heading, bushes and sides as its source, with bush entries of its own in the file (the game
  does not refill a harvested bush between trials); it repeats the pairs whose reward gap is nearest the median, one with the left bush correct and one with the right, so the sides stay balanced (10 and 10). The later trial of a pair carries `repeatOf` in the
  `.interlude.json` (the data has equal attributes and different bush ids; no new column). **Purpose of the repeats:** how consistent a participant's choices are (two agreements out of two per participant: a screen, not a noise estimate, and memory of the first pick adds to it).
  Participants who played before 2026-11-04 saw the earlier 20 distinct pairs: their Interludes are not comparable trial for trial.
- **Random mode** (`interludeMode: Random`; the field's default is now Hybrid; the practice Interlude uses it). The practice Interlude is then three random pairs, not easy contrasts. Instead of the three designed stimulus types, every
  trial is a pair of bushes with independent uniform random shape and colour (moisture is still the terrain's at the final positions, so
  relevant-moisture sessions still see moisture differences; roughly a quarter to a half of random pairs differ by more than 0.2). Pairs whose
  true rewards are within the tie tolerance are redrawn, so every trial has a definite correct side, half of them on the left; the geometry
  rules (equal edge distance and bearing, clear view, no hump) are unchanged. **Elevation floor (S3 and S4 only):** `interludeMinElevationDifference` is 3 world
  units on `S3_Interlude` and `S4_Interlude` (0 = off, the default and the value on the others): the two bushes of every trial stand on ground whose
  elevation, `(1 - moisture) * terrainMaxElevation`, differs by at least that (moisture difference 0.25 at elevation 12, about one terrace step),
  so the terrain difference is clearly visible. Placements that fail it are discarded (about 43% of random placements on the S3/S4 terrain),
  which also makes moisture more informative about the correct side than the unconstrained 60% (S3) and 51% (S4). S1 and S2 are unconstrained
  because moisture does not affect their reward. All trials have type `random` in `interlude.csv`; scoring
  is accuracy only (small gaps are hard on purpose: they probe the resolution of the learned value function). The trial count is
  `interludeTrialCount`: the human assets keep their small counts, and the simulator can use another (`interlude_trial_count=50` as a
  session override, recorded in the environment) because 50 trials is a measurement of a model, not a block a person sits through.
  Generation takes about 1 s per world (a 40 000-placement pool; designed mode searches 500 000). Both modes are generated by
  the same function, so what an agent is scored on is what a human could be shown.
- **Moisture comes from the terrain.** There is no Interlude-specific terrain logic: a bush's moisture and elevation are
  those of the session's terrain where it stands, as in the main task. The generator therefore searches half a million
  (spawn point, heading) placements for ones where the two bush positions have the moisture relation a trial needs, then
  chooses shape and colour: *same* (|Δ| ≤ 0.02, used for contrasts on shape and colour), *one plateau level apart*
  (0.20–0.34), or *two or more levels apart* (≥ 0.45, used for the moisture contrast). Placements also must not let the
  terrain hide a bush: the eye line from the spawn point clears the ground to a point 1 unit above each bush's base, and the ground
  does not rise and then fall (by more than 0.5 units) on the way to either bush; the spawn slope is gentle, and trial spawn
  points are at least 80 units apart (relaxed if the pool is thin). In the generated files the largest rise-then-fall is 0.4 units.
  With bushes 28 apart, two-level pairs are about 0.5% of placements and the full 0.1-versus-0.9 range is essentially
  unavailable (terrace levels change one step at a time), so the largest moisture contrast is about 0.5 (about 10 units
  of height). In S1/S2/P (moisture irrelevant) moisture is whatever the placement gives, matched only in contrasts.
- **Geometry:** the harvest rules refer to the canopy edge (the range is the distance to the edge, and the cone uses the
  bearing minus the canopy's angular radius), and canopy radius depends on shape (0.5–3 units), so placing the bush
  *centres* symmetrically made the bushes unequal: the wide one was closer by its edge and looked closer, and the tall narrow
  one looked further (size cue). Each bush is now placed from its own radius so that **its edge is `interludeBushDistance`
  (22.6) from the spawn point and its inner edge is `interludeBushBearing` (31.5°) off the heading, on opposite sides**:
  the heading bisects the pair (it points at the midpoint between the two inner edges, not exactly between the centres, which
  differ when the radii differ), and the turn and walk to start harvesting either bush are the same by the game's own rules.
  The generator checks this exactly in every trial. What cannot be equalized: apparent size (a narrow canopy looks smaller, part
  of the shape channel), the 3D distance when the bushes stand at different elevations (up to about 4 units), and, because
  each bush's final position shifts a little with its radius, the terrain moisture under it (the design re-checks the
  moisture relation at the final positions). The lateral clearance must stay ≥ the harvest range (7) + the canopy radius, otherwise a bush
  could be harvested by walking straight ahead and the game's selection (smallest bearing) would default to the widest canopy,
  biasing the choice by shape. The wide separation (bushes about 28 apart, a walk of about 2 s) is what makes two-level
  moisture differences available.
- **Scoring:** a choice is correct if it is the bush with the higher true reward, or if the true rewards are
  within 0.05 (either answer). Each correct choice adds hidden points (`interludeBonusPerCorrect`, 5 points); trials with no
  commitment before the time limit, and practice-Interlude trials, earn none (a committed choice still counts if the limit runs out before the bush is finished). Only the practice Interlude's end screen shows points (what its choices would have earned; it pays nothing); the other Interludes show none until the final screen ("This interlude: +y points"; never which trials were correct, nor anything about the reward function), which adds the total ("Total: +n points" = sessions +
  Interlude points). Practice sessions are excluded from the total. Participants only ever see "points" (never "reward" or "bonus") and "bushes" (never "trees"). Instruction text: `instructions_interlude_P.txt` (practice) and `instructions_interlude.txt` (1-4), terse, saying that correct choices earn hidden points.
- **Data:** `interlude_trials.csv` in the Interlude's own folder (it also writes trajectory.csv, events.csv and
  session.json like any session, with `trial_start`/`teleport`/`trial_end`/`trial_go` events (`trial_go` ends the harvest block that starts at `trial_end`: no bout can start in between), with `name` e.g. `S1_Interlude` and `is_interlude`; `world_file` in session.json is the
  session world file whose terrain was used): one row per trial with presented order, the design id, type, varied feature,
  both bushes' attributes and true reward, the correct side, choice (left/right/none), correct, timed_out, response_time
  (to the last fruit), first_harvest_time and side (first bush started), fruits taken from each bush, the bonus, and `locked_at` (appended: the trial
  clock when the commitment happened; empty under Allow or with no commitment). The matching `choice_lock` event in `events.csv` names the committed and the locked bush and the policy.
- **Generating the files:** `./venv/bin/python scripts/interlude.py P_Interlude S1_Interlude S2_Interlude S3_Interlude S4_Interlude`
  writes one small `<name>_seed<N>.interlude.json` each (3–9 KB: the bush table and trial list; no terrain). Each Interlude is a
  `SessionConfig` copy of the session it probes with `isInterlude` on, `interludeFor`, `interludeTrialCount`, a `worldSeed` equal to
  that session's, and the bush geometry; the script checks that its reward function and terrain parameters match the session's.
  Re-run it after changing the session's terrain, reward function or the Interlude geometry. The instructions are
  `instructions_interlude_P.txt` and `instructions_interlude.txt` (first drafts; the 1–4 text no longer mentions the time limit, the countdown shows it; a
  `{trial_seconds}` placeholder, filled from `interludeTrialSeconds`, is still supported).
- **Not built:** the prediction (reward-estimate) mode, analysis code, and a simulated learner. Design rationale and
  rejected alternatives: DECISIONS ("Interlude").

## Historical: the S1-S7 era task design (session durations, harvest cone, lattice world, session sequence, instructions) (moved from SCIENCE.md, 2026-11-19)

**Superseded by:** "Current design" in SCIENCE.md: FOR and TUT are tiles worlds, the harvest rule is the range plus the crosshair's hidden circle (no 35 degree cone, no progress ring above bushes), there are no Interludes, and the instruction texts and hints are the tutorial's. The facts of this text that still hold (the sun path, speed, the glow, the harvest keys) were carried into SCIENCE.md's "Task design".

- **Session:** fixed duration per session (P 30 s, S1 and S2 90 s, S3 and S4 120 s, S5 to S7 180 s; PI, 2026-11-05), the
  second part of a day cycle: the session starts when the sun is `sunStartElevation` (30°) above the horizon on the morning
  side and ends at dusk, when it is `sunEndElevation` (10°) on the afternoon side (same calculation for both; the mountain
  skyline is about 3–22° from the valley, median 9°; the 30°/10° pair is a tuned-by-eye trial, since equal values did not look symmetric). The sun follows a real solar path (`sunLatitude` 40°,
  `sunDeclination` +12°: a start at 30° elevation, a peak of about 62°, rising toward the east-south-east and
  setting toward the west-north-west, moving faster near the horizon; `sunAzimuthOffset` rotates the path). Every session
  plays this same path, mapped onto its length, so a shorter session plays it faster; Interludes hold the sun still
  (at noon, from the south). Light and sky take hue from
  physics (the sun's colour is its transmittance through the atmosphere, warm white at noon and orange near the horizon; the procedural
  sky reddens from the sun's direction with a constant neutral tint) and brightness from curves of the sun's elevation (light intensity,
  ambient-probe multiplier, sky exposure), plus an exposure ramp (post-exposure, in stops) that darkens everything on screen toward
  dusk. Important:
  the terrain and fruit shaders ignore the sun's colour and intensity (terrain lighting is `0.15 + 0.85 * shadow * N.L`, with white light
  and a black ambient term; fruit has an ambient floor), so the hue and intensity curves act on the canopy, the sky and the ambient
  probe, and the terrain darkens through the sun's direction plus the exposure ramp. Movement costs time (fixed player speed); harvesting costs
  `fruitHarvestDuration` seconds per fruit (0.2 s in sessions, so 10 fruits = 2 s per bush; 0.05 s in Interludes,
  0.5 s per bush); player speed 11.25 (the same in every session and Interlude; was 7.5 in sessions and 15 in the S1-S5 Interludes until 2026-11-04). The progress ring is computed from this value, so it adapts.
  Goal: maximize total reward.
  **Harvesting (first person):** bushes glow gradually as you approach them, in
  proportion to horizontal distance from the canopy edge (glow begins 20 units out,
  full at 7) and to how directly they are in front of you (full within 25° of straight
  ahead, none past 45°; yaw only, after subtracting the bush's angular radius). The glow
  never reveals reward. A bush becomes harvestable within 7 units of its
  canopy edge and within 35° of straight ahead; the best such bush (closest to
  center) is shown as selected, and a "Hold [Space] to harvest" hint (Space on a key chip) appears.
  A clock-style progress ring floats above every bush in harvest range (constant
  apparent size, camera-facing): a faint full track with the bright arc erased clockwise
  from 12 o'clock as fruits are collected, so you can see how much is left even if
  the fruits are on the far side, or on returning to a bush; progress through the fruit
  in hand is kept on the bush. An exhausted bush stays as a landmark and obstacle but
  eases into a "spent" look (uniformly shrunk to 70%, drab canopy tint), so depleted bushes are
  distinguishable from afar; there is no external record of which bushes are left beyond that.
  Highlight: a soft glow on the bush's edge that grows as you approach, plus a thin crisp edge line on the
  selected bush, in a slightly different rim color once selected. Holding Space collects one fruit every `fruitHarvestDuration` (the fruit
  nearest the camera first); walking is locked while Space is held, looking stays free.
  Looking more than 35° away pauses the harvest (hint: look back); releasing Space
  ends the bout, and a fresh press starts the next one. +X popups appear in a central row of slots (a fixed
  cycle, so concurrent popups never overlap), and the score updates per fruit. Optional `harvestLookResistance`
  (default 0, off) slows mouse yaw to zero as you turn away from the bush.
- **World:** ~685–700 trees (P, S1–S7; the count follows from the valley area; `worldHalfExtent` 350, valley
  about 580 units across) placed on a
  jittered hexagonal lattice (`treeSpacing` 23, `placementJitter` 0.5; nearest-neighbour
  distance ≈ 18.6, CV ≈ 0.13, no pair closer than 11.5, so ≈ 2.5 s walk to the
  nearest bush at speed 7.5; `startClearingRadius` 8 keeps only the spawn point itself clear, so the nearest bush at the start is
  17–23 away), on Perlin-noise terrain, in a valley enclosed by an
  unclimbable rocky/snowy mountain band built into the terrain (no trees on it).
  A per-session `worldSeed` fixes the terrain, the mountain skyline, the tree
  layout/attributes, and every per-fruit reward (all generated by `scripts/world.py`
  and loaded by Unity from `StreamingAssets/Worlds`).
- **A participant plays a sequence of sessions** (`P`, `S1`–`S7`, each followed by its Interlude), each with
  a different world seed and reward function. `P` is an unanalyzed practice
  session (`SessionConfig.isPractice`): its end screen says "Practice session complete" and it
  is not counted in "Session x/7". Between sessions the player sees a score screen and
  continues with Enter (Space is reserved for harvesting). After every session, including the practice
  one, comes its Interlude, a short forced-choice block (see "Interlude" below).
- **Instructions:** the file shown before each session is `SessionConfig.instructionsFile`
  (`{session}`/`{total}` placeholders count non-practice sessions). Practice
  (`instructions.txt`) gives the goal and controls ("different bushes give different points";
  walk next to a bush and hold SPACE), keeps a faint controls reminder on screen all session
  (`controlsReminder`, `controlsReminderOpacity`), and after the first harvest that collects fruit
  pauses on a one-time message (`firstHarvestMessage`: "This harvest earned X points"; Enter resumes).
  S1–S7 each have their own file (`instructions_S1.txt`–`instructions_S7.txt`; the files of S5, S6 and S7 are copies of each other): "This is a new
  area. The features that determine points are now different (S1) / more complicated (S2) /
  even more complicated (S3 to S7). Collect as many points as you can." These are the old texts and are provisional.
  The wording never says "higher is better" and does not describe the structure of the
  mapping. The hint texts of the session table below ("Fruit colour determines points.", ...) are drafts and are not in the game; whether to use them is decided after pilots.

## Historical: earlier session configurations P to S4 (superseded 2026-11-05) (moved from SCIENCE.md, 2026-11-19)

**Superseded by:** the 2026-11-05 redesign, "Session structure" (below), itself superseded by the cleanup of 2026-11-14 and the realised cells of FOR/TUT/the pilots. The reward-scale history here (best bush 3, then 4, `rewardStd` 0.3 to 0.6) led to the rule now in DECISIONS "Reward scale per session".

*The current sessions are in "Session structure" below; this section and "Terrain by session"'s old table describe the earlier build and are kept for the record.*

`sessionDuration` is the design value on P and S1–S5 (the table below; restored from a temporary 15 s on 2026-10-31). The Interlude assets' `sessionDuration` is only a cap (they end when the
trials are done; 150 s, 60 s for the practice one). The simulated battery still runs S1–S4 at 120, 120, 180, 180 s (`--battery long`), longer than the participants' sessions.

All five sessions: `rewardStd` 0.6 (was 0.3 until 2026-10-30), 10 fruit/tree, speed 11.25, `fruitHarvestDuration` 0.2 (0.05 in the Interludes), first-person camera, `worldHalfExtent` 350,
`terrainMeshResolution` 449, ~685–695 trees
(seed-dependent: P 686, S1 700, S2 694, S3 691, S4 701). Weights apply to (shape, color, moisture).

| Session | Seed | Duration | Shape | Color | Moisture | Character |
|---|---|---|---|---|---|---|
| P (practice) | 100 | 60 s | Linear, w=4 | w=0 | w=0 | one feature, linear (mechanics) |
| S1 | 1 | 90 s | (redrawn 2026-11-02: see the asset) | | | one relevant feature of three |
| S2 | 2 | 120 s | (redrawn 2026-11-02: see the asset) | | | one feature, non-monotonic |
| S3 | 3 | 120 s | (redrawn 2026-11-02: see the asset) | | | two features, monotonic; moisture (terrain) dominant |
| S4 | 4 | 150 s | (redrawn 2026-11-02: see the asset) | | | all three, additive, monotonic, one inverted |

**Reward functions redrawn (2026-11-02, so the PI learns something new in a live test after earlier runs):** the structure of each session is kept (S1 one feature, S2 one feature with a peak, S3 moisture dominant at 2.67 plus one of shape/colour at 1.33 with the third irrelevant, S4 all three features, unequal weights summing to 3.9 in any order across the features (the first redraw kept moisture weakest to protect the terrain's role in S4; the PI dropped that), exactly one inverted; the best bush still pays about 4) but the details were drawn at random and differ from the earlier functions, twice (the PI asked to not be told which features, weights and orders until after the test). The draw is in the assets and in `results/reward_key_2026-11-02.json` (gitignored); this table does not repeat it. Worlds and Interludes were regenerated; every earlier simulation of S1-S4 and its baselines is stale (environment hash changed), as are weight-specific numbers quoted below.

**Reward scale, second step (2026-10-30):** all sessions were then rescaled so the best bush pays 4 per fruit (P, S1, S2 weight 3→4; S3 1.33/2.67; S4 1.2/1.8/0.9) and `rewardFeedbackMax` is 4 (was 6), so per-fruit rewards 0–4 span the full range of popup size and pitch. Means of R are now 2.0 (S1), 2.0 (S2), 2.0 (S3), 1.95 (S4); max 4.0, 4.0, 3.9, 3.7; share with R < 0.5: 13%, 23%, 4%, 1%. `rewardStd` was then raised from 0.3 to 0.6 (the weights' 4/3 scaling alone would give 0.4; 0.6 was chosen so that bushes at every R show visible fruit-to-fruit variation after integer rounding: a bush at a whole-number R pays a different integer 40% of the time, versus 10% at 0.3; mean std of the paid reward 0.67 vs 0.40). Consequences: the standard error of a 10-fruit bush mean is about 0.2, so neighbours 0.3–0.5 apart are not separable from one harvest; the `max(0, ...)` clamp bites at the bottom (share of fruits paying 0: S1 14%, S2 21%, S3 8%, S4 6%; a bush with R = 0.3 pays 0 in about 63% of draws and on average slightly above its R); and about 1–3% of fruits in S1/S2 and under 1% in S3/S4 pay more than 4 (maximum 6), which popup size and pitch show as 4 (the clamp at `rewardFeedbackMax`) while the displayed number and score are exact. Rewards are not capped at 4 (no per-fruit cap on purpose). The figures in the paragraph that follows are from the first step (best bush 3). All simulated baselines and the tests with weight-specific constants (test_world S4, test_interlude) are stale.

**Reward scale, first step (2026-10-30):** S3/S4 weights were 1.5+3 and 2+3+1.5 (best bush 4.3 and 6.2, mean 2.3 and 3.3, vs best 3.0 and mean 1.5 in S1/S2; playtesters found every bush good). They are now scaled by 2/3 and 1/2 (ratios kept) so the best bush is 2.9 (S3) and 3.1 (S4), means 1.5 and 1.6; share of bushes with R < 0.5: S1 17%, S2 26%, S3 7%, S4 2% (a sum of several features concentrates near its mean, so S3/S4 have fewer poor bushes; std of R 0.66 and 0.57 vs 0.87). Moisture's reward spread in S3 is therefore ≈ 0.6 (was 0.89) and 0.22 in S4 (was 0.44); the notes below quote the old values. Simulated baselines for S3/S4 are stale.

(Read from `Assets/ScriptableObjects/SessionConfig/*.asset`; the assets are the source of
truth and may have moved on — re-check before citing.) The relevant feature rotates
across sessions so a "it's always shape" rule can't carry over. The S2 peak is off-centre
(0.65) so it is not just "avoid the extremes". Earlier designs explored five configs, then
a 60 s S1–S3 (one linear; three linear; mixed), replaced by this progression; see DECISIONS.

## Historical: terrain by session (S1-S7 era) (moved from SCIENCE.md, 2026-11-19)

**Superseded by:** the tiles world (hexagonal plateaus, `scripts/tiles.py`; moisture is decoration, `terrainMaxElevation` 9 in FOR and TUT). The terracing rules of `world.py` still apply to the plateaus' construction in a general way, but the numbers below describe the terraced S3/S4 worlds and the continuous P/S1/S2 worlds.

**Current (PI, 2026-11-05):** with moisture out of the reward function every session has the same terrain: the terraced moisture field of the old S3 and S4 (4 plateau
levels, sharpness 0.3, residual 0.1, noise frequency 2) with a lower relief, `terrainMaxElevation` 6 (the old terraced sessions used 12 and hid 65-68% of the bushes near the start
from the player). The plateaus, their ground colours and their heights are decoration; they are set by `scripts/ladder.py` (`TERRAIN`) on every template session and the worlds and
Interludes were regenerated. The rest of this section (the table and the terracing notes) describes the earlier build (continuous in P, S1 and S2, terraced in S3 and S4, where moisture paid); the terracing rules themselves
still apply.

Terrain only matters for reward in S3 (moisture weight 2.67, the dominant feature) and S4 (since 2026-11-02 moisture may carry any of S4's three weights; it was 0.9), so it is deliberately
different there. All values are `SessionConfig` fields; the field is built in `scripts/world.py`.

| Sessions | `terrainMaxElevation` | Moisture field |
|---|---|---|
| P, S1, S2 (moisture irrelevant) | 12 (snow line kept by `snowLineFraction` 0.564) | continuous, wavelength ~50 units (`terrainNoiseFrequency` 2), range up to ≈ 12 units of relief (bushes span about 0–12) |
| S3, S4 (moisture rewarded) | 12 (as P, S1, S2; was 20) | **terraced**: `moistureTerraceLevels` 4, `moistureTerraceSharpness` 0.3, `moistureTerraceResidual` 0.1, `terrainNoiseFrequency` 2 (wavelength ~50 units, as the other sessions; was 0.6, ~165 units) |

Terracing: the continuous field is rank-normalised over the valley (so each level covers about the
same area), snapped to 4 evenly spaced moisture levels with ramps between plateaus, and given a small
undulation (±0.1) on plateau tops; levels are inset by that amplitude so the full 0–1 range is used
without clipping. Elevation and ground colour follow moisture, so there are 4 ground colours and
4 height tiers. **Patch size (PI, 2026-10-26):** S3 and S4 use the same noise frequency (2) and elevation (12) as the other sessions; the earlier
long patches (frequency 0.6, about 165 units, elevation 20) kept a learner from using what it knew (S3: its share of the oracle's lead 0.31, against 0.65 at
frequency 2; DECISIONS, "S3 patch size"). On the S3 and S4 worlds now: about 165–190 bushes per moisture level, valley slope median 7.6–7.7° and 99th percentile
49–50°, and 65–68% of the bushes within 150 units of the start hidden from it by terrain (the old terrain: 4.6°, 37°, 41% for S3); the simulator's view cone ignores
that occlusion. Earlier figures for the old terrain: ~6–7 large patches holding
~80% of bushes (median ~65 bushes per patch), p99 slope ≈ 31° (the old terrain: 27°), bush moisture
std ≈ 0.30 (old continuum: 0.16, so moisture's reward spread is ≈ 0.44 at weight 1.5 (S4) and ≈ 0.89 at weight 3 (S3), vs 0.24 at 1.5 on the old terrain; in S3 colour's spread is 0.43, so moisture contributes about twice as much).
On the old S3 terrain the start region had few of the wettest (level 3) bushes nearby (16 within 160
units against 72 of level 0), so reaching them took travel (not rechecked on the new terrain). The moisture–height coupling is
likely to be revisited (TODO below). Design decision and alternatives: DECISIONS ("Terraced moisture").

## Historical: session structure of the Complex Features ladder P, S1 to S7 (built 2026-11-05) (moved from SCIENCE.md, 2026-11-19)

**Superseded by:** the removal of CF (2026-11-09), the cleanup of 2026-11-14 and the single FOR template (DECISIONS, "Cleanup: everything is FOR"; the ladder's sessions are frozen only as test fixtures). The reward ladder survives as positions in the Gaussian bump's parameters (SCIENCE.md, "Reward complexity ladder").

**Experiments (2026-11-06).** The sessions below belong to experiments, each a titled progression with its own assets and downloads: **Tutorial** (`TUT`: `TUT_S1`, the practice session with random reward, and its Interlude `TUT_I1`) and **Complex Features** (`CF`: `CF_S1` to `CF_S7` with `CF_I1` to `CF_I7`, the ladder below; this is what the tables and "S1" to "S7" in this section mean). A participant completes the Tutorial first (a prerequisite the server enforces), then Complex Features; each experiment has its own run, completion code, points and payout, and later experiments will add their own. The old names (P, S1 to S7) are used in this section and in the older notes; the mapping is in `world.LEGACY_NAMES`. See DECISIONS, "Experiments" and "Experiment assets and the naming scheme".

**Hypothesis:** adding more features, feature nonlinearity and feature interaction to the reward function makes the mapping harder to learn, so learning is slower and the ceiling lower. **Why this ladder:** each
step adds one thing, and the jump into the last sessions is smaller than the old one (a pilot found the two-bump S5 too large a step from S4: Interlude accuracy 75% and then 55%, chance 50%). Moisture is
not a reward feature: it was the regional, position-confounded one (patches, hidden bushes, a prior of its own), and patch structure belongs to the patch experiments (patch leaving and patch assessment, "Planned experiments" below), with priors and unlearning a further one not yet designed. Rationale and rejected alternatives: DECISIONS, "Session structure revised (2026-11-05)".

**Environment (all sessions).** Bushes on the jittered hexagonal lattice, a terraced decorative terrain of relief 6, moisture weight 0, and the reward spread evenly over the map by tile balancing and
swaps (`spatialBalance` TilesAndSwaps; "Open questions"). Reward features are shape (the canopy aspect ratio) and fruit colour (the plasma ramp). A feature that "does not vary" gives every bush the middle
value of it (identical canopies, or one fruit colour). Every session's best bush pays about 4 per fruit; `rewardStd` 0.6; 10 fruit per bush.

| Session | Seed | Duration | Features that vary | Reward | Goal | Draft hint (not in the game) |
|---|---|---|---|---|---|---|
| P (practice) | 200 | 30 s | shape and colour | a random value per bush, uniform 0 to 4, that no feature predicts | learn the controls and the harvest | tutorial text |
| S1 | 201 | 90 s | colour (shapes identical) | linear in colour, weight 4 | find the better end of the colour spectrum | "Fruit colour determines points." |
| S2 | 202 | 90 s | shape (colours identical) | a peak on shape at 0.65, width 0.2, weight 4 | find the best spot on the shape spectrum | "Bush shape determines points." |
| S3 | 203 | 120 s | shape and colour | only colour pays: reversed linear, weight 4 | find which feature matters and its better end | "Only one feature matters." |
| S4 | 204 | 120 s | shape and colour | only shape pays: a peak at 0.30, width 0.2, weight 4 | find which feature matters and the best spot | "Only one feature matters." |
| S5 | 205 | 180 s | shape and colour | both pay: shape up (weight 2.4) and colour down (weight 1.6) | find the relative weights | "Both features matter, to different degrees." |
| S6 | 206 | 180 s | shape and colour | an interaction: `4 * shape * exp(-(colour - 0.6)^2 / (2 * 0.25^2))` | find the interaction rule | "The two features interact." |
| S7 | 207 | 180 s | shape and colour | a 2-D Gaussian at (shape 0.30, colour 0.70), spreads 0.25 and 0.15, height 4 (about 16% of bushes pay over half the best) | find the interaction rule | "The two features interact." |

S3 repeats S1's feature and function class with shape as a distractor, and S4 repeats S2's with colour as one; the direction (S3) and the peak position (S4) differ so that the earlier answer does not carry over (a
draw, not a design requirement; counterbalancing it is later work). Each session is followed by an Interlude (20 hybrid trials with 2 repeats; the practice one 3 random trials with no correct side). Source of truth:
the assets; the table of the ladder is `scripts/ladder.py`, which writes it (and the terrain, the durations and the spatial switch) onto the template assets.

**Contrasts the ladder supports:** S1 against S2 (a linear against a nonlinear single feature), S1 against S3 and S2 against S4 (adding the question of which feature matters), S3 against S4 (nonlinearity under
that question), S4 against S5 (integrating two relevant features), S5 against S6 and S6 against S7 (interaction, first partial, then full). The core analysis compares rewards over time and the Interlude's
picture of the learned value function across these sessions, within and across participants:
1. Point trajectories in each session: the rate and curvature of increase show the quality of performance, the periods of learning and the trade-off between exploring and exploiting.
2. Interlude performance assesses the learned value function and how well it approximates the true mapping.
3. The comparison of both across sessions addresses the hypothesis.

**Decisions taken** (PI, 2026-11-05):
- **S1 is colour, S2 is shape.** A nonlinear (peaked) mapping is easier to identify on shape, whose ends are clear, than on colour, which is a wheel. Whether the order of colour and shape is counterbalanced across
  participants is left for later.
- **Reward matching is a tuning problem, not a design problem:** the sessions' reward scale, the spread of the reward over bushes, the share of bushes near the top, the peak widths and the noise are to be set
  parametrically so that the sessions differ in structure and not in signal strength. How the ceiling is measured (a fraction of an oracle forager's score, or a plateau of the participant's own reward rate) is open;
  no normalised score is decided. Not done yet.
- **Hints may be removed.** The draft hints state the class of rule and make the task parameter learning within a known family; they depart from the instruction principle (the wording never says "higher is
  better" and does not describe the mapping). Pilots decide whether the progression is as clean without them. "Colour" in a hint means the fruit colour, not the ground.
- **Durations** are practice 30 s, S1 and S2 90 s, S3 and S4 2 minutes, S5 to S7 3 minutes, adjusted as needed; the Interlude analysis, and whether 20 trials suffice for the 2-D sessions, come later.
- **S7 does the old S5's job** (one bump over shape and colour); the two-bump version stays rejected.

**Where it lives.** Reward terms: `RewardFunction` with `RewardBump` (a spread along each axis: `width` along shape, `widthColor` along colour, 0 = the same) and `RewardProduct` (C#; removed 2026-11-17), mirrored by `world.bush_value`
(C# and Python agree to 1e-6, pinned in `test_world.py`); a random per-bush value `randomBushValueRange` (removed 2026-11-17); constant features `shapeVaries` / `colorVaries` with `shapeWhenFixed` / `colorWhenFixed`; moisture as decoration
(`world.moisture_matters`: out of the Interlude's feature gap only; the simulated agents sense moisture like participants do); `ladder.py` (the table of the ladder, `--recreate` copies S2 into a new session), `spatial.py`. The generator tests that need the old moisture-paying or bump sessions use `legacy_sessions.py`.

**Provisional, not done:** the durations are first values; the reward spread across sessions is not matched; the instruction files are the old texts (S6 and S7 copies of S5's); the carry-over scripts
(`prior_carryover.py`, `carryover_decay.py`) summarise a session's rules as a count of bumps and do not know products, and the human analyses still use moisture as a choice regressor (useful for testing whether the
decoration steers choices); the simulated agents' critics are unchanged (an additive critic cannot represent either interaction; the joint-kernel GP can); the ABAB design (archived, below) is not part of it.

## Historical: planned experiments FN, RW, FI, PL, PA (2026-11-06) (moved from SCIENCE.md, 2026-11-19)

**Superseded by:** the single experiment FOR (2026-11-13), the pilots PCX/PSP/PSC and the cleanup of 2026-11-14. DECISIONS, "Historical: the planned experiments FN, RW, FI, PL, PA" (the full designs) is history too.

The single Complex Features ladder above changes the number of rewarded features, the nonlinearity and the feature interaction together, and
duration and practice with them. The plan is to split it into experiments that each vary one family of things, and to add experiments on
foraging policy. **FN is built (2026-11-09, provisional numbers; see `scripts/design/FN.py`); the others are not**; the game plays `TUT` and `FN` (the CF experiment, the ladder described above, was removed 2026-11-09; its sessions are kept as frozen test and simulation environments `S1` to `S7` in `scripts/fixtures/sessions/`, and in git). The full designs (hypotheses, session types, order and hints, open
items, analyses) are in **DECISIONS, "Historical: the planned experiments FN, RW, FI, PL, PA"**; the reasoning and rejected alternatives in DECISIONS, "Experiments split by question (2026-11-06)".

| Experiment | Hypothesis in one line | Sessions |
|---|---|---|
| Learning with more rewarded features (FN) | Visible but unrewarded features slow discovery a little; more rewarded features slow learning much more and lower the probability of learning the true value function; the probability of learning a rewarded feature rises with its weight against the other weights and the per-fruit noise | short baselines (one feature pays, one to three visible), intermediate sessions (two of two or three visible features pay equally), then long sessions with three visible features and varied weights; each baseline cell three times |
| Learning with sparse rewards (RW) | Narrower (sparser) peaks mean more exploration and fewer points; with a local and a global maximum people settle on the local one more when peaks are narrow, far apart, close in height or noisy | one 1D peak, one 2D peak, two 1D peaks, two 2D peaks (short to quite long), the last two with varied sparsity, separation, height ratio and noise |
| Learning with feature interactions (FI) | The more the reward depends on the combination of shape and color, the slower the learning and the lower the ceiling; sharper sigmoids at matched sparsity are harder | additive, sigmoid × sigmoid, sigmoid × Gaussian, tilted 2D Gaussian, at matched sparsity |
| Patch leaving (PL) | People take a cluster down and move to another, staying longer when the walk is longer and leaving sooner when others are richer; efficiency improves over sessions | easy (linear, one feature) reward; travel cost × patch contrast |
| Patch assessment (PA) | When a patch's value is hard to judge, people are less efficient but improve their explore/exploit policy over sessions, with heuristics that never reach the optimum | two-feature additive reward; patch size × diversity; contrast high early, low later |

**Shared rules.** Each session is an instance drawn from a pool (own world seed, own draw of features, directions, weights and positions); an
ease-in of the simplest cases comes first, the later instances are intermixed in random order; hints say which features matter in the early
sessions and are dropped later (the patch experiments give none); the knowledge state in PL and PA is inferred from a participant's choices,
not told. **Sparsity** is defined in feature space (the fraction of the interval or plane whose reward is in the top x% of the range) so one-
and two-feature sessions are on one scale. **Efficiency** is the reward relative to an oracle following the marginal value theorem in the
same world. **FN's balancing (2026-11-09):** the old reward balancing made the rewarded feature conspicuously regular (a cue to which feature pays) and coupled shape and colour to moisture; FN balances each visible feature on its own instead (DECISIONS, "Reward balancing leaks which feature pays"). **FN's ground (2026-11-09):** moisture, which sets ground colour and height, is the Diffusion terrace mode (flat regions with soft slopes and steps, plateaus of varied size and height, no level count; DECISIONS, "Terrace modes without a level count"). **Open:** the distribution of FN's weak weights and of RW's peak parameters (TODO in DECISIONS, "Historical: the planned experiments FN, RW, FI, PL, PA"), durations and
Interlude trial counts (they wait for measured timing), moisture as FN's third feature (built: spatial balancing now evens the totals including a moisture term; `moistureVaries` gives a flat valley), typed Interlude trials for RW and FI (FN's per-feature trials exist), and a clustered placement mode with `spatialBalance` off or within
tiles for the patch experiments.

## Historical: earlier session progression P to S5 (superseded 2026-11-05) (moved from SCIENCE.md, 2026-11-19)

**Superseded by:** the 2026-11-05 redesign, "Session structure" (above), then by the cleanup of 2026-11-14.

Goal: each session is long enough for a participant to sample many bushes and
learn the reward mapping, but not so long that most of it is spent exploiting a
fully learned rule; and complexity increases across sessions so learning takes
progressively more stops. Rationale and rejected alternatives: DECISIONS
("Session progression").

**Time budget logic.** The first sizing assumed player speed 5 and 0.5 s per fruit:
~9 s per full-harvest stop (5 s harvest + ~3.7 s walk), so 60 s held only ~7 stops, too few to
learn and then exploit anything beyond one feature. Speed was then raised to 7.5 and harvesting
doubled to 0.25 s per fruit (later 0.2 s in sessions and 0.05 s in Interludes), so a stop was ~5 s (2.5 s harvest + ~2.5 s walk): roughly 1.8×
the stops per session at the same duration (about 12 / 18 / 24 / 24 / 30 stops for
P / S1 / S2 / S3 / S4 if full-harvesting). **The durations in the table below were sized for the old
~9 s stop and have not been retuned: TODO(PI) shorten them (≈ 50 / 70 / 70 / 85 s keeps the
original stop counts) or keep them and accept longer exploitation phases.**
With `rewardStd` 0.3 (as of 2026-10-30 it is 0.6, which makes a bush's mean about 0.2 uncertain after 10 fruits and a one-fruit peek clearly noisy, so the following no longer holds as written) a bush has 10 fruits and its value was known almost exactly after
1–2 fruits: **each visited bush is roughly one clean (attributes → reward) data point**, and the
difficulty is credit assignment, not noise. A one-fruit "peek" now costs ~0.25 s + walk (~2.5 s)
versus ~5 s for a full-harvest stop, so peeking is cheaper in absolute terms but saves about half
a stop rather than ~90%; whether participants discover this is itself a measurable behavior.
Session lengths target learning taking ~35–50% of the stops.

| Session | Reward structure (shape, color, moisture) | New concept | Duration (~stops) | Expected learn point (stops) |
|---|---|---|---|---|
| P (practice, unanalyzed) | shape linear, others 0 | controls, harvest mechanic | 60–90 s | n/a |
| S1 | one feature linear, two distractors | credit assignment | 90 s (~10) | 4–6 |
| S2 | one feature Gaussian peak, others 0 | non-monotonic value | 120 s (~13) | 7–10 |
| S3 | two features linear, third irrelevant | integrating two features, relative weights | 120 s (~13) | 7–10 |
| S4 | all three non-zero, additive, monotonic, unequal weights, at least one inverted | integration over all three; "higher is better" is not a safe default | 150 s (~16) | 10–14 |
| S5 | one Gaussian bump over (shape, colour) plus one linear moisture term | an interaction no sum of one-feature terms can express (a nonlinear peak, learned by trial and error) | 180 s | not estimated |

Stops-to-learn figures are guesses, to be calibrated by a model-based learner
agent and then by pilots. Durations are likewise provisional. P–S4 are implemented as
the table above (P is 60 s); S5 is 180 s.

- **S2 before S3.** S2 isolates one new idea (non-monotonic value) while one
  feature is relevant. It also tests whether the linear prior built in S1
  carries over (choosing extreme attribute values). S3 → S4 then adds one
  feature at a time, with no step back in function complexity.
- **S4 is the first all-three-relevant session** and is deliberately additive
  and monotonic. It may already be hard enough; S5 should not be committed until
  S4 pilot data exist.
- **S5 (built 2026-11-02, in the game's session sequence since the same day): one bump plus moisture.** `R = H·G(shape, colour; c) + w·f(moisture)`,
  `G` a circular Gaussian (the same width σ on both axes). σ 0.2, height 3.0, moisture weight 1.2 (linear or inverted, drawn), so the best bush pays
  about 4. The centre is drawn at random inside [0.2, 0.8]² and is in the assets and the gitignored `results/reward_key_S5_2026-11-02.json`, not here.
  History: S5 began as two bumps (heights 2.8 and 1.8, then both 2.8). In two pilots (one participant, the PI) the learner found only one of the two
  bumps each time (the other got 9% and then under 3% of the fruits) and the S5 Interlude was at 75% and then 55% (chance is 50%), so S5 was too large a step
  from S4; it became a single bump plus moisture, a smaller step (see DECISIONS, "S5: one bump"). About 17% of random bushes lie above half the bump's
  height at σ 0.2, so trial and error can find the centre. Shape and colour are the interacting pair because moisture is harder to judge visually.
  Additive learners (the delta-rule critic and the GP critic's additive kernel) cannot represent the bump; the joint-kernel GP can. Code: `RewardBump`
  (C#), the `bumps` list of the reward function in `SessionConfig`, `bush_value` and `check_values` in `world.py` (a test pins the formula; C# and Python
  agree to 1e-7 on sample points), `relevant_features` in `interlude.py` (a bump makes shape and colour relevant; designed-mode Interludes are refused
  for a reward function with bumps). The Interlude is Hybrid like the others (20 trials). Wired into the `GameManager` list (12 entries: P, its Interlude,
  S1-S5 with theirs). Not done: the simulated battery for the single-bump S5; play-testing of the single bump with people.
- **Instructions must not imply monotonicity** ("reward depends on the tree's
  features", not "higher is better").
- **Extra difficulty knobs:** raising `rewardStd` further (≈1.0) in later sessions slows
  per-bush estimates without touching the visual channels; a moisture-driven
  reward adds regional structure (and the spatial-autocorrelation confound
  noted under open questions).
- **Calibration metrics for pilots:** predicted R of the bush chosen at stop k
  vs. k; the stop where choices first exceed a rank-correlation threshold with
  true R; fraction of the session left after that stop (target median ≈ 50%).
- **Alternative left open:** counterbalancing S2/S3 across participants (similar
  expected difficulty; would allow comparing learning a nonlinearity with
  learning feature integration, at the cost of sample size and an order factor).

## Historical: the tile-leaving calibration of the early FOR layout (tile radius 45) (moved from SCIENCE.md, 2026-11-19)

**Superseded by:** the re-measurement on the pool-and-placement worlds (2026-11-18), which is kept in SCIENCE.md ("Current design"). The first paragraph here was measured on the layouts of before 2026-11-18 with patch centres and scatter; the last sentence is review item A-1 saying its numbers no longer reproduce.

**Is leaving a tile early the right policy?** (measured on the layouts of before 2026-11-18, with patch centres and scatter; the pool-and-placement layout has not been re-measured) `scripts/tile_calibration.py` (an oracle forager through the simulator on tile worlds; 8 seeds, 180 s): the incentive to leave comes from the within-tile decline
relative to the differences between tiles. At tile radius 45 with 9 bushes the best partial policy takes the bushes at or above the 60th percentile of the world's values, about 4 to 6 bushes per visit,
**+9 to +11% over exhausting every tile**; larger radii (55 to 90) favour taking most of the tile (6 to 7 bushes), bimodal worlds favour exhausting. The optimum is flat (top-6 to top-9 differ by a few percent)
and the forager is an oracle, so these are provisional; radius 45 and 9 bushes are the tentative choice (DECISIONS, "FOR: tentative tile radius and bushes per tile"). **Re-measured on the pool-and-placement worlds (2026-11-18, 20 seeds, `tile_calibration.py FOR_S1|TUT_S1 --seeds 0-19`):** FOR_S1 (180 s, 8 s travel): the best top-k is top-5 (1372 points; top-4 to top-6 within 3%), top-1 loses 42% and top-9 13%; the best threshold is thr-60 (1421, 4.4 bushes per visit, +19.7% over exhausting every tile), thr-90 loses 33% and thr-10 11%. TUT_S1 (120 s, 5 s travel): top-4 is best (top-3 to top-5 within 3%), top-1 loses 35% and top-9 17%; thr-70 is best (+25.6% over exhaust), thr-90 loses 24% and thr-10 17%. Both shapes are an inverted U with a clear loss at each end (the shape check, `tile_calibration.profile_check`; the best policy is the best of the heuristics, a lower bound on the optimum). **Superseded (2026-11-17, review item A-1):** `tile_calibration.py FOR_S1 --seeds 0-7 --set session_duration=180` now gives, at the commit before the value-map change, thr-40 / 6.1 bushes per visit / +9.2% and, with the wide corner Gaussian reward, thr-50 / 5.3 bushes / +8.6%, both verdict TOO MANY; the numbers above no longer reproduce and the radius has not been re-opened.

## Historical: the direction paragraph and the built-and-not list of FOR (2026-11-13/14) (moved from SCIENCE.md, 2026-11-19)

**Superseded by:** the current-design text of SCIENCE.md (FOR, TUT and the pilots built; the tutorial since 2026-11-16; the session tools of 2026-11-17 and 18). The "not built" items (parameter samplers, simulated agents on the break schedule, a difficulty score) are covered by the knob tables and the patch-foraging benchmarks.

**Direction.** After PI discussions the five planned experiments (FN, RW, FI, PL, PA; DECISIONS, "Historical: the planned experiments FN, RW, FI, PL, PA") are replaced by **one experiment, FOR**, in which the reward function (number, form and sparsity of
features) and the spatial arrangement (tile value, distance, heterogeneity) vary from session to session, and a **ranking** of a few bushes is asked for periodically *inside* the session. Harvesting earns the
main points; the rankings add a bonus per correct pair. The old tutorials, sessions and Interludes (the old TUT, FN, RW, FI, the P to S7 ladder) were removed in the cleanup of 2026-11-14 (the tutorial was then rebuilt as the present `TUT`, below) (DECISIONS, "Cleanup: everything is FOR");
the sections below that describe them are history, kept for the reasoning, and where they disagree with this section, this section is current. DECISIONS ("FOR ...", "The crosshair harvest rule", "Ranking breaks inside the session") hold the reasoning and the rejected alternatives.

[...]

**Built and not.** Built: the tiles world and assignment modes, the calibration, the crosshair rule, ranking breaks (trigger, arc, clocks, fade, scoring, logging, replay, resume, pool), the single prototype session
`FOR_S1` (`scripts/design/FOR.py`). Built since: the tutorial `TUT` (below). Not built: any further session (FOR_S1 is the only FOR session), the parameter specification and samplers that swap reward and spatial settings from session to session (phase 3 of the plan), simulated agents on the break schedule,
a difficulty score, instructions text for the rankings. Not play-tested since the cleanup: the Unity side (it compiles; the Editor did not advance frames when driven from the CLI).

## Historical: the first study's hypothesis and the first-study framing of the goal (2026-11-05) (moved from SCIENCE.md, 2026-11-19)

**Superseded by:** the reward complexity ladder and the pilots (SCIENCE.md, "Scientific rationale" and "Current design"); the three-attribute reward and the S1-S7 sessions no longer exist.

The first study within that program asks how people learn a reward function
defined over continuous tree attributes (see "Task design"). Participants
harvest trees whose reward depends on three attributes; the
researcher-defined reward function is the independent variable, and the
dependent variable is which trees participants harvest and in what order
(plus movement/visibility data from the logs). The platform is meant to
outlast any single question.

**Hypothesis (first study, PI, 2026-11-05):** adding more features, feature nonlinearity and feature interaction to the reward function makes the
mapping harder to learn: learning is slower and the performance ceiling lower. The session structure that tests it is "Session structure" (built 2026-11-05; practice and S1 to S7). The ladder is planned to be split into experiments that each vary one thing, and followed by experiments on reward sparsity, patch leaving and patch assessment ("Planned experiments", DECISIONS, "Historical: the planned experiments FN, RW, FI, PL, PA"); priors and unlearning is a further experiment not yet designed. The later experiments have their own designs (they will use the terrain and spatial reward structure that the first study
leaves decorative, and the switch that evens the reward over the map, `spatialBalance`, which they can turn off).

[...]

  al., 2018; Wu et al., 2018). Our reward function over continuous
  attributes (linear and Gaussian-peak basis functions over one to three
  features) sits directly in this line, moved into an embodied,
  continuous-time setting.

## Historical: the first two rows of the table of four features of "naturalistic" (moved from SCIENCE.md, 2026-11-19)

**Superseded by:** the updated rows in SCIENCE.md (two reward features, a tiles world).

| 1 | **Multidimensional, continuous-valued features** | Each tree has three continuous attributes (shape, fruit color, moisture), each on its own visual channel; reward is a function over all three |
| 2 | **Multiple potential actions at every timestep** | ~150 trees in the world at all times; the participant can approach any, harvest any in range, or keep exploring |

## Historical: the Interlude's data tables and the trial and teleport events (moved from SCIENCE.md, 2026-11-19)

**Superseded by:** the cleanup of 2026-11-14: no `interlude_plan` / `interlude_trials` tables, and `trial_start`, `trial_end`, `trial_go`, `choice_lock` and `teleport` events are no longer logged (the ranking breaks log `rank_*` events and a `ranking_sets` table; SCIENCE.md, "Data").

| `events` (`events.csv`) | `seq, t, real, type, tree_id, k, reward, running_total, payload` (JSON; `tree_id` is the bush's id). `real` is unscaled seconds. Types: `session_start`/`session_end`, `pause`/`resume` (payload `reason`: instructions, upload or pointer), `focus_lost`/`focus_gained`, `harvest_press`, `harvest_pause`/`harvest_resume` (target left/re-entered the range-and-cone mid-bout), `fruit` (one per fruit: bush, `k` = its index among the fruits taken from that bush, reward, running total), `harvest_release`, `teleport` (Interlude trial change), `trial_start`/`trial_end`, `trial_go`, `choice_lock`, `session_resume` (the participant came back to an interrupted session). |

[...]

| `interlude_plan`, `interlude_trials` (`interlude_plan.json`, `interlude_trials.csv`) | The trial order (the file's, the same for everyone), and one row per trial (columns in the "Interlude" section, plus `paused_seconds`: real seconds the game was held still while the trial was live). |

## Historical: recorded simulation runs on the S1-S4 environments (results database, 2026-10 and earlier) (moved from SCIENCE.md, 2026-11-19)

**Superseded by:** the cleanup of 2026-11-14: every environment and engine hash changed, so these results are stale (CLAUDE.md, "Results database"); no S1-S4 sessions or Interludes exist. The tables kept their numbers because they are the only record of the Interlude-based learner readout.

## Findings and current thread

**No analyses of human data are recorded in this repo.** The only results are
the simulated agent baselines below (code in `scripts/`).

#### Recorded simulation runs (results database)

Runs are recorded in `results/results.sqlite` (gitignored; conventions in CLAUDE.md, "Results database") and queried with
`scripts/analysis.py`. They supersede the stale table below as it is re-run.

**Current baselines: the `long` battery** (tag `newterrain-floor-100`: seeds 0-99, engine `9c6f77c2dcd0`, commit `3891865` plus uncommitted edits (dirty tree);
S1 120 s, S2 120 s, S3 180 s, S4 180 s, motor costs on, default view cone; each followed by its random Interlude of 50 trials, one pick per trial, with the
S3 and S4 pairs at least 3 elevation units apart (`interludeMinElevationDifference`); the agent scored on a copy at 0, 0.1, 0.2, 0.35, 0.5, 0.75 and 1.0 of the session).
Agents: `nearest` (rate utility within 15 s, no value knowledge), `oracle` (the same actor with the true values) and `learner` (delta-rule critic on additive
RBF features, `ConstantPrior(0.1)`). Lead = paired mean difference to `nearest` in reward points ± se, split into quality (better bushes) and efficiency
(more fruits); accuracy is the final Interlude accuracy; `auc` is the chance-corrected area under the learning curve (1 = perfect from the start) and `t80` the
fraction of the session at which accuracy first reaches 0.8:

| Session | `nearest` total | Oracle lead | Learner lead | Learner quality / efficiency | Learner final accuracy | Learner `auc` | Learner `t80` |
|---|---|---|---|---|---|---|---|
| S1 (120 s) | 383 | +141.3 ± 4.6 | +80.0 ± 4.9 | +102.3 / -22.3 | 0.90 | 0.60 | 0.36 |
| S2 (120 s) | 353 | +209.2 ± 5.7 | +91.9 ± 5.8 | +108.2 / -16.3 | 0.83 | 0.54 | 0.47 |
| S3 (180 s) | 860 | +223.4 ± 8.1 | +145.4 ± 9.6 | +181.8 / -36.5 | 0.86 | 0.50 | 0.55 |
| S4 (180 s) | 1260 | +188.5 ± 8.6 | +109.5 ± 8.9 | +164.7 / -55.2 | 0.88 | 0.51 | 0.55 |

`nearest` stays at chance in every Interlude (0.49-0.51); the oracle is at 1.00. Both agents earn their lead through quality; they take fewer fruits
than `nearest` (the oracle gives up 89-155 points of efficiency, the learner 16-55). Reading it: S3 and S4 are the slowest to be learned (`t80` 0.55 against 0.36 and 0.47). **What changed against the earlier record
`newterrain-long-100`** (engine `b53c58237da4`, S3/S4 Interlude pairs unconstrained): the reward columns are identical (the floor only changes the Interlude
pairs, and the same worlds and seeds were used); S1 and S2 Interlude numbers are identical; S3 `t80` 0.59 to 0.55 with accuracy 0.86 unchanged; S4 accuracy 0.90 to 0.88,
`auc` 0.57 to 0.51 and `t80` 0.42 to 0.55, so the floored S4 pairs are a little harder for this learner (the cause is untested: a pair that differs in height need not differ much in reward, since moisture is the weaker weight there). Figures: `results/newterrain-floor-100_main_{reward,advantage,interlude}.png` (gitignored). **These supersede the
old S3/S4 numbers anywhere in this file or the database: every S3 and S4 record made before the terrain change (frequency 0.6, elevation 20) or before the
floor has a different environment hash and is not comparable.** The two earlier 100-seed S3/S4 battery records (`newterrain-long-30`, `newterrain-long-100`)
are kept in the database for comparison.

**`s1-90s-learning`** (first 100-seed run on a clean tree: commit `f3f5606`, engine `282a3fe3d692`; S1 at its design 90 s, motor costs on,
default view cone, seeds 0-99; random Interlude with 50 trials and 20 samples per trial; Interlude scored on copies of each agent at
0, 10, 20, 30, 45, 60, 75 and 90 s). Total reward, mean ± se, paired difference to `nearest` ± se, and Interlude accuracy at the end of the session:

(In this table `nearest` is the old full-map agent (`ec2396541b09`) and `delta_rate_10` has the old neutral prior: both names now build different specs, so select them by id.)

| Agent | Total | vs nearest | Interlude accuracy at 90 s |
|---|---|---|---|
| `nearest` | 289.6 ± 3.7 | , | 0.50 |
| `delta_rate_10` (delta-rule critic, additive RBF features, neutral prior, full memory) | 335.2 ± 3.4 | +45.6 ± 4.1 | 0.91 |
| `greedy_rate_10` (oracle) | 399.8 ± 2.3 | +110.2 ± 3.9 | 1.00 |

Learning curve (STALE: taken before the mid-visit checkpoint fix, which moves checkpoints up by about 0.4 points on average, and before bush ids were shuffled; re-run to refresh) (Interlude accuracy of the learner against training time; the 95% interval is about ±0.01 to ±0.03): 0.50 at 0 s, 0.62 at 10 s,
0.76 at 20 s, 0.82 at 30 s, 0.86 at 45 s, 0.89 at 60 s, 0.90 at 75 s, 0.91 at 90 s; `nearest` stays at chance and the oracle at 1.00 throughout.
The learner closes 0.39 ± 0.04 of the nearest-to-oracle gap per seed in total reward. Its reward lead over `nearest` (cumulative-reward advantage)
is about zero until roughly 28 s and then grows at close to the oracle's slope, so the Interlude shows it knowing the value function (0.76 at 20 s)
before the reward shows it. Figures:
`results/s1-90s-learning_{learning,cumulative,advantage}.png` (gitignored). With one relevant feature (S1) a good learner
should reach the oracle's accuracy, so 0.91 leaves room for stronger critics. The earlier 10-seed and dirty-tree trials (`first-s1-90s`,
`rate-trial`, `learning-trial`) are superseded by this run.

## Historical: simulated agent baselines (preliminary, STALE) and the old next-steps list (moved from SCIENCE.md, 2026-11-19)

**Superseded by:** the patch-foraging benchmarks on the tiles world (`scripts/patch_foraging.py`, `docs/pilots/agents.md`, SCIENCE.md "Pilot experiments") and by the removal of the S-sessions. These numbers were already stale when written (speed 5, 0.5 s per fruit, 140 trees).

**Superseded by the battery table above** (view-cone agents, the current terrain, motor costs, the speed and harvest rate of the current build). The table below is kept only for the full-information reference agents (`greedy_rate_15`, `plan_beam`), which the battery does not run; its `nearest` is the old full-map agent and its S3/S4 columns are for the old terrain.

**These numbers were computed before the speed, harvest-rate and map-size changes** (speed 5,
0.5 s per fruit, `worldHalfExtent` 200 with ~140 trees; session durations as in the table below). Player speed is
now 7.5, fruit harvest 0.25 s (since 0.2 s; 0.05 s in Interludes), and the map ~5× larger in tree count, so the table, the
percentages and the "stops per session" notes do not describe the current build. Baselines are
re-run on request only, not after every change.

Reward per session for three reference agents with a known map, run on
the same worlds (seeds 0–99, `python scripts/sim.py <S> --seeds 0-99 --agents
nearest,greedy_rate_15,plan_beam --baseline nearest`) at each session's own
duration. Mean ± standard deviation across seeds; "vs nearest" is the paired
difference ± SE. Rewards include the fruit noise (`rewardStd` 0.3 when these were run; now 0.6 and the rewards rescaled, so they are stale).

| Agent | What it knows / does | P (60 s) | S1 (90 s) | S2 (120 s) | S3 (120 s) | S4 (150 s) |
|---|---|---|---|---|---|---|
| `nearest` | nothing about value; walks to the quickest-to-reach bush, harvests it empty, repeats | 95.4 ± 25.0 | 167.7 ± 32.8 | 202.8 ± 42.4 | 332.3 ± 38.9 | 608.9 ± 48.9 |
| `greedy_rate_15` | full map and true `R_bush`; goes to the bush with the best expected reward per second (walk + harvest) among those within 15 s of walking; no planning | 152.4 ± 12.8 (+57.0 ± 2.8) | 231.3 ± 16.2 (+63.6 ± 3.5) | 328.5 ± 22.6 (+125.8 ± 4.6) | 402.9 ± 25.1 (+70.6 ± 3.8) | 687.6 ± 38.3 (+78.7 ± 5.7) |
| `plan_beam` | full map and true `R_bush`; plans the whole route (beam search, width 300), whole-bush harvesting, no reward noise in the plan | 166.5 ± 9.1 (+71.1 ± 2.6) | 251.3 ± 12.1 (+83.5 ± 3.3) | 354.5 ± 15.9 (+151.7 ± 4.4) | 438.3 ± 17.6 (+106.0 ± 3.8) | 748.4 ± 29.9 (+139.5 ± 4.9) |

Relative to `plan_beam`: greedy gets 91.5% / 92.0% / 92.7% / 91.9% / 91.9%
(P/S1/S2/S3/S4) and nearest gets 57% / 67% / 57% / 76% / 81%. **The value of
knowing the reward function shrinks in S3 and S4**: with more relevant features
and larger summed weights, even a blind nearest-bush forager reaches 76–81% of
the ceiling, so the incentive to learn the mapping is weakest in the sessions
that are hardest to learn. Worth watching in pilots (a lower-weight or
higher-contrast design, or steeper reward dependence, would restore it).

Notes for reading these numbers:
- **`plan_beam` is a near-optimal ceiling for expected reward, not the strict
  optimum.** The exact branch-and-bound planner (`plan_exact`, 11–28 s per
  world, 1.3–3.0M search nodes) proved optimality in 23 of 24 worlds tested
  (12 seeds each of the earlier 60 s S1 and S2 — the former S1 is now P; the other hit its 3M-node cap). The beam planner
  was within 0.05% (S1) and 0.13% (S2) of the exact planner's expected reward,
  found the exact optimum in 19 of those 24 worlds, and never beat it. Neither
  uses partial harvesting (leaving a bush early) or the realized fruit rewards,
  so a clairvoyant agent could still do slightly better.
- **Stops per session.** In the 60 s practice session the best route visits 6–7
  bushes (5 s to harvest each, ~3.4 s average walk between neighbours), so the
  choice is which few bushes to spend the session on, not a long tour; the
  longer sessions scale roughly with duration (~10 stops at 90 s, ~16 at 150 s).
- **Greedy is sensitive to its scoring rule.** Value-only greedy (best
  expected reward within a walking-time radius, ignoring harvest and travel
  time) beat `nearest` at a 5–10 s radius but fell below it at 20–30 s;
  rate scoring is insensitive to the radius from 10 s up (it is worse at 5 s).
- **These are full-information agents.** None learns the reward function, so
  they bound what a learner could earn but are not models of participants.
- **Engine assumptions** (see `docs/DECISIONS.md`): straight-line walking to
  the edge of harvest range, no regrowth, facing time and canopy collisions
  ignored, decisions at fruit boundaries, per-fruit rewards pre-drawn from the
  seed. Re-run the baselines after changing spacing, jitter, speed, session
  length, fruit count or reward weights; all of these move them.

The project is at the platform-building stage: hypotheses are unwritten, no
pilot has been run, and no analyses exist. When analyses exist, reference
them here (path to code/notebooks; abandoned analyses with a pointer to an
`archive/HISTORY_*.md`-style entry, as in evidence_integration).

Next steps and open TODOs (details in the sections they live in): **re-run every peek-and-leave result (`peek`, `curious_peek`, `gp_peek`,
`gp_curious_peek`, the `scan-peek` and `scan-delta-peek-margin` populations) on the fixed code: the first version walked back to the bush it had left, so the
recorded results measured that loop and are invalid (DECISIONS, "Exploration policies"); re-record the roster, the scans and the matched-critic comparison on a clean
tree and then write the results into this file;** restore the design session durations
(temporarily 15 s) and retune them for the faster pace; rebalance rewards/world/timing so the blind `nearest` agent stays
clearly worse than `greedy`/`plan_beam` in S3–S4; re-run the full-information reference baselines (the battery table above covers `nearest`, `oracle` and `learner`); revisit the moisture-to-height
coupling; decide and build S5 (interacting pair plus additive feature); for the Interlude, the prediction (reward-estimate)
mode, analysis code, a simulated-learner agent to calibrate stops-to-learn and Interlude length, and a freshness check on
its generated files; a participant-ID screen; and writing the hypotheses down.

## Historical: the Interlude parts of the agent ladder (evaluation of a frozen critic on forced-choice trials) (moved from SCIENCE.md, 2026-11-19)

**Superseded by:** the cleanup of 2026-11-14: the simulator's Interlude evaluation (`evaluate_ranking`, `evaluate_interlude`) and the checkpoint scores were removed with the Interlude; the battery is reward only and no ranking evaluation of agents exists yet.

- **Evaluation:** the assessment battery (`scripts/battery.py`; the `long` session durations are the default) records populations of agents, with their
  paired reward lead over `nearest`, final Interlude accuracy and learning-curve area; the Interlude choice is greedy for every actor, and a checkpoint is
  the agent as it stood at that time of a full-length session. **Not built:** SSP features, a recency-weighted replay (it needs the memory to record the order
  of visits), limited or forgetful memories, and the agent list. Agreed design:

[...]

- **Interludes:** after a session the critic is frozen and carried over (no outcomes are shown in an Interlude, so humans do not learn there either), the
  agent starts a fresh memory for the Interlude's own bushes, and both bushes of each trial are shown to it as observed, whatever its sensor (the trials are
  built so both are in view; the Interlude tests what was learned, not perception). The actor then picks between them greedily by its own utility (whatever its choice rule), repeated enough times to
  estimate accuracy; scored by a separate function (correct choices
  overall and by trial type, and the hidden bonus). The Interlude an agent faces is generated by `scripts/interlude.py` for the same world seed
  (`generate_interlude(..., seed=)`), with the same search and trials the game uses, so it is what a human sees on that world; if more or different
  trials are needed to separate agents, the change belongs in the human Interludes as well, not in a simulation-only variant.

## Historical: open questions of the S1-S7 era (spatial balancing, ABAB, ladder items, legacy machinery, Interlude parameters, moisture) (moved from SCIENCE.md, 2026-11-19)

**Superseded by:** the spatial balancing (`spatialBalance`, `spatial.py`) was replaced by the pool-and-placement worlds (DECISIONS, "Bush generation: a pool of bushes, then a placement", "The `balanced` placement"); the ABAB alternation is archived (`archive/abab/`); the ladder, the Interlude and the moisture-paying sessions were removed on 2026-11-14; participant IDs exist since the online database (`docs/ONLINE_DATA_PLAN.md`). The "Reward-noise stream" bullet that sat between these (resolved) is kept in SCIENCE.md, "Data".

**Status (2026-11-05):** the sessions, terrain, durations and spatial balancing described under "Session structure" replace the earlier S1-S5 build. Several items below refer to that earlier build (the old S5 structure,
moisture as a reward feature in S3 and S4, the terraced-terrain TODO, the baselines "STALE" above and in the agent ladder) and are kept as history; they have not been re-checked against the new sessions.

[...]

- **Spatial evenness of the reward (built 2026-11-05, on for the ladder).** *Problem:* attributes are drawn independently of position, so with about 700 bushes the rewarding ones cluster by chance and a
  lucky participant can find a rich cluster and exhaust it; the later explore/exploit and patch-foraging experiments need that to be a design variable, not luck. *Method* (`scripts/spatial.py`,
  `SessionConfig.spatialBalance` Off / Tiles / TilesAndSwaps; `ladder.py` sets TilesAndSwaps on every session): the (shape, colour, random value) records are dealt to other positions (the marginal
  distribution of every attribute and of the reward is unchanged), coarse tiles first and each tile an even interleave of the reward quantiles, then swapped between bushes to lower a patchiness cost
  to a target of 0.4. *Scales:* tiles and disks of 40, 60 and 120 world units (3, 6 and 24 bushes per disk; the lattice spacing is 18). Larger scales are left out because a random world is already even
  there: the spread of disk means, in units of the bushes' own spread, is 0.69, 0.56, 0.44, 0.31 and 0.15 at 30, 45, 60, 120 and 240 units, and optimising at 60, 120 and 240 (the first version) cut the large
  scales to 0.03 to 0.12 but left 0.61 at 30 units; optimising at 40, 60 and 120 gives about 0.56, 0.40, 0.21 and 0.09 at 30, 45, 60 and 120. *Metrics:* the spread of disk-mean reward over its random-assignment
  null (1 = random, lower = more even), the same for the top decile, Moran's I, the most top-decile bushes in a disk, and the largest cluster of top-decile bushes; no simulated forager is involved.
  *Measured* (`scripts/spatial_report.py`, 20 seeds, practice, S2, S5, S7; cost 1 = a random world): as drawn 1.00 to 1.03; **the most even of 5 random seeds 0.91 to 0.94; tiles 0.72 to 0.74; tiles plus swaps
  0.40**; the largest top-decile cluster goes from 4.3 to 5.0 bushes to 2.6 (tiles) and 1.8 to 2.0 (swaps); local spread ratios at 40, 60 and 120 units about 1.0 (random), 0.9, 0.8 and 0.7 (tiles) and 0.67,
  0.47 and 0.25 (swaps). A seed search recovers only a small part of what the tiling does. *Side effect:* neighbours become negatively correlated (Moran's I about -0.2 for tiles and -0.4 for swaps at 22 units,
  against 0 for a random world): a rich bush tends to have poorer neighbours, which is the evenness itself and also a regularity a participant could in principle notice; a lower target makes it stronger
  (target 0.3 at these scales gives about -0.6). *Open:* the target (0.4 is a first guess), whether the same scales suit the later patch-foraging experiments, and how visible the regularity is to participants.

[...]

- **ABAB feature sets: what was tried (2026-11-05).** *Aim:* reduce carryover between sessions (a participant who learns that yellow or tall pays should not be helped or misled in the
  next session) by alternating two complete looks. *Built:* two hue-only colour ramps at one lightness (`warm_arc`, `cool_arc`: lightness fixed so it is never the reward axis), two
  one-dimension shape sets (`height_only`, `width_only`), a start variant per participant (hash of the ID) with Default, Abab, Baba and Counterbalanced designs, per-variant
  session assets generated from templates, a rounded-cylinder ("capsule") canopy, and a quick-test mode. *What a playtest found:* (1) hue-only ramps give small steps (about 4 to 5 per
  10% of the range, against 9 for plasma) and are effectively unreadable for red-green or blue-yellow colour-blind participants, so they would need a colour-vision screen; the
  first cool arc (120 degrees) was too hard to tell apart and was widened to 165; (2) a stretched ellipsoid changes its crown sharpness as it changes height or width, so a
  "height-only" set still read as a change of shape, which led to the capsule form (a constant rounded crown); (3) the capsule needed its texture mapping, fruit scatter (a
  lattice shows as a spiral) and collider rewritten before it looked natural; (4) the default design looked better overall to the PI. *Open concerns that were not tested:* absolute
  height or width depends on viewing distance (an aspect ratio does not), both sets grow to the biggest bush at the high end (a "bigger is better" prior can carry over), tall bushes are
  seen from farther away, the two sets' discriminability was never measured, and the occlusion and visibility models still treat every bush as an ellipsoid. *Cheaper ways to
  reduce carryover* that were discussed and not tried: randomise which end of a feature pays per participant or session, alternate only the colour ramp, and measure the carryover first
  (`human_analysis.py carryover` and `decay`). *Archived 2026-11-06:* the code is in `archive/abab/` (README there; `removal.patch` reverses the removal). *To revive it:* restore it, regenerate the files with `build_sessions.py ... --wire`, counterbalance the start variant, match the two sets'
  discriminability, and screen for colour vision.

[...]

- **Session structure (2026-11-05):** open items are in "Session structure" above: the matching of reward across sessions (and what "ceiling" means),
  hints against no hints, the counterbalancing of the colour and shape order, session durations, and the Interlude's trial count for the 2-D sessions. The
  later experiments are designed in DECISIONS, "Historical: the planned experiments FN, RW, FI, PL, PA" (reward sparsity, patch leaving, patch assessment; priors and unlearning is not designed yet); they need the terrain and carry-over machinery
  (terraced moisture; same-features-in-successive-sessions, the opposite of the ABAB alternation), so both are kept.

[...]

- **TODO(PI): clean up the machinery for the old pilot configurations (later; keep it until then).** The pre-ladder sessions (P, S1 to S5 as they were:
  moisture-paying, continuous or terraced terrain, bumps) live on as `scripts/legacy_sessions.py` with `scripts/fixtures/legacy_S3-S5.asset`, the
  `LEGACY_NAMES` aliases in `world.py`, the pilot-era analyses keyed on the old names (`idle_analysis`, `human_gap`, `prior_carryover`, `carryover_decay`,
  `human_analysis`), the old agent battery sessions (S1 to S4), and the moisture-paying and bump code paths of the generators and `FIELD_DEFAULTS`. Most of it can
  go once nothing needs the pilot data or those worlds. It is kept on purpose for now: small checks on the old data, and the generator tests that pin the old
  rules. When it goes, take the tests that use `legacy()` with it and re-check `docs/DECISIONS.md` for what each piece was for.

[...]

- **TODO(PI): rebalance so `nearest` stays clearly worse than `greedy`/`plan_beam` in every
  session.** In the baselines below the blind nearest-bush forager reaches a large share
  of the planner's score in S3 and S4 (76% / 81% at the original speed and harvest rate), so the
  payoff for learning the mapping is smallest in the sessions that are hardest to learn.
  Levers: reward weights/contrast (including making the optimum steeper), world attributes
  (spacing, bush density, attribute distributions), session timing, harvest rate and
  movement speed. Re-run the baselines after each change. Deferred: not yet decided.

[...]

- **S5 reward structure (earlier build, superseded 2026-11-05):** was a Gaussian bump plus moisture; S5 is now a weighted linear mixture and the bump is S7's (see "Session structure"). The new sessions are untested with people.

[...]

- **Participant identity:** sessions are keyed only by a generated
  `sessionId`; no participant ID is collected yet (planned).

[...]

- **Interlude files can go stale (now caught by a test).** Unity warns when a *session's* world file no longer matches its
  `SessionConfig`, but not for an Interlude's `*.interlude.json`. `scripts/test_interlude.py::test_committed_interlude_file_is_fresh`
  regenerates each Interlude from the current assets and fails when the committed file differs (re-run `scripts/interlude.py`);
  `run_tests.py` runs it whenever a session or Interlude asset or an `.interlude.json` changes. Unity itself still gives no warning, and
  the session `.world` files have no such test (Unity's startup check covers them).
- **Interlude parameters are untuned:** trial counts (3 practice, 20 otherwise; the 5-point bonus per correct choice was not rescaled when the count went from 5 to 20), the Interlude walking speed (15), the 10 s limit (with a
  ~1 s walk and 0.5 s harvest), the bush distance/bearing, and the stimulus mix. The Interlude uses the session's own
  terrain, so participants may recognise regions (a spatial-memory confound); the harvested bushes are gone and the
  pairs straddle elevation boundaries, which should limit it. The instruction texts are first drafts.

[...]

- **TODO(PI): revisit how moisture maps to height** (and ground colour) after seeing the
  terraced terrain in play, to get good visual and reward variance: the current linear
  `(1 − moisture) × elevation` coupling, the 4 levels, the ramp and residual settings, and
  moisture's now larger reward spread (std 0.16 → 0.30) may all need adjusting.

[...]

- **Moisture is spatially structured**, so moisture-based reward creates
  location-dependent reward gradients (foraging by region, not just by
  inspection) — possibly a feature, possibly a confound for S3/S4. In the terraced sessions
  this is much stronger: neighbouring bushes share a moisture level, so moisture is largely a
  regional choice (find a good plateau and stay), raising the exploit share and lowering
  planning demand, and it is strongly confounded with position. Likewise
  shape and color are independent of position, moisture is not.


## Historical: the planned experiments FN, RW, FI, PL, PA (moved from docs/EXPERIMENTS.md, 2026-11-19)

Status when moved: history. Nothing here is in the game. The plan of five single-variable experiments (written 2026-11-06, see "Experiments split by question (2026-11-06)" above) was superseded on 2026-11-14 by one experiment, `FOR`, in a world of hexagonal tiles that varies the reward function and the spatial arrangement together, with ranking sets played in place and both harvesting and the rankings paying. The cleanup of 2026-11-14 deleted FN, RW and FI (generators, screens, assets, tests; git tag `pre-cleanup` has them), the old tutorial and the Interlude. DECISIONS, "Historical: the planned experiments FN, RW, FI, PL, PA" was deleted on 2026-11-19 after this entry was written; its text follows (the RW build-plan phases, which were executed, are summarised) as the record of the single-variable designs, the screening numbers behind them, and a source of ideas for FOR's later sessions. Items marked TODO were never decided. Sections referring to `interlude.py`, `spatialBalance`, `server_admin.py`, `featureCoverage` and the like name code that no longer exists.

#### Why the experiments are separate

The `CF` ladder (S1 to S7) changes three things at once: the number of rewarded features, the nonlinearity of the mapping, and the
interaction between features, and it changes duration and practice along with them. Each experiment below varies one family of
things and holds the rest fixed, and the later two ask different questions altogether (scarce reward, foraging policy).

| Experiment | Code (planned) | Question | Reward functions |
|---|---|---|---|
| Learning with more rewarded features | FN | How do visible and rewarded feature numbers, and weak weights, change learning? | linear, one to three features |
| Learning with sparse rewards | RW | How do narrow peaks, and a local against a global maximum, change exploration? | Gaussian bumps in one or two features |
| Learning with feature interactions | FI | How does non-additive structure change learning? | additive, sigmoid products, tilted bump |
| Patch leaving | PL | Do people leave clusters of bushes efficiently, given travel and contrast? | easy: linear in one feature |
| Patch assessment | PA | How do people judge a cluster's value and decide when to leave? | additive, two features |

Codes are provisional (the assets, folders and database keys use them; renaming one means renaming those, see DECISIONS,
"Experiments"). The existing `CF` ladder maps onto the first three: S1 to S3 and S5 are cases of FN, S1, S2 and S4 to S7 are cases of RW
(single peak) and FI (S6, S7).

#### Conventions shared by the experiments

- **Instances.** A session is an instance drawn from a pool: its own world seed and its own draw of the reward function's features,
  directions, positions and weights, so a participant never replays an answer. A pool is generated in Python (`scripts/world.py`,
  `scripts/interlude.py`) like today's worlds. The size of a pool, and how many instances each participant sees, are open in each
  experiment.
- **Order.** A short ease-in first (the simplest cases, simple to complex), then the later instances intermixed in random order, so
  complexity jumps around and participants cannot assume the next session is harder. Counterbalancing across participants is not settled.
- **Hints.** Where a hint is used it says which features matter in the early sessions; later sessions have no hint about the structure
  (what is discovered is part of what is measured). The patch experiments give no hint about the reward function.
- **Sparsity** (RW, FI): the fraction of the feature interval (one feature) or plane (two features) whose reward is in the top x% of
  the reward range (x to be decided). It puts sessions of different dimension on one scale. The bushes are assigned so that they cover
  the feature space evenly, so it carries over to the bushes. FI matches it across types.
- **Matching.** The best bush's reward and the per-fruit noise (`rewardStd`) are matched across the types that are compared, unless
  the noise is the variable.
- **Moisture** is decoration (weight 0) except where FN makes it the third feature (an open question there). Elevation and moisture
  mark tiles in the patch experiments.
- **Knowledge state** (PL, PA): never told. It is inferred from the progression of a participant's bush choices (when they begin to
  track the true values).
- **Efficiency** is the reward collected relative to an oracle that knows the reward function and follows the marginal value theorem
  in the same world.
- **Simulated agents** (`scripts/agents.py`, the battery) screen instances for difficulty and calibrate durations before any
  participant plays.

Open items that cross experiments: the Interlude today picks pairs by reward gap, and FN, RW and FI each need typed or per-feature
pairs (below); `spatialBalance` evens the reward over the map, which the patch experiments need off (or applied inside tiles) and
a moisture-paying reward does not support; session durations and Interlude trial counts wait for measured Interlude timing; the
bonus design for sparse sessions.

---

#### Learning with more rewarded features (FN)

1. **Display name:** feature number (FN)
2. **Hypothesis:**
   1. Visibly varying features that do not influence reward slow the discovery of the relevant features slightly.
   2. Increasing the number of rewarded features slows learning much more and lowers the probability of learning the true value function.
   3. The probability of learning to evaluate a rewarded feature (at a nonzero value) is proportional to its weight in the reward function
      (relative to the other feature weights and the per-fruit noise).
3. **Experiment:**
   1. *Features and terms.* Shape, color and moisture are the three attributes a bush can vary in. A feature is *visible* if it varies
      across bushes, and *rewarded* if its weight is nonzero. All mappings are linear. The direction of each feature's mapping (which end
      pays) and which features pay are drawn per instance. Bushes sit on a hexagonal lattice, and reward density is roughly uniform in space.
   2. *Instances.* Each session is an instance drawn from a pool, with its own world seed and its own draw of weights and directions, so a
      participant never replays the same world.
   3. *Baseline sessions: one feature pays, one to three features are visible.* The hint names the features.
      * One visible feature, and it pays. Goal: find the better end of the spectrum. Hint: feature X determines reward.
      * Two visible features, one pays. Goal: find which one, and the better end. Hint: one of feature X or Y determines reward.
      * Three visible features, one pays. Goal: find which one, and the better end. Hint: one of X, Y or Z determines reward.

      These are short, with few repeats and few Interlude trials. They measure the cost of perceptual variance when only one feature pays.
   3a. *Intermediate sessions: at least two features are visible and two of them pay, with equal weight.* These are of intermediate length and
      measure more complicated hypothesis testing and search.
      * Two visible features, both pay. Goal: find both better ends at once. Hint: both of the features X and Y determine reward.
      * Three visible features, two pay. Goal: find which feature does not pay, and the better ends of the other two. Hint: two of the three features determine reward.
   4. *Weighted sessions: three visible features, all of which can pay.* These are long, with more repeats and more Interlude trials.
      * Three randomized weights sum to one, and a variety of weight breakdowns across the three features is simulated to get broad coverage
        of the complexity and threshold space.
      * Goal: find the relative weights. Hint: all three features matter, but some matter more than others.
      * **TODO:** how to distribute the normalized weights so that they cover the weight space in a way that makes hypothesis testing
        straightforward. Considerations so far: express a weak feature's strength in noise units (its weight times its range of values, over
        `rewardStd`); joint sampling of the two weak weights over a grid including zeros against a one-parameter family such as (1, r, r²); a
        fixed strongest weight against a fixed total; how many instances a participant sees from a larger pool; whether to adapt the weights
        to a participant's previous Interlude.
   5. *Order (PI, 2026-11-09).* One pass through the cells in order: row 1 (one rewarded feature; one, two, three visible), row 2 (two rewarded;
      two, three visible), then the first weighted session. The remaining iterations of every cell follow in a random order across the whole set.
      Within a cell the iterations are counterbalanced over the features (each feature pays, or is the idle one, once; each visible pair once).
   6. *Status (2026-11-09).* Built as `scripts/design/FN.py` with provisional numbers: each of the five baseline cells (V visible, R rewarded:
      (1,1), (2,1), (3,1), (2,2), (3,2)) is played 3 times, plus 6 weighted sessions (3,3), 21 sessions in all. The weak weights use the stand-in family
      (1, r, r²) for r = 1, 0.7, 0.5, 0.35, 0.2, 0.1 over a random ranking of the features (the tiling of the weight space is still the TODO above).
      Duration (PI): 60 s at (1,1) plus 15 s per extra visible feature and 30 s per extra rewarded one, so 60, 75, 90, 105 and 120 s for the baseline cells and 150 s
      for the weighted sessions (about 37 minutes of play, Interludes not counted). Interlude trials (PI): 5, 10 and 20 for one, two and three rewarded features (20 = 2 repeats, 2 per-feature trials) for weighted.
      Durations and trial counts wait for measured Interlude timing. Moisture is the third feature (flat, single-coloured ground where it is not
      visible). See DECISIONS, "FN built on the new generators".
4. **Analysis:**
   1. Point trajectories of reward against time in each session. The rate and curvature of increase show performance and periods of learning.
   2. Interlude choices can be analyzed to estimate a participant's feature weights, and hence how well they learned the true value function.
   3. A detection curve: the probability that a weak feature is learned, against its strength in noise units, as a mixed model with a
      random effect per participant.
   4. Baseline sessions compared with each other for the effect of perceptual variance on learning speed and top performance.
   5. Weighted sessions compared with the baselines for the effect of the rewarded-feature breakdown on learning speed and top performance.

---

#### Learning with sparse rewards (RW)

1. **Display name:** reward sparsity (RW)
2. **Hypothesis:**
   1. When the feature-to-reward mapping is sparse (only a narrow range of feature values pays well), people explore longer and earn
      fewer points.
   2. With two peaks, a local and a global maximum, people are more likely to settle on the local one. This should be more likely when the
      peaks are narrow, far apart or close in height, or when per-fruit noise hides the difference between them.
3. **Experiment:**
   1. *Features and terms.* Shape and color always vary across bushes. In every session the reward is a Gaussian bump, or a sum of two bumps,
      over the features that pay. The other feature, if any, is decoration. Bushes sit on a hexagonal lattice, and reward density is roughly
      uniform in space. A *peak* is one bump of the reward function. The *global maximum* is the higher peak and the *local maximum* is the
      lower one.
   2. *Sparsity* is defined in feature space (see "Conventions"): the fraction of the feature interval or plane whose reward is in the top x%
      of the reward range. The value of x is to be decided. A narrow 2D bump with the same width as a 1D bump covers far less of its space,
      so width alone is not comparable across the two.
   3. *Instances.* Each session is an instance from a pool, with its own world seed and draw of parameters. Peak positions are drawn away
      from the ends of the feature range, since a peak at an edge behaves like a linear mapping. Which feature pays in the one-feature
      sessions is drawn per instance.
   4. *Session types, from simple to complex.* The number of peaks and the number of features that pay together set the difficulty, so
      session length grows with it.
      * One peak, one feature pays (the other feature is decoration). Short. Goal: find the best spot on the spectrum.
      * One peak, both features pay (one 2D bump). Medium. Goal: find the best spot in the plane.
      * Two peaks, one feature pays (two 1D bumps with a local and a global maximum). Medium to long. Goal: find the best peak, not just a
        good one.
      * Two peaks, both features pay (two 2D bumps with a local and a global maximum). Quite long, to encourage continued exploration.
        Goal: find the best peak in the plane.
   5. *Parameters that vary across instances* in the two-peak sessions: the sparsity (peak width), the separation between peaks (in units of
      width), the height ratio of global to local, and the per-fruit noise (`rewardStd`). The two-peak sessions have more repeats and more
      Interlude trials than the one-peak sessions.
   6. *Order and intermixing.* The two one-peak sessions come first, from simple to complex. The two-peak sessions follow, in a random order
      of their parameters, with the one-feature and two-feature types mixed.
   7. *Hints.* The hints of the one-peak sessions say which features matter. The first two-peak session of each type (one with one feature
      paying, one with both) says that there are two types of valuable bushes. Later two-peak sessions have no hint about the structure.
      Participants then cannot count on the hint, and what they carry over from the hinted sessions is part of what we measure.
   8. **TODO, distribution of the peak parameters.** This needs careful thought to cover the parameter space evenly and to give differences
      we can analyze: sparsity, separation in width units, height ratio and noise; how many instances each participant sees from the pool;
      and how to separate the effect of the parameters from the effect of fading the hint.
   9. *Other open items.*
      * Session durations and Interlude trial counts for each of the four session types (these depend on measured timing).
      * Bounds on the width. The narrowest peak must still hold enough bushes, and be wide enough that neighbouring feature values are visibly
        distinguishable. The world generator needs to guarantee a minimum number of bushes near each peak.
      * Earnings. Sparse sessions pay little to a participant who never finds a peak, so the bonus design needs a check.
      * Typed Interlude trials. The Interlude today picks pairs by reward gap. This experiment needs typed pairs: global against local, local
        against the median bush, global against the median, and a valley bush, so we can read the preference order.
      * Screening instances with the simulated agents, to check that a greedy agent really is trapped by the local peak and an exploring one
        is not.
4. **Analysis:**
   1. Point trajectories of reward against time in each session. The slope and curvature show learning, and the time of leaving a peak shows
      the explore/exploit trade-off.
   2. Interlude performance by trial type and by parameters: does accuracy on global against local depend on sparsity, separation, height
      ratio and noise? Read the learned preference order across the median, local and global bushes.
   3. Dynamics of the explore/exploit transition: change points in the visit sequence, the spread of visited feature values over time, and
      the time and rate of settling.
   4. Trapping: the share of late harvests in the local peak's neighbourhood, and whether participants who visited both peaks ended on the
      global one.
   5. Per-fruit noise: how the noise level changes exploration and trapping, in a mixed model with the other parameters and a random effect
      per participant.
   6. Hinted against unhinted sessions, and the instance index as a covariate, to see whether people learn to expect more than one peak.

5. **Build plan (2026-11-10), executed.** RW was built like FN: a design module `scripts/design/RW.py` that `build_experiment.py RW` turned into session and Interlude assets, worlds, Interlude files and instruction texts. Phases done: the decisions below; the peak model (`scripts/rw_peaks.py`, DECISIONS "RW peak model"); plane coverage (a `world.py` assignment stage, DECISIONS "RW plane coverage"); the agent screen (tag rw2, 38,340 instances, DECISIONS "RW screening"); typed Interlude trials; the design module and build; a development build was deployed. All of that code was deleted on 2026-11-14 (tag `pre-cleanup`). Not done: the publish and pilot step. No data-format change was needed (the Interlude trial `type` strings were new values of an existing text column).
   * *Decisions (PI, 2026-11-10):*
     * The sparsity measure is taken at x = 10, 20 and 30 (the fraction of the feature interval or plane whose reward is in the top 10%, 20% and 30% of the reward range); an
       instance reports all three. **TODO (confirm): whether the three x are three thresholds at which every instance is measured, or three target sparsity levels of the pool.**
     * The pool: one instance of each session type for now; how many instances in all, and how many of each type a participant sees, are decided later.
     * The margin from the ends of the feature range: wide enough that the reward visibly declines between a peak and the feature extreme. Confirmed, as operationalised: a peak's
       centre is at least about 1.5 spreads from each end, so the reward at the nearer extreme is at most a third of the peak's height.
     * The prerequisite is the tutorial, for now.
     * `rewardStd` is constant (the same in every RW instance), for now.
     * Decided in phase 3: every peak of a built world holds at least 5 bushes in its top-10% region, and the narrowest peak is expected to hold 10 (the draw then gave at least 7 in 300 placements). In spread that is 0.016 for a one-feature peak and 0.147 for a two-feature one at 700 bushes; the one-feature figure is far below what a person can tell apart, so the perceptual bound on the width (phase 4) will be the binding one there.
     * The bonus rule is the same as everywhere else (bonus per point, a fixed payment for the time). A participant who never finds a peak earns almost no bonus; that is accepted
       for now. Considered and not chosen: a guaranteed minimum bonus per session, a bonus on the share of the best possible points, a small baseline reward everywhere (it would change
       the sparsity design).
   * *No change to the data format is expected:* the world files, the session rows and the database tables stay as they are; the Interlude trial `type` strings are new values of an
     existing text column.

6. **Session plan, draft v8 (2026-11-10; nothing here is built; v7 plus the rw4 crossing screen).** Built like FN: cells with an `iteration` index in their `design` record (so the reduced-run `repeats` knob works), a first pass
   through the baseline cells in order, then the rest in a random order, one world seed and one random draw of the peaks per instance (which feature pays in a one-feature session alternates over the
   instances), hints per cell type, Interlude trial counts by type. **Sparsity is the share of all the bushes that pay at least 70% of the best bush** (about 7 good bushes per percent in a world of 700);
   **in a two-peak session it is the total, split equally over the two peaks**. A peak's spread follows from its share (share / 1.69 for one feature, sqrt(share / pi) / 0.844 for two). FN covers the number
   of features, so the sparsity scan (S) and the separation crossing (T) use two features only; the one-feature sessions are only in the baseline (B). **Discovery is reported strict** (PI, 2026-11-10): a
   fruit from a bush in the global peak's top-10% region, at least 90% of the best bush's value; **lenient** is the top-30% region (at least 70%). A **person** is taken to be 2 to 3 times slower than the
   agents: the proxy is the agents' discovery at (session length) / 2 and / 3 (`rw_screen_analysis.human_proxy`).
   * *The design (16 sessions with 2 iterations of S and T; B once, the teaching sessions):* **B** (baseline, 120 s, fixed order): one and two features by one and two peaks at 15%, the two-peak ones at the
     nearest separation. **S** (one peak, two features, 180 s): 15% and 5%, 2 iterations. **T** (two peaks, two features, 180 s): **proposed (rw4): sparsity 15% and 10% crossed with the height ratio, 0.3 and 0.75, at one separation of 4.5 spreads, with the margin relaxed to 1.0 spread (the 15% cell does not fit with 1.48); 2 iterations** (v7 had 10% and 5% crossed with the separation, 3 and 4.5, at ratio 0.75). Hints: one-peak sessions name the feature(s) that pay; the first two-peak session of each feature count (B3, B4) says there are two kinds of valuable
     bush. Order: B in order, then S and T in a seeded random order. Interludes: 5 trials (one feature) and 10 (two) for one peak, 20 typed pairs for two peaks (phase 5). Every peak holds at least 3 bushes
     in its top-30% region (the guarantee replacing 5 in the top-10%; no instance needed a replacement world in rw3). Time: 44 minutes of play, at most 84 with the Interludes (trials at their 7 s cap,
     20 s per instruction screen); a participant may stop between sessions.
   * *The agents on the ladder (rw3: nearest, learner, softmax, curious; 100 worlds per cell; learner, softmax and curious pooled, 300 worlds; strict):*

     | id | features | peaks | sparsity total (per peak) | spread | length | separation | found: agents | person k = 2 | k = 3 | trapped: agents | k = 2 | k = 3 | lenient found k = 2 | k = 3 | points (agents) |
     |---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
     | B1 | one | 1 | 15% | 0.089 | 120 s | | 99% | 88% | 71% | 0 | 0 | 0 | 99% | 92% | 399 |
     | B2 | two | 1 | 15% | 0.259 | 120 s | | 90% | 63% | 46% | 0 | 0 | 0 | 99% | 89% | 530 |
     | B3 | one | 2 | 15% (7.5%) | 0.044 | 120 s | 3 | 87% | 54% | 38% | 11% | 24% | 26% | 80% | 61% | 361 |
     | B4 | two | 2 | 15% (7.5%) | 0.183 | 120 s | 3 | 61% | 35% | 20% | 17% | 16% | 13% | 75% | 65% | 437 |
     | S2F-15 | two | 1 | 15% | 0.259 | 180 s | | 97% | 81% | 64% | 0 | 0 | 0 | 100% | 98% | 805 |
     | S2F-5 | two | 1 | 5% | 0.149 | 180 s | | 72% | 41% | 24% | 0 | 0 | 0 | 90% | 73% | 431 |
     | T2F-10-near | two | 2 | 10% (5%) | 0.149 | 180 s | 3 | 65% | 37% | 27% | 24% | 27% | 24% | 73% | 55% | 560 |
     | T2F-10-far | two | 2 | 10% (5%) | 0.149 | 180 s | 4.5 | 45% | 28% | 20% | 35% | 26% | 18% | 56% | 52% | 449 |
     | T2F-5-near | two | 2 | 5% (2.5%) | 0.106 | 180 s | 3 | 50% | 25% | 14% | 22% | 14% | 12% | 61% | 42% | 385 |
     | T2F-5-far | two | 2 | 5% (2.5%) | 0.106 | 180 s | 4.5 | 40% | 22% | 17% | 23% | 13% | 9% | 48% | 32% | 331 |

     (The score of a B session is at 120 s; S2F-15 at 120 s scores 528, the same as B2, which has the same parameters.)
   * *What rw3 shows.* (1) **The discovery model holds for the one-peak cells** (agents, strict: B1 99% observed against 97% predicted, B2 90 against 93, S2F-15 97 against 98, S2F-5 72 against 74, a
     two-feature extrapolation to 5%); the **two-peak cells are lower than the model** (B4 61% against 74, T2F-10-far 45 against 74), by the trapped fraction. (2) **The three learners are
     indistinguishable again; `nearest` (blind to values) finds less when sparse (S2F-5 48% against 68 to 75) and is trapped less in the far cell** (global found 54% against 42 to 44). (3) **Trapping is
     large wherever there are two peaks** (11% to 35% for the agents) and zero for one peak. (4) **The separation matters at 10% for the agents (trapped 24% near, 35% far; global found 65% against 45%)
     but little at the people proxy** (k = 2: trapped 27% against 26%, global found 37% against 28%; k = 3: 24% against 18%, 27% against 20%; a proportion of 300 worlds has a 95% half-width of about 5
     points) **and not at all at 5%** (22% against 23%). (5) **Sparsity matters a lot for points and discovery**: S2F-15 against S2F-5, 805 against 431 points (-46%), strict discovery 81% against 41% (k = 2).
     (6) **Under the strict definition no cell reaches 85% for a person except B1** (88% at k = 2, 71% at k = 3), and the hardest cells are 14% to 28%.
   * *The crossing screen (rw4: T at 15% and 10%, separation 3 and 4.5 at ratio 0.75, ratio 0.3, 0.75 and 0.9 at separation 4.5; margin 1.0 spread; the same four agents, 100 worlds per cell; 800 instances, none needed a
     replacement; the 10% cells reproduce rw3's).* Strict, learners pooled (300 worlds, a 95% half-width of about 7 to 8 points). Trapped fraction, **agents / person k = 2 / k = 3**: 15% sep 3 ratio .75: 15 / 21 / 24%;
     sep 4.5 ratio .75: 43 / 34 / 29%; sep 4.5 ratio .3: 20 / 20 / 20%; sep 4.5 ratio .9: 46 / 37 / 28%; 10% sep 3: 16 / 19 / 16%; sep 4.5 ratio .75: 36 / 24 / 20%; ratio .3: 6 / 8 / 8%; ratio .9: 32 / 22 / 15%.
     Found the global peak, same order: 15%: 80 / 53 / 33, 49 / 34 / 25, 76 / 51 / 37, 49 / 32 / 22; 10%: 70 / 45 / 33, 46 / 29 / 20, 76 / 46 / 29, 50 / 32 / 24. Points at 180 s: 15%: 708, 553, 535, 603; 10%: 586, 466, 451, 506.
     **The effect on trapping of separation 3 to 4.5 and of ratio 0.3 to 0.9** (points of the trapped fraction, agents / k = 2 / k = 3): 15%: +28 / +13 / +5 and +26 / +16 / +8; 10%: +20 / +5 / +4 and +26 / +14 / +7. So **the
     ratio is the more robust crossing factor at the person proxy** (the separation at 10% is within the noise); **the ratio effect is all between 0.3 and 0.75** (0.75 to 0.9: +3 and -4, nothing), so 0.9 is wasted; the
     separation costs points (-155 at 15%, -120 at 10%) while a higher ratio gains them (+68, +56: the local peak one is stuck on pays more); 15% and 10% carry more trapping signal than 10% and 5% (k = 2: 20 to 37% against
     13 to 14%); `nearest` (value-blind) is trapped 16% to 28% whatever the ratio and separation, so the learners' effects are learning, not geometry.
   * *Open (PI):* **the baselines' target** (the 85% was set on the lenient definition: B1 and B2 meet it at k = 2, B3 80% and B4 75%; B4 cannot be easier, two two-feature peaks above about 8.7% each do
     not fit the plane); **the T sparsity**: at the people proxy T at 10% has the most trapping (26% to 27%), at 5% it is 13% to 14% with global discovery of 22% to 25%, so 5% is mostly "nobody finds
     it"; a T pair of 15% and 10% (the 15% far cell needs the margin relaxed from 1.48 to 1.0 spread) or 12% and 8% would keep more signal; **the separation** has a small effect at the people proxy, so the
     height ratio (0.3 against 0.9 at one separation, which was as strong in rw2) is worth screening as T's crossing factor before deciding.

   * *Proposal v9 (PI, 2026-11-10; replaces the T crossing of v8, which is too much to characterise sparsity).* **S and T both take three sparsities, 15%, 10% and 5%, 3 iterations each; T's height ratio (0.5) and
     separation (4.5 spreads) are fixed, the margin 1.0 spread** (S 3 x 3 = 9 sessions, T 9, B 4: 22 sessions). Screen rw5 (`rw_screen.py run --tag rw5 --design sparsity`, 150 worlds per cell; learner, softmax, curious pooled, 450 episodes; strict):

     | cell | spread | found: agents | k = 2 | k = 3 | trapped: agents | k = 2 | k = 3 | lenient found k = 2 | points (agents) |
     |---|---|---|---|---|---|---|---|---|---|
     | S2F-15 | 0.259 | 98% | 81% | 65% | 0 | 0 | 0 | 100% | 810 |
     | S2F-10 | 0.211 | 92% | 71% | 54% | 0 | 0 | 0 | 99% | 655 |
     | S2F-5 | 0.149 | 78% | 42% | 32% | 0 | 0 | 0 | 87% | 438 |
     | T2F-15 | 0.183 | 64% | 43% | 27% | 32% | 27% | 23% | 65% | 526 |
     | T2F-10 | 0.149 | 69% | 37% | 26% | 16% | 16% | 12% | 75% | 447 |
     | T2F-5 | 0.106 | 49% | 22% | 14% | 14% | 13% | 8% | 62% | 311 |

     Discovery falls steadily with sparsity in both stages (S: 81, 71, 42% at k = 2), so three levels give a usable dose-response. T's trapping falls with sparsity (27, 16, 13% at k = 2), and T2F-15 is hardest to
     get right because its two peaks are wide and close in absolute terms; the T2F-15 global discovery is below T2F-10 at the agents' pace, so T is not monotone in discovery (fewer bushes outside the two peaks to
     be distracted by, but the margin of 1.0 packs them together). The ratio 0.5 is a new value, untested before rw5.
     **Power of v9** (`rw_power_sparsity.py`; 3 iterations x 3 sparsities per stage per participant, participant random intercept sd 0.8, cluster-robust t-test at 0.05, 400 reps; the agents' person-proxy
     slopes, or half as strong). Power to detect the sparsity slope of discovery:

     | person slowdown, effect | S, N = 20 / 40 / 60 | T, N = 20 / 40 / 60 / 100 | stage x sparsity, N = 60 / 100 |
     |---|---|---|---|
     | 2x, as agents | 99 / 100 / 100% | 57 / 89 / 99 / 100% | 68 / 88% |
     | 2x, half as strong | 54 / 84 / 96% | 21 / 33 / 54 / 75% | 20 / 33% |
     | 3x, as agents | 91 / 99 / 100% | 46 / 76 / 91 / 99% | 67 / 87% |
     | 3x, half as strong | 32 / 70 / 84% | 14 / 28 / 36 / 56% | 21 / 37% |

     T's trapping slope over sparsity is about as detectable (2x as agents: 46 / 75 / 90 / 99%; half: 21 / 29 / 42 / 60%). S is well powered at N = 40; **T needs about 60 for the full-strength effect and more than 100
     if people show half the agents' slope**, because T's discovery is low at every level; the stage-by-sparsity contrast is weakest.
   * *v9.1 (PI, 2026-11-10): T's sparsities become 15%, 11% and 7%* (S stays 15, 10, 5%). Screen rw6 (`--design tsweep`, T at 15, 13, 11, 9, 7, 5%, 200 worlds per cell, strict, 180 s): global found at a person 2x slower
     48, 43, 42, 38, 26, 22% (3x: 34, 31, 28, 23, 17, 13%); trapped at 2x 24, 20, 16, 13, 15, 13%. 5% is at the floor (22% found), so it is dropped from T; 15/11/7 keeps the range of discovery (49 to 26% at 2x)
     and raises its level. Power of the T slope of discovery at N = 40 / 60 / 100: 89 / 97 / 100% (2x, as agents), 36 / 59 / 79% (2x, half as strong), 86 / 96 / 100% (3x); that of trapping falls to
     40 / 57 / 75% (2x), because trapping is flat between 11% and 7%. The cost: S and T no longer share sparsity levels, so the stage-by-sparsity contrast compares slopes, not matched cells. **The levels, lengths, ratio and
     separation are plain entries of the design table, so the pilot (about 8 to 10 people, to measure the slowdown k) sets the final ladder: fixed in advance, the middle T cell aimed at about 50% global discovery.**
   * *Built (2026-11-10 and 11; `scripts/design/RW.py`, `scripts/test_rw_design.py`; development build deployed).* 22 sessions: B1 to B4 (120 s), then the nine S and nine T sessions (180 s: S at 15, 10, 5%, T at 15, 11, 7%
     total, 3 iterations each, the first iteration of each of the six cells in a seeded random order before the later ones), T at the ratio 0.5 and the separation 4.5 spreads. Every number the pilot may move is a constant of the module;
     rebuild with `build_experiment.py RW`. **Where it differs from the plan above:**
     * *Interludes: 20 trials in every session, 17 distinct pairs plus 3 exact repeats* (PI), so the count gives nothing away (FN's baseline had 5 and 10). Two peaks: 6 global against local, 6 global against off, 5 local against off,
       one repeat of each type; one peak: 17 peak-against-off pairs and 3 repeats. Reward gaps are spread evenly within a type (0.25 up to the 95th percentile of what the type offers), bushes of different trials differ by more than
       0.07 in shape or colour where the pool allows, repeats are at least 8 trials from their source and alternate the correct side. A peak bush is one that pays at least 70% of its peak (the sparsity definition; the first build used
       90%, and its peak bushes looked alike from trial to trial). `interludePeakTrials` in `SessionConfig`; the fingerprint leaves it out at 0, so no stored result hash moved.
     * *The margin is 0.7 spreads for every cell* (was 1.48, and 1.0 for T): the smallest at which no instance's realised sparsity falls more than 10% below the untruncated peak's (600 draws per cell; 0.65 gives 11%). Peaks can sit
       near an extreme, so extreme feature values are no longer always poor.
     * *The ground varies* (`moistureVaries` on, `moistureIsFeature` off, weight 0): the screens ran on a flat valley and the first build copied that. The power and screening results above are for a flat valley and the old margins; not re-run.
     * *Hints:* both features or one feature; B1 and B2 add "most bushes give few points", B3 and B4 add "two kinds of valuable bush"; S and T say only which features matter. The two sentences are on separate lines.
     * *Time:* about 62 minutes of play, plus the Interludes: at most 20 trials of 7 s per session at the cap (51 minutes over 22 sessions); the one test run showed a median response of 2.3 s, so expect well under that. Not measured end to end.
     * *Checked:* the built Interlude files of all 11 two-peak sessions (counts, repeats, sides, gaps); a logged run showed the one-peak Interludes (B1, B2) playing and logging as type `peak`. A two-peak Interlude (B3) also played and logged: 10 trials in a `short=0.5` run, type `peak`, all three pair types (`0>1` 5, `0>off` 3, `1>off` 2), no timeouts; its repeats were not in the shortened half. A run resumed across two deployed builds mixes their world files (`pull` warns).

---

#### Learning with feature interactions (FI)

1. **Display name:** feature interaction (FI)
2. **Hypothesis:**
   1. Learning is slower and the performance ceiling lower the less separable the reward is in the shape and color axes.
   2. The cost grows from a rule that is monotone in both features (a Gaussian at a corner, close to additive), to a peaked product (a round Gaussian in the middle, separable in the axes), to a rule separable only in
      a rotated basis (an elongated Gaussian turned 45 degrees).
3. **Experiment (built 2026-11-11; `scripts/design/FI.py`, `fi_terms.py`; replaces the first design of sums, products and sigmoid rules, see DECISIONS "FI: three Gaussians"):**
   1. *Features and rule.* Only shape and color pay (elevation varies and pays nothing). The reward is one Gaussian over the (shape, color) plane with one optimum, so there is no trapping. Bushes sit on the
      hexagonal lattice with the features dealt evenly over the plane (`featureCoverage`).
   2. *Cells.* **CORNER**: round, centred at a corner (the four corners in a seeded order). **MIDDLE**: round, centred near the middle (0.4 to 0.6). **ROTATED**: stretched (elongation 3.5) and turned 45 degrees (sign
      alternating over its sessions). **Sparsity is matched** across the cells: each draw solves the Gaussian's spread so that the share of the plane in the top 40% of the reward range is 0.20 (every instance within 1%);
      the best bush pays 4 and `rewardStd` is 0.6 everywhere. A linear ramp can replace the corner Gaussian if its small non-separability becomes a concern.
   3. *Iterations (PI): 3, 3 and 6.* The rotated Gaussian is the hardest and the most variable cell, so it has the most sessions: **12 sessions** of 150 s (a reduced run takes `repeats` and `short` as for FN and RW).
   4. *Order.* The first iteration of each cell in the order corner, middle, rotated; then the other nine sessions in a seeded random order.
   5. *Hint.* The first iteration of each cell: "There is one best **combination** of bush shape and fruit color." (only "combination" bold); later iterations have none.
   6. *Interlude trials,* 20 in every session (17 distinct pairs, 3 exact repeats at least 8 trials apart), typed by where the reward lies: high, middle and low parts of the reward (HL, HM, ML, MM), one feature varied
      (S, C), and for the rotated Gaussian along and across its long axis (`interlude.INTERACTION_PLANS`; `SessionConfig.interludeInteractionTrials`). No pair is shown with a true gap under 0.25, so every trial has a correct
      side; gaps are spread within a class and look-alike bushes avoided. **Reversal pairs** (the best separable fit, a function of shape plus a function of color, orders the pair the wrong way) are 3 trials of the rotated
      Gaussian's session (R, a shortfall goes to HM); a round Gaussian has hardly any.
4. **Analysis:**
   1. Points over time by cell, and the share of the oracle's score.
   2. **The interaction cost** for simulated learners is the same-prior pair (`fi_screen.py`): a delta rule over 1-D bumps of shape and color, summed (`learner_add2`) or multiplied (`learner_joint`), same centres, same
      spread, same learning rule. Their difference is the cost of ignoring the interaction. It also contains a peak-localisation benefit (an exactly additive peaked rule gave +23), so it is read against the corner cell.
   3. Interlude choices fitted by models of the same pair (additive, joint) and a model with a free rotation, per participant and cell; reversal-pair accuracy separates a separable learner from one that represents the interaction.
5. **Agent screen `fi3` (2026-11-11; 80 worlds per cell, 480 worlds, no errors; `fi_screen.py run --tag fi3 --extras`).** Share of the oracle's score at 150 s, additive twin / joint, and the gap (joint minus twin, points):

   | cell | twin | joint | gap (+- se) | Interlude accuracy, twin / joint | found a high bush by 30 s |
   |---|---|---|---|---|---|
   | CORNER | 0.92 | 0.92 | +5 +- 7 | 0.99 / 1.00 | 0.80 |
   | MIDDLE | 0.79 | 0.86 | +63 +- 7 | 0.93 / 0.98 | 0.91 |
   | ROTATED (45 deg, 3.5) | 0.64 | 0.73 | +70 +- 9 | 0.64 / 0.80 | 0.85 |
   | control: ALIGNED (0 deg, 3.5) | 0.70 | 0.74 | +35 +- 8 | 0.80 / 0.87 | 0.70 |
   | control: ROTATED 22 deg | 0.67 | 0.73 | +52 +- 9 | 0.71 / 0.79 | 0.84 |
   | control: ROTATED, elongation 5 | 0.57 | 0.66 | +72 +- 10 | 0.53 / 0.71 | 0.75 |

   (`nearest`: 0.65, 0.63, 0.57, 0.52, 0.55, 0.53.) **The three cells separate strongly in difficulty:** the twin's share falls 0.13 (z -12) from corner to middle and 0.14 (z -12) from middle to rotated; a person 2.5 times slower
   than the agents (the agents at 90 s) is at 0.86, 0.76 and 0.64. **The corner is nearly additive** (gap +5, the twin equals the joint learner). **The gap does not separate middle from rotated** (+63 against +70, z 0.6; the earlier
   screen gave +65 against +89): the Interlude does (twin 0.93 to 0.64, joint 0.98 to 0.80). **Rotation alone** (aligned against rotated, same width, elongation and sparsity): +36 here (z 3.0), +82 in the first test (z 6.8). The aligned
   gap was +7 there and +35 here (a 2.5-sigma difference), so about +20 pooled, against about +80 for the rotated, a rotation effect of about +60 points. **Reversal pairs of the rotated Gaussian:** twin 0.30, joint 0.48 (chance is 0.5);
   the aligned control's twin 0.69, joint 0.98. Elongation 5 is harder (twin 0.57) but leaves little to learn from (`nearest` 0.53); **3.5 is kept.**
   **Caveats:** the joint learner (8 x 8 bumps of spread 0.3) is too coarse to resolve a ridge of short spread 0.13, which probably understates the interaction cost of the rotated cell (a finer pair is untested); the learner gap
   mixes interaction with a peak-localisation benefit; 80 worlds per cell, one sparsity.

---

#### Patch leaving (PL)

1. **Display name:** patch leaving (PL)
2. **Hypothesis:** when valuable bushes are unevenly distributed in clusters, people learn to take a cluster down and then go to another good
   one, even if they give up immediate reward on a longer walk. The longer the walk, the longer they stay in a cluster, and the richer the
   other clusters, the sooner they leave. Efficiency relative to the optimal policy improves over sessions.
3. **Experiment:**
   1. *Features and terms.* A *tile* is a cluster of bushes (a hexagonal tile with several bushes near its center), and tiles are far apart. The
      *travel cost* τ is the walking time between tile centers divided by the time to harvest one bush. The *patch contrast* ρ is the difference
      in mean reward between tiles divided by the spread of reward within a tile. The *marginal value theorem* says to leave a patch when the
      instantaneous reward rate falls below the average rate of the whole environment, including travel. Elevation and moisture distinguish tiles
      visually and do not pay.
   2. *Reward function.* Easy to learn: linear in one feature (shape or color), with the direction and the feature drawn per instance, so each
      session starts without knowledge. Bushes within a tile are similar in that feature (low diversity), and tiles differ in it, so the value
      of a tile is readable once the rule is known.
   3. *Layout.* The number of tiles and bushes per tile are fixed in this experiment. The tile distance varies across sessions, in a way that
      keeps the number of tiles fixed (**TODO**: how, given the bounded terrain).
   4. *Time scarcity.* The session is always too short to harvest every tile, so a participant must choose between exhausting the current tile
      and travelling. The session time is set relative to the time to exhaust one tile and walk to another, and is held at the same ratio in
      every session.
   5. *Sessions.* Each session combines a level of travel cost (short, medium, long) and a level of patch contrast (low, high). Each cell has
      several instances with different tile layouts and feature draws.
   6. *Order and intermixing.* The first session has short travel and high contrast, where the right policy is clearest. Later sessions are
      intermixed in random order, so participants cannot predict the cost.
   7. *Knowledge state.* Not told to participants. The hint says only what the controls and the timer do. Knowledge of the reward function is
      inferred from the progression of each participant's bush choices.
   8. **TODO, the design:** the number of levels of each axis and the instances per cell, the session length, how to keep the number of tiles
      fixed as distance grows, the hint wording, and whether to add a short Interlude after each session to check the learned function.
   9. *Other open items.* `spatialBalance` evens the reward across the map, the opposite of what this experiment needs, so it must be off or
      applied only within tiles. Clustered tiles need a new placement mode in `scripts/world.py`.
4. **Analysis:**
   1. Once the reward function is learned (inferred from choices) and tile value is easy to read, how efficient is the patch-switching policy?
      Efficiency is the reward collected relative to an oracle that knows the function and follows the marginal value theorem in the same world.
   2. Leaving gap: the instantaneous reward rate at the time of leaving a tile, minus the environment's average rate. The theorem predicts zero.
      How does it depend on travel cost and patch contrast?
   3. Before the function is learned, how does exploration split between bushes within the current tile and new tiles?
   4. Which tile do participants go to next: the richest, the nearest, or a trade-off between them?
   5. The time from the start of the session to the point where choices track value, and whether it changes over instances.

---

#### Patch assessment (PA)

1. **Display name:** patch assessment (PA)
2. **Hypothesis:**
   1. When the value of a patch is hard to judge at a glance, people are less efficient at leaving patches, but they learn how to explore and
      exploit over time and across sessions.
   2. When the learning rule and the diversity of bushes within a patch are complex enough, people develop moderately efficient heuristics but
      never explore enough to approach the optimal behavior.
3. **Experiment:**
   1. *Features and terms.* A tile is a cluster of bushes. The *patch size* is the number of bushes in a tile. The *diversity* is the spread of
      bush values within a tile. The patch contrast is the difference in mean reward between tiles divided by the spread within a tile.
      *Glanceability* is how many of a tile's bushes can be seen at once from its edge, which the view cone and terrain occlusion limit.
      Elevation and moisture distinguish tiles visually and do not pay.
   2. *Reward function.* An additive linear function of shape and color with unequal weights, so the value of a tile needs several bushes to
      judge. The features and directions are re-drawn per instance, so each session starts without knowledge.
   3. *Sessions.* Each session combines a patch size (for example few, medium, many bushes) and a diversity level (low, high). Sessions are much
      longer than in patch leaving, to allow time for the transition from exploring to exploiting. Because a larger tile is richer in total and
      takes longer to exhaust, the time scarcity ratio (session time relative to the time to exhaust one tile plus a walk) is held constant
      across sizes. The session is always too short to harvest every tile.
   4. *Patch contrast across sessions.* Contrast is high in early sessions and low in later ones. When contrast is high, looking around to get
      a quick sense of the other patches' mean values pays off, so early sessions favor that kind of exploration. When contrast is low it does
      not, so later sessions test whether people adapt how much they look around. (Contrast is then confounded with practice; a second group
      with the reverse or a random order would separate them, at the cost of more participants.)
   5. *Order.* The first session has few bushes and low diversity. The order of the later cells is random within each contrast stage.
   6. *Knowledge state.* Inferred from the progression of each participant's bush choices, as in patch leaving, not given by a hint.
   7. **TODO, the design:** the levels, instances per cell, session length at constant scarcity, the hint wording, how to hold the mean bush value
      fixed across sizes, and where the contrast switches from high to low.
   8. *Other open items.* The same placement mode and `spatialBalance` points as in patch leaving. How to set glanceability, which depends on the
      placement and the terrain, so it is partly confounded with size.
4. **Analysis:**
   1. Efficiency (reward collected relative to an oracle that knows the function and follows the marginal value theorem in the same world)
      against the number of bushes per tile and the diversity within a tile.
   2. Meta-learning: how efficiency and the leaving gap (the reward rate at leaving minus the environment's average rate) change within a session
      and across sessions. Do people reach the transition from exploring to exploiting sooner in later sessions?
   3. Heuristics: fit candidate rules to the logs. Leave after a fixed number of bushes, leave after a run of low rewards (giving-up time),
      leave when the last reward is below a threshold, leave by an estimate of the tile's mean from the bushes sampled, and the marginal-value
      rule with the true value. Which fits best, and does it change over sessions?
   4. Exploration shortfall: how many tiles are sampled before settling, compared with how many the optimal policy would sample. A shortfall
      that persists is what the second hypothesis predicts.
   5. Looking around: how much of a participant's early time in a tile or on arrival is spent sweeping the view (yaw changes, peeks at
      neighbouring tiles) without harvesting, and how it differs between high-contrast and low-contrast sessions.
   6. Before the function is learned, how does exploration split within and between tiles?

## Historical: the cleanup plan "everything becomes FOR" (moved from docs/CLEANUP_PLAN.md, 2026-11-19)

Drafted 2026-11-13, executed 2026-11-14 (see "Cleanup: everything is FOR" for the glossary of old to new names; git tag `pre-cleanup` holds the old code). The goal: one experiment, `FOR`; a session is foraging in tiles with ranking breaks in place; nothing is called an Interlude; the old tutorials and experiments (TUT, FN, RW, FI) are gone; the tutorial is redesigned afterwards on the prototype (it became the present `TUT`, 2026-11-14 to 16). The step list (phases 0 to 6: tag and backup, delete old experiments, remove the Interlude kind from Unity, rename config/data/SQL/Python mirrors in one pass, rebase the simulator stack, docs, final tests and build) is dropped as executed. What is kept is the survey, the decisions asked of the PI (the defaults were taken) and the risks.

Survey before the cleanup: experiment assets `ScriptableObjects/Experiments/{TUT 3, FN 43, RW 45, FI 25, FOR 3}` files and `StreamingAssets/Experiments/{TUT 8, FN 120, RW 134, FI 92, FOR 8}` files (about 50 MB old); design modules `design/{FN,RW,FI}.py`; the Interlude in 33 C# files (`SessionConfig.cs` 115 mentions, `InterludeManager.cs` 38), about 48 Python scripts and tests, 8 SQL migrations and `handlers.ts` (table `interlude_trials`); 47 Python files used the old aliases `TUT/FN/RW/FI_*`, `S1`-`S7` or `LEGACY_NAMES`.

Decisions (defaults taken):
1. Names: `interlude*` config fields became `ranking*` (arc fields `rankingArc*`; break fields dropped "Break": `rankingEvery`, `rankingSets`, `rankingSeconds`); table `interlude_trials` became `ranking_sets`; events and files `interlude_*` became `ranking_*`; class `InterludeManager` deleted (its set logic was already in `RankingSets` / `RankingBreak`). With no participant data, the database table and columns were renamed outright in one migration, not kept under old names.
2. The simulator stack (`sim`, `agents`, `battery`, `results`, `fingerprint`, `analysis`, `plots`) was kept as the engine for FOR: drop the Interlude evaluation, re-base on tiles worlds, re-add a ranking evaluation later (rejected: archive it all). Done in its own phase after the C# and data cleanup so it could be paused.
3. Fixtures `S1`-`S7`/`P` (frozen non-tiles sessions used as arbitrary test environments) were kept until a synthetic tiles environment replaced them (now `synthetic.py` on `FIX_T0`).
4. Old design/analysis scripts of retired experiments were deleted; generic exploratory ones (`idle`, `gap`) would move to `archive/` only if they still ran; git history keeps the rest.
5. No tutorial in the prototype: FOR_S1 was the only session until the new TUT was built.

Risks recorded: scene and asset GUIDs (only CLI edits; delete assets with `delete_asset --confirm true`, then check for missing-script warnings); the rename migration must run after the database backup and before the new build is published (the server refuses unregistered commits anyway); replay mirrors C# rules, so every rename touches `HarvestManager`, `RankingBreak`, `replay.py`, `visibility.py` together (hence one pass); every edit of `ENGINE_FILES` / `AGENT_FILES` moves the engine hashes and makes older `results/` stale (accepted, said in the commit message); `unity test` finds no tests, so each phase ended with a play test by the PI.

## Historical: the validation plan (moved from docs/VALIDATION_PLAN.md, 2026-11-14 plan, moved 2026-11-19)

**Scope (PI, 2026-11-14): a small validator and a release checklist. Nothing more until a pilot argues for it.** The validator was built: `scripts/validate_run.py` (CLAUDE.md "Testing" describes its checks: scoring recomputed independently of the C# code, log integrity, the ranking-break rules; `scripts/test_validate_run.py` has golden sessions with one injected fault per check kind and the two real browser runs of 2026-11-13 as fixtures in `scripts/fixtures/runs/`). Run it on every pilot run (`validate_run.py --all` after `database.py download`) and after any change to `RankingBreak`, `RankingSets`, `DataLogger` or `replay.py`; a FAIL is either a validator bug or a game bug, decide which before collecting more.

Release checklist (by hand; each line has a command that proves it), before `database.py publish` and `deploy_webgl.sh`:
- Git: `git status` clean (the font atlases excepted), HEAD pushed, `Builds/web/StreamingAssets/build_info.json` has `"commit"` = `git rev-parse HEAD` and `"dirty": false`.
- Tests: `run_tests.py --all` green at HEAD (slow tests need the PI's yes); `validate_run.py` clean on the latest pilot or browser run.
- Generated files fresh: `world.py` / `ranking.py pool` output equals the committed files (the slow freshness tests); `online.json` has `"enabled": true`.
- Server: every migration applied (`select version from supabase_migrations.schema_migrations`), the Edge Functions' `updated_at` (`supabase functions list`) later than the last commit touching `supabase/functions`, `ALLOWED_ORIGIN` set. Migrations and functions go together (an old build breaks in between); back up with `database.py backup` first.
- Unity: `recompile` clean, no console errors, scenes saved, build target back to Linux after a WebGL build.
- After deploy: `https://<user>.github.io/foraging-web/StreamingAssets/build_info.json` shows the new commit (Pages caches up to 10 minutes); play one reduced run in the browser (`?short=0.3`), `database.py download`, `validate_run.py` on it.

Not built, on purpose: a scripted `release_check.py`, `monitor_runs.py`, a scheduled canary, a server-side guard in `finish_run`, CI with fixture runs, a validation table in the database, and behaviour warnings (idle share, hidden tab, duplicate runs). They pay off with many unattended participants; at pilot scale each run is looked at anyway. Revisit after a pilot. (The full design of these is in git history of `docs/VALIDATION_PLAN.md`, commit `bbf06e5`.)

## Historical: adversarial review rounds of 2026-10-30 (moved from docs/reviews/2026-10-30-review-rounds.md, 2026-11-19)

Topics: online data stack, WebGL and consent flow, participant UI, replay tooling, a reward re-balance. Applied with the PI's approval: round 1 (server, upload, resume): dead code removed (about -300 lines), migrations squashed to two and the live history repaired, `start_run` takes the run's advisory lock (a second tab could lose events), a finished run returns its completion code from `run-start`, anonymous token resume removed. Round 2 (WebGL input, consent): invariant culture for the consent time (a browser language could block `run-start`), the "Paused" overlay below the data overlay (4900 < 5000) so the completion code stays readable, Enter ignored while "Paused", a malformed `?PROLIFIC_PID=` stays editable. Round 3 (UI, replay tooling): UI simplifier batch, Interlude points only on the final screen (since replaced by the ranking points design), desktop Escape quit accepted, legacy loader and `convert_legacy.py` removed, replay tie rule (the logged fruit decides within 1e-5 s), last-two-frames release, `pull_run` archives world files, `run_tests.py` dependencies derived from imports; replay verify then passed on 33 of 33 real browser sessions (22 of 23 with fruits failed before).

Declined or left (the ones that may still matter): drop the 1.3 s relock cooldown only after a Chrome and Firefox test (Escape, click immediately: no pop-up, next click resumes); one cached `OnlineSettings.Current` (readability only); `patch_webgl_page.py` size as constants; keep the 15 s quit timer; a pause records its reason only when it starts (decide with the analysis plan); `replay.steps` removal (about -165 lines); keep `server_smoke.py`; `load_test.py` exits 1 even when a retry recovered; `webgl_smoke.mjs` never fails; `FORAGING_DENO` is not set in the shell, so `run_tests.py --all` silently skips the 23 server tests; "This harvest earned 1 points" (plural declined); run-finish can race the final batch if Enter is pressed in the exact last-session frame (no data lost, no code withheld). Re-balance review findings (stale SCIENCE baselines, the Interlude tie tolerance being absolute in points per fruit, `rewardFeedbackMax` C# fallbacks of 6 against assets' 4, "free either trial" only in designed mode) concern code and sessions deleted since. Pre-deploy list of that day: a Finnish-language browser reaches the game, malformed PID editable, Escape on the completion screen shows the code, Enter does nothing behind "Paused", the feedback field (migration `20261102000000_feedback.sql`, `supabase functions deploy feedback --no-verify-jwt`, check `select * from public.feedback`), and replace the placeholder `consent.txt` (it also said "about 30 minutes") with the IRB text and bump `version:`.

## Historical: adversarial review 5792605 to b7e1895, 2026-11-06 to 2026-11-16 (moved from docs/reviews/2026-11-16-since-5792605.md, 2026-11-19)

Five slices (A resume and data integrity, B the ranking system and its Python mirrors, C worlds, tiles, config and design tooling, D UI, popups and session flow, E simulator, agents, results and analysis), each reviewed by the simplifier then the red-team; no arbiter was needed. About 40 red-team findings (1 high, 2 medium) and about 120 simplifier proposals (about -1,900 lines if all were taken). Applied by commit 35681b3 and a docs pass: RT-B1 (high: the player's height snaps to the terrain while standing still; replay failed on a real session because the eye stayed 0.1 m low after walking uphill into a break); RT-A1 / RT-A2 (migration `20261116000400_open_break_twice.sql`: an aborted trailing break end counts as an open break, so a second reload no longer loses an interrupted break); the hash batch (small tiers of `ranking.py`, `world.py`, `agents.py`, `sim.py`; `ranking.py` left `ENGINE_FILES` because nothing the simulator runs imports it); the seven unused hint triggers removed (SM-D12); `validate_run` no longer reads old log formats (SM-B3); the on-terrain ranking and `SessionConfig.rankingStage` removed (owner's decision, SM-B1: the floating stage stays). **Owner's decisions:** the reward terms (bumps, products, factors; SM-C1; later narrowed on 2026-11-17 to the bump alone), the unused tile modes and redraw checks (SM-C2) and the single-entry stage tables (SM-C3) are kept as alternatives.

Held up (checked): `HarvestManager.Aimed` against `replay._aimed` line by line; C# pair scoring against `ranking.pair_scores`; schedule and resume bookkeeping; `SIM_FIELDS` (the tracing test could not be got around); the v3 to v4 results migration; the information boundary of the agents; every `ResumeReply` field has a `resume_state` key; each server function has one live definition; `append` retries are idempotent; Edge Function input validation and tokens; the k-th fruit reward and rounding agree with C#; the deploy script never pushes; no reachable deadlock or leftover `PauseGate` flag.

Findings that stayed open when the review was written (many may since have been fixed; check before acting; those not in REVIEW_POLICY "Known and deferred" are collected in the reply that accompanied this move):
- RT-A5: `resumed_run` is never logged (one early return after `Configure`). RT-D4: the Enter handlers ignore the "Saving your data" gate (+3 lines). RT-D5: score-screen Enter works behind the Paused overlay. RT-A6: `real` of events before `DataLogger.Start` counts from launch (nothing reads it). RT-A9: `append` silently drops an old build's `trials` and `plan`.
- RT-C7: a development build accepts `?short=` in the URL (logged in `run_modes`); `deploy_webgl.sh` says the build must be a release build and does not check. SM-D18: `harvestRingSizeDeg` sizes the rank numbers while the ring uses `crosshairRingSizeDeg` (a rename changes a key of the logged session JSON).
- RT-B5: no test fails if the press block from a set's end to the next `rank_go` is removed (about 8 lines: a timed-out set, then a press). RT-B6: no test runs `replay.verify` on a resumed or stage run (fixture candidate: run `521651ec`, 564 KB, replays clean). RT-C4: no test loads `FOR.py` or `TUT.py`, and TUT reads FOR's private `_fields`, so editing FOR and rebuilding TUT regenerates the tutorial world silently (a fast test of about 25 lines). RT-C2: a bump added to a config with none and the text fields that choose the generator do not trigger Unity's stale-world warning (the environment hash and the slow test catch them; the bump case was fixed 2026-11-17 as RT-2).
- RT-C5: `tile_calibration --quantiles 5-95` becomes 10..90 and `--ks 1-3` redefines "exhaust". RT-C6: `ExperimentBuilder` keeps the last built value of a field a design drops, and `--remove-stale` leaves old `.world` and `.ranking.json` files after a seed change. RT-C9: `FOR_PREVIEW` is a gitignored throwaway; if it exists at build time its world ships.
- RT-E2: `analysis.select` fails for good when a tag was rerun after `agents.py` changed, and its advice cannot help. RT-E4: `human_data download` drops the participants table on a schema upgrade, leaving orphans.
- RT-D1 / RT-D3: the hints file's header should say a waiting foraging hint holds back ranking hints and that counts resume from the highest shown hint. RT-D7: the menu's "Start" estimate excludes the rankings and rounds to 5 min, "Continue" includes them. SM-A10 / A11 (squash or split the migrations; one more migration was added instead), SM-B27 (split `RankingBreak.cs`, 879 lines), SM-B28 / B29 (name `replay_harvests`' steps and tolerances; one break-pairing function for replay, visibility and validate_run), SM-D14 (one popup owner), SM-D17 (session end out of `SessionTimerUI`), SM-B2 (unused ranking metrics `kendall_tau`, `rank_gain`, three more), SM-B4 (disc underside), SM-B5 (`rankingEvery` as a flag; the `switches` key of `rank_break_start` is a data-format question), SM-E1 to E4 and E20 (finished populations and aliases, the engine's `Explore` / `Look` / `_walk`, sim.py's third comparison table, the t-interval in `CumulativeCurves`, the deprecated `standard` battery), SM-C4 / C5 (the `Repeats` knob, `TerrainPreview` and `LightingDebug`).
- Fact worth keeping: the logged ranking-bush id is `TreeCount + pool id` and replay rows are `n0 + row index`; the hint id format is a stored key (renaming a hint breaks resume of runs under way); the simulator models no ranking breaks and its `total` is the human `foraging_points`. ADJ-2 (not a defect): `validate_run` FAILs an abandoned-then-resumed session with two `session_end` events, which ONLINE_DATA_PLAN section 4 expects.
- Already in "Known and deferred": RT-B2 (cooldown after a resume), RT-B3 (visibility hides stage bushes), RT-A3 (two bogus (0, 0) trajectory rows per resume), RT-A8, RT-C8 / RT-E5.

## Historical: adversarial review 2026-11-17, the reward function is a sum of Gaussian bumps (moved from docs/reviews/2026-11-17-reward-bumps-only.md, 2026-11-19)

Scope: the uncommitted diff against `b1bd7fd` (35 files, +278 / -762): the removal of the per-feature ramp components, product and sigmoid terms, `randomBushValueRange`, `moistureIsFeature`, `terms_relevance` / `RELEVANCE` / `session_features` and `Ramp` / `ramps`; FOR_S1 and TUT_S1 rebuilt as the additive rung. Verdict: no data or scoring defect; 9 small simplifications, 4 red-team findings (1 medium), 2 outside the diff, no conflict between the reviewers.

Applied (the PI's answers, 2026-11-17): the small simplifications S1 to S9 (docstring and comment corrections, a leftover `moistureIsFeature` in FIX_T0, unused `synthetic.py` parameters, duplicate tests); RT-1 (new fast test `test_every_committed_pool_pays_its_sessions_value_map`: a committed ranking pool's `value` equals `bush_value(asset.reward_function, shape, color)`; HEAD's pools were stale against the new maps by up to 0.545 and 0.736 and passed all 78 tests); RT-3 (`world.generate_world` raises on a reward function with no bumps or the removed format instead of silently giving an all-zero world); RT-4 (three `SessionConfig.cs` tooltips); RT-2 (the one-clause stale-world check: `WorldData.FindMismatches` also flags a missing `.centerShape`; a hand-added round bump at angle 0 and widthColor 0 gave no stale warning); doc fixes ("3/4 of the slope" is a measured 0.71, the quarter-power recipe of `wide_corner`; "(removed 2026-11-17)" on history passages); SM-4 (`ValueMap.describe()`), SM-5 (merged bump-formula tests into `test_bump.py`), SM-6 (`gaussian()`'s `width` renamed `across`). A-1: the tile calibration quoted in SCIENCE and DECISIONS ("FOR: tentative tile radius and bushes per tile": thr-60, 4.3 bushes, +10.1%, the only setting where a few good bushes per visit is favoured) was already false at HEAD: `tile_calibration.py FOR_S1 --seeds 0-7 --set session_duration=180` gave thr-40, 6.1 bushes, +9.2%, TOO MANY at HEAD and thr-50, 5.3 bushes, +8.6%, TOO MANY with the bump rewards; marked stale in SCIENCE and DECISIONS.

Declined (the rationale, so they are not re-proposed): SM-1 (`ValueMap(bumps, sd)` instead of `noise` / `equaliser` dicts: it would change the `value_map` JSON inside the logged designJson and cuts against the PI's decision that noise is a second map and the equaliser a pluggable slot); SM-2 (remove the reward-stage machinery: `REWARDS` has one entry and `reward_stage` threads a callable through 15 functions, about -20 to -30 lines, reverses "kept for path B"); SM-3 (always write every field in the world header: changes the header format and regenerates the worlds; RT-2's one clause was chosen); SM-7 and SM-8 left to taste. A-2 (latent): `between_bimodal`'s "poor" region shrinks under a wide corner map. These five are in REVIEW_POLICY "Known and deferred".

Held up (red-team, by evidence): no live reader of a removed name (scripts, design, C#, Editor scripts, supabase, scenes, prefabs; golden run fixtures hold the old logged config but nothing evaluates it); FOR_S1 and TUT_S1 worlds and pools regenerate identically; pool minimum gap per set at least 0.63 (FOR) and 0.68 (TUT) against a tie gap of 0.25; live bush values 0.57 to 4.0 (FOR) and 0.39 to 3.99 (TUT), realised slopes +2.07 and +2.07 (FOR), shape -3.15 and colour +1.18 (TUT), per-fruit rewards 0 to 6 as before so `rewardFeedbackMax` 4 needs no change; the C# and Python bump rules agree (the TUT map checked at three points to 6 places). Not checked: Unity runtime behaviour of the stale check beyond the two sessions, a playtest with the new rewards, `run_tests.py --all`. The edits moved `world.py`, `tiles.py` (engine) and `agents.py` hashes, so every stored simulation result became stale (accepted).

## WebGL: hardware acceleration is required (2026-11-24)

Reports of very low frame rates and trouble connecting; one participant (Rhi) found it much better after turning on the browser's hardware acceleration. The game is now **hard-gated**: a browser that renders WebGL in software gets a full-page message with steps for its browser and Unity's loader is never added to the page, so no ~100 MB download and no login until the check passes (PI, 2026-11-24).
- **Where:** in the page (`scripts/webgl_gpu_check.js`, embedded in `index.html` by `scripts/patch_webgl_page.py`, which `deploy_webgl.sh` runs), not in C#: the login screen is drawn by Unity, which is what may fail or crawl on software GL. A custom WebGL template would need a ProjectSettings change (see the fixed-drawing-buffer entry above).
- **How:** `getContext('webgl2', {failIfMajorPerformanceCaveat: true})` (null when the browser would fall back to software), and the unmasked renderer string (`SwiftShader`, `llvmpipe`, `Software`, `Microsoft Basic Render Driver`). No WebGL2 at all gets the same message. Recent Chrome versions phase out the automatic software fallback, so both "none" and "software" are handled.
- **Instructions** per browser (Chrome, Edge, Brave, Opera, Firefox, Safari); an unrecognised browser (user agent) is told to use Chrome, Firefox, Safari or Edge and gets no steps. Safari has no switch (update, or use another browser).
- **No override** ("Continue anyway" rejected: it would let slow sessions into the data). **Cost:** a false positive (a blocklisted Linux driver, a VM) locks a participant out, who is pointed to another major browser. **Not detected:** a hardware GPU that is simply weak (old integrated graphics).
- **`--dev`:** `patch_webgl_page.py --dev` leaves the gate out (development builds, and `webgl_smoke.mjs`, whose headless Chromium renders in software and would be blocked). A release deploy always has it.
- **Diagnostics:** each session logs a `graphics` event after `session_start` (payload `device`, `api`, `memory_mb` from `SystemInfo`), so a slow session can be matched to a software renderer. No table column changed; `validate_run` and replay ignore the event type.

## Ranking sets as a plus around the value map's peak: first implementation (PI, 2026-11-24)

**Decision (generator and figures only; not in any shipped session).** After the pilot feedback and a talk with the advisor, a second way to choose a ranking set exists beside the first ("ladder": five bushes whose true values form a ladder, spread over the feature plane). `SessionConfig.rankingDesign` = `"plus"` makes `ranking.generate_pool` draw each set as a **plus in the (shape, colour) plane**: a centre near the value map's peak and four arms, two along each of two orthogonal axes, so that all five bushes pay a good share of the peak (at least 25%, `ranking.PLUS_MIN_FRACTION`) and the ranking asks how well the participant knows the map's axes. The old design stays the default (`"ladder"`, byte-identical pools: a test checks it) and can be used again by setting the field back; `generate_pool_*` are not separate functions, the choice is inside `generate_pool`. The game reads the same pool file, so `RankingBreak` is unchanged; the plus fields ride in the sidecar (`design`, `peak`, `frame`, `plus` per set, `summary`, a `role` on each bush; unknown to Unity's `JsonUtility`, which ignores them).
- **Settings** (`SessionConfig.rankingPlus*`, read by `ranking.py`; an asset without them gets the defaults): `rankingPlusAxes` `aligned` (the shape and colour axes), `bump` (the peak bump's own turned, stretched axes), `random` (a random turn and a log-uniform stretch up to `rankingPlusArmRatio`) or `mixed` (the sets take the three in turn, the default); `rankingPlusJitter` (1: the centre is the peak plus a draw from the ellipse of that many spreads of the peak bump); `rankingPlusArm` (1 spread; each arm draws 0.7 to 1.3 times its nominal length, so the four values are never symmetric); `rankingPlusMinSeparation` (0.08 in the unit plane, so the bushes look different). A draw is kept only when all five points lie inside the unit square, pay at least a quarter of the peak and differ by the tie gap (`rankingTieGap`); the sign of each axis is random, so no role is systematically the arm toward the peak.
- **Why jitter replaces decoy sets (PI):** enough centre jitter already obscures where the maximum is, so decoy sets (centred elsewhere in the rewarding region) are not built. **Leakage measure:** `plus_summary` reports the distance from the mean of the sets' centres to the true peak and the scatter of the centres (both in the peak bump's mean spread), and how often the centre is the best bush of its set: what someone who saw only the bushes (no outcomes: the ranking feedback is sealed) could infer. **Known bias:** a peak near the edge of the plane (PSC's at 0.71, 0.71) pushes the centres toward the interior, because arms that would leave the square are rejected; the figure shows it.
- **Pay (decided, not built):** one ranking set picked at random pays exactly 100 points; the exact rule is to be set later. Until then the plus sets are paid like any ranking (every set, `rankingBonusPerPair`); do not use the plus design in a live session before the payout is built (`RankingBreak`, `validate_run.py` and the `ranking_points` accounting change together).
- **Figures and mockup:** `scripts/ranking_plus.py preview <session>` (the sets drawn as pluses on the value map, one panel per axes mode, the centre offsets, the value share by role) and `ranking_plus.py mock` (set beside an in-game screenshot). The screenshots were taken in the Editor's Play mode: the pool file was read with a reflection swap into the running `RankingBreak` (`_pool`, `_poolIndex`, `_due`), the instruction page dismissed from code, and `capture_game_view --source screen` (this includes the UI). Nothing was written to the project's pool files. Figures: `docs/pilots/PSC_S1_ranking_plus.png`, `PSC_S1_ranking_plus_mock.png`.
- **Not done:** the payout; a design file that opts in (`design/*.py`) and `build_experiment.py` handling of the new fields; hint and instruction wording; tests of the arc geometry for plus sets (the arc is unchanged, so `check_arc` still applies); play-testing.

**Addendum (PI, 2026-11-24): even centres, aligned and random only, fit by shrinking and turning.** The first version drew each centre at random from the jitter ellipse, mixed aligned, bump and random sets, and rejected a plus that left the map (so centres near an edge were biased inward and coverage was uneven). Now: (1) `mixed` is **aligned, random, random** in turn (`PLUS_MIXED`; `bump` stays available as a setting but the PI prefers aligned and random); (2) the centres of each axes mode lie on a **sunflower spiral** over the ellipse of `rankingPlusJitter` spreads around the peak (equal area per set, a random turn of the spiral per mode), instead of random draws; (3) a plus that does not fit (outside the unit square, a bush under a quarter of the peak, two bushes closer than `rankingPlusMinSeparation`, two values within the tie gap) is **shrunk (to at most half) and turned (up to 45 degrees about its centre) by the smallest change that fits** (`plus_fit_options`), then arms and axes are drawn again, and only then is the centre pulled toward the peak (`pull` in the set's `plus` meta, with `scale` and `turn`). Note the tie gap also turns pluses with short arms, not only edges. **Cost, a leak the PI should weigh:** the spiral is centred on the peak, so the **mean of the sets' centres is the peak** (`summary.meanCentreToPeak` 0.01 spreads in PSC_S1); a participant who averaged the bushes of many sets would find the maximum. Options if it matters: shift each mode's spiral by a random offset, or give each ranking break its own spiral shift. PSC_S1's peak is near the corner (0.71, 0.71), so 97% of its pluses had to be shrunk or turned (mean scale 0.69); PCX S1 and S3 need their own treatment (PI). The in-game mockup of the first version was removed (it showed sets this generator no longer draws); redo it with `ranking_plus.py mock` after the settings are tuned.

**Addendum (PI, 2026-11-24): aligned never turns; the spiral stays centred on the peak.** A turned "aligned" plus is not aligned, so a plus on given axes (aligned, and bump too) is now only **stretched** to fit: each axis' arms shrink by their own factor (down to half), never turned (`plus_fit_options(turnable=False)`); only the random mode shrinks together and turns. The meta of a set holds `scales` (per axis), `scale` (their mean) and `turn`. The PI chose not to shift the centres' spiral off the peak, so the leak above stands (the mean centre is the peak).

**Addendum (PI, 2026-11-24): the combined rankings figure and the value-spread figure.** `ranking_plus.py rankings <session>` draws one row per ranking of three consecutive sets (aligned, random, random): column 1 the value map with the three pluses overlaid (colour by axes mode), columns 2 to 4 the five bushes of each set in their slots with the true value above each and the role under the ground, titled with the set's axes mode and any shrink or turn. **The bushes are a flat mockup** (a half ellipsoid with the width and height of `Tree.ApplyAttributes` and fruits of the ramp's colour), not Unity renders: 30 Editor screenshots would take minutes and the mockup is deterministic; `mock` (Editor screenshots) stays for a few chosen sets. `ranking_plus.py spread` plots the values of the sets by mode: the ladder from best to worst, the spread (best minus worst, share of the peak) and the smallest gap between neighbours against the tie gap, the tools for choosing the distribution and stretching rules. Outputs: `docs/pilots/PSC_S1_ranking_plus_rankings.png`, `PSC_S1_ranking_plus_spread.png`.

**Model recovery of the plus ranking sets, aligned against random (2026-11-24; `scripts/ranking_recovery.py`, `docs/pilots/ranking_plus_recovery.txt`, `ranking_plus_recovery.png`).** Question (PI): does aligned buy anything over random now that the centres are randomised? Method: four simulated learners (full map, its additive part, shape-only, colour-only) rank each set by Plackett-Luce at temperature tau (points per fruit); per set the exact Jeffreys divergence of two learners' ranking distributions is the evidence one ranking gives; recovery accuracy is simulated for n sets of a mode. Sets: the plus pools of 10 world seeds per session (about 100 aligned and 200 random sets each), PSC_S1-S3 and PCX_S1-S3, tau 1 (0.5 and 2 give the same pattern).
- **Result.** On PSC and PCX_S1/S2 an aligned set carries 10 to 60% more evidence per set than a random one for every contrast (conjunction: additive vs full, 0.29 against 0.23 nats in PSC_S1; which feature: 1.8 against 1.4), but at the sizes of the design (10 aligned and 20 random sets) the recovery accuracy of the mix and of 30 random sets differ by at most 0.01 to 0.03 (conjunction 0.91 against 0.91 in PSC_S1), except where one feature barely pays (below). **On the rotated, elongated map PCX_S3, random is better for the conjunction contrast (4.3 against 3.2 nats)**, as expected: the feature axes are not its axes. **Aligned helps most for "does the participant use shape" in PCX_S1 and S3**, where shape pays little and the contrast is weak for both modes (accuracy 0.88 against 0.80 in PCX_S1 at tau 1; about 0.7 in PCX_S3 for either), so those contrasts need other sets if they matter.
- **Reading.** Aligned is not needed for statistical power, so keeping it is justified by interpretability (single-feature pairs readable without a model) and by the matched comparison, not by information; it costs little (the mix is as good as all-random at this n). If the pilots' analysis will fit a joint model anyway, all-random is equivalent; for a rotated map like PCX_S3 all-random is better. Not yet decided by the PI.
- **Caveats.** Idealised learners (the additive part is the uniform-weight best additive fit); a single temperature per run; divergence per set also rises with the set's value spread, so part of aligned's edge may be larger spreads, not structure (not separated); PCX_S1 and S2 sets use the **provisional inward fallback** (`PLUS_INWARD`: when no plus fits around a peak at an edge, the centre moves from the peak toward the middle of the map; 29 of 30 PCX_S1 sets, 11 of 30 PCX_S2 sets, mean centre to peak 0.72 and 0.36 spreads), and 2 of the 10 seeds of PCX_S1 still failed, so PCX_S1 rests on 240 sets. The edge rule is for the PI to design.

**Plans for placing and valuing the plus sets (PI, 2026-11-24; `scripts/plus_plans.py`, `ranking_plus.py plans`, `docs/pilots/ranking_plus_plans.txt` and `*_ranking_plus_plans.png`).** The mix of one aligned and two random pluses per ranking is kept (PI, after the model recovery). New settings `rankingPlusPlan` (`spiral`, the first version, `ring`, `tile`) and `rankingPlusDifficulty` (`free`, `easy`, `medium`, `hard`, a number, `mixed`); the defaults reproduce the first version exactly.
- **ring:** each ranking a triangle (three centres 120 degrees apart) around the peak, the ring's radius from the equal-area series in a random order, its phase turned by the golden angle per ranking, the two random pluses 45 degrees apart in turn and the stretch ratio stratified. **tile:** greedy space filling: each set the best of 40 draws by the mean distance from the rewarding region (value at least 0.3 of the peak) to its nearest bush. **Ladder:** the values of a set a step `delta` apart (a share of the peak: easy 0.16, medium 0.10, hard 0.06; `mixed` cycles over the rankings), the centre's place in the ladder drawn among those the peak and the floor allow, each arm's length solved on a grid to hit its level, levels assigned to arms by the best of 24 orders; a random plus may turn to hit them, an aligned one only stretches; a plus that hits every level (within 0.3 step) is preferred to one that misses. A step must exceed 1.1 tie gaps (hard needs a peak of at least about 4.6 points at the gap 0.25).
- **Findings (6 sessions, 12 variants, `ranking_plus_plans.txt`).** *tile* is clearly the best placement: the mean distance from the rewarding region to the nearest bush 0.025 against 0.030 to 0.035, the 95th percentile about half (0.045 against 0.065 to 0.1), and it never has to move a centre; *ring* is about the same as *spiral* (the ring's evenness is in the centres only, the arms blur it). The ladder controls the step exactly (median step 0.06, 0.10, 0.15 of the peak for hard, medium, easy) at a cost in evenness of the session's values (entropy over ten bins 0.97 free, 0.85 hard: a narrow ladder anchored at the centre's value piles the values in the middle) and, for `hard`, a worse coverage with spiral and ring (95th percentile up to 0.13) that tile repairs. Hit rates after the preference for hits: PSC all 100%; PCX_S3 87 to 100%; PCX_S2 40 to 73% with spiral and ring but 93 to 100% with tile.
- **Not solved (PI: PCX_S1 and S3 are to be treated apart):** PCX_S1 (a peak in a corner) has no ladder plan that works except tile:hard (80% hit, coverage 0.054, 95th percentile 0.17); easy and mixed fail outright. PCX_S2's peak at an edge makes spiral and ring ladders miss half their levels. The edge rule (the provisional inward fallback) is still to be designed.
- **Open design questions:** how to keep the session's values even under a ladder (vary the step and the anchor, not only the step); whether the difficulty should vary by ranking (`mixed`) or by session; the ladder's step is on the true values, the participants see noisy fruit (reward std 0.6) so the steps that are "hard" for people are not the same as for the true map.

**Fix (PI, 2026-11-24): a random plus never lies along the feature axes.** The `ring` plan gave the first random plus of the first ranking a turn of exactly 0 degrees and the fits could turn a random plus onto an axis, so "random" sets looked aligned (two aligned in a ranking of one aligned and two random). A random plus now keeps at least `PLUS_OFF_AXIS` (15 degrees, a plus repeats every 90) from the feature axes in every plan, including the baseline in `ranking.py`: its drawn turn lies in 15 to 75 degrees and any shrink-and-turn that would land inside the band is skipped. Tested for all plans (`test_a_random_plus_never_lies_along_the_feature_axes_in_the_plans`). The recovery and plan tables in `docs/pilots/` were made before this fix and are stale in detail (the pattern should hold; rerun to refresh).

**A fourth placement plan, `cover`, and the ladder's centre (PI, 2026-11-24; `plus_plans.plan_cover`).** The PI worried that `ring` imposes too much structure and that centres need not sit near the maximum, as long as the values are separated (easy, medium, hard) and the arms are well separated. `rankingPlusPlan` `cover`: the centres are drawn from the whole rewarding region (value at least 0.4 of the peak, not the jitter ellipse); each set is the best of 60 draws by three coverage terms (all bushes over the pool, the centres alone over the pool, all bushes over its own ranking, so the three pluses of a ranking tile the region between them); the ladder leaves the centre where it is and draws its place in the ladder among those its value allows. **Why the centre-only term:** with only all-bush coverage the greedy search put the first plus at the region's middle (its arms did the covering) and the centres stayed within 0.09 of the peak; with it the mean centre distance rose to 0.13 to 0.21 (a uniform draw would give 0.23). Measured on PSC_S1 (`ranking_plus_plans.png`): coverage of a ranking by its own 15 bushes 0.080 against 0.088 to 0.096 for ring, tile and spiral (so each ranking alone is more even); coverage of the whole pool 0.028 against 0.025 for tile (the price); ladders hit 100%; the centre is the best bush in 60 to 73% of the sets (the plan does not force it lower: a centre in the middle of the rewarding region is high).
- **Geometry the ladder rule must respect:** along one axis only one of the two opposite arms can climb toward the peak (the other descends), so at most two bushes of a plus lie above its centre: the centre's place in the ladder is 1st, 2nd or 3rd, never 4th or 5th. For `spiral`, `ring` a lower centre is made by pushing the centre outward along its own ray (`ladder_centre`, `CENTRE_LOWER` 0.5, `LADDER_TOP`), which leaves the best bush's value drawn at 0.80 to 0.93 of the peak (an arm line seldom passes the peak); in practice the centre is still the best in 43 to 83% of ring ladders.
- **Observed, not explained:** in `cover:medium` the aligned sets' ladders all lie in the top band (0.95 down to 0.5 of the peak) while the random sets form two bands; to look at before a plan is chosen.

**Adaptive 3x3 ranking grid: simulation of three ways to place and zoom it (PI idea 2026-11-24; `scripts/adaptive_grid_sim.py`, `docs/pilots/adaptive_grid_sim.txt` and `.png`).** Not a design: a comparison before one. Setting: one 3x3 grid (axis-aligned, shape across, colour up) per ranking, spacing between `s_max` 1/3 (even coverage) and `s_min` (the smallest spacing where the median difference between neighbouring cells, for a grid at the peak, is at least twice the tie gap: 0.130 PSC_S1, 0.105 PCX_S2, 0.075 PCX_S3), ten rankings, 150 simulated participants of each of six types (fast, slow, noisy, wrong, sandbag, centre) with Gaussian subjective maps and Plackett-Luce choice. Policies: fixed (the even grid), staircase (spacing follows Kendall's tau of the ranking against the true values, centre at a rank-weighted estimate of the belief plus a random offset of up to half a spacing), posterior (spacing from the posterior spread of the believed peak under a Plackett-Luce model with forgetting, centre at its mean plus the offset; truth-blind). Pay: the two-term rule 100*(L+R)/2 (level: true value of the top cell over the peak; refinement: (tau+1)/2).
- **Recovery** of the participant's belief (distance, feature units, ranking 10): fixed 0.078, staircase 0.043, posterior 0.044 on PSC_S1; 0.052, 0.039, 0.041 on PCX_S2; 0.044, 0.043, 0.049 on PCX_S3 (the ridge: no gain). The staircase is as good as the posterior and simpler.
- **The staircase zooms gradually and sensibly:** the spacing of a fast learner falls from 0.33 to about 0.18 over the ten rankings (slow learner 0.26), a participant who never learns stays at 0.33. **The posterior spacing does not tell right from wrong:** it falls to the minimum after one ranking for every type, and tempering the likelihood only trades that against recovery (power 0.5, 0.25, 0.15 give end errors of 0.051, 0.083, 0.132 on PSC_S1) without ever separating a consistent wrong participant from a fast learner, because a posterior spread measures the precision of a belief, not its accuracy. So **the scale needs truth in some form** (performance, or the distance of the estimated belief from the true peak); the posterior is useful as the estimator (centre, stopping) but not as the scale driver.
- **Pay:** fast learners earn 4 to 5 points more per ranking under the staircase than the fixed grid (85 against 81 on PSC_S1); a participant who never learns earns 8 to 16 less (they zoom around a wrong belief and never see the peak: the incentive is as intended, the cost is that they cannot see truth either). **Honesty pays under all three policies** (+117 to +144 points over ten rankings against feigning ignorance for five): no perverse incentive in this model.
- **Leakage:** what the spacing tells a participant about their error is weak and inconsistent (r = -0.20 to +0.24 across fast learners); the staircase's centre drifts toward the truth beyond the belief by about nothing (-0.03 to -0.06 spacings), the posterior's lags behind a moving belief (-0.19 to -0.51).
- **A trap found:** a ranker who knows nothing and ranks by distance from the grid's centre earns 75 points on PCX_S3 under the fixed grid (a central peak makes the middle cell the best), more than a slow learner (64); the staircase cuts it to 55, the posterior to 67. The first grid must not be centred on the middle of the map (randomise its centre), or the middle-first heuristic pays.
- **Limits:** the simulated participants' maps are in the estimator's own family (a Gaussian), which favours both adaptive policies; ten rankings; the parameters (staircase target 0.6 and gain 1.2, forgetting 0.85, offset 0.5) are not tuned; recovery is of the believed peak only; information-maximising placement was not run; pay weights 50/50 are a placeholder.

**Adaptive 3x3 grid, second run: a scale from the truth distance, and the offset of the centre (PI, 2026-11-24; `adaptive_grid_sim.py --policies ... truthdist:<K>`, `docs/pilots/adaptive_grid_sim_truthdist.txt` and `.png`).** Policy `truthdist:K`: the spacing is K times the distance between the estimated belief (the posterior mean) and the true peak, clamped to the limits; centre at the posterior mean plus the offset. 150 participants of each of six types, ten rankings, PSC_S1, PCX_S2, PCX_S3.
- **No better than the staircase.** Recovery at ranking 10 (distance, feature units): staircase 0.043, 0.039, 0.043; truthdist:1 0.049, 0.052, 0.054; truthdist:2 0.044, 0.041, 0.043 (PSC_S1, PCX_S2, PCX_S3). Pay for fast learners 82 to 83 (staircase 85, 85, 74 against 82, 82, 73), for the participant who never learns 57 to 61 (staircase 60, 62, 48). Honesty still pays (+111 to +123 points over feigning ignorance).
- **It tells the participant how wrong they are.** The correlation of the mean spacing with the belief error across fast learners: staircase +0.17, +0.17, -0.08; truthdist:1 +0.34, +0.32, +0.54; truthdist:2 +0.57, +0.59, +0.69. That is the strongest implicit feedback of the policies tried, for no gain; **not recommended**. The staircase remains the lead candidate.
- **A separate exploit risk, the middle cell.** With the centre at the belief plus an offset of half a spacing, the best cell of the window is the middle one in 74% (staircase, PSC_S1), 32% (PCX_S2), 53% (PCX_S3) of the windows of fast learners (truthdist 58 to 68, 62 to 65, 26 to 36%): "rank the middle first" is a good heuristic for anyone whose belief is decent, and the rankings then carry little more than distance from the middle. **A larger random offset fixes it without cost to pay** (staircase, 40 participants per type): offset 0.5, 1.0, 1.5 spacings gives the middle cell best in 75, 39, 23% (PSC_S1) and 35, 23, 10% (PCX_S2) of the windows, fast-learner pay 84, 85, 85 and 85, 86, 85, the ranker with no knowledge 54, 47, 42 and 46, 40, 36; the price is the recovery of the belief (error at ranking 10 0.021, 0.026, 0.034 and 0.022, 0.026, 0.029). **Use an offset of about 1 spacing or more** (the code's default is 0.5).
- **Also seen:** on PCX_S2 the even grid's cells (1/6, 1/2, 5/6) do not span the peak at 0.12: the "even coverage" maximum leaves the edges of the map out.

**Where the staircase settles and what the grids cover (PI question, 2026-11-24; ad hoc runs of `adaptive_grid_sim.py` on PSC_S1, 40 participants, not saved as a script).** *Stationary participant* (belief fixed, no learning), staircase, 60 rankings: the spacing reaches its level by about ranking 5 and stays (within-run spread about 25% of the spacing). The level depends on the participant: belief at the peak with choice temperature 0.25, 0.5, 1.0, 2.0 settles at 0.134 (80% of late rankings pinned at s_min 0.130), 0.173, 0.288, 0.327 (about s_max 0.333). **A consistent belief 0.15 (0.55 spreads) off the peak stays at 0.31 to 0.33 for every temperature, even 0.25:** the equilibrium is set by the belief error (bias plus noise against the spacing), and a modest bias keeps the grid at the broad even grid forever. *Coverage* of the region paying at least half the peak (mean distance from region points to the nearest shown cell): one even grid 0.121; the last window alone 0.09 to 0.13 (no better than the even grid: a zoomed window spans only about half the region); the cells of rankings 6 to 10 together 0.047 to 0.063; all ten rankings 0.036 to 0.048; offsets 0.5, 1.0 and 1.5 spacings differ little, 1.5 a little worse (windows wander out of the region). Even coverage of the high-value region therefore comes from **accumulating jittered windows over rankings**, not from the spacing converging.

**Adaptive grid from the participant's recent harvests: prototype and first simulation (PI, 2026-11-24; `scripts/harvest_grid.py`, `docs/pilots/PSC_S1_harvest_grid.*`, `PCX_S3_harvest_grid.*`).** PI idea: the 3x3 grid follows the bushes harvested in the last N harvests (or k patches), converging when they are similar and staying wide when they are diverse, stretching along the axis on which they differ more, clamped between `s_min` and `s_max`, with widening and shifting probes to test inference and generalisation. Prototype: centre = the recency-weighted (optionally reward-weighted) mean of the harvests plus a random offset of up to one spacing; spacing per axis = K times the interquartile range over 1.35 of the harvests, shrunk toward the broad grid with 3 pseudo-harvests, clamped; every 4th ranking a probe, alternately *widen* (spacings times 2, with the offset) or *extrapolate* (the centre shifted by 2 spacings along the least-squares direction in which the participant's own rewards rose: nothing of the true map enters). Simulated foragers (oracle, learner, softmax, curious, nearest) on 8 worlds, a ranking at every patch leaving (5 to 13 rankings per session).
- **The grid does not zoom much:** with K=1 the spacing is about 0.22 for the oracle and 0.29 to 0.30 for the others (s_max 0.333, s_min 0.130), whether the window is the last 5, 8 or 12 harvests or the last 2 patches. Even a good forager harvests a spread of bushes (patches are diverse and any bush above the marginal value is taken), so the harvested set is about as wide as the region of acceptable bushes (a spread of about 0.2). Weighting each harvest by its reward (power 1 or 2) narrows it a little (oracle 0.20 to 0.21, others 0.22 to 0.26); K=0.6 with reward power 1 gives 0.165 to 0.20 for every agent: a constant-size grid that follows the region, with **little separation between expert and novice agents** (oracle 0.165 to 0.177 against 0.18 to 0.20). **Whether human foragers differ more than these agents is open.**
- **What it does give:** 43 to 62% of the cells lie within 0.12 of a recently harvested bush (more for larger N: 0.65 for the oracle at N=12), the best cell is within 0.92 to 0.97 of the peak in nearly every window, and over a session the cells cover the region paying at least half the peak with a mean distance of 0.03 to 0.05 (one even grid: 0.121) on PSC_S1 and 0.05 to 0.07 on PCX_S3. The middle cell is the best in 25 to 32% of the normal windows.
- **Probes:** *widen* gives spacing 0.32 (cells within 0.12 of a harvest fall to 0.31 to 0.32 from 0.43 to 0.49); *extrapolate* lands far from experience on PCX_S3 (0.18 against 0.43) but not on PSC_S1 (0.44 against 0.49), only 8 to 17 events. **Two traps found:** with the spacing near s_max there is no headroom to widen or shift (the grid is clamped to the unit square), so K must leave room; and a probe without the random offset made the middle cell the best in 87% of the widen windows (fixed: now 50 to 53%).
- **Open choices (PI):** the window (N harvests, k patches), whether to weight by reward, K (the span of the grid in spreads), and whether to combine with a performance staircase for the scale. The probe schedule and sizes are placeholders. Not simulated: how participants would rank these grids (pay, recovery of their belief) and any steering of the grid by foraging behaviour.

**Harvest grid, second version: spacing from the variance, jittered middle, the default map (PI, 2026-11-24; `scripts/harvest_grid.py rules|table`, `docs/pilots/PSC_S1_harvest_grid_rules.png` and `.txt`; replaces the figures of the first version, deleted: their numbers stay in the entry above).** PI: keep the last N harvests, relax the centring and the spacing, set the grid from k1 and k2 (above 1) times the variance along shape and colour so that it reaches beyond the sampled range, try a substantial random jitter of the middle instead of centring on the mean, test on the default map (the PSC and PSP layout: a wide Gaussian away from the corner and the middle: PSC_S1, peak (0.71, 0.71), spread 0.27) and draw each grid as its own panel (rankings 1 to 4 in columns, one row per rule). Probes are off for now.
- **The SD version saturates; the variance version does not.** The harvests of a forager spread over the square have a standard deviation of about 0.28, so k times it is over the maximum spacing for every k above 1.2: the rows for k = 1.5 and 2.5 were identical and every grid was the even grid (spacing 0.30 to 0.32, 62% of the windows clamped at s_max). With the variance itself (about 0.08), spacing = k x variance is 0.20 at k = 3 (6% clamped) and 0.26 at k = 5 (50% clamped), and it falls much faster when the harvests are similar: spacing of the oracle forager 0.149 against 0.23 to 0.24 for the others at k = 3 (0.19 against 0.29 to 0.30 at k = 5; the SD rule gives 0.26 against 0.32). Variance is in feature units squared; it works because the features run from 0 to 1. **The rule used is spacing = k x variance** (`spread="var"`), with the SD and the interquartile range as options. The prior for a small sample is a pseudo-sample at the maximum spacing (3 pseudo-harvests).
- **Placement by jitter** (windows of rankings 3 and later, 8 worlds x 5 foragers, k = 3): centred on the mean, cells outside the range of the harvests 2%, cells within 0.12 of a harvest 57%, middle cell best 36%, best cell 0.94 of the peak, coverage of the region paying half the peak over a session 0.050; jitter up to 1 spacing: 27% outside, 51% near, 25% middle, 0.94, 0.051; up to 2 spacings: 42% outside, 43% near, 16% middle, 0.90, 0.058. More jitter means more cells beyond the experienced range (the generalisation test) and less middle-cell advantage, at the price of grids that sometimes sit off the high-value region (the best cell falls to 0.90 of the peak at 2 spacings).
- **Open:** other placement rules (shifted toward the rising reward, away from the mean, to cover what the window has not), k1 and k2 differing, the clamps, the window N, and how participants would rank these grids (pay, recovery of their belief).

**PI's fixed-schedule idea: a broad grid at ranking 1, then a fixed shift and zoom toward the true value region at every ranking, independent of history (PI's suggestion, 2026-11-24; an ad hoc check of the geometry, not saved as a script).** PSC_S1, 8 rankings, spacing falling linearly from s_max 0.333 to s_min 0.130, the middle moving linearly from (0.5, 0.5) to the target, 300 simulated participants; errors in map spreads (0.27). Observer measures: the centroid of the cells of the last three grids against the peak, and a straight line fitted to the eight grid middles and extended one step against the peak.
| schedule | middle cell best | late centroid error | drift extrapolation error | level of a random pick, ranking 1 to 8 |
| linear drift to the peak | 0.83 | 0.16 | 0.16 | 0.35 to 0.86 |
| + jitter up to 1 spacing | 0.27 | 0.28 | 0.36 | 0.32 to 0.81 |
| + target displaced 2 final spacings (random direction per participant) | 0.17 | 0.74 | 0.94 | 0.32 to 0.64 |
| + target displaced 4 final spacings | 0.14 | 1.23 | 1.58 | 0.32 to 0.41 |
| zoom levels in random order, jitter 1, displaced 2 | 0.19 | 0.78 | 0.86 | 0.49 flat |
| slower zoom (reaches 60% of the way), jitter 1 | 0.26 | 0.63 | 0.55 | 0.32 to 0.58 |
- **A schedule that zooms on the true region is informative about it by design**: with no jitter the grids' centroid is within 0.16 spreads of the peak and the middle cell is the best in 83% of the windows from ranking 3 on; jitter alone removes the middle-cell advantage but still locates the peak to about 0.3 spreads; a random displacement of the target (fixed per participant, independent of history) trades the leak against the zoom (displaced 2 spacings: errors 0.7 to 0.9 spreads, the level of a random pick at ranking 8 down from 0.86 to 0.64).
- **The level term of the pay rule breaks:** a ranker who picks a cell at random earns a level that rises from 0.35 to 0.86 with the ranking number, and always picking the middle cell from 0.54 to 1.00, so the level pays for the schedule, not for knowledge; it would have to be measured against the window's best cell, or dropped. Shuffling the zoom levels removes the time trend (0.49 flat) and with it the "finer as experience grows" property.
- **Not simulated:** how participants rank these grids; a schedule indexed by the session clock instead of the ranking number (everyone at the same time sees the same zoom whatever number of patch transitions they made) is proposed.

**Pilot value maps: stretched Gaussians in PCX_S2, PSC and PSP (PI, 2026-11-25; `value_maps.calibrate_map` class `stretched`, `design/tables/{PCX,PSC,PSP}.json`, realised cells, rebuilt assets and worlds).** The PI asked for the PSC and PSP maps to be stretched Gaussians like PCX_S2, varying the amount and the direction of the stretch (1:2, 1:1, 2:1), and PCX_S2 to be 2:1 (it was 1.6:1). *Decision:* PCX_S1 2:1 on the corner (unchanged), PCX_S2 2:1 at (0.12, 0.65), PSC 2:1, 1:2 and round, PSP 1:2, 2:1 and round (shape width : colour width). A new table class `stretched` puts an axis-aligned Gaussian exactly at `at` with `aspect`, its size solved for the Gini (the round class takes no aspect: the existing round cells draw `aspect` as a nuisance that it ignores, so giving it the aspect would have stretched them at random); `value_maps.default_interaction` returns None for it (the interaction follows). *What the checks showed (`scripts/pilot_figures.py trends`, `pilot_report.PILOTS`):*
- **A stretch at a fixed width product breaks the Gini.** Keeping each map's geometric-mean width and stretching it changed the share of the bump inside the unit plane: Spacing's Gini went 0.53, 0.55, 0.50 (hold 0.03 failed) and Sparsity's 0.45, 0.55, 0.60 (span 0.15, needs 0.20). The stretched maps therefore have both widths scaled together until the Gini is the real design's (0.50 for PSC; 0.40, 0.50, 0.60 for PSP; 0.55 for PCX), which `calibrate_map` does by solving the width.
- **Spacing 2 needed the right peak, not a weaker stretch.** A 1:2 map at the old centre (0.21, 0.58) sat on the left edge, so the edge cut it into a one-way slope that a plane fits: nonlinearity 0.22 and interaction 0.04 against 0.40 and 0.09 to 0.13 for its neighbours. Rejected: widening it to 1:1.4 and moving the peak to shape 0.25 (it passed the holds, 0.095 and 0.39, but weakened the stretch the PI wanted); moving the peak alone to shape 0.28 (nonlinearity 0.43 but interaction 0.06, spread 0.07 against 0.05). *Chosen:* Spacing 2 is Spacing 1 turned (shape and colour swapped) and reflected in shape, centred at (0.288, 0.712): the fits are symmetric under swapping and reflecting, so it has Spacing 1's Gini, interaction (0.09) and nonlinearity (0.40) exactly, and its peak differs from the other two sessions' ((0.712, 0.712), (0.578, 0.21)) so each session still needs fresh learning.
- **The trends that hold** (realised maps): Complexity: interaction 0.09, 0.17, 0.40 (span 0.31, needs 0.30), nonlinearity 0.14, 0.51, 0.92, Gini 0.55 in all three. Spacing: Gini 0.50 in all three, interaction 0.09, 0.09, 0.13 (spread 0.04, tolerance 0.05), nonlinearity 0.40, 0.40, 0.41. Sparsity: Gini 0.40, 0.50, 0.60, interaction 0.06, 0.08, 0.21 (spread 0.150 against a tolerance of 0.15: on the limit; the round maps' were 0.098, 0.150, 0.210), nonlinearity 0.87, 0.76, 0.80. The bush Gini of the generated worlds is within 0.006 of the map Gini.
- **Gains.** PSP: the standard anchor solve (the learner earns 1124, 1114, 1131 against 1125 on the 40 check worlds; gains 1.38, 1.61, 2.25, peaks 5.5, 6.4, 9.0; the mean bush value 2.24, 2.08, 2.03). PCX_S2: gain 1.739, peak 7.0, learner 1126. PSC (longer sessions, so the anchor solve would ask for more points): S1's gain solved (1.2545, 1128 learner points), then S2 and S3 measured at that gain (1058, 937 points) and scaled by the ratio (1.3375, 1.5113), realised again with the gains fixed: 1128, 1124, 1135 points. The same procedure as the 2026-11-23 redesign, whose per-session gains were set by hand.
- **Not redone:** the PSC world seeds (9610, 9714, 9805), picked from 20 candidates per session so that the optimal bushes per patch rise evenly for the old round maps, are kept; with these maps the rise is not checked. The patch-foraging benchmarks and `docs/pilots/agents.md` for PSC, PSP and PCX_S2 are stale (not re-run, per the rule against re-running baselines unprompted); `docs/pilots/SUMMARY.md` says so.
- **Consequences:** the tables, the realised cells (PCX id 2, PSC and PSP) and the sessions' assets, worlds and ranking pools were rebuilt (`cells.py realize`, `build_experiment.py`; PCX_S1, PCX_S3 and PSP_S3 only gained the new ranking config fields); the old PNGs of `docs/pilots/` (the pilot figures, `PSC_layout.png` and the prototype figures) were deleted and replaced by two key figures from `scripts/pilot_figures.py`: `pilot_trends.png` (maps with the world's bushes, descriptor trends, the Spacing hex layouts) and `pilot_ranking.png`.

**The dense 5x5 ranking grid (PI, 2026-11-25; `scripts/dense_grid.py`, `docs/pilots/pilot_ranking.*`; a prototype, nothing in the game).** The PI's idea after the 3x3 and harvest-driven grids: show a dense grid with the peak exactly on a grid point, ask the participant to harvest the best 5 bushes in any order, and score the summed true value against the best 5 of the grid (payment, normalised to 100 points per set, to be fixed later). A point on the maximum gives every grid a gradient to the best bush; picking 5 lets people express a preference for shape or colour (the pattern of the 5 shows the stretch they believe in). *Iterations and what each settled:*
- **Size.** 6x6 first, then 5x5 (25 bushes; less to search and to harvest). The score saturates (the best 5 of a grid near the peak are within a few percent of five peaks), and a random 5 already earns about half: the payment rule has to subtract a baseline (open).
- **Where the peak sits.** The first version drew a random peak position per participant; the PI wanted every participant to see the same grids ("no individual variability"), so the positions are drawn once per session at design time from a generator seeded by the session's name. A first ranking centred over (0, 0) to (1, 1) with the peak somewhere off the grid was relaxed to the peak on the grid at every ranking (widest spacing at which it fits). The restriction "peak in the inner 3x3" was dropped (the peak may be on the border; a map's edge pins the peak's index: PCX_S2's peak at shape 0.12 is always in the first column).
- **The schedule is a share, not a spacing.** A linear fall of the spacing across rankings was replaced by a linear rise of the share of points inside the half-peak contour (24, 30, 36, 42, 48%; PCX_S3 36, 40, 40, 44, 48% because its thin ridge already has 9 of 25 points inside at the widest grid, so it starts broader and converges less), with the spacing chosen for the drawn position so the count is exact where a position can reach it (within a point or two elsewhere), never widening between rankings. Cost seen: some sessions' spacing plateaus over rankings 3 to 5 and the progress comes from the peak moving in the grid, and a grid can hang to one side of the peak. Tried and rejected: unique rows of the peak for PCX_S2 with exact counts (none exists), and a unique row across rankings with counts within two points (none either).
- **The grid stretches with the map.** On a square grid the best 5 of a 2:1 map are 3 in a row and 2 in the next at every spacing (the order of the values depends on the stretch only); 4 + 1, which shows the stretch, needs a colour spacing 1.41 to 2.0 times the shape spacing. The ratio rises linearly over the session to r^0.77 (1.7 for 2:1; PCX_S3's tilted ridge 1.3), so rankings 4 and 5 of PCX_S1 show 4 + 1. Tilting the grid was rejected (the PI: no tilting).
- **Convergence of the other sessions follows Complexity 2.** The PSC and PSP sessions and PCX_S2 share the geometric-mean spacing of PCX_S2's first grids (0.210, 0.157, 0.124, 0.129, 0.128), with the peak's position chosen towards the shares; the share is then the thing that gives (PSP_S1 overshoots to 52% inside from ranking 3 on and PSP_S3 stays at 36%): matching the spacing and the share exactly pull apart and the spacing won. The reference numbers are fixed in `dense_grid.REFERENCE`, so a change of a map does not move them.
- **Pilot data on the number of rankings.** The downloaded database (the PI's own runs excluded): 33 non-practice sessions of 11 participants in PCX, PSC and PSP had 4.7 rankings per session on average (1 to 8; PCX 4.8, PSC 5.1 with S3 3.7, PSP 4.2); the simulated learner at one ranking per patch leaving had 5 to 7. So five rankings.
- **Not built, not decided:** the C# stage and the pool (`ranking.py`), the mirrored replay and validator rules, the payment rule (100 points per set, one set paying at random, a baseline and saturation correction), the camera for 25 bushes and aiming among them, and whether the repeated peak bush is noticed or lets an observer intersect the lattices out (a leak the 3x3 and the fixed-schedule studies below measured in other forms).

**Fixed-schedule grid prototype (PI's hybrid, 2026-11-25; `scripts/fixed_grid.py`, `test_fixed_grid.py`).** The displaced fixed schedule of the entry above, drawn on five sessions: a broad 3x3 grid at ranking 1, then spacing linear from 0.33 to the finest and the middle linear from (0.5, 0.5) to the target (the peak plus a per-participant displacement of two fine spacings), jitter of up to one spacing from ranking 2. Lowering the jitter from 1 to 0.3 spacing converged the grids on the valuable region (best cell 0.9 or more of the peak in most rankings) at the cost of the middle cell becoming the best more often (0.83 with none against 0.27 with jitter 1, measured earlier) and of a cleaner path that points at the target. Superseded by the dense grid; kept as the prototype of the 3x3 variant.

**Dense grid: the peak's position is searched to vary across rankings (PI, 2026-11-25; `dense_grid.schedule`, `docs/pilots/pilot_ranking.*`).** The PI: the peak sat in the same spot too often (Complexity 2: always on the left and mostly in the top two rows), and participants should have to judge where the peak is instead of always taking an extreme grid position; vary it across rankings, let the grid be a little smaller if that helps, keep the shrinking progression similar across sessions. *Method:* the design-time draw of positions was replaced by a beam search over the five rankings' positions with costs for the same cell (4), the same column or row in two rankings (2 each, plus 1 for consecutive rankings), a border coordinate (1 each), a count away from its target (0.8 a point), a fall in the count (1.5 a point), and a grid smaller than the reference spacing (8 per unit of shrink; 100, 95, 90 or 85% of it allowed; the spacing never grows more than 5% between rankings). Compared on the nine sessions (distinct columns and rows summed, border coordinates): the earlier draw 27 and 26 with 39 border coordinates; a first search 31 and 29 with 36 (but the count fell between rankings 15 times); the chosen weights 30 and 28 with 36, no falls, shrinking by 0.15 of the reference at most in one ranking (PSP_S3 and PSC_S2 85% twice). Higher count weights bought a closer share and 3 to 4 fewer distinct positions.
- **The map's edges set the limit, not the search.** The peak must be a grid point and the grid must lie in the map, so a peak at 0.71 on an axis allows only the last columns or rows at the reference spacing and the middle ones only once the spacing is below about 0.13 (PSC_S1 columns 3 only at ranking 1, 1 to 4 at ranking 5); Complexity 2's peak at shape 0.12 allows columns 0 and 1 at every ranking and rows 2 to 4 (it now visits (0,3), (0,4), (1,4), (0,2), (1,3)); Complexity 1's corner peak is always (4, 4). Putting the peak in the middle of the grid at every ranking would take a spacing below 0.07. A grid that ran past the map's edge (dropping the points outside) was not tried: it would change the 25.
- **Cost seen:** the share of points inside follows its targets less closely (Spacing 1 reads 40, 40, 40, 40, 60% against 24 to 48%; Spacing 3 stays at 44% from ranking 2), because the positions that hide the peak from the edges do not have the counts. The weights are the constants `W_*` of the module.

**Dense grid: a feasibility table and one solver replace the four placement paths (PI, 2026-11-25; `dense_grid.build_table`, `solve`, `plan_session`, `test_dense_grid.py`, `docs/pilots/pilot_ranking_options.txt`).** The PI asked for a systematic way to balance a share of points inside the value region that rises evenly and noticeably (anywhere in 20 to 50%, endpoints adjustable), the peak as a grid point, a peak position that varies, and the special rules of Complexity 1, 2 and 3, because the beam searches (reference spacing, share-driven, smooth, planned) took many slow iterations and per-session weight tuning. *Why it was slow:* each beam state regenerated and scored the same candidate grids with a Python call per grid, and the weights competed in one sum, so a weight changed for one session moved another. *Method:* (1) a table per ranking (the ratio rises as (ranking / last) ** power, powers 1 and 2) of, for every spacing on a 0.005 grid and every peak index, whether the grid fits, the count inside and whether the best 5 are in the peak's row, in one vectorised call (about 0.01 s a table); (2) a vectorised beam search over the table with hard constraints (the count never falls, rises by 1 to 4 a ranking and by at least 4 in all; first and last counts in the session's ranges, default 4 to 7 and 10 to 13 of 25; the geometric-mean spacing never grows, falls at most 30% a ranking and ends at 50 to 72% of its first; per-session rules at the last ranking) and costs by preset: `even`, `balanced`, `diverse` (uneven rise, repeated cell, column or row, border positions, a narrow first grid, the spacing's total fall, a high last count). Where no plan exists the constraints are relaxed in a fixed order (wider count ranges and zoom, steps of 0, a bigger fall) and the relaxation is reported. All nine sessions and three presets solve in about 2 s. *Session rules:* Complexity 2's last grid must have a column to the left of the peak and the best 5 in the peak's row (`min_col` 1, `row5`; last count 10 to 11, the loosest that allows it: the peak at the top of the grid), Complexity 3's ratio ends at 1.3, Sparsity 1 starts at 8 to 11 points (a colour-wide map has 10 of 25 inside even at a coarse spacing) and ends at 11 to 13; Complexity 1 is pinned at (4, 4) by its corner peak, so its three presets agree. *What the presets differ in* is in `pilot_ranking_options.txt` (counts, positions, spacings, how varied the positions are per session); the figure uses `balanced`, `PRESET` picks another per session. *Cost seen:* the share ends at 40 to 52% (10 to 13 of 25) in all sessions and at 40% only where a rule asks for it; Complexity 1's colour spacing no longer falls (0.245 to 0.230) because the ratio rises while the shape spacing falls; Sparsity 1 starts at a finer spacing (0.13) than the others.
- **Addendum (PI, 2026-11-25): no special rule for Complexity 2; the peak's column and row differ from ranking to ranking.** The Complexity 2 last-grid rule (a column left of the peak, the best 5 in its row, last count 10 to 11) was removed from `dense_grid.SPEC` and the solver (`row5`, `last_rules`, the table's best-5 flag are gone); Complexity 2 now has the default ranges and the map's own final ratio (2:1, 1.7). In its place a general rule: the peak's column and row at ranking r differ from those at r - 1, a hard constraint (`repeat` "both") tried first at each relaxation level of the other constraints, else a cost of 10 per repeated column or row (`soft`). Kept as the soft fallback because the hard rule alone forced heavy relaxations of the share (Complexity 2 ended at 15 of 25 points with a plateau; Spacing 1 and 2 and Sparsity 1 at 60%). *Result* (balanced preset, consecutive repeats of column / row): Complexity 3, Spacing 3, Sparsity 2 and 3: none; Spacing 1: 1 / 0, Spacing 2: 2 / 0; Complexity 2: 2 / 1; Sparsity 1: 4 / 0; Complexity 1: 4 / 4 (the corner pins it). *What the repeats are:* a peak at an edge of the map has one or two usable columns or rows at a coarse spacing (Complexity 2's shape 0.12 gives column 0 until the shape spacing is 0.10; Sparsity 1's narrow shape width puts three columns inside the contour for any central position, so the count cap of 13 of 25 leaves only the left-hand positions). Raising the share ceiling or starting coarser would free those positions at the cost of a higher last share.
- **Addendum (PI, 2026-11-25): the first grid is at least 0.19 wide.** Some first grids were tight (Sparsity 1 0.13, Sparsity 3 0.125, Complexity 2 0.165); lowering the first count range (2 to 5 of 25) did not help (the count also depends on where the peak sits, so a lower target can be met by a tighter grid with the peak at the grid's edge: Spacing 1 and 2 and Sparsity 2 got tighter, Complexity 2 and Sparsity 3 broader). A hard floor on the first grid's geometric-mean spacing, `first_geo_min` 0.19 (the broadest every session can reach; Complexity 1 is 0.245, Spacing 1 and 2 0.22), is now in `DEFAULT_SPEC`. Effects: consecutive repeats of the peak's column or row over the nine sessions 18 to 15 (Sparsity 1's vanish; Complexity 2's rows rise from 1 to 2: the coarser first grid leaves the peak fewer rows); Sparsity 1 starts at 10 of 25 (40%) and ends at 15 (60%) (`SPEC`: first 10 to 11, last 13 to 15, zoom 0.4 to 0.85; the 52% ceiling is given up for that session). Counts of the balanced preset now: Complexity 1 6 to 10, Complexity 2 7 to 13, Complexity 3 9 to 13, Spacing 1 6 to 12, Spacing 2 6 to 11, Spacing 3 6 to 13, Sparsity 1 10 to 15, Sparsity 2 6 to 13, Sparsity 3 5 to 12.

**Build of the dense ranking: the fixed schedule, the 25-bush stage, the lifted camera, the top-k score (PI, 2026-11-25; `RankingBreak.cs`, `CameraController.cs`, `RankingSets.cs`, `SessionConfig.cs`, `scripts/ranking.py` `dense_pool`, `replay.py`, `visibility.py`, `validate_run.py`, `design/FOR.py` `DENSE_RANKING_FIELDS`).** The PI asked for the dense grid machinery in the game, a fixed schedule (rankings at 30, 60, 90, 120 and 150 s in all pilot sessions, the same times in the 200 and 220 s sessions; the tutorial unchanged) so everyone completes exactly five, and a soft cap (wait for the end of a harvest bout). *Decisions (all recommended by the plan and accepted):*
- **Schedule.** `rankingTimes` (session seconds on the unpaused clock; the clock is held in a ranking). A ranking falls due at its time and starts at the next moment no bout is under way; a bout that outlasts `rankingMaxWait` (10 s) is cancelled. Logged as `rank_due` (n, scheduled, elapsed); `rank_leaving` is not logged in these sessions; a resume continues from the number of breaks done. With `rankingTimes` empty the patch-leaving rules apply (the tutorial).
- **Pool.** `rankingDesign` "dense": set k is the k-th grid of `dense_grid.plan_session` (preset `rankingGridPreset`, balanced); 25 bushes, ids `k * 25 + slot` with slot `a * 5 + b`, at one lattice for every set: shape index a left to right, colour index b near to far, `rankingGridSpacing` 6 units, the middle `rankingGridDistance` 24 ahead (`layout` "grid", `pickCount` 5 in the file). Position encodes the features, ordered like a map, not scrambled: the dense grid is meant to let a participant express a shape or colour preference, which needs the neighbourhood visible; scrambling would only add visual-search noise. Moisture is a constant; fruits pay nothing on the stage as before.
- **Stage view.** The camera rises by `rankingCameraLift` (11 units) and pitches down to look at the grid's middle (about 31 degrees at these numbers) over `rankingCameraBlend` (0.6 s) before the set grows, and sinks back at the end; the view may turn `rankingLookRange` (12 degrees) from it meanwhile; the real world stays grey behind. A first-person view hides rows behind rows, a straight-down view would erase the canopy's height (the shape cue is its width-to-height ratio); 31 degrees keeps both. The harvest rule needed no new aim rule: the crosshair rule is already a ray against the canopy ellipsoid from the camera's position and view direction (`HarvestManager.Aimed`), so a lifted, pitched camera works as is; `replay.py` adds the lift to the eye height from `rank_go` to the set's end and `visibility.py` while a set stands.
- **Picking.** Harvesting a bush picks it (committed, as in the arc ranking); the ranking ends at the 5th pick or after `rankingSeconds` (45 s), scoring what was picked; no rank numbers: the picked bush keeps its spent look and a small "OK" label (the UI font has no check mark), the HUD shows "Picked n / 5" and the countdown. Values and the sealed "+???" stay hidden.
- **Score.** `top_k` points mode: 0 to `rankingTopKPoints` (100), the picked values' sum against the grid's best 5, from the expected sum of 5 random bushes (so a random pick scores about 0, the best 5 score 100, fewer picks sum fewer values); `rankingPaid` "one": one ranking, drawn from the world seed (`paid_set_index`), pays its score, the others 0; "all" pays every ranking. This pay rule is provisional (PI: tweak later); it is isolated in `top_k_score` / `RankingSets.TopKScore` and `paid_set_index` / `PaidSetIndex`. The `ranking_sets` row keeps its columns: `correct_pairs` is the number of the picked bushes among the grid's true best 5 and `total_pairs` is 5; `points` is the paid score; the `rank_set_end` payload also has `score` and `paid`.
- **Mirrors.** `validate_run.py` checks scheduled breaks (a break no earlier than its time and at most `rankingMaxWait` + 1 s later, every scheduled break of a completed session, `rank_due` numbering) and recomputes the dense scoring independently; the patch-switch, cooldown, minimum-bushes and last-seconds rules are skipped in a scheduled session. `ranking.py` has the pool and the scoring (`test_dense_pool.py`).
- **Checked in a build.** A standalone Linux build on a virtual display (offline: `online.json` disabled in the build copy only) shows the first ranking at session second 30, the lifted view, the 5x5 grid on the disc with the banner, the counter and the 45 s countdown; two harvests gave "Picked 2 / 5" and the validator passed all checks on that partial run. Not checked: the full five rankings, the rankings that time out, a resume mid-schedule, the WebGL build, and the grid's look on other window sizes. **Open:** the spacing, lift and pitch (tuning from screenshots), whether the grid should be drawn larger, the pay rule, a participant-facing instruction text for the dense ranking, and the menu's time quote (five rankings of up to 45 s add up to 225 s of ranking time).
- **Addendum (PI, 2026-11-25): no look limit in the dense ranking; a larger stage view.** The ±12 degree look range (`rankingLookRange`) stopped the PI aiming at the whole field; it is removed entirely (the field, `CameraController`'s clamp and `BlendToStage`'s range argument): the view turns freely as in the foraging, within `lookPitchLimit`. To make the grid and the disc fill more of the screen the stage numbers were searched with a pinhole model of the camera (75 degrees vertical field, the 25 canopies' extremes, margins for the banner and hint, fitting a 4:3 window): the grid's share of the screen area rose from 0.30 to about 0.40 (16:9) at the same spacing (6 units) by moving the grid's middle from 24 to 20 units ahead and the camera from 16.1 to 18 units high (`rankingGridDistance` 20, `rankingCameraLift` 12.9), which pitches the view from 34 to 42 degrees; pitches above 42 give 0.41 to 0.44 but lose the canopy's height (the shape cue). A larger spacing does not help (the bushes then look smaller). Screenshot check in a build: the grid and disc span about 57% of the width and 67% of the height at 1280 x 720. The bushes were not scaled up (a uniform scale of the stage's bushes would change their size against the foraging; not tried). Seen: the "Hold Space to harvest" hint plate overlaps the near row of the grid.
- **Addendum (PI, 2026-11-25): nothing above a picked bush; a closer camera at the same pitch.** The "OK" label above a picked bush is gone (the HUD's "Picked n / 5" counts the picks; a picked bush keeps its spent look); only the arc ranking still shows rank numbers. The stage view keeps its 42 degree pitch but the camera is lower and closer: spacing 5.5 (the widest canopy is 5 units, so 0.5 apart), the grid's middle 18.2 units ahead, the camera 16.4 units high (`rankingCameraLift` 11.3; it was 20 ahead, 18 high, spacing 6). The pinhole model (4:3 window fitting the whole grid) gives the same share of the screen (0.43 at 16:9) with the middle bush about 10% wider on screen (0.075 of the width against 0.068); a spacing of 5 would be closer still but leaves the widest canopies touching. A screenshot of a build at 1280 x 720 confirms the view.
- **Addendum (PI, 2026-11-25): more space between the bushes, a larger disc.** Spacing 5.5 to 6.0, the grid's middle 19.6 ahead and the camera 17.6 high (`rankingCameraLift` 12.5; the least distance at which the whole grid fits a 4:3 window at a 42 degree pitch), the disc's margin around the grid `rankingStageMargin` 4 to 6.5 in the dense design. Checked in a build at 1280 x 720. The PI also asked whether the stage could be shown without moving the player's camera at all (a disc of zoomed bushes seen from a similar angle); the plan was described, not built: an independent stage camera (see the next entry when built).

**An independent stage camera for the dense ranking: the player's camera does not move (PI, 2026-11-25; `RankingBreak.EnterStageView`, `HarvestManager.SetStageView`, `replay.py`, `visibility.py`; supersedes the lifted main camera of "Build of the dense ranking").** The PI asked whether the stage could be shown without moving the player at all, as a disc of zoomed bushes seen from a similar angle. *Decision:* the overlay camera that already drew the stage layer leaves the player's camera for a ranking and stands `rankingCameraLift` (22.5) units above it, looking down at the grid's middle, with its own field of view `rankingStageFov` (50 degrees; the main view is 75). The player's camera is never lifted, pitched or blended (`CameraController` is back to its committed state; the 0.6 s blend and `rankingCameraBlend` are gone); the world behind stays in the player's own (grey) view. The stage camera's yaw is the view's and its pitch is the view's plus a constant offset, set when the ranking begins so the grid starts in the middle of the screen whatever the view's pitch (the stage camera looks down `atan(height / rankingGridDistance)`, about 42 degrees); the mouse turns the view as before and the grid moves on the screen as it turns. *Numbers* (the pinhole model, a 4:3 window fitting the grid, 42 degree pitch): a 50 degree stage view at spacing 7 fits at 30.6 units (height 27.6, so `rankingCameraLift` 22.5): the grid takes about 0.49 of the screen area against about 0.45 for the 75 degree view at spacing 6, with a middle bush 0.075 of the width against 0.071; a narrower view also compresses the far rows less. Spacing is 7.0, the disc's margin 5.5 (7.5 made the disc run off the bottom of the screen). *Aim:* the ray test is unchanged but uses the stage camera's position and pitch (`SetStageView(lift, pitchOffset)`, set when a set goes live and cleared when it ends). *Logging:* the `rank_set` event carries `stage_lift`, `stage_pitch_offset` and `stage_fov`; the trajectory still logs the player's yaw and pitch. `replay.py` takes the lift and the offset from the event (replacing the config-based lift) and `visibility.py` also the field of view; the replay of a played ranking reproduced every logged harvest. *Checked in a build:* the first ranking at 30 s, the grid and disc filling the middle of the screen, the picks counted, the validator's 19 checks passing; the disc's margin of 5.5 was not looked at in a build. *Open:* the world's bushes are partly visible behind the disc at the sides; the hint plate overlaps the near row.
- **Addendum (PI, 2026-11-25): the world behind the dense stage is hidden.** Looking around during a dense ranking made the PI motion sick: the world behind the stage turned at the player's camera's 75 degree field of view and the stage at its own 50 degrees (about 1.5 times faster across the screen), from a camera 22 units higher, so two layers moved at different rates. Not inevitable with an independent stage camera. Options weighed: (1) freeze the view and move the crosshair over a fixed stage (nothing moves; the aim ray is unchanged because the yaw and pitch are still logged; needs the crosshair drawn at the ray's projection, a frozen camera rotation and a fixed stage in `visibility.py`; a pointer on a board instead of looking around), (2) hide the world behind the stage, (3) match the stage's field of view to the main camera's (loses the zoom, leaves the parallax). *Chosen (PI): option 2, the smaller change:* while a dense stage stands the main camera draws only a flat grey (`rankingBackdrop`, culling mask 0, solid colour (0.42, 0.44, 0.47)); the overlay stage camera draws the stage layer over it; the world returns, grey and fading to colour, when the set ends while the stage shrinks. The stage still turns with the view, as a single layer. Option 1 remains the stronger fix if this is not enough. Checked in a build: the grey backdrop, and the disc (margin 5.5) now inside the screen.

**Dense ranking, option 1: a fixed view with a cursor (PI, 2026-11-25; supersedes the stage following the view and the flat backdrop; `CameraController.FreezeView`, `RankingBreak.EnterStageView`, `AimCrosshair.StageCursor`).** The forced perspective change and the world disappearing were still awkward after the flat backdrop, so the PI chose option 1: nothing in the picture moves. While a dense stage stands the main camera and the stage camera are fixed (the stage camera at the pose it had when the ranking began, the main camera as the player left it, the world visible behind as in the foraging); the mouse still changes the yaw and pitch (logged as always), but they no longer turn a camera: they move the aim, drawn as the crosshair over the fixed stage (`AimCrosshair` places it at the viewport point where the aim ray, the yaw and pitch plus `stage_pitch_offset`, falls in the stage camera's view; the ring is sized for the stage's field of view). The aim may move 0.8 of the stage view's half width and 0.9 of its half height from the start. When the set ends the yaw and pitch return to what they were when the view froze, so the player comes back to the view they left. The aim ray and so `replay.py` are unchanged (it reproduced every logged harvest of a played ranking); `visibility.py` takes the stage view's fixed yaw and pitch from the `rank_set` event (`stage_yaw`, `stage_look`) and its field of view. `rankingBackdrop` stays as a switch, now off. *Checked in a build:* the stage, the disc and the world behind are identical before and after mouse movement and the cursor moves (a screenshot pair); picks work; the validator's 19 checks pass. *Not checked:* whether it is comfortable (the PI will try it), how the cursor behaves at the edges of the screen, and the pointer feel of the mouse gain (the cursor moves about 1.5 times faster across the screen than the old view turned, at the stage's 50 degree field). If it does not work the fallback is the earlier raised main camera ("Build of the dense ranking"). *Open:* the "Hold Space to harvest" hint plate overlaps the near row.

**Failed stage-view methods removed; the stage becomes a tilted hillside (PI, 2026-11-25; `RankingBreak.cs`, `SessionConfig.cs`, `CameraController.cs`, `HarvestManager.cs`, `replay.py`, `visibility.py`, `ranking.py`, `design/FOR.py`).** Every way of viewing the 25-bush stage from a moved or second camera made the PI motion sick or felt wrong: the lifted, pitched main camera (nauseating with free look), an independent stage camera (two layers at different field of view and parallax), a flat grey backdrop (the world disappearing), and a frozen view with the crosshair as a cursor (forced perspective change). All code for them is removed to prevent bloat: the stage camera, backdrop and cursor mode in `RankingBreak`, `rankingCameraLift`, `rankingStageFov` and `rankingBackdrop` in `SessionConfig`, `design/FOR.py` and `ranking.py`, and the lift and stage-pose mirror code in `replay.py` and `visibility.py`; `CameraController`, `AimCrosshair` and `HarvestManager` are back to the committed state. The player's camera is never moved in a ranking. The look limit stays removed. `rankingGridDistance` is now 18 (spacing 7). *Direction:* a tilted hillside (the original arc idea with more landscape and more options): the 5x5 stage stands on a ramp rising away from the player at about 30 degrees, bushes upright, seen from the player's ordinary camera, so look, aim and harvest are the normal ones; a pinhole check gave full canopy visibility at 30 degrees, spacing 6 to 7, 14 to 18 units ahead, the grid filling 0.33 to 0.40 of the screen. Not built yet.

**Built: the tilted hillside stage (PI, 2026-11-25; `RankingDisc.cs`, `RankingBreak.BuildDisc`, `SessionConfig.rankingStageTilt`, `design/FOR.py` `DENSE_RANKING_FIELDS`).** The disc is tipped about the player's right by `rankingStageTilt` degrees (30 in the dense pilots; 0 = flat, as in the tutorial's old ranking), the far side up; the mask plane tips with it, bushes stand upright on the slope (ground = the slope plus the old dome, `RankingDisc.HeightAt`; the logged `y` is that ground, so replay, visibility and the validator are unchanged) and the player's camera is never moved, so look, aim and harvest are the normal ones. The disc's slope half-size is the horizontal half-size over cos(tilt), so it covers the same footprint. *Checked in a build* (PSP_S1, Xvfb): the 25 bushes stand on a visible hillside, the far rows are not hidden by the near rows, picks count (Picked 2 / 5) and the validator's 19 checks pass on the partial run. *Open:* the tilt, spacing, distance and drop are tuned by eye (the far row reaches the horizon; the nearest row is close to the bottom edge, and the hint plate overlaps it); the full five rankings, time-outs, resume and WebGL are unchecked; whether it still makes the PI motion sick (ordinary look, so not expected).

**Hillside tuning (PI, 2026-11-25).** Tried a slope pivoted at the near edge with the grid moved to 22 to 26 units (25 degrees) and at 18 units with 30 to 36 degrees: all rejected; the first layout was the best ("still fine to look down for the first row, just not as far"). Settled: pivot at the grid's middle, 30 degrees, `rankingStageDrop` 2 (was 3, in `DENSE_RANKING_FIELDS`), distance 18, spacing 7. The near-edge pivot code was removed again. Look-down angles to the row bases (eye 5.1): near row about 76 degrees at drop 3 (about 74 at drop 2), middle 24, far 0.

**"Selection" for participants; the tutorial plays the dense selection once (PI, 2026-11-25; `design/TUT.py`, `design/FOR.py` `RANKING_TEXT`, `ScoreScreen.cs`, `RankingBreak.cs`, `ranking.py` `dense_sets`).** Participants see the phase as a "selection" (they pick the best 5 of a grid; "ranking" had become inaccurate and "evaluation" sounds like a test); code, data and column names keep `ranking` (renaming deferred). Texts: banner "Select the 5 most valuable bushes. 100 points available.", counter "Selected n / 5", score label "selection", captions "Points earned from harvesting / selecting bushes", tutorial popups "Selection" ("**Select** the most valuable bushes based on what you learned"; "You earn up to **100 points** for selecting better bushes"; hidden points). The tutorial now uses the pilots' dense stage (hillside 30 degrees, drop 2, distance 22) and top-5 scoring with one selection at 45 s of its 120 s (`rankingTimes` one entry); its grid is the first of a five-ranking plan (`dense_sets` plans five and truncates, since the planner divides by rankings - 1). Checked in a build: the popup, banner, counter and hillside show at 45 s. Not changed: the pilot instruction pages still say "rank"; the bout-2 popup still says "then move to a new area" (no longer needed to trigger a ranking).

**Plan after the commit of 2026-11-25 (PI).** In order: (1) revisit the scoring of the selection (baseline, saturation, the paying rule, the tutorial and the score screen); (2) rename ranking to selection in the code in a commit of its own (`FormerlySerializedAs` on every serialised field; the mirrored pairs `RankingBreak` with `replay.py` and `visibility.py`, `RankingSets` with `ranking.rankings_to_points`, together), then decide on the stored names; (3) the checks listed in `docs/SCIENCE.md` (open questions); (4) the agent benchmarks on the new maps. In this and earlier entries "ranking" means what participants now call the selection.

**Code rename: ranking to selection (PI, 2026-11-25; code only).** The code now says selection: `SelectionBreak`, `SelectionSets`, `SelectionDisc`, every `SessionConfig` field (`rankingX` is `selectionX`, each with `[FormerlySerializedAs("rankingX")]`; the 11 session assets were re-saved and kept their values), the scripts (`selection.py`, `selection_plus.py`, `selection_recovery.py`, `test_selection*.py`) and their `selection_*` parameters, the hint triggers, the docs and the pilot figure files (`pilot_selection.png`). **Kept, because they are stored or on the wire:** the `ranking_sets` table, CSV and view, `ranking_points`, `ranking_pairs`, `session_rankings` and the server's `'rankings'` key (the migrations in `supabase/` and the fixtures are history and unchanged), the `rank_*` event types, the `ranking_picks` view, and the pool file's name (`*.ranking.json`) and format string (`ranking-pool`). The stored session row's `config` JSON carries the new field names for new runs; old logs and debugging data are unsupported by the validator as before. The ordinal ranks inside a set ("rank" of a pick, `rank_gain`, `PlaceRank`) are not renamed. Entries above this one use the old names: "ranking" there is the selection and `rankingX` is `selectionX`.

**Selection scoring (PI, 2026-11-25; `selection.py` `top_k_score`, `SelectionBreak.FinishSet`, `SessionConfig.selectionPaid`, `validate_run.py`).** Decided: (1) the score is the picks' summed value minus five times the grid's mean, over the best five's sum minus the same baseline, floored at 0 points (and capped at 100): unchanged from the first build; (2) saturation is not a problem on these grids (grid means 2.0 to 3.4 against best-5 means 4 to 6, even at the fifth selection; the mean subtraction keeps late scores from bunching at 100 without making them jumpy: a near-best swap costs 0.1 to 5 points, two swaps 4 to 15, a random pick from the top ten scores 60 to 87, measured on PSP_S1, PCX_S1 and PSC_S2); (3) 100 points a selection is the effective gain, to be tuned later if it is not enough; (4) **every selection pays**, the selection points are the sum of the five (maximum 500): `selectionPaid` defaults to "all" (the design, the C# default and the validator's fallback; "one", the selection drawn from the world seed, stays selectable); (5) a missing pick is not made up: the picks made are summed and the baseline stays 5 x the mean, so each missing pick counts as a bush worth nothing, which the PI wants strongly discouraged; (6) ties and plateaus are handled because the score is value-based: near-equal bushes swap for a few points. *Not decided:* the points-to-money rule, the end screen's wording, and whether 500 against about 1,100 foraging points (PSP_S1) is the right weight.

**Checks of the selection machinery (2026-11-25).** A standalone Linux build (PSP_S1, private display, no server) played all five selections: they started at 30.2, 81.8, 158.3, 206.7 and 283.3 s of the session clock (the schedule's 30, 60, 90, 120, 150 s of *foraging* time, plus the earlier selections' own time: the soft cap waits for a bout to end and the held clock is not counted), one finished with 5 picks, three timed out at 45 s with 3 to 4 picks (scored on the picks made, 0 to 45 points), foraging time was 180.7 s of 180, and `validate_run.py` passed 20 of 20 after one fix: the dense score is recomputed from bush values the log rounds to 4 decimals, so the check's tolerance is now 0.01 points (`DENSE_POINTS_TOL`; it was 1e-6 and failed on 0.0008). The server side of resume (migrations and Edge Functions over a real PostgreSQL, `test_server.py` and `test_resume_sql.py`, with Deno installed outside the project) passed 50 of 51; the failure, the load-test script, needs `FOR_S1_seed7101.world`, which was deleted in 22f16b4 (not new). **Not checked:** the game's own resume (clock, pose, score, schedule restored after a crash): a build pointed at a local server over `http://` stays on "Connecting. Reaching the server." although the server answers its login (200, the experiment list); cause not found (the Player setting `insecureHttpOption` is 0; not changed). The resume of a participant mid-selection therefore still has no end-to-end check; WebGL and the tutorial's two selections are also unchecked.

**Grid orientation cycles over the four reversals (PI, 2026-11-26; `selection.py` `grid_orientations`, `grid_slot_position`).** Until now every grid put shape left to right and colour near to far, so the good region sat in the same part of the stage whenever the value map had the same trend (a participant could learn "good bushes are far right" and not read the bushes). Each grid now reverses the shape axis and/or the colour axis (`flipShape`, `flipColor`, recorded in the pool's `grid` record): the four orientations in a seeded random order per session, a new random order for the fifth. Chosen: cycling the four rather than independent random flips (random flips can repeat an orientation in a row, and with five grids can leave one orientation unseen). Generator side only: values, scoring, the planner, replay, visibility and the validator read the logged positions and are unchanged; the pools of all ten sessions were regenerated (the changed pool files must be registered again with `database.py publish`). Consequence for the text: nothing a participant is told may say that higher shape or colour lies to a given side of the stage. Not changed: the stage's tilt, distance or hit circle (the top-row targeting question is open).

**Stage at 60 degrees, laid along the slope (PI, 2026-11-26; `SelectionBreak.SlopeZ`, `scripts/design/FOR.py` `DENSE_SELECTION_FIELDS`).** Asked for a more top-down view of the grid without looking down (the camera stays unmoved, so the plane is turned to face the gaze instead: a steeper tilt, which also lessens the foreshortening that makes the top row hard to target). Setting only `selectionStageTilt` 60 would have been unusable: the rows were laid at their horizontal spacing, so the height grew as `dz * tan(60)` and the near row lay about 76 degrees below the horizon (30 degrees tilt: 62). Now the pool's lattice is laid along the slope (a row's distance from the lattice's middle shrinks by cos(tilt), the height is `dz * sin(tilt)`), the plane's middle is at eye height (`selectionStageDrop` -5.1, the eye height) and the middle is 28 units ahead (`selectionGridDistance`; the pool's `bushDistance`, so the pools were regenerated). Expected view from the player's eye at the bush bases: near row about 30 degrees below the horizon, middle level, far row about 19 above. Not played yet (the PI playtests). The pool and the logged positions are unchanged in kind: the log holds the bushes' x, z and y as placed, which replay and visibility read; nothing mirrored changed. Tilt 0 keeps the pool's own z.

**Stage at 90 degrees: a wall in front of the player; stage geometry in slope coordinates (PI, 2026-11-26; `SelectionDisc`, `SelectionBreak.BuildDisc` / `RunSet`; supersedes the 60 and 85 degree settings above).** The PI found 60 degrees not good enough and 85 degrees showed wrong bush orientation and a stretched texture, and proposed drawing the grid on a flat plane viewed from straight above. That is the independent stage camera removed on 2026-11-25 (motion sickness; the world disappearing; a forced change of view), and a view from above also hides the shape cue (canopy aspect), so the PI chose to keep the player's own camera and use 90 degrees "for simplicity". *Built:* the stage is a vertical wall facing the player (`selectionStageTilt` 90, `selectionStageDrop` -5.1 so its middle is at eye height, `selectionGridDistance` 28). The code is in slope coordinates: a bush's place is its lattice offset `s` along the slope from the stage's middle, `s * cos(tilt)` further ahead and `s * sin(tilt)` higher (`HeightAt(x, s)`; no division by cos or tan, so 90 is a valid value; the disc's half size along the slope is the lattice's own). The terrain texture lies in the stage's own plane (it was a world-xz projection, which smeared on a steep plane). The stage is lit as if flat on the ground (the tilt is taken out of the normals) and neither it nor its bushes receive the real world's shadows (the near rows lie below the ground). *Bush orientation (PI, same day):* first built with the bushes world-upright (each canopy a side view, the shape cue readable, but the tall ones overlapped the row above); the PI said that was wrong and chose, with the cost stated (a bush grown out of the wall is seen end on, so canopy height is hidden and only width and the perspective lean of the off-centre bushes remain), to orient every bush to the stage: its up axis is the wall's normal (`tree.transform.rotation` set in `RunSet`, a no-op on a flat stage). Mirrored: `HarvestManager.Aimed` takes the ellipsoid along the bush's own up axis; `replay.py` `_aimed` and `Bushes.up` do the same, from `up_x`, `up_y`, `up_z` added to the `rank_set` payload (a log without them: upright); `visibility.py` turns the sampled canopy the same way and lets a tipped bush not occlude others (the occlusion test in `perception.py`, an engine file left untouched, takes upright ellipsoids). *Seen in a build:* the grid reads like a plan view of bushes, bright, with no overlap; the shape columns differ in width and in the lean of the tall ones. *Scientific cost to watch:* shape is now a weak cue in the selection (the foraging shows it from the side); check with the participants' accuracy and the agent benchmarks. *Open:* the hint plate over the bottom row, the top-row targeting (not yet played).

**Adversarial review of 39767b9..ca43c77 (PI, 2026-11-26; `docs/reviews/2026-11-26-selection-wall-and-cleanup.md`).** Applied: `visibility.py` samples an upright bush at the unit sphere's own axes again (the new basis had rotated the sample points of every bush, changing `visible_fraction` in all logs; a golden-value test) and reports a wall bush's angular height across its axis; tests for the live rules (the dense validator branch and its 4-decimal tolerance, a selection cut short, practice pays 0, a tipped bush's aim in `replay._aimed`); a log with the pre-rename `ranking*` config keys is unsupported (a clear message from `replay.load_session_log` and `validate_run`, not a silent misread); a resumed dense session's end-screen points are the paid points (they were hits times the pair bonus); a time-scheduled session without `selectionEvery` keeps its pool preload and split clock; at tilt 90 the stage mesh's dome no longer stands the bushes behind the drawn surface; stale comments and a few unused fields and helpers removed (about 30 lines). *Not done, deliberately:* the PI keeps the arc, ladder, pair-scoring and patch-leaving code until the dense selection is validated on participant data (`docs/RETIRE_ARC_DESIGN.md` says what would go: roughly 2,300 lines of Python and tests, 280 of C#, 200 of validator and tests); the hit-circle overlap on the wall (8 of 50 grids, about 0.5 square degrees each) and the arbitrary best-5 at exact ties in six shipped sets are recorded in `docs/REVIEW_POLICY.md` "Known and deferred". Left out as unverifiable without a playtest or a decision: merging `_setCounter` into `_poolIndex` and deleting a duplicate `SetStationary(false)` (the simplifier's small tier).


## Prolific: one shared code, the bonus at cash out (PI, 2026-12-01)

**Decision.** One Prolific study (about 20 minutes, $1.50 fixed, auto-approved) covers TUT and the first study (PCX, "Complexity study"); the other two (PSC, PSP) are optional play outside Prolific's knowledge, paid as a bonus. All three carry one shared completion code; the participant enters it on Prolific by hand and presses Continue in the menu; Cash out asks for the bonus and closes the participant; the PI pays every bonus by hand (`scripts/bonus.py` lists and computes, never pays). Study titles are now "Complexity study", "Spacing study", "Sparsity study"; PSC and PSP require PCX. The flow's text appears only in the menu and the screens reached from it (the strip, the finish screens, the cash-out page), never in a session's own screens. Mockups were agreed in the conversation of 2026-11-30 (menu states A to E, finish and cash-out screens). Bonus: $0.01 per 100 points (`paymentBonus` 0.01), $1.50 fixed per bonus study.

**Rejected.** (a) one code per pilot and one study each: too much manual work on Prolific; (b) per-pilot codes in one study: Prolific takes one submission per participant per study, so later codes would pay nothing; (c) the redirect to Prolific (same tab leaves the game; a new tab needs a gesture workaround and may be blocked): replaced by a shown code and manual entry, `RedirectTo` and `DataPipeline.OpenProlificCompletion` removed; (d) automatic payment of inactive participants: the PI manages all bonuses; (e) an early-exit code: not wanted; (f) a Cash out that is itself the Prolific submission with the code withheld until then: it risks timeouts, which the Continue step prevents. **Why Continue:** with no redirect the server cannot know the code was entered; Continue is the participant's statement, logged (`code_confirmed_at`), and it greys out the optional studies and Cash out until it is pressed so the code gets entered first and no Prolific submission times out.

**Note.** The earlier decision "No money on the menu" (2026-11-17 area) is superseded for the payment column: the amounts are shown, as `ExperimentConfig` payment fields.


## The selection minigame (PI and the PI's PI, 2026-11-30)

**Decision.** The wall stage did not work, so the selection is a separate minigame (`SessionConfig.selectionStyle` "minigame", `SelectionStage`, `SelectionBreak.RunMinigame` / `RunStageSet`): the screen fades to black, the player's camera is switched off and a stage built far from the world (`SelectionStage.Origin`) replaces it: flat ground with the terrain's own grassland texture (the terrain material at moisture 0.5, lit by the stage's light), a fixed camera looking down at 40 degrees (`selectionCameraPitch`, `Distance` 46, `Fov` 40; first 55, shallower on the PI's request the same day), a light of its own (the sun is off: `SunController.SetStageLighting`; ambient flat, exposure 0), no mountains, no shadows. The ground texture is seeded per selection (arid, grassland or swamp; logged as `ground` in `rank_set`, 0 to 2), so the ground does not stay the same; the world's fog is off meanwhile (it washed the ground out). The 5x5 grid is the pool's lattice centred on the stage; the camera aims `selectionCameraShift` (5) units short of its middle, because the perspective squeezes the far rows and the grid looked low on the screen. A click picks a bush (a rising bubble for a pick, 220 to 520 Hz, and a short deep glide down for an unpick, 400 to 110 Hz in 110 ms; synthesized in `FeedbackAudio`, chosen by ear among ten candidates and their variants), a picked bush is marked by a solid yellow ring on the ground under it (`selectionMarker` "ring"; "rim" is the bush's glow, kept to compare), a click on a picked bush unpicks it (lower tick), at most five are picked, and [Space] with five picked confirms and ends the set (0.5 s hold, then black, then the world fades back in). The set also ends when the 45 s are up, scored as picked. The world is not touched, only not drawn; the clock is held and the player frozen (`SetFrozen`, so the camera does not turn); `HarvestManager.SetSuspended` stops focus, highlights and the Space hint.

**Cursor.** The mouse stays captured and the game draws its own cursor (mouse deltas times `selectionCursorSpeed`). Releasing the pointer lock would pause the browser game behind "Paused" (`PointerLockGuard`) and the browser may refuse the capture again without a fresh gesture after the stage; the cost is that the cursor does not feel exactly like the system one.

**Data.** A click writes the same `rank_pick`, `rank_set_end` (`picked`, `pick_times`) and `ranking_sets` rows as a harvest did; new events `rank_unpick` (a pick taken back; the later picks keep their order, `pick_times` holds the times of the final picks) and `rank_confirm`; `rank_set_end` gains `confirm_time` (null on a timeout) and a minigame row's `response_time` is the confirm time; the `rank_set` bush table is in stage coordinates (about 4000, 1000, 4000), with `"minigame": true` and no `up_*`, `disc_texture`. A minigame break has no harvest bouts or `fruit` events; `first_harvest_time` is null. Not yet checked: `replay.py`, `visibility.py` and `validate_run.py` on a real minigame log (the first playtest run is the test).

**Kept.** The wall code (`SelectionDisc`, the overlay camera, bush orientation to the stage normal, the oriented aim in C# and Python) stays until the minigame is validated and will probably be deleted then: `docs/RETIRE_ARC_DESIGN.md` SM-5. `selectionStyle` "wall" still plays it.

## No pause offered (PI, 2026-11-30)

`SessionConfig.allowPause` (default false; `design/FOR.py` `ALLOW_PAUSE`). Off: the tutorial has no "Pausing" hint (its last 30 s go with it: TUT is 120 s, the "Scoring" time hint moved from 90 s left to 60 s left, the two selections stay at 30 s and 90 s), and the controls reminder leaves Escape out. In a browser Escape still releases the mouse capture (it is the browser's) and the game waits behind "Paused: click to continue" (`PointerLockGuard`): that is needed anyway, since the player cannot look without the capture, and a click resumes. A standalone build still quits on Escape (`QuitHandler`, a development convenience). The menu's TUT length (`estimatedMinutes` 4) was not changed.

## The game keeps running when the mouse is released; time away is caught up (PI, 2026-11-30)

**Decision.** With `allowPause` off (the default) a released mouse (Escape) no longer pauses the game: `PointerLockGuard.PauseOnRelease` is false, `MouseFree` is true, look and the selection cursor are off, the clock and the world run on, and a screen says "You have disconnected the mouse. Click to return to the game. / Warning! The game is not paused, and the clock is still running." The logger writes `mouse_lost` and `mouse_regained`. A hidden or backgrounded tab stops the browser's frames, so the time away is played through on return (`AwayCatchUp`): a gap over `awayThresholdSeconds` (5) between frames by the wall clock, while the game was running, is away time; it is applied when the capture is back (the return click; at once if the mouse was never lost). With `allowPause` on nothing of this runs and the old pause stays.

**What the catch-up does** (as if the participant had stood still): the session clock (so the sun and the selection schedule) advances by the away seconds, up to the end of the session, which then ends; a selection that falls due in them takes `selectionMaxWait + selectionSeconds` (55 s) of the away time (the clock is held); if all of that had passed it is skipped entirely (not shown, no row, no points, the pool does not move on, its number is `rank_skipped`), if only part of it had it begins on the return with its full time; if a selection was running, its countdown uses the time (the set ends at once when it is up). No harvest or walking happens.

**Data.** `away` (payload `from` = the clock before the jump, `clock` = how far t moved, `seconds` = the wall seconds away, `session` = the foraging seconds the session clock advanced, `skipped` = the numbers of selections skipped); for each skipped selection a `rank_due` (`skipped: true`) and a `rank_skipped`; `mouse_lost`, `mouse_regained`. The logger's clock `t` moves by `clock` (the server's foraging clock, t minus the time held in breaks, stays right, so the server is untouched). `replay.py` takes `clock` out of the frame after `from`; `validate_run.py` counts `rank_skipped` as played selections for the schedule. Break numbers are the schedule's (a skipped number is missing from the breaks).

**Not caught.** The server is not a clock here: nothing is verified against its receive times. A resume after a skip re-derives skips from the clock (`SelectionBreak._checkOverdue`: a scheduled selection more than `selectionMaxWait` + 1 s past and never begun is skipped); a skip followed by less than that much foraging, then a reload, shows the selection after the reload (rare). `visibility.py` resamples on t, so it credits the jump as time standing still. Escape itself still cannot be blocked in a browser.

## Payment: $3 fixed, 1 cent per 100 points (PI, 2026-11-30)

Prolific refuses a study whose fixed payment and estimated time come to less than $8 an hour, so the fixed payment of the pilots is $3.00 (`ExperimentConfig.paymentFinish` of PCX, PSC and PSP; was $1.50, in the entry above) and the bonus stays at $0.01 per 100 points (`paymentBonus`, `paymentBonusPoints`). The menu's payment column and `scripts/bonus.py` read the same assets. The Prolific study's own price is set on Prolific.

## Menu and selection stage touches (PI, 2026-11-30)

- **Study names.** The PI's PI does not want participants told what a study varies: the pilots are "Study 1, 2, 3" in the menu, the strip, the notes and every screen (`design/PCX.py`, `PSC.py`, `PSP.py` `TITLE`; the verbose names, Complexity, Spacing and Sparsity, stay in `NAME` and in our docs and analysis). The Cash out note "Finish the ... first" is gone. `MenuFlow.Group` writes "Studies 2, 3".
- **Menu spacing.** With the Prolific strip the title, the strip, the table and the bottom row (consent form, Cash out) share the screen's height with equal gaps (`MenuScreen.Build`).
- **Selection stage.** The stage light casts soft shadows (strength 0.8) on the grass and the bushes. A click hits only the visible canopy: the upper half of its ellipsoid, the first hit above the ground, nearest bush first (`selectionPickScale` 1 is the canopy exactly; it was 1.2 and counted the buried half, which let a click through the ground beside a bush hit it and made the hover flicker between overlapping bushes). "Press [Space] to confirm" is the bottom hint pill where "Hold Space to harvest" is. The mouse-off warning has "Warning!" in bold red. Enter continues from the welcome (ID) screen.

**The stage's ground is the main world's kind of terrain (PI, 2026-11-30; `SelectionStage.SetGround`).** The ground is hexagonal tiles as in `scripts/tiles.py`: each tile a plateau at its own level (a moisture value from `tileMoistureLevels` evenly spaced levels; it is the texture and the height, (middle level - moisture) * `terrainMaxElevation`, so drier tiles stand higher) with the logistic ramp of `tileRampWidth` across each edge (the same weights as `TileGrid.moisture`). The grid stands on the middle tile, flat and at the stage's height, whose radius (`selectionTileRadius`, 40, apothem 35; 44 first) lets it fill most of the screen; three rings of neighbouring tiles, no two adjacent alike, are drawn from the selection's seed, and beyond them the camera's background colour shows. `rank_set` `ground` is the middle tile's level index (0 to 3, moisture index/3). A first try with a smooth texture blend and sine relief was dropped for this. Targeting and the rings use the flat height under the grid. Seen in the Editor (screenshots sent in the conversation, made by a temporary Editor script that was deleted).

**Shadows on the stage (2026-11-30).** The first stage light shone along the camera's view direction, so every bush's shadow fell straight behind it, hidden by the bush (the shadows seen in the first Editor render came from the scene's sun, which the game turns off in the stage). The light now has its own direction (`selectionLightAngles`, 48 degrees down, heading 108 degrees from the view direction: shadows to the right and a little towards the viewer). Checked in the Editor with the stage lighting held (`SunController.SetStageLighting`), as in play.

**A different sun for each selection (PI, 2026-11-30; `SelectionBreak.RunStageSet`, `SelectionStage.SetLight`).** The stage light's pitch is drawn uniformly from `selectionLightPitchRange` (38 to 52 degrees down; first 30 to 45, which was too dark: a lower sun lights the ground and the canopy less) and its heading from `selectionLightHeadingRange` (70 to 290 degrees from the camera's view direction, which avoids the band round 0 where shadows fall straight behind the bushes), seeded like the ground (the same for every participant of a session), and logged as `sun_pitch` and `sun_heading` in `rank_set`. Shadows are full strength (`selectionShadowStrength` 1; the foraging sun's is 0.8) and the stage's flat ambient is 0.42 (`selectionAmbient`), light intensity 1.25, so the shadows are darker than the first try (the replaced `selectionLightAngles` was never in a build). The foraging lighting is the same kind of shadow (soft, 0.8) but from a sun that is high for most of the session, with the sky's ambient, so its shadows are short and light. The varying sun changes how the canopy is shaded and so the canopy's look from selection to selection; fruit colour does not change (the fruit shader is unlit).

## Held keys are forgotten when focus or the mouse capture changes (PI, 2026-11-30; `InputGuard`)

A participant reported W walking on after he released it. His logs (the runs of 2026-11-30 morning) show no stuck key in what was uploaded, but his PCX run ends with a pause, two focus flickers and a resume at t = 159 and nothing after it (the tail never reached the database), which fits an operating-system pop-up (Sticky Keys) taking focus: the browser then never gets the key's release and the Input System keeps the key down. Sticky Keys cannot be detected or turned off from a web page. `InputGuard` resets the keyboard device and the player's held input whenever the window loses or regains focus, the mouse capture is lost or regained, or the pointer pause starts or ends, and logs `input_reset` (`reason`, `keys`: the trajectory's `keys` bits believed held) when a key was held. A participant still holding a key has to press it again. Not done: a flush of the pending rows when the tab is closed (the last seconds of a closed tab are lost).

**Study letters (PI, 2026-11-30).** The pilots are "Study A", "Study B" and "Study C" (not 1, 2, 3, which read as an order or a count) in every menu and screen; the strip's step 4 reads "4  Studies B, C" (it read "4  (optional) Studies B, C" until 2026-12-02: the note under the strip says they are optional) (`design/*.py` `TITLE`, `MenuFlow.Group`). `NAME` keeps our verbose names. The registered experiment titles change at the next `publish`.

## Small changes after the first browser test (PI, 2026-11-30)

- **Sounds:** the selection clicks are the quiet "thup" (M4): 30 ms, 320 Hz for a pick, 230 Hz for an unpick, gain 0.55; the bubbles and the other candidates were dropped as too quirky.
- **Bonus:** $0.03 per 100 points (`paymentBonus` of PCX, PSC, PSP; was $0.01); the fixed payment stays $3.00. The Prolific study page must match.
- **Welcome screen:** the keyboard-and-mouse note comes first, then the headphones note.
- **Time quoted:** the menu's total time, the progress bar and the time left count each scheduled selection as `ExperimentConfig.SelectionAllowanceSeconds` (20 s) on top of the foraging time, and the pilots and TUT no longer state `estimatedMinutes` (0: computed): a pilot is 3 x 180 s + 15 x 20 s = 14 minutes, TUT 120 s + 2 x 20 s = 3 minutes. The time left of the session under way counts the selections scheduled after its foraging clock. Before, selection time was left out and the stated figure was 15 (TUT 4).
- **Focus-loss reset:** the PI saw `InputGuard` work in the browser.

**Away time measured from the focus too, and a selection's leftover (PI, 2026-11-30; `AwayCatchUp`).** The PI saw no fast-forward after leaving the window. The logs of the PI's earlier test (`away` events with `seconds` 5 to 46) show the catch-up did fire for a gap of more than 5 s between frames, so a shorter absence, or an absence during a selection (the session clock is held there: only the countdown used the time), would look like none. Now the away time is also the wall-clock seconds between losing and regaining the window's focus (at least 0.5 s), less the game time that ran meanwhile, so a 1 s absence counts and a browser that keeps the frames running is not counted twice; the 5 s gap between frames stays as the fallback for a browser that sends no focus event. When the participant left during a selection, its countdown uses the time and what is left of the away time passes in foraging when the break is over (`SelectionBreak.FastForward` returns the seconds used; `away` events: one for the countdown, one for the foraging).

**A stale key survives the reset (PI, 2026-11-30; `InputGuard.CheckStale`, `KeyTruth`, `PlayerController.SetStaleKeys`).** The PI held W, pressed Escape, clicked back in and was stationary, but the next Space press started a walk forward that only a W press stopped. The reset clears Unity's managed key state, but the browser's next key event (Space) brings back a W that Unity's platform layer still holds because the release never reached it. The browser's own key state is now tracked on the window (`Plugins/WebGL/PointerLock.jslib`, `event.code`, cleared on blur and when the tab is hidden) and every frame a W, S, A, D or Space that Unity holds and the browser says is up is ignored by the player (`input_stale` is logged when one first appears) until it is really pressed again or released. WebGL only; the Editor and a standalone build have no such check. Not yet tried in a browser.

**The rings follow the ground (PI, 2026-11-30; `SelectionStage.RingMesh`).** The ring under a picked bush was a flat disc at the stage's height, but the middle tile is not exactly flat near its corner (the neighbours' logistic weights leave a hundredth or so of their height difference there, and more on a swamp tile, whose neighbours are all higher), so the ring of a wide bush near a corner went under the ground. Each ring is now a mesh whose vertices are at the ground's height at that point (`GroundHeight`, the formula the ground mesh uses) plus 0.08. Checked in the Editor with every bush ringed on swamp tiles.

**Escape: the browser's key tracker is cleared too (PI, 2026-11-30).** The stale-key fix worked for alt-tab (the window's blur clears the tracker) but not for Escape: with W held and Escape pressed, the PI came back to continuous walking after the next key press, which means the tracker still had W down, so the browser's own keyup was lost with Unity's (or never came). `InputGuard.Reset` (focus, mouse capture or pointer pause changes) now also clears the tracker (`KeyTruth.Clear`, `ClearKeys` in `PointerLock.jslib`): after it a key counts as down only when its keydown, including a key repeat from a key really still held, is seen again, so a W released unseen is stale (ignored) until pressed again, and a W really still held walks again after the key repeat starts (about half a second). Not yet tried in a browser.

## One rule for the keys: none reach the game while the mouse is not connected (PI, 2026-11-30; supersedes `InputGuard`, `KeyTruth` and the stale-key entries above)

The stale-key work (a reset on focus changes, then a tracker of the browser's own key state, then clearing it on Escape) was a chain of patches, and a Space press on the warning screen still walked the player. It is replaced by one rule, `PlayerController.UpdateInputGate`: while `PointerLockGuard.InputBlocked` (the mouse released with the game running, Escape, another window, or the browser's pause) the player has no walking or harvesting input at all, whatever Unity thinks is held, and the instruction screens and the selection stage read the same flag, so no key does anything meanwhile; the game, the clock and the warning screen run on as before. When the mouse comes back every key that is down at that moment (W, S, A, D, Space) is ignored until it is up or pressed again (`input_ignored` is logged): a key released while the mouse was away may never have sent its release, and Unity would hold it. "Pressed again" is a new keydown the page sees (`KeyEvents`, a counter of keydown events in `PointerLock.jslib`, nothing cleared and nothing trusted as "down"): a stale W walks again at the next real W press (no missed key), a W still really held sends key repeats and walks at once, and a W released unseen sends none and stays ignored until it is up. The reset of the keyboard device, the JavaScript key tracker and the `input_reset` and `input_stale` events are gone. Not yet tried in a browser.

**The missed window is its own setting, 30 s (PI, 2026-11-30; `selectionMissedSeconds`).** When the participant is away and a selection falls due, it counts as missed entirely (skipped, not shown) if at least this much of the away time passed after it fell due, else it begins on their return. It was `selectionMaxWait + selectionSeconds` (55 s, "about a minute"); the PI asked for 30 s. The picking time (`selectionSeconds`, 45 s) is unchanged: the missed window is no longer tied to it.

**Selection picking time 30 s (PI, 2026-11-30; `selectionSeconds`).** 45 s (and the 60 s the PI had in mind for a selection) is overkill for picking five bushes; the pilots' and the tutorial's selections allow 30 s, and the missed window for a participant who is away (`selectionMissedSeconds`) is the same 30 s. The 20 s the menu assumes for a selection (`SelectionAllowanceSeconds`) is unchanged. The pilots have not been run at 30 s: the time pressure on the pick is new.


---

## Sliding around bushes, and smaller spent bushes (2026-12-02)

**Decision:** `SessionConfig.slideAroundBushes` (default on, logged with the session) makes `PlayerController` cast the player's capsule along each step and, when a bush's collider is in the way, drop the motion into it and keep the tangent; a walk nearly head-on turns to the tangent on the side the bush's centre is not (right when dead centre) at no less than `slideMinSpeedFraction` (0.5) of the walking speed. `spentScale` went from 0.7 to 0.5 (the spent bush's collider follows), so a harvested bush is less in the way.

**Why:** the participant data (po, vayle, 2026-12-01) showed stalls against bushes: forward held, under half speed for 0.2 to 0.7 s, with no turning while stuck (Nava, alireza, Alireza, dduggins, vayle; the experienced players turned away at once). Before this, the player's velocity was overwritten every step and only the physics engine's zero-friction contact could deflect it, so a straight walk at a bush's middle stopped. Less experienced players, who walk straight and turn when stopped, paid for it most. Mountains already slide the same way (`IsWalkable`).

**Rejected: bushes without collision** (the layer matrix or the colliders). The canopy is opaque and double-sided, so a camera inside it sees only the inside surface; `visibility.py` already lists a camera inside a canopy as a known limit; the harvest crosshair test (`Aimed`) is an ellipsoid around the bush's centre and is not defined for the camera inside it; spent bushes could not stand as landmarks that are physically there; and it makes a foraging task about bushes less natural. The simulator ignores canopy collisions either way, so neither choice moves the stored agent results (`PlayerController` and the assets are not hash-sensitive).

**Comparability:** sessions before this change (everything up to build b2f317f) have the old contact and spent size; the flag and `spentScale` are in each session's logged config, so the two can be told apart. Not playtested at the time of writing; a bush's contact with the slide on oblique approaches is the thing to watch.

---

## Arrow keys, a mouse spike filter and look speed (PI, 2026-12-02; `ArrowKeys`, `MouseFilter`, `LookSpeed`, `LookSpeedKeys`, `CameraController`, `SelectionStage`)

**What happened.** Participants on laptops reported trouble with the mouse or trackpad (po: slow turning; vayle: awkward turning and bumping into bushes; Vivek: "it points me erratically unless I move really slow", on Edge). Vivek's log shows it: about 20 single-frame view jumps a minute of 700 to 4,000 mouse counts (30 to 178 degrees) in both axes, more likely the faster the mouse was already moving (0.3% of frames after a slow movement, 24% after a fast one), from his tutorial on, so 56 to 68% of his logged turning was spikes. About 0.7 frames a minute over the cap in Alireza's log (one or two a session); none in the other ten participants'. Frame time was normal on those frames. Searching other projects found the same symptom in Godot and Unity web builds (browser pointer-lock deltas that spike at high polling rates, at the pointer re-centring, or at a lock change), no tested fix, and workarounds that are either a raw-input request (`unadjustedMovement`, Chromium only, not shown to help here) or a threshold on the delta. Whether Vivek's spikes come from his browser or from Unity's input path is **not known**; a probe page that records the browser's raw `movementX` would settle it.

**Decisions.**
- **The arrow keys look, alongside the mouse, with no mode switch** (the PI's choice: nothing to find or learn; a participant drifts to whichever works). Left and right turn at `keyLookYawSpeed` 135 degrees/s, up and down tilt at `keyLookPitchSpeed` 90; a constant rate, never scaled by the look speed. 135 degrees/s turns around in about 1.3 s; the experienced players' 90th-percentile sweep is 260 to 340 degrees/s and their median turn 45, so a key user is steadier but slower in a fast sweep. A first step, not tuned against data. `ArrowKeys` reads the four keys once a frame under the same input rule as the walking keys (zero while the mouse is not connected; a key down when it returns is ignored until up or pressed again, `KeyEvents`). The trajectory's `keys` bitfield gains 8 left, 16 right, 32 up, 64 down (no column added; replay reads bits 1 and 4 only), so an analysis can use the share of frames with an arrow held.
- **Selection: the mouse or the arrows move the cursor, [Space] or a click picks or unpicks the bush under it, [Enter] confirms** (`selectionCursorKeySpeed` 700 pixels/s). Before this, a click picked and [Space] confirmed; [Space] now picks, so a keyboard user and a mouse user press the same key, and a click stays as a second way. `HarvestManager` discards harvest presses while it is suspended (a selection), since [Space] is now pressed several times there and a leftover press must not start a harvest when the world returns. The "Press [Enter] to confirm" pill replaces "Press [Space] to confirm".
- **A spike filter** (`filterMouseSpikes`, default on, logged with the session). `MouseFilter` rejects a frame's whole mouse delta (yaw and pitch together: not a clamp, which would still snap the view about 25 degrees) when it implies a turn above `mouseMaxDegreesPerSecond` 1,200 at the base sensitivity (27,273 counts/s; the frame time is floored at 1/120 s) and drops the first `mouseSettleFrames` 2 frames after a gap in use. One instance each for the look and the selection cursor. The cap is a physical bound, so it does not depend on browser, OS or hardware; the evidence: over 12 participants' logs (frames over the cap per minute) Vivek 20 to 33 at 1,200 and every other participant 0 to 0.2 (Alireza 0.7, the same glitch at a low rate), the fastest genuine sweeps about 1,250 to 1,300; at 1,500 the filter catches all of Vivek's jumps above 30 degrees, at 3,000 only 70%. **Rejected:** a ratio to the previous frame (as in a Godot forum workaround) would reject genuine acceleration, and Vivek's spike rate rises exactly when the mouse is fast; a clamp; `unadjustedMovement` alone (a mitigation for acceleration, not for a delta the browser already got wrong, and it can throw on some systems). Each rejection is logged (`look_spike`: `dx`, `dy`, `dt`, `source` look or cursor; the first 300 of a session, then `look_spike_total`), so we keep learning who has spiky input; a filter that hid it would be a loss. `scripts/look_input.py` summarises it, and for an older log counts what the filter would have rejected. **What it does not fix:** spikes under the cap, and erratic scaling (a slow trackpad, an acceleration curve).
- **A participant look speed, [-] and [+]** (also the numpad's): a multiplier on the mouse look and the selection cursor, x1.25 a press between 0.25 and 4 (`lookSpeedStep`, `lookSpeedMin`, `lookSpeedMax`), starting at 1 (the configured sensitivity), kept in the browser's storage (`PlayerPrefs`; it carries between sessions in the same browser only), shown on a pill for 1.5 s, and logged (`look_sensitivity`: at every session start and every change). The filter's cap uses the base sensitivity, so raising the multiplier cannot reject real movement; the arrow keys are never scaled. **Rejected for now:** a calibration (the game sees counts, not hand distance, so it cannot equalise effort across hardware; a speed control covers the slow-trackpad case), a keyboard hint offered after repeated rejections (the tutorial text will explain the options instead).

**Cost and what to watch.** A constant key rate cannot match a fast mouse flick, so a key user scans more slowly and may earn slightly fewer points (3 cents per 100); participants choose their input, so use is confounded with skill and hardware, and the logged arrow bits and `look_sensitivity` are the covariates. Participants before this change had none of it and, with Vivek, the spikes. Not played, in a browser or standalone, when written; the filter's cap is checked against logged turns, not against live input.

## Tutorial text for the new controls (PI, 2026-12-02)

- **First popup:** "In this study, you gather points by harvesting fruit from bushes / Use the [Mouse] or [Arrows] to look around / Use [W] and [S] to move / Walk up to a bush and hold [Space] to harvest it". **Controls bar:** "[Mouse] or [arrow block] look, [+ / -] look sensitivity, [W / S] walk, [Space] hold to harvest" (`CONTROLS_REMINDER`).
- **A "Looking around" popup at 20 foraging seconds** (a new hint trigger, `time_elapsed s`: the first moment s foraging seconds have passed; not during a selection break): "You can control the sensitivity of the mouse with [+/-] / The arrow keys always look at a fixed rate". 20 s, not 10, so it does not land on the first walk.
- **Selection:** the popup says "Move the cursor with the [Mouse] or [Arrows] / Press [Space] or [Click] on a bush to select or unselect it / Press [Enter] to confirm your choices". The banner (`selectionText`) is "Select the 5 most valuable bushes" for every selection, the tutorial's included (a longer tutorial-only banner naming the controls was tried and dropped, PI 2026-12-02: the popup explains them). The banner goes through the same chip conversion as the popups and its plate is as wide as its line.
- **The arrow-key block** (`[Arrows]` in a text, `ArrowGlyph`): the inverted T of four small keys in two rows, as tall as a key chip, drawn at runtime into a TextMeshPro sprite asset (the interface's text components all carry it). Chosen over a row of four arrows (the PI's mockup choice).
- **Spacing:** the popups' body lines are spaced (`LineSpacing` 36) so the chips of one line clear those of the next at the old size 36 (a smaller size for long popups was tried and dropped), and blank lines in a body are removed, so the spacing is even (a short blank line still left a visible gap).


## PCX S3: a compact diagonal Gaussian instead of a long ridge (PI, 2026-12-02; `calibrate_map` `angle`, `design/tables/PCX.json` cell 3)

**Problem.** The non-separable map of PCX S3 (Gini 0.55, interaction 0.40) was a Gaussian with a short width 0.137 and a long width 0.81 turned 21 degrees: its half-peak region crossed the whole shape axis (32% of the map, against 21 and 22% in S1 and S2) and the value fell only 2% over a grid step along the ridge, so the peak could not be found at all. The search (`calibrate_map`, a differential evolution then Nelder-Mead over the centre, the short width, the aspect and the angle, 15 to 75 degrees) has several solutions at one Gini and interaction, and which it returns depends on the seed: seed 0 gave that ridge, seed 1 a compact map at 34 degrees, seed 2 another ridge at 23.

**Decision.** `calibrate_map` takes an `angle` range (default 15 to 75, as before) and a cell may give `"angle": [low, high]`; PCX cell 3 asks for [40, 50], the positive diagonal. At a Gini of 0.55 and an interaction of 0.40 a 45-degree Gaussian needs an aspect of only about 2 (the interaction grows with the tilt, peaking at 45 degrees), so no extra "stay away from the edge" rule was needed: every seed returns a compact map when the angle is held near 45. The cell realised as centre (0.46, 0.57), widths 0.304 by 0.151, 46.5 degrees: Gini 0.550, interaction 0.400, nonlinearity 0.94, half-peak area 19%, the half-peak region inside shape 0.2 to 0.8, a step of 0.15 along the long axis lowering the value by about 12% (2% before) and across it by about 40%. The ladder keeps rising: interaction 0.09, 0.17, 0.40 and nonlinearity 0.14, 0.51, 0.94 (the PI: they need only rise clearly from S2, not hit set values; the interaction was still asked for 0.40).

**Cost.** The compact map needs a higher gain to equalise the points earnable (1.99 against 1.63), so its best bush pays 8.0 against 6.5 (`rewardFeedbackMax` 8, the others 7); the learner earns 1,090 points against the anchor 1,125 (within tolerance), the nearest-bush agent 1,017 and the oracle 1,556. The candidates (35, 45, 55 and -45 degrees, with the old S2 and S3) are drawn in `docs/pilots/pcx_s3_candidates.png`. The world seed (9203) is unchanged, but the map, the world file and the selection pool of PCX_S3 are new: **every participant who played S3 before this date saw the old map** (po, vayle, Vivek, Nava, alireza and others; the world-file hash check in `learning_measures` already marks them as another world). The dense-grid plan of S3 (`dense_grid.plan_session`, still used by the pool) was recomputed for the new map; `grid_schedule.py` plans it again when it replaces it.


## The grid schedule: even zoom, small peak steps, an axis flipped every selection (PI, 2026-12-02; `scripts/grid_schedule.py`, wired into `selection.dense_sets`)

**Problem.** The count-driven solver of `dense_grid.py` made the points inside the half-peak region rise (4 to 7 of 25, then 10 to 13) and the peak's column and row differ every time. That forced a large and uneven shrink (the spacing ended at 50 to 72% of the first, and in a stretched session the shape spacing could even rise while the geometric mean fell, because the colour:shape ratio was ramped), a window that jumped across the map between selections (0.32 to 0.51 of the map), and finer final grids than participants discriminated well (the pilot data: `pick_frac` rose with the colour step, about 0.55 per 0.1 within a person and session; po, vayle, Vivek and Nava fell on the last set of PCX S3, whose colour step was 0.11). Positional strategies were already defeated by the orientation flips (a participant who repeats the previous set's best screen cells scores about 0).

**Decision: three layers in order, replacing the solver.** (1) **Zoom, explicit:** both axes shrink geometrically by one factor to `ZOOM` 0.75 of their first spacing (0.85 was planned and drawn too and not chosen; its grids ended at 0.12 to 0.18 but held the peak at one index in 21 of 36 moves, against 12), at a constant colour:shape ratio, the map's stretch to the power 0.77 held to `RATIO_RANGE` 0.7 to 1.4; the only free number is the first shape spacing, the **largest** for which a peak path exists (size first, then the walk: with the walk weighed above size the first grids of the stretched sessions were only 0.09 to 0.14, and a grid is four steps wide, so the longer axis must fit the map); a colour step below `COLOUR_FLOOR` 0.12 at the last grid is reported. (2) **Peak walk:** a dynamic program over the 25 indices, a king's move (one row and/or one column) or a stay (a cost, so it is used only where a peak at a map edge or corner leaves one index), hard that all 25 points lie inside the map margins, soft costs for a stay, a cell visited before and a border index. (3) **Orientations:** every selection flips the shape axis, the colour axis or both relative to the one before; the four orientations are used as evenly as five selections allow; the peak's stage cell differs from the previous one's where it can; ties by a seed from the session's name. **Dropped as constraints:** the count of points inside the region (still reported: PCX S3 7 to 9 of 25, the stretched sessions often 15 from the first grid, so the rising progression of the old design is gone), the geometric-mean schedule, the ratio ramp, the peak's column and row differing, and the presets (`selectionGridPreset` is no longer read; the C# field stays).

**Result** (all nine pilot sessions plan; window jumps 0.03 to 0.23): PCX S1, PCX S2 and PSP S3 keep the peak at one index through most or all selections where the geometry pins it (the orientation flips still move it on the stage); the others move it one step a selection. Last-grid steps 0.10 to 0.16 for the smaller one of the two axes (0.07 to 0.135 in the first draft with the map's own ratio; 0.06 to 0.13 before). The tutorial's two grids are the first two of a five-selection plan, as before (its peak sits at one index). The pools of all ten sessions (nine pilots and TUT) were regenerated; `grid_orientations` is gone.

**Cost.** The grids differ from the ones every participant so far played (and PCX S3 has a new map, DECISIONS above), so selection measures before and after 2026-12-02 are not comparable across the same session. Not played in the game when written.


## Counterbalance: which feature dominates the value map alternates, in two groups (PI and the lab's PI, 2026-12-02; `scripts/counterbalance.py`)

**Decision.** Participants are assigned to group A or B. Down the whole progression (TUT, PCX S1-3, PSC S1-3, PSP S1-3) the **dominant feature** of the value map, the one the Gaussian is narrower along, alternates from session to session: group A shape, colour, shape, ... starting with the tutorial; group B colour, shape, colour, ... The aim is to remove the carry-over of a preference for one feature from the sessions and studies before (and from the tutorial into PCX S1) and to push people to explore both features.

**Method.** Each realised map has a **transposed** copy (`ValueMap.transposed`: shape and colour swap everywhere: centre, spreads, and a turned bump's angle goes to 90 degrees minus itself). It is exact (`map(a, b) = transposed(b, a)`, tested) and keeps Gini, interaction, nonlinearity, the gain, the world seed, the tile layout and the feedback maximum; the world is regenerated from the same seed with the swapped map, and its bush count, bush Gini, mean and peak value match the base world (checked on all ten pairs: the bush Gini differs by at most 0.003 and the peak by at most 0.15 points). A pair costs no new calibration. The copies are the assets `<code>_M<n>` beside the base `<code>_S<n>`; `design/tabled.py` builds both, the experiment's `sessions` is group A's play order and `sessionsB` group B's (`ExperimentBuilder`, `ExperimentConfig.SessionsB`).

**Which session each group plays** (`counterbalance.names`): where a map is stretched, the one whose dominant feature the group's pattern asks for; the existing maps happen to be group B's in every stretched session but PCX S1, so B plays the base sessions (the ones the pilots so far played) and A the copies, with PCX S1 the reverse. The maps with no dominant feature (the round S3s of PSC and PSP, the 45 degree diagonal of PCX S3: `NEUTRAL_RATIO` 1.15) cannot alternate; B plays the base and A the mirror image about shape = colour (a peak swapped, as the PI suggested), so the two groups still differ there. **The tutorial was round and is now stretched 2:1** (additive, the corner where shape pays more when lower, colour dominant, Gini 0.4; re-realised: gain 1.30, was 1.48, peak 5.2), so that the tutorial joins the chain. **PSP now requires PSC** (the order of the optional studies is fixed), because three sessions per study keep the alternation across studies in one order only.

**Cost and caveats.** Shape and colour are not equivalent channels (a canopy aspect against a hue, with different discriminability), so a transposed map is the same function but not the same perceptual problem: group is an analysis factor, not a nuisance to ignore. A group's own tutorial teaches a direction (one feature pays more when lower) that its S1 map does not share, as before. The pilots' data so far (po, vayle, Vivek, ...) are on the base maps and on the old round tutorial. **Assignment (built the same day).** The server assigns the group at a participant's first login by the smaller count (a coin when equal) and returns it at every login; a null group (participants from before) plays group A's list. Rejected: assigning by a hash of the Prolific ID (the counts can drift apart in a small sample), by the order of the Prolific submissions (not available at login), and a server check of the session list at `run-start` (the server would need both lists registered with every release; the validator checks it after the fact for now). Details: docs/SCIENCE.md, "Counterbalance".


## Bonus batches: pay those who stopped without cashing out, tentatively; wait for those still playing (PI, 2026-12-03; `scripts/bonus.py sheet`)

**Decision.** The PI approves and bonuses everyone in one batch. A participant who cashed out is paid the bonus. One who finished PCX and confirmed the code but did not cash out and has not written to the server for an hour (`--idle-minutes`) is listed **tentatively** (flagged; every finished run counts, since there is no cash-out time to cut at); one still active is left out until they stop or cash out. `sheet` says READY only when nobody is playing and the download is fresh, and writes `approve.txt` and `bonus.txt` only then.

**Why.** The first pilot batch had a participant (P3) who finished TUT and PCX, confirmed the code and left without cashing out: 4,341 PCX points ($1.30) earned and valid, but outside `compute`'s cash-out rule. Paying only cash-outs would drop real earned pay silently, and waiting for a cash-out that never comes would stall the batch. **Rejected:** paying every non-cash-out at once (a participant still playing would be paid for an unfinished run); inferring "stopped" from the clock instead of the download time (a stale download would call everyone stopped). Whether a stopped participant is owed the bonus at all stays the PI's call, which is why they are flagged. "Submitted code" is the menu's Continue; Prolific's own status (for example "timed out", as one participant showed) is not visible to the database, so approval is the PI's last check.
