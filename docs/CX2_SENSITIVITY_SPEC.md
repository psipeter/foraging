# CX2 test sensitivity: harness specification (2026-12-10; built the same day: `scripts/cx2_pool.py`, `cx2_tools.py`, `cx2_sensitivity.py`, `cx2_items.py`; revised after the adversarial review)

**What this is.** A small simulation harness that asks, for each of four test tools, how well it tells apart participants who hold different beliefs about a CX2 map, and how that changes with the tool's own free parameters. It uses structural beliefs only (no learner or RL agent; those are a later phase). Nothing is recorded in the results database. Participants all see the same fixed items, so no item depends on foraging history. Reasoning and rejected alternatives: `docs/DECISIONS.md`, "The CX2 maps and the test battery".

**The one idea.** Every tool queries the same simulated participant: a belief map plus noise. Discrimination (how often the belief type is identified from the responses) is then directly comparable across tools at equal noise, and each tool is swept over its own knobs. Time cost is not in the model; it can be added later by relabelling a tool's x-axis.

## 1. Maps

`scripts/cx2_maps.py`: `easy`, `medium`, `hard`, each a function of (shape s, colour c) on the unit plane, scaled 0 to 1 over the whole 101 x 101 grid (evaluate it on `value_composition.S`, `C`, never on scattered points). ANOVA across the map (w_shape / w_color / w_conjunction): easy 0.80 / 0.20 / 0.00, medium 0.35 / 0.35 / 0.29, hard 0.04 / 0.04 / 0.92. A bush is a point (s, c); items are points or sets of points.
Best bushes: easy (0.30, 0.70) and hard (0.20, 0.80), unique. Medium's arms are equal and its hole is at their crossing, so its best bush is **four-way tied**, one on each side of the hole: (0.04, 0.70), (0.30, 0.44), (0.30, 0.96), (0.56, 0.70), two of them within 0.04 of an edge (accepted by the PI: the goal is a region, not a bush). The grid window (0.05 to 0.95 for every map since 2026-12-14; it was 0.25 to 0.75 on medium, which held two of the four) reaches all four arms.

## 2. The goals and what each can be asked of each map

| Goal | Belief contrast the tool must resolve | easy | medium | hard |
|---|---|---|---|---|
| 1. Best region | truth vs the map displaced by d (d = 0.1, 0.2, 0.3; 8 directions) | yes | yes | yes |
| 2. Feature weights | truth vs shape-heavy vs colour-heavy (f or g scaled by 1.25 or 1.5, the belief then rescaled about its mean to the truth's SD, so the weights are not read off the spread of its values) | yes | yes | not run (main effects about 0) |
| 3. Conjunction | truth vs additive (f + g, no h) vs partial (f + g + λ h, λ = 0.25, 0.5, 0.75) | null: h = 0, every candidate is the same belief and accuracy must sit at chance | yes | yes |
| 4. Dynamics | a belief trajectory over T = 5 occasions: additive before an onset occasion, truth after (stage 2, section 7) | null (as goal 3) | yes | yes |

A goal that does not apply is skipped (hard, weights); the null rows (easy, conjunction; easy, dynamics) are run and are the harness's own check.

## 3. The simulated participants (the pool)

A participant is (belief, noise level σ, replicate). The belief is a function B(s, c) built from the true map's ANOVA terms (`value_composition.decompose`): truth, additive, partial, shape-heavy, colour-heavy, displaced(d, direction), with the error sizes of section 2 (PI, 2026-12-10, so each goal gets a curve of error size against discrimination). The pool is the candidates of a goal × σ ∈ {0.1, 0.25, 0.5} (in units of the map's SD) × 20 replicates, run through every test design on 5 item draws (the pairs vary with the seed; the top-k grid does not). Seeds make every participant and item set reproducible.

