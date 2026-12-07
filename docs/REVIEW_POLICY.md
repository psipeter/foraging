# docs/REVIEW_POLICY.md — what code review optimizes, and who decides

Used by the adversarial review (`/adversarial-review`: the **red-team**, **simplifier** and **arbiter** agents in `.claude/agents/`).
The red-team argues for more (guards, tests, handling); the simplifier argues for less. This file is what the arbiter weighs them
against. `CLAUDE.md` is the source of truth for conventions and hard research constraints; this file adds the priorities and the
complexity budget. The person owns it: edit it when the goals change.

---

## What the code is for (in priority order)

1. **Participant data is complete, correct and replayable.** The logs plus the world file must reproduce what happened
   (`scripts/replay.py`). A bug that loses or corrupts a session is the worst kind; a silent one is worse than a loud one.
2. **Results stay comparable over time.** Simulated results are keyed by environment and code hashes; a change that silently
   changes what a stored number means (or that moves the hashes for no reason) costs more than its line count suggests.
3. **Research tool first, game second.** Ecological validity, perceptual clarity of bush attributes and unambiguous reward feedback
   outrank polish and gameplay. Changes to the visual channels, reward system, data format and session flow are scientific design.
4. **The agent ladder is trustworthy.** The simulator mirrors the game closely enough that agent-versus-human comparisons mean
   something, and what an agent may know is enforced by the interfaces, not by habit.
5. **A researcher can read it.** Small, plain code that one person can hold in their head; documentation that says *why*.

When two of these pull apart, the lower number gives way, except that a clarity cost never justifies removing a check that protects 1 or 2.

## The complexity budget

Complexity is spent where a failure is silent, expensive or unrecoverable, and saved everywhere else.

- **Validate at boundaries, where files, logs, configs and humans enter** (loaders, manifests, world files, `SessionConfig`): fail
  loudly, with a message that says what to do. These checks are cheap and are worth their lines.
