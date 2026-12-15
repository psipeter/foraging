# The tutorial for the rank block: plan (2026-12-15; nothing built)

**Decisions (PI, 2026-12-15):** guided practice, not a scripted demo; the true order is never shown; part 1 break 2 has **three rank sets: a peak set, a transect and a rectangle**; part 2 has the top-k grid and the full six rank sets in every break; **no hints beyond those the PI asks for** (so the proposed part-2 "timed tests" hint and the `rank_set 2` reminder are out until the PI says); the PI rewrites the part-1 wording: `@selection_start 2` is now "Selection" / objective "Rank the bushes from best to worst" / "We will sometimes test what you've learned. For this test, rank the bushes from best (1) to worst (4)." (in `TUT.py`; no extra text for the click mechanics, they match the grid's); `@selection_start 3` unchanged for now. Section 6 is kept for the record; its questions 1 to 3 are answered, 4 to 7 are still open.

Context: CX2's tests are now a 9 x 9 top-k grid plus six sets of four bushes to rank (`docs/RANK_PROBES_PLAN.md`). The tutorial (`scripts/design/TUT.py`) still teaches the retired format, 16 binary pairs. This plan replaces that with the rank format, demoed and explained, using the tutorial's own maps and no participant-visible talk of "peaks", "transects" or "rectangles" (the instruction pages never describe the structure of the mapping; `docs/SCIENCE.md`, "Instructions").

## 1. What the tutorial has now (and what changes)

- **Part 1, `TUT_S1`/`TUT_M1`** (untimed start, a 90 s timed lesson): foraging hints, then two untimed selection breaks at the patch leavings. `TUT_PAIRS` sets `selectionBreakSets "1,16,17"`: break 1 a grid (top-k), break 2 the 16 pairs, break 3 both. Hints `selection_start 1`, `2`, `3` and `selection_end 1`, `2`, `3` explain them (`hints_S1.txt`).
- **Part 2, `TUT_S2`/`TUT_M2`** (3 minutes, timed, the pilots' schedule): every break is a grid and 16 pairs (`selectionSets` 17, `selectionBreakSets "17,17,..."`), on the part-2 map. No hints yet for part 2 (the file says so).
- **Items:** `cx2_items.tutorial_occasions` builds a grid and `pairs` random pairs of the tutorial's own map (clear gaps: true values differ by at least 0.15 of the range, at least 0.3 apart). `selection.battery_pool` writes them for a session whose map is not a CX2 map.
- **Hint triggers:** `selection_start n` fires for the first set of the n-th break only (`TutorialHints.HandleSetReady`); there is no trigger for a later set or for the rank block. The `choice_start`/`choice_end` of the pair-picker plan (P6) were never built.

Everything the pairs needed in the tutorial (the pair items, the hints for break 2 and 3, `TUT_PAIRS`, `pair_tests`) goes when this plan is done; the rank kind replaces it in both parts.

## 2. What a participant must come away knowing

1. What the rank screen is: four bushes in a row, to be put in order from the one they think pays most (1) to least (4).
2. How to answer: click or Space on the bush, in order; the number appears above it; clicking a numbered bush takes the number back (the later numbers renumber); Enter confirms when all four are numbered.
3. That it is timed (the countdown, the "n / 6" counter) and that an unfinished set earns only the pairs ranked.
4. That every set looks different (the four bushes may differ in shape, in colour or both) and that the answer is about how many points the bush would give, as everywhere in the study; no feedback on correctness, as in the main study (scores stay hidden).
5. That these tests come in a block of six after the grid test, so the grid-then-six rhythm is not a surprise.

Not taught: the probe classes, the landmarks, what is being measured.

## 3. Proposed teaching sequence

| Moment | What happens | Mechanism |
|---|---|---|
| Part 1, break 1 (existing) | the grid (top-k), as now | existing hints `selection_start 1`, `selection_end 1` |
| Part 1, break 2 | **the first rank block, a guided practice of two sets, untimed**: a set with clearly different bushes (a peak-like set, gaps of 0.25 or more), then a transect-like set | new `rank_start 1` hint before the first set (what a rank set is and how to answer), `rank_set 2` hint before the second (a short reminder: "Some sets are more alike") |
| Part 1, break 3 | grid then **three rank sets** (one of each shape of set the study uses), untimed, the same as the study except the count | `selection_start 3` as now, then `rank_start` hints are not repeated |
| Part 2 (timed) | every break is a grid and the **full six** on the part-2 map, with the 25 s limit and the "n / 6" counter | one hint at the first timed rank block: "Now these tests are timed" (the countdown pill is already on screen) |

Everything is practice (`isPractice`: unpaid); the tutorial's scores stay sealed like the study's. The demo is the participant's own first set under a hint; a scripted auto-play demo (the game ranks four bushes itself) is the alternative in section 6.

## 4. Build steps

1. **Items (Python).** `cx2_items.tutorial_rank_occasions(value_of, ...)`: occasions of a grid plus probes built from `rank_probes` on the tutorial's own map (a `Landmarks` object on `value_of` over a grid), with the tutorial's clear-gap rule (true gaps at least 0.15 of the range, as `TUTORIAL_GAP`) instead of the study's `GAP` 0.07, and a fixed kind list per break (break 2: peak set, transect; break 3: peak set, transect, rectangle; part-2 breaks: the study's six, whatever `PLAN` the map suits: a tutorial map is a single Gaussian, so the rectangle and decoy roles may not exist; fall back to peak sets and transects, which need no interaction). Seeded by session and occasion.
2. **Pool.** `selection.battery_pool` branches for the tutorial (`map_name` not a CX2 map): per occasion a grid part and a rank part from step 1; the `plan` list says per break which parts (`"grid"`, `"ranks"`, `"both"`) and how many rank sets.
3. **Design.** `TUT.py`: replace `TUT_PAIRS` by `TUT_RANKS` (`selectionBreakSets "1,2,4"` for part 1, say), the part-2 `pair_tests` by `selectionSets 7` / `selectionBreakSets "7,7,..."`; add the `selectionRank*` fields (`tabled.RANK_FIELDS`); keep the tutorial untimed in part 1 (`selectionUntimedBreaks`, `selectionRankSeconds` ignored when untimed).
4. **Hint triggers (C#, `TutorialHints.cs`).** `rank_start n` (the first set of the n-th rank block, after it has grown) and `rank_set k` (the k-th rank set of the session, for a reminder at a given set); `HandleSetReady` learns the set's kind (an event from `SelectionBreak`, which has it as `_rankSet`). Add both to `Triggers`, the header comment and `docs/SCIENCE.md` ("The tutorial").
5. **Hints text (`TUT.py`, `hints_S1.txt`)** and the part-2 hint file (`hints_S2.txt` does not exist: part 2 has none yet). Draft text in section 5; the wording is the PI's.
6. **Instruction pages.** `instructions_S2.txt` ("you have 3 minutes to collect points by foraging and taking tests") stays; `INSTRUCTIONS` of part 1 needs nothing.
7. **End screen and score bar.** `session_benchmarks.py selection` assumes the top-k score and, for the tutorial, the pairs; teach it the rank block (random order scores about half the pairs, perfect all six) and rerun it for TUT, then rebuild (`build_experiment.py TUT`). Confirm the tutorial's sealed popups ("? / n") read the rank cap.
8. **Regenerate and check.** `build_experiment.py TUT`, `selection.py pool` for the tutorial if the pool needs the separate command, `validate_run.py` on a played tutorial, tests (`test_selection.py`, `test_battery_pool.py`, a new `test_tutorial_rank.py`); slow tests only with approval, before the commit.
9. **The PI plays the tutorial** (R5 for the tutorial): wording, pacing, whether the first set is clear without feedback.
10. **Retire the pair path for the tutorial** (`tutorial_occasions`' pairs, `TUT_PAIRS`, the pair hints) once the PI agrees; the pair kind stays in C# until R7.

## 5. Hint wording (first draft for the PI to rewrite)

- **`rank_start 1`:** *Ranking* — "For this test, **rank** these four bushes. Click the bush you think is worth the **most** points first, then the next, down to the **least**. A number appears above each bush you rank. To change an answer, click a numbered bush again. Press [Enter] when all four are ranked."
- **`rank_set 2`:** *Ranking* — "Some sets are alike in shape, some in colour. Judge each bush by the points you think it would give."
- **`selection_start 3`** (existing, reworded): "This test has a grid and then ranking sets. There is no feedback, as in the main study."
- **Part 2, first timed rank block:** *Timed tests* — "Ranking sets now have a **time limit**. If time runs out, only the pairs you have already ranked count."
- **`selection_end` of the last break:** unchanged ("scores stay hidden").

## 6. Questions for the PI

1. **Demo or practice only?** Guided first set under a hint (proposed), or a scripted auto-play (the game ranks four bushes while a popup explains each step) before the participant's own first set. The scripted demo is a new C# component; the hint alone costs only the new triggers.
2. **Feedback in the tutorial's first rank set?** Proposed none (as the study: it keeps the practice faithful and does not teach the tutorial's map beyond what part 1 foraging has). The alternative shows the true order after the first practice set only; it would teach the map and the format at once but the participant sees something the study never shows.
3. **How many rank sets in the tutorial?** Proposed 2 (break 2) + 3 (break 3) in part 1 and the full 6 in each part-2 break; or fewer in part 1.
4. **Which shapes of set in part 1?** Proposed a peak-like set first (large differences, the easiest to read), then a transect, then a rectangle; or all three on the first break.
5. **Where does the tutorial map's interaction come from?** The tutorial's maps are a single round Gaussian (additive), so there are no decoys or conjunctions to illustrate; the practice sets are format practice, not examples of the study's contrasts. Is that acceptable, or should part 2's map be one of the diagonal maps?
6. **Time limit in part 2:** the study's 25 s placeholder, or a longer limit in the tutorial.
7. **The grid (top-k) teaching** stays as is, or gets the same guided treatment.

## 7. Dependencies and order

Needs the rank block played and tuned by the PI first (R5: the UI, the time limit and the set sizes feed the hint wording), then this plan's steps 1 to 5 can go in one change with `TUT` rebuilt once. Does not touch the CX2 assets or the pool files already built.

## 8. Build plan: rank items and the pool in TUT (written 2026-12-15; nothing built)

Decided (PI): part 1 break 1 the grid; **break 2 three rank sets (a peak set, a transect, a rectangle), no grid**; break 3 (the end of the timed lesson) the grid then the same three; part 2 every break the grid and the full six rank sets; no new hint triggers (`selection_start n` already fires on a rank block's first set); the true order is never shown.

**Feasibility checked (2026-12-15):** `rank_probes.peak_set`, `transect(which=2)` and `rectangle` build on both tutorial maps (cells 1 and 2 of `design/tables/TUT.json`, a single round Gaussian: one maximum, no decoy, no interaction). The peak set gets roles summit, two flanks of the summit and a low reference; the rectangle is a control (no decisive disagreement). The practice sets teach the format, not the study's contrasts. Their true gaps are not always at the tutorial's 0.15, so the gap rule below is needed.

**Steps (in order; each small).**
1. **`cx2_rank_items.build_on(L, plan, key, seed, min_gap=None)`**: the body of `build` taking a `Landmarks` object, a plan (a list of `(kind, kwargs)` as `PLAN`), a seed key and an optional `min_gap`; `build(name, seed)` calls it with the map's landmarks and `PLAN[name]` (no behaviour change for CX2: same streams, so the pool files built already stay valid; check by comparing the three `*.ranking.json` before and after). With `min_gap` a probe whose smallest true gap among its six pairs is below it is redrawn (the rng continues) up to a cap before the whole occasion is redrawn.
2. **`cx2_items.tutorial_rank_occasions(value_of, breaks, seed)`** (or a function in `cx2_rank_items.py`, which `cx2_items` already imports: put it there, avoiding a cycle): for each break the grid (`grid_nodes("easy", t)` as `tutorial_occasions`) and the probes of that break's spec. `Landmarks` is built from `value_of` on a 101 x 101 grid of the unit plane. `min_gap = TUTORIAL_GAP` (0.15 of the range). Specs: `THREE = [("peaks", {}), ("transect", {"which": 2}), ("rectangle", {})]` and `SIX = PLAN["easy"]` (peaks, peaks away, three transects, rectangle). Seeds: `pool.seed_of("tut_rank", session, occasion, attempt)`.
3. **The break spec in the design.** `TUT.py` puts a list in the instance's `design` dict (design_json), e.g. `"tutorial_battery": [{"grid": true, "ranks": 0}, {"grid": false, "ranks": 3}, {"grid": true, "ranks": 3}]` for part 1 and `[{"grid": true, "ranks": 6}] * breaks` for part 2; `selectionBreakSets` is derived from it (`"1,3,4"`; `"7,7,..."`), `selectionPoolSets` is the sum. One source for the pool and the config, so the counts cannot drift (the old code inferred the parts from the counts of `1,16,17`).
4. **`selection.battery_pool`**: the tutorial branch (`map_name` not a CX2 map) reads `design["tutorial_battery"]`, calls step 2 and writes, per break, the grid set (if any) and the rank sets in the probes' order (`kind "rank"`, as the CX2 branch: slots shuffled once, `rank` object). The vantage and spacing come from `selectionRankDistance`/`Spacing`. The `plan` strings (`"grid"`, `"pairs"`, `"both"`) and `tutorial_occasions`' pair path go once the pairs path is retired (step 9 of section 4).
5. **`TUT.py`**: replace `TUT_PAIRS` and the part-2 `pair_tests` by the derived fields of step 3 plus `tabled.RANK_FIELDS`; keep `tabled.CHOICE_FIELDS` only if something else reads them (the grid's `selectionPicks 8`, `selectionTopKPoints`, `selectionChoiceMax` do: take those, not the pair text). Part 1 breaks 1 and 2 stay untimed (`selectionUntimedBreaks`).
6. **Benchmarks.** `session_benchmarks.py` treats a set of `kind "choice"` specially and **every other set as a top-k grid**, so a rank set would be scored as a grid of four with k = 8: **teach it `kind "rank"`** (random: half of the six pairs, `selectionRankPoints` each; perfect: all six; capped by `selectionChoiceMax` with the choices) and rerun `session_benchmarks.py selection`, for CX2 **and** TUT, then rebuild both so the score-bar arrows are right. This is also an open defect of the CX2 build (gap 3 of the "Picking this up" block at the top of `docs/RANK_PROBES_PLAN.md`).
7. **Regenerate and check:** `build_experiment.py TUT` (the Editor; ask first), confirm the hints file has the new `@selection_start 2` text, `validate_run.py` on a played tutorial, tests: `test_battery_pool.py` (a tutorial rank pool: counts per break, kinds in order, gaps at least 0.15, the same pool for the same session), `test_selection.py`, a new `test_cx2_rank_items.py` case for `build_on` (CX2 unchanged). Slow tests only when the PI approves, before the commit.
8. **The PI plays the tutorial** (break 2's three sets, break 3, part 2's blocks).

**Not in this plan:** hint wording beyond `@selection_start 2` (the PI), a scripted demo, any feedback.