**Noise (one model for all tools; PI, 2026-12-10).** Every query of the belief gets its own independent N(0, σ²) draw (σ in units of the map's SD), and a repeated item gets a fresh draw. There is no persistent noise field: a persistent misbelief belongs to the belief type (displaced peak, no conjunction, wrong weights), not to the noise. Independent noise makes nearly equal pairs close to a coin toss, as human discrimination is. σ is not anchored to human data, so absolute discrimination is provisional, while the ordering of tools and the shape of each curve are the result.

## 4. The four tools: item families, knobs, response rules

An *item set* is generated once per (map, design, draw) from the map's structure and the seed, and is the same for every participant.

| Tool | Items | Free parameters (the designs swept) | Response of a participant |
|---|---|---|---|
| **Top-k** | an m x m grid of bushes over a window of the plane | grid size m ∈ {5, 7, 9, 11}; window ∈ {full (0 to 1), wide_shape (shape 0 to 1, colour 0.25 to 0.75), wide_colour, centre (0.25 to 0.75 on both)}; k ∈ {3, 5, 10} | the k grid bushes with the highest noisy B |
| **Morph** | a bush the participant moves, from the centre (0.5, 0.5) | 2 degrees of freedom: n ∈ {1, 2, 4, 8} morphs; 1 degree of freedom: frozen feature ∈ {shape, colour, alternating} × frozen values ∈ {spread (0.2, 0.5, 0.8), conditional (the two values whose best position along the free feature differs most)} × n ∈ {2, 4, 8}; step Δ = 0.1 of the feature range (a guess), so 11 positions per free feature | the endpoint: the argmax of independent noisy B over the positions |
| **Binary choice** | pairs, or 2 x 2 grids (two shape values × two colour values, giving the shape contrast at each colour: two pairs per quartet) | family ∈ {weights: shape favours one bush, colour the other by a similar amount, the conjunction nearly the same; conjunction: the quartets with the largest true interaction contrast; region: one bush with value ≥ 0.85, the other 0.4 to 0.7; random; mixed: a third each of the first three} × n pairs ∈ {4, 8, 16, 32} | the bush with the higher noisy B |
| **Value estimate** | the points of the same pairs (n points) | same families, n ∈ {4, 8, 16, 32} | B at the point plus independent N(0, σ² + 0.15²) noise (0.15 = the slider's own noise as a fraction of its 0 to maximum-fruit-reward range, the map's 0 to 1; `cx2_tools.ESTIMATE_RESPONSE_SD`), no gain or offset |

## 5. Discrimination: how it is scored

For each (map, goal, tool, design, σ): the pool of participants that hold the goal's candidate beliefs responds to the design's item set, and each participant is assigned to the candidate belief under which the observed responses are most probable (maximum likelihood; PI, 2026-12-10). σ is not known to the classifier: it is fitted from the same responses for each candidate (profile over a grid of σ). A tie between identical beliefs is broken at random. The likelihood is a measure of what the items can show, not of how good a classifier is.

- binary: P(choose a) = Φ((B(a) − B(b)) / (σ√2)); the likelihood is the product over items (exact).
- estimate: Gaussian around B(point) with SD √(σ² + 0.15²) (exact).
- top-k (an approximation, no closed form): each bush is picked with probability sigmoid((B − θ) / τ), τ = σ√3/π, θ set so that the probabilities add up to k.
- morph (an approximation): a softmax of B / τ over the positions of each morph, same τ.

Columns of the table (`cx2_sensitivity.py`): **acc** (the share assigned to the belief they hold, balanced over the candidates; chance 1 / number of candidates), **acc_truth** (the same for the truth participants only: with the true weights a participant sits between the two heavy beliefs and is the hardest to name), **detect** (balanced accuracy of "truth or not"), **auc_truth** (how well the log-likelihood of the truth minus the best wrong belief separates truth participants from the others, for every contrast; 0.5 = chance), **se** (the standard error of acc across the 5 item draws), the chance level and the number of participants. Template matching (nearest noise-free response) is not used. A best-region error (distance between the believed and the recovered peak) is not built.

## 6. Outputs

- `cx2_sensitivity.py run` writes a tidy CSV (map, goal, error size, null flag, tool, design, main knob, variant, σ and the columns above), a summary figure (a heat map of the best design of each tool for each map and goal at σ = 0.25 and the middle error size), one figure per (map, goal) (a row per σ, a column per tool, accuracy against the tool's main knob, a line for each of the five best variants, chance dashed), a text summary and a provenance file, in the project's figure style under `figures/value_maps/`.
- `battery` scores the shipped item sets (section 10); `dynamics` writes the onset recovery per design; `figures` redraws from a written table.

## 7. Stages

1. **Static discrimination** for goals 1 to 3 (sections 3 to 6).
2. **Dynamics (goal 4):** the same design on T = 5 occasions (a fresh item set each) for a participant whose belief steps from additive to the truth at an onset occasion (0 = truth throughout, 5 = never), σ shared across the occasions. Scored by how often the onset is recovered exactly and within ±1 occasion (chance for exact: 1/6). A step is a trajectory, not a learner model.

## 8. Code layout and tests

`cx2_maps.py` (the maps and their figure), `cx2_pool.py` (beliefs, candidates, seeds), `cx2_tools.py` (item generators, responses, likelihoods), `cx2_sensitivity.py` (scoring, sweeps, battery, dynamics, tables, figures, CLI), `cx2_items.py` (the fixed item sets of the battery and their schematic); reused: `value_composition.py` (the decomposition). Tests: `test_cx2_*.py` (names avoid the prefix `test_` for modules, which pytest collects). They state their own configuration:
- σ near 0: accuracy 1 for any contrast with a distinct noise-free response; identical candidate beliefs: accuracy at chance, and the truth class at chance too (a classifier that always answered "truth" passes the balanced accuracy only).
- Easy map, conjunction contrast: at chance (the null).
- Accuracy falls as σ rises and rises with more items; the likelihood of the truth's own responses is higher under the truth than under a wrong belief, for every tool.
- Item sets are the same for every participant and reproducible from the seed; the battery's pairs are distinct within a session and their correct responses are the true ones.

## 9. Decisions (PI, 2026-12-10)

1. **Noise:** independent per-query noise only; the morph's step Δ = 0.1 is a guess.
2. **Classifier:** maximum likelihood; template matching dropped for now; top-k and morph use an approximate likelihood.
3. **Error sizes:** displacement 0.1, 0.2, 0.3 in 8 directions; weight factors 1.25 and 1.5; partial conjunction 0.25, 0.5, 0.75. Heavy beliefs are rescaled to the truth's SD (review, RT-2).
4. **Morph start:** always the centre. The response rule does not use the start, so anchoring on it is not simulated.
5. **Estimate scale:** a slider from 0 to the maximum fruit reward, belief noise plus the slider's own noise (0.15 of the range), no gain or offset.
6. **Earlier exploratory scripts:** `sensitivity.py`, `pair_test.py`, `pair_select.py`, `map_candidates.py` and their tests were never committed and were deleted once the harness worked; so were the constructor and suite of `value_composition.py`.
7. **Medium's tied best bushes:** accepted (section 1).
8. **Morph and estimate are not in the battery** (section 10); their code stays.

## 10. The battery (draft, 2026-12-10)

> **Superseded in the game (PI, 2026-12-15):** the 16 binary pairs below are replaced by six rank-4 sets per test (`docs/RANK_PROBES_PLAN.md`); the harness here and `cx2_items.py` keep the pairs for comparison (`cx2_rank_power.py`, `cx2_rank_validate.py` compare the two formats).

Morph and estimate are dropped from the battery: morph's gain from repeats is an artefact of independent noise on an identical question and it never beat top-k or binary; estimate needs about 32 items and, with the slider's noise, leads only hard conjunction (median design 0.86 against at most 0.74 at noise 0.25; best 0.97 against 0.95) and ties the other goals, at a cost in UI and items that the pair test does not have. Their code and tests stay.
Every occasion of every session has the same size: a **9 x 9 top-k with k = 8** and **16 binary pairs** (24 responses). The pairs differ by map and are new every occasion; the grid window is the same for every map (0.05 to 0.95; PI, 2026-12-14, so the top-k test is standardized: medium had 0.25 to 0.75, which put the grid mean at 0.71 of the peak and made the score hard to compare) and shifts 0.025 per occasion (`cx2_items.py`; `figures/value_maps/cx2_items.json`; medium and hard are symmetric under (s, c) to (1 − c, 1 − s), so their five grids hold three distinct sets of values).

| Map | Top-k window | 16 binary pairs |
|---|---|---|
| easy | 0.05 to 0.95 | 16 weight trade-offs |
| medium | 0.05 to 0.95 | 8 weight trade-offs + 4 quartets (8 pairs) |
| hard | 0.05 to 0.95 | 8 quartets (16 pairs) |

Scored by `cx2_sensitivity.py battery --reps 100` (the shipped sets at the smallest error of each goal; accuracy at noise 0.25 / 0.5 SD; mean over the five occasions; written to `figures/value_maps/cx2_battery.csv`; in brackets the truth class alone, the hardest to name):

*Stale (2026-12-14): these scores were computed for the old maps (plus + hole, two bumps) and medium's old window (0.25 to 0.75). The picked diagonal maps (`docs/DECISIONS.md`, "The picked CX2 maps") and the shared window 0.05 to 0.95 have not been rescored with `cx2_sensitivity.py battery`; the studies of `docs/CX2_IDENTIFIABILITY_PLAN.md` section 10 are their record.*

| Map | Region (d = 0.1; chance 0.11) | Weights (1.25), one occasion | Weights, pooled over 5 | Conjunction (λ = 0.25) |
|---|---|---|---|---|
| easy | 0.93 (0.92) / 0.75 (0.68) | 0.71 (0.53) / 0.60 (0.38) | 0.93 (0.86) / 0.76 (0.58) | null: 0.35 / 0.35 |
| medium | 0.98 (0.99) / 0.87 (0.92) | 0.76 (0.63) / 0.61 (0.45) | 0.95 (0.91) / 0.84 (0.79) | 0.96 (1.00) / 0.89 (1.00) |
| hard | 0.99 (0.99) / 0.92 (0.94) | none | none | 0.92 (0.95) / 0.87 (0.89) |

A weight trade-off pair must split the shape-heavy and colour-heavy beliefs (k = 1.5) by at least 0.4 map SD in their predicted value difference (d' >= 1 at noise 0.25; `cx2_tools.MIN_WEIGHT_SPLIT`; PI, 2026-12-10); this replaced a floor of 0.05 SD on each feature's contribution, which let through pairs the two beliefs barely disagreed about.

Weights are a session-level measure: the pooled rows use the binary pairs of the five occasions together and assume the same belief on all of them.

**Ad hoc results behind the sizes** (scratch runs of 2026-12-10 on the earlier harness, before the heavy beliefs were rescaled and the item draws averaged; no command in the repository reproduces them; the direction is what we rely on):
- k = 8 at 9 x 9: against k = 10 it costs at most 0.03 at noise 0.25; k = 6 costs about 0.05 on Medium region at noise 0.5.
- 16 pairs: 12 to 16 gains 0.02 to 0.10 on weights; 16 to 20 gains little (averaged over item draws the review found +0.02 to +0.05, about as much as 12 to 16); conjunction is saturated by 12.
- Distractors (pairs whose true values differ by at least 0.3, so every candidate belief answers them alike; no code exists): replacing informative pairs cost weights accuracy (25% of the 16: −0.04 to −0.06 per occasion; 50%: about −0.10) and almost nothing for region and conjunction; adding 4 to the 16 costs no accuracy. Not used for now (PI).

## 11. Limits found in review

- σ and the slider's noise are not anchored to human data.
- The "best design" of a tool in the sweep tables is a maximum over 16 to 48 noisy designs (top-k has the most): it is optimistic by 0.00 to 0.06; the medians are the fairer comparison.
- The 8 best grid bushes are nearly tied with the 9th and 10th (within 0.02 on Medium; up to 0.08 on some Easy occasions), so score picks by value, as the selection score does, not by hits.
- The top-k and morph likelihoods are approximations with no exact form to compare against.