- **Check internal invariants with tests, not runtime machinery.** A property test (time is conserved, the planner equals a brute
  force, the Python rule equals the C# rule on generated input) beats a defensive branch. A single `raise` is justified only where the
  alternative is a silent wrong answer or a hang that would corrupt a whole batch.
- **Mirrored code gets a test that compares the two sides**, not a comment asking people to keep them in sync (a comment is
  still required where the mirror is not testable, e.g. C# against Python).
- **No speculative generality.** A parameter, hook, class or option needs a second user today, or a value a researcher will vary
  (then it belongs in `SessionConfig` or `costs.py`, per `CLAUDE.md`). "It might be useful when we add X" is not a reason.
- **New code pays by deleting code.** A fix that adds code, tests or options names what it lets us delete, merge or stop maintaining, unless it prevents a named failure that has happened or plausibly will. Count net lines of a whole review, not of a single finding; a review that adds much and removes little has not met the complexity budget. Readability and compactness are goals of review in themselves, not only a tie-break.
- **A fix pays for itself.** Anything costing more than about 30 lines, a new concept, or a new file must name the failure it prevents
  and say how it would happen. Below that, adopt a red-team fix when its severity is medium or higher, or when it is a line or two.
- **A test must be able to fail.** A test that survives every plausible mutant of the rule it names (see `scripts/mutation_check.py`)
  should be strengthened or deleted. Tests assert behavior, not implementation.
- **Docs say why.** Record non-obvious constraints and rejected alternatives in `docs/DECISIONS.md`; do not restate code in comments.
  A doc that no longer matches the code is a defect, not a nit.

## Severity and what to do

| Severity | Meaning | Default action |
|---|---|---|
| blocker | corrupts or loses data or results | fix before committing |
| high | wrong behavior a user will hit | fix before committing |
| medium | wrong in a plausible case, or fails silently | fix, or record as known-and-deferred with a reason |
| low | latent, cosmetic, or needs an unlikely setup | batch, or defer |
| nit | taste | skip unless free |

## Escalate to the person (never decide)

- Anything touching **scientific design**: visual channels, the reward system, data logging columns or paths, session flow, task
  parameters, what is counted as a response.
- Changes to what stored results mean, or that move the code hashes of `ENGINE_FILES` / `AGENT_FILES`, unless the change is already
  being made for another reason (then say so).
- A disagreement about a **goal** rather than a means.
- Anything the arbiter cannot decide with confidence from this repository; say what fact would settle it.

## Tie-breaks

When the options are otherwise equal, take the smaller change. When a check protects data or comparability, keep it even if it
is ugly. When a past decision in `docs/DECISIONS.md` rejected an alternative, a reviewer who wants it back must say what changed.
Reviewers propose; nothing is applied without the person's go-ahead (the simplifier's small, behavior-preserving tier included,
when it runs under `/adversarial-review`).

## Known and deferred (reviewers: do not re-report; the person maintains this list)

Re-raise one only with new evidence or because the code around it changed.

- `replay.verify` compares float32 game timing against double replay. Where the replayed fruit timer is within 10 microseconds of the
  fruit time (a tie), the logged fruit decides which frame it falls on (`TIE`); without that, browser data (whole-millisecond frame
  times) had about 98 per 1000 fruits one frame off. Outside a tie `TIME_TOL` is the only absorber. A game bug that moved fruits one
  frame only at ties would go unseen, as it would be indistinguishable from float rounding.
- `trial_start` is applied one frame early in `replay.py` and `visibility.py` (the row at that time still has the old pose).
- Visibility samples 1.8% of canopy points below the terrain; a few count as visible.
- Non-finite critic utilities (`inf`, `nan`) are not rejected by the choice rules.
- The actor's RNG exposes the world seed. The information boundary guards against accidents, not against a deliberate cheat.
- `costs.py`: the W-press time is a guess and every constant is fitted to the developer's debug sessions, not participants. The
  decision time between actions is not modelled.
- The simulator pays about 0.9 more fruits per 60 s than the game (frame quantisation): compare agents to humans as paired
  differences.
- After walking to a bush, rounding leaves the agent a hair outside its range in about 40% of cases, so re-harvesting it after leaving early is charged a W press the game would not need (`costs.approach`). No actor leaves a bush early yet; fix when one does (see DECISIONS, "Review of the engine-agent boundary").
- A resume does not restore the cooldown after the last selection break (`_lastEnd`; RT-B2): the first patch leaving after a reload counts at once, and `validate_run` can FAIL a session the game produced correctly when a resume falls between two breaks. Accepted with the other gaps of ONLINE_DATA_PLAN section 4 (a fix needs a server field).
- A resume does not restore the progress on a partly harvested bush or on the fruit being picked, nor which individual fruits were taken (only counts per bush); the k-th fruit pays the pre-drawn reward, so scores stay right and the loss is a few fruits' look.
- The idle hint's standing time is not restored: the idle trigger no longer exists (removed 2026-11-16), kept here only so the older note in ONLINE_DATA_PLAN section 4 is not re-raised.
- `visibility.py` hides stage bushes behind the real terrain (RT-B3: about 46% of the stage sightings of run 521651ec): the occluders do not know the stage disc. Documented in its docstring; a fix would split the occluders.
- Two bogus trajectory rows at (0, 0) at each resume (RT-A3: the world's start pose, logged for two frames before the pose is restored), until fixed: analyses of path or visibility drop the frames before the restored pose.
- `human_data.py download` pages with OFFSET (RT-A8): rows can repeat if participants upload during a download; a rerun fixes it.
- The world generator draws from scipy's Halton sequence and no file records the installed scipy version (RT-C8 / RT-E5): a different scipy could produce different worlds from the same seed; the world hash in the session row would show it.
- The "poor" region of `tiles.between_bimodal` (at most 30% of the best value) shrinks under a wide corner reward map, because the map no longer reaches 0: 13% of the plane at `wide_corner` base 0.7, empty from about base 0.95, where `_region` raises (A-2, 2026-11-17). FOR does not use bimodal; revisit when a session does.
- `ValueMap`'s `noise` and `equaliser` are dicts with one buildable type each, and `REWARDS` has one entry (SM-1, SM-2, 2026-11-17): they are the slots for the noise map, the equaliser transform and path B of `docs/SESSION_FACTORS_PLAN.md`; do not re-propose removing them before M3 and path B are decided. Also left to taste: the stage key `"terms"` (SM-7) and `design/FOR.py`'s constants and nested spread (SM-8).
- Double touches on the selection wall (RT-5, 2026-11-26 review): the two bushes of a column are equally near, so where the 1 degree circle touches both (8 of 50 sets, the upper rows of an outer squat column, about 0.5 square degrees each) C# takes the first in scene order and replay may take the other. The PI did not notice it in play; a hit circle of 0.8 degrees has no overlap in any set (a task parameter), and a stable tie rule on both sides is the code fix.
- Ties at the 5th and 6th place of a selection grid (RT-2, same review): `correct_pairs` (the hit count) can differ between C#'s unstable `List.Sort` and the validator's stable sort in 6 shipped sets (TUT 0 and 1, PCX_S2 4, PSC_S3 3, PSP_S2 4 and 0); the score is value-based and right. Fixing it changes what a stored column means for ties; not decided.
- Retiring the arc, ladder, pair-scoring and patch-leaving code (the simplifier's SM-1 to SM-4): deferred by the PI until the dense selection is validated on participant data; `docs/RETIRE_ARC_DESIGN.md` lists what would go.
- Away catch-up (2026-11-30, `docs/DECISIONS.md` "The game keeps running when the mouse is released"): `visibility.py` credits the `away` jump as time standing still; a reload soon after a skipped selection can show it again (`_checkOverdue`); the catch-up is client-side and not checked against the server's receive times.
- Random patch placement (PI, 2026-12-04, `docs/DECISIONS.md` "Random placement: a lever kept in reserve"): worlds deal every patch about the same total (the balanced placement) on purpose; random placement would separate the harvest-everything strategy from better ones more, but the PI keeps the balance for its control. Do not report the equal patch totals as a defect.
