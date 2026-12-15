# CX2: identifiability and learner plan (draft, 2026-12-11)

Status: parts 1 and 2 built and run (2026-12-11, `scripts/cx2_recovery.py`, `scripts/cx2_confusion.py`); part 3 built (`scripts/cx2_learners.py`, `scripts/cx2_learner_analysis.py`, tests written), not yet run. It follows `docs/CX2_SENSITIVITY_SPEC.md` (the harness and the battery) and `docs/PAIR_PICKER_PLAN.md`.

## 0. What exists and what it does not yet show

- **The maps** (`cx2_maps.py`, in the game via `value_maps.cx2`) and **the battery** (`cx2_items.py`; per test occasion a 9 x 9 top-8 grid and 16 pairs, 5 occasions, the same items for every participant).
- **The harness** (`cx2_pool.py`, `cx2_tools.py`, `cx2_sensitivity.py`): a simulated participant is a *belief* (the truth, a shifted truth, a re-weighted truth, an additive or partial-conjunction truth) plus independent noise on every query. The classifier is maximum likelihood over a *small fixed candidate set* (3 to 9 beliefs) at one error size, and it reports accuracy against chance.
- **What that does not show.**
  1. It classifies among candidates; it does not *estimate* a continuous quantity (how large is the weight mismatch? how far is the best region?), with bias and a confidence interval.
  2. It scores one property at a time. A real participant differs in several at once (wrong weights *and* noisy *and* no interaction), and these trade off in the likelihood (a participant who is noisy looks like one with flat weights).
  3. Beliefs are given, not learned. Whether a learner in the actual 300 s sessions ends up holding a belief of the kind the tests are tuned to tell apart is untested.
  4. Noise is independent per query. People err consistently on particular items, so every accuracy in the spec is an upper bound.
- **Learners** exist in `agents.py` (delta rule on additive bumps `learner`; joint grid `delta2d`; Gaussian processes `gp_add`, `gp_iso`, `gp_shape`, `gp_colour`, ...), and `feature_sim.py` (another thread, untracked) already runs them on the PCX maps with fine 9 x 9 tests every 30 s. CX2 can reuse its roster and runner.

## 1. Part 1: can the battery identify the map's properties? (parameter recovery)

**Question.** With 5 grids and 80 pairs per session, can a participant's best region, shape-to-colour weight ratio and amount of non-separable structure be *estimated*, with what error, at the noise levels we expect?

**Method.** Replace classification by estimation in a parametric belief family
`B(s, c; theta) = mu + kf f(s - dx) + kg g(c - dy) + lam h(s - dx, c - dy)` (the ANOVA terms of the true map, `value_composition.decompose`), with theta = (dx, dy, kf, kg, lam) and a noise sd sigma (and optionally a lapse rate and a left/right bias for pairs). One participant = one theta drawn over a design (a grid of values plus random draws), responses simulated on the shipped items by `cx2_tools.respond`, fit by maximum likelihood (`cx2_tools.loglik`) over a theta grid with sigma profiled out.

**Checks, per map (easy, medium, hard) and noise (0.1, 0.25, 0.5 SD):**
1. *Best region.* Recovered (dx, dy) error (median, 90th percentile) against the true shift; for medium, error to the *nearest of the four tied bushes*; the share of participants whose estimated best bush lies within the pool's tie of the true best. Report in map units and in "grid cells".
2. *Weights.* Recovered log(kf / kg): bias, RMSE, 95% interval coverage (is it near 95%?). Report the smallest ratio recovered with 80% power. Check that the estimate does not move with sigma (the confound).
3. *Non-separable amount.* Recovered lam against the true lam (0 to 1): bias, RMSE, the smallest lam distinguished from 0 with 80% power. Easy is the **negative control** (no interaction in the map): lam must come out at 0 with no false positives at the nominal rate; hard is the positive control.
4. *Joint identifiability.* The profile-likelihood curvature and the correlation matrix of the estimates (Fisher information at the truth) for the full theta; which pairs trade off (kf, kg with sigma; lam with the region shift) and what that costs in precision. If two parameters are confounded, report the identifiable combination instead.
5. *What sets the precision.* Drop the grids, drop the pairs, use 2 or 3 occasions instead of 5, to show which test carries which parameter and what a shorter battery would lose.
6. *Realism sweeps (sensitivity, not the main result).* A lapse rate of 5%, an item-specific error (each item has a fixed random offset the participant repeats on every occasion, sd 0.5 sigma), and a left/right bias: how much does each degrade the recovery in 1 to 3? Report which conclusions survive.

**Pass criteria (to be agreed before running).** Proposed: region error under 0.15 of the feature range at noise 0.25 on all three maps; weight ratio recovered within a factor 1.5 at noise 0.25 on easy and medium; lam recovered within 0.25 on medium and hard at noise 0.25; the easy map's lam is not rejected from 0 more often than 5% of the time. The 0.25 value is the "typical" noise for a participant who knows the map, which we have not measured; the criteria should be re-stated at 0.5.

**Output.** `figures/value_maps/cx2_recovery/` (error against true value, per parameter, map and noise), a table of bias, RMSE, coverage and power, and a one-page summary.

## 2. Part 2: telling a mistaken belief from a correct one, and measuring the mistake

**Question.** If a participant (or an agent) holds a *wrong* belief, can the tests tell which kind of wrong, and how wrong?

**Families of mistake** (each a one-parameter family of beliefs with truth at 0):
- *Weight mismatch*: kf or kg scaled (and rescaled to the truth's SD).
- *Separable only*: lam from 1 down to 0 (the additive part of the truth).
- *Displaced best region* (shift d in each of 8 directions).
(Smoothed and shrunk-toward-the-mean beliefs were dropped, PI 2026-12-11: shrinking is the same as more noise in every likelihood here, the belief entering only as a difference over the noise.)

**Method.**
1. *Confusion matrix* (model recovery): simulate participants from every family at 3 magnitudes, fit every family to each one (nested and non-nested; compare by log-likelihood penalised for parameters, and by held-out likelihood: fit on 4 occasions, score the 5th), and report how often the right family wins, per map and noise. Easy cannot tell "separable only" from the truth by design; say so, do not hide it.
2. *Magnitude recovery within the right family*: the same bias, RMSE and coverage tables as Part 1, as the mistake grows.
3. *What a misspecified fit reports*: fit the weights family to a participant who is separable-only or displaced and report what the weight estimate says (does a displaced best region look like a weight error? that is the thing we most need to know before interpreting the empirical weights).
4. *Minimum detectable mistake* per family, map and noise, with its confidence interval from repeated simulation (the three smallest sizes already in `cx2_pool.SIZES` are the starting point).

**Output.** A confusion-matrix figure per map and noise level, recovery curves per family, and the minimum detectable magnitudes in one table. Decision it feeds: which mistakes the study can claim to measure and which it cannot.

## 3. Part 3: learners in the sessions, learning and the separability of their representation

**Setup.** Run learners on the shipped CX2 sessions (`CX2_S1` to `S3`, 300 s, tests at the five session times of the schedule; seeds and worlds as the sessions use, plus extra worlds for variance as `feature_sim.py` does). Learners (the same actor, rate rule, no exploration bonus, so they differ only in representation):
- **Roster (PI, 2026-12-11): `gp_add`, `gp2d` (= `gp_iso` of `feature_sim.py`, the isotropic joint Gaussian process), `delta` (= `learner`, the delta rule on additive bumps) and `delta2d` (the delta rule on a joint grid).** Separable: `gp_add`, `delta`; combined: `gp2d`, `delta2d`.
- References: nearest-bush forager and MVT/perfect forager (already benchmarked; the star marks).

**Adapter** (the new piece): at each test the agent's critic gives a predicted value for every item. The tests are taken *through the real battery*: the grid is answered by the k = 8 highest predictions (random among ties), a pair by the higher prediction, both with a decision noise on the predictions (sigma in units of the critic's own prediction SD; swept over the same three levels, plus no noise), so the output is the same kind of response table as a participant's.

**(a) Learning and its limit.** Per learner, map and occasion: top-8 grid score and pairs points (the game's own scores; also the star scale: random and perfect), foraging efficiency in the same window (`learning_efficiency.py`'s measure) and the share of the true best region sampled. Report:
- the *increase over occasions* (slope with a confidence interval across worlds and repetitions, test occasion 1 against 5, against zero and against random picks),
- the *maximum reached* (the plateau, as a share of the perfect score of the test, and of the best a learner of that representation could ever reach: an oracle *fitted* to the true map by the learner's own representation, i.e. its approximation error, which for the additive learner is the ANOVA's additive part),
- how that differs by map (easy: both can learn it; medium: the joint learner should gain from the interaction and the hole; hard: the additive learner should stay near chance, the joint learner should climb if the session is long enough).
- Run once at the participant's length (300 s, 5 tests) and once long (600 s, 19 tests, from `feature_sim.py`) to separate "has not learned yet" from "cannot learn it".

**(b) Recovering the representation from the tests.** Treat each learner run as a participant and fit it with the Part 1 and 2 machinery:
- Fit lam (and kf, kg) per run; classify separable against combined from the lam estimate and from a likelihood ratio (additive against full belief), per map, noise and number of occasions pooled (1 to 5).
- Report the classification accuracy and the area under the curve (separable against combined learners) against occasions pooled, against learning stage, and against the fit's own sigma.
- Controls: *easy* (no interaction in the map, so the two representations should not be separable by tests: accuracy must sit at chance), and *the best belief of each learner given as a fixed belief* (does the test fit recover the representation when it is given without the noise of learning?). The gap between the control and the learner is the cost of learning being incomplete.
- Report whether the *foraging* (which bushes it harvests) separates them better than the tests do (a secondary question: it needs the harvest-side fit of `learning_fit.py`).

**Output.** Learning curves with intervals per learner and map, the plateau table, a representation-recovery table and figure, and a statement of the data a participant would have to give to make each claim.

## 4. Order of work, size, and what stays out

| Step | Content | New code | Run time (estimate) |
|---|---|---|---|
| 1 | Part 1: estimation harness (`cx2_recovery.py`: belief family, ML fit on a grid, recovery tables) | about 250 lines + tests | minutes (vectorised) |
| 2 | Part 1 results and the realism sweeps | none | about 10 minutes |
| 3 | Part 2: families, confusion matrix, misspecification report (`cx2_confusion.py`, shares step 1) | about 200 lines + tests | about 15 minutes |
| 4 | Part 3 adapter (`cx2_learners.py`: critic to responses through the battery) | about 150 lines + tests | |
| 5 | Part 3 runs: 6 learners x 3 maps x 10 worlds x 2 reps x (300 s and 600 s) | the runner of `feature_sim.py` | the main cost: `feature_sim.py` took minutes per episode with 14 workers, so budget a few hours |
| 6 | Part 3 analysis (a) and (b), summary | about 200 lines + tests | minutes |

I would stop after step 3 for a review: it answers "can the battery do the job" before any agent is run, and its results may change the battery (a pair design that carries the weights better, an extra conjunction test) before the learner runs are worth their cost.

**Not in the plan.** Distractor items (deferred earlier), the morph and estimate tools (dropped), a human-noise model beyond the sweeps in 1.6, hierarchical (across-participant) models, and online data. Nothing is recorded in the results database; everything is exploratory.

## 5. Decisions for the PI

1. Pass criteria in Part 1 (above, proposed): region error, weight-ratio factor, lam error, at which noise level to hold them.
2. Which mistakes belong in Part 2's families (the five above) and whether "shrunk" should be separated from noise.
3. The learner roster for Part 3 and whether the long (600 s) runs are needed.
4. Whether the compute for step 5 (a few hours on the 14-worker machine) is approved; the other steps are cheap.
5. Whether `feature_sim.py` (another thread, untracked) is to be extended for CX2 or reused as it is.

## 6. Part 1 results (2026-12-11, `scripts/cx2_recovery.py run`, 15 participants per cell, 45 at each null; the output is in `figures/value_maps/cx2_recovery*`)

All eight pass checks pass. Region, weights and interaction are recovered on the shipped battery at every noise level tried (0.1, 0.25, 0.5 of the map's SD), with every other parameter fitted freely:
- **Region** (a shift of the whole map by 0.1, 0.2): median error 0.01 to 0.03 of the feature range, detected every time; the regret of the fitted best bush is about 0.01 SD.
- **Weights** (shape/colour ratio 1.25, 1.5; easy and medium): median error 0.03 to 0.08 in the log ratio. Detection of 1.25: easy 0.93 and 0.87, medium 1.00 and 0.60 at noise 0.25 and 0.5. This is the weakest result and sets the limit of the battery.
- **Interaction** (lam; medium and hard): median error 0.02 to 0.13; detection of lam = 0.5 is 1.00 everywhere. On easy there is nothing to measure: the estimate is arbitrary (error about 0.5) and the likelihood does not move, so the test never fires (the negative control holds).
- **Trade-offs:** on hard the interaction amount and the noise are strongly correlated (+0.8 to +0.9 at noise 0.25 and 0.5): the hard map's value is almost all interaction, so a participant who knows the interaction well and a noisy one look alike in how much of it they show. Hard's weight estimate is poor (SD 0.3 to 0.5) but hard has no weights to measure. Medium's estimates are nearly uncorrelated.
- **Calibration:** the nominal chi-square test rejects the null 9 to 16% of the time on easy and medium weights and region (the grid's likelihood is approximate), so only the calibrated cutoffs (4 to 8.5, not 3.8 to 6.0) are usable.
- **Optimiser:** 0.1% of fits miss; a first version of the start search missed 15 of 40 in one cell (the true belief was far more likely than the fit); the start grid was widened.

Optimistic by construction: the participants are exactly in the fitted family with independent noise per query. The ablations (grids only, pairs only, 3 occasions) and the realism sweeps (lapses, a smooth distortion of the belief, a left-bush bias) are in the code (`--extras`) and were run once with 40 participants per cell before the lean default (the weights error about doubled with 5% lapses or a distortion of 0.5 sigma; interaction on easy is unaffected, being unidentifiable); rerun them with `--extras` when they are needed.

## 7. Part 2 results (2026-12-11, `scripts/cx2_confusion.py`, 20 participants per cell, 60 who hold the truth; `figures/value_maps/cx2_confusion*`)

Families: weights (k = 1.25, 1.5, 2), separable only (lam = 0.75, 0.5, 0), displaced (d = 0.1, 0.2, 0.3), and the truth; four models fitted to each participant, the winner by BIC with a margin of 6 over "none".
- **No false alarms:** nobody who holds the truth wins a mistake model, on any map or noise.
- **Displaced** is named every time (95 to 100%) at every size, map and noise, with a shift error of about 0.01.
- **Weights** are named at k = 1.5 and 2 on easy and medium at noise up to 0.25 (1.00), and k = 1.25 at noise 0.1; at noise 0.5 k = 1.25 is mostly missed (30% on easy, 5% on medium) and k = 1.5 on medium drops to 0.75. Size error 0.02 to 0.2 in log ratio, worst when the call is marginal.
- **Separable only:** easy cannot show it (by design, never named). Medium: lam = 0 is named always, 0.5 at 0.95 to 1.0 (noise up to 0.5), 0.75 only at noise 0.1 (0.5 at noise 0.25, 0.15 at noise 0.5). Hard: only lam = 0 is named; lam = 0.5 is mostly missed (0.35, 0.10, 0.05 at noise 0.1, 0.25, 0.5) because hard's main effects are tiny and a half-known interaction is mostly noise.
- **A wrong model's reading** (the cross-fit columns): a displaced participant fitted by the weights model reports a large |rho| (0.7 to 1.6, the bound, on medium for d >= 0.2). An empirical weights estimate is therefore not a weight error until the displaced model has been rejected (the BIC winner decides); a separable-only participant on medium reads as lam equal to their own lam, i.e. the separable model is clean there.
- **Smallest size named 80% of the time:** weights 1.25 (noise 0.1), 1.5 (0.25 and 0.5 on easy), 2 on medium at 0.5; separable 0.75 to 0.5 on medium, 0 on hard; displaced 0.1 everywhere.

Same caveats as part 1: participants hold exactly one mistake from the fitted families, with independent noise on every query. A learner's real error mixes them; part 3 is where that is tested.

## 8. Part 3 in detail, with estimates (draft, 2026-12-11; roster set by the PI: `gp_add`, `gp2d`, `delta`, `delta2d`)

**What it answers.** (a) Do the learners improve over the five tests, and how far do they get; (b) can the battery tell a separable learner from a combined one; (c) can the five tests say whether a learner is still improving or has stopped, and whether it stopped short of the truth (the dynamics question). The learners give what no participant does: the true belief at every moment (their critic) and, by running longer, where each ends up.

**Runs.** Each learner plays the shipped CX2 world of each map (`CX2_S1`, `S2`, `S3`, each session's own world seed, and extra worlds of the same map with `agent_benchmark.EXTRA_SEEDS`) with the same actor; nothing about the actor differs. Two lengths per run: the session (300 s, tests at 30, 90, 150, 210, 270 s) and a long run (1200 s, a test every 30 s: 39 tests) whose last tests give the learner's asymptote (checked: the 900 s and 1200 s beliefs should agree). The long run is the prefix of the same episode as the short one only if the learner's actor does not read the time left (`feature_sim.py check-prefix` tests that), so the short run is simply the first 300 s of the long one and both come from one simulation.

**What is saved at each test.** The critic's predicted value at (i) that occasion's battery items (the 81 grid nodes and 16 pairs, the parallel form of the occasion; the long run cycles through the five forms) and (ii) a 41 x 41 lattice of the plane (for the critic's own belief). Nothing else of the episode is needed (harvest rows are kept for the efficiency curves).

**Taking the tests.** The learner answers the real battery from its predictions: the grid by the 8 highest (random among ties), a pair by the higher prediction, both after adding independent decision noise of sd sigma x the SD of its own predictions over the lattice, sigma in {0 (no noise: a noise-free reading of the critic), 0.1, 0.25, 0.5}. The responses are scored by the game's own rules (the top-8 score with its 150 maximum, 10 points a pair, up to 150) and then fitted exactly as in parts 1 and 2.

**Analyses.**
1. *Learning and its limit (a).* Per learner, map and test: the game score of the grid and of the pairs (and their sum against the 300 per test and the star marks), the foraging efficiency in 60 s windows (`learning_efficiency.py`'s measure) against the nearest-bush and MVT references, and the critic's accuracy (correlation with the true map over the lattice, and the regret of its best bush). Report the slope over the five tests with an interval over worlds and repetitions, the plateau (the last test as a share of the perfect score), and the long run's asymptote. The *ceiling of each representation* is computed without simulation: the score of a noise-free belief equal to the additive part of the true map (the best a separable learner can do), and the same for the truth.
2. *Representation recovery (b).* Fit each learner's responses with the part 2 models (none, weights, separable, displaced) on the pooled five occasions and on prefixes (occasions 1 to k), and report: the winning model per learner and map; ΔBIC of separable against none and the fitted lam; the accuracy and AUC of "separable or combined learner" from lam and from the ΔBIC, against occasions pooled and sigma. Controls: *easy* (no interaction: the two kinds must not be distinguishable; chance), and the same fit applied to the critic's own lattice by least squares (no noise, no battery): the difference between the two is what the tests lose.
3. *Dynamics (c).* Ground truth from the critic: its (dx, dy, rho, lam) by least squares on the lattice at every test, and its correlation with the true map. A learner is *still learning at test 5* if its correlation at 300 s is more than 0.05 below the long run's, and *converged short of the truth* if the long run's is below 0.95 of the best the representation can reach... (the thresholds are the PI's to set). From the battery alone: the per-occasion fits (each occasion's 81 grid responses and 16 pairs), their trend over occasions 1 to 5 (slope of the fitted lam, rho, shift, of the battery score and of the sigma), and a rule from them; report how often it calls "still learning" and "converged wrong" correctly (accuracy and AUC over the world and repetition runs, with the worlds split into a fit half and a test half), and how well the fitted trajectory tracks the critic's (the error of each per-occasion estimate against the critic's value at that test). The same analysis on scripted trajectories (a belief moving from the additive map to the truth at known rates) goes into the same figure as the method's own sanity check.

**Size and time (measured and estimated).** One 300 s episode takes 0.1 to 0.3 s for each of the four learners (timed on `CX2_S1`: 0.1 s `delta`, 0.3 s `gp_add`, 0.2 s `gp2d`, 0.2 s `delta2d`), so the episodes are not the cost. The plan is 240 runs (4 learners x 3 maps x 10 worlds x 2 repetitions) of 1200 s with a snapshot of the critic every 30 s: about 3 CPU-minutes, under a minute on 14 workers (a GP prediction at about 2,300 points per snapshot is the dearer part). The cost is the fitting, estimated from parts 1 and 2 (a pooled 5-parameter fit 1.3 s, a model of part 2 0.3 to 1.3 s, a per-occasion fit 0.3 to 0.5 s):
- per-occasion fits at all three decision-noise levels (0.1, 0.25, 0.5): 5 occasions x 3 levels x 0.4 s = 6 s per run;
- the part 2 model comparison on the five prefixes, at noise 0.25 only: about 20 fits x 0.8 s = 16 s per run;
- the critic's own fit by least squares on the lattice, at every test of the 300 s and the 1200 s runs: 0.05 s x 44 = 2 s per run;
- 240 runs x about 25 s = **about 100 CPU-minutes, so about 8 minutes on 14 workers**. With 20 worlds it doubles; with all three noise levels in the model comparison it is about 2.5 times more.
Total wall time after the code is written: about 10 to 15 minutes.
**Code** (about 300 lines + tests): `scripts/cx2_learners.py` (episode runner with the critic snapshots on the battery items; the adapter; the runs), the analyses in `scripts/cx2_learner_analysis.py` (reuses `cx2_recovery.Model.fit` and `cx2_confusion`'s models). It imports the roster of `feature_sim.py` (the other thread's file, untracked; it builds `delta2d`, `gp_add` and `gp2d` through `learning_measures.local_agents`, also modified by that thread); I would copy the four constructors into the new file instead, so that the other thread's edits cannot break it.

**Risks.** (1) A learner's predictions are on the game's reward scale, not the unit scale of the fitted family: the family's amplitude is fixed at the truth's SD, so a learner that has learned the pattern but not its size looks like a noisier participant (sigma absorbs it: shrinkage and noise are the same in every likelihood here); sigma is reported, but "noisy" and "has not yet learned the size" cannot be told apart. (2) The critics see only the bushes the learner visits: the unvisited regions of the map stay at the prior, so a learner can have a displaced or truncated belief that none of the part 2 families describes; the fit of the nearest family is reported with its residual (log-likelihood against the best belief on the lattice). (3) 1200 s may not reach an asymptote for the GP learners: the check above says so.

**Decisions for the PI.** The thresholds in analysis 3 (0.05 and 0.95); 10 worlds x 2 repetitions per map; the 1200 s asymptote; whether a foraging-based fit (which bushes it harvests) is wanted as a comparison now or later; and the decision-noise levels.

## 9. Part 3 and returns results (2026-12-11; `scripts/cx2_learners.py`, `cx2_learner_analysis.py`, `cx2_curves.py`; `figures/value_maps/cx2_learners_summary.txt`, `cx2_curves_summary.txt`)

Setup: 4 learners x 3 maps x 10 worlds, 1200 s (240 episodes, 1 min 43 s; the learners are deterministic, so the two repetitions are copies: the sample is 10 worlds per learner and map, and the bootstrap resamples worlds), the battery answered from each critic's predictions at the five session tests with decision noise 0.1, 0.25, 0.5 of the prediction SD; the analysis took 17 minutes on 14 workers (the estimate was 8 to 10). The returns curves are 25 static-belief participants per cell at noise 0.25 and 0.5.

**Learning (a).** Share of the 300 points of a test at the last occasion (delta / gp_add / delta2d / gp2d): easy 77 / 90 / 84 / 90 %; medium 28 / 40 / 38 / 86 %; hard 61 / 70 / 66 / 95 %. Only gp2d learns medium and hard (critic correlation with the truth 0.99 at the end of the long run); the additive learners stay at 0.81 to 0.86 on medium and 0.0 to 0.06 on hard. **delta2d has the capacity for the interaction but does not learn it** (medium 0.86, hard 0.52 at 1200 s: its 8 x 8 bumps of width 0.3 are too wide for the medium map's hole, 0.12): the representation labels (separable: delta, gp_add; combined: delta2d, gp2d) are not what the learners achieved; analysing against the critic's own fitted interaction rather than the label is still to do.

**Representation (b).** AUC for combined against separable, pooled lam: easy 0.60 (chance by design), medium 0.81, hard 0.71; the evidence for "separable" over "none": medium 0.84, hard 0.88. The ceiling is lowered by delta2d.

**Dynamics (c).** The five tests do not tell a learner still improving from one that has just converged: the per-occasion fits track a scripted rise of the interaction well (medium, tau = 150: true 0.18 0.40 0.55 0.66 0.83, fitted 0.15 0.49 0.69 0.76 0.82), but the late change (0.1 to 0.2) is about one occasion's noise, so tau = 60 and tau = 150 look alike; the AUC for "still learning" is 0.25 to 0.73 for every feature. "Converged wrong" is detected (balanced accuracy 0.76 to 0.96 on medium, 0.73 to 0.75 on hard) because it is the representation again. The tracking error of the fitted interaction against the critic's is 0.12 on medium; on easy it is meaningless and on hard unreliable (the additive critics have correlation about 0 with the truth, so their fitted lam is arbitrary).

**Returns to tests and samples (static beliefs, errors at noise 0.25 / 0.5).**
- *Region*: the error is 0.02 to 0.04 with one occasion and 0.01 to 0.02 from the second or third; the later steps are not significant. 4 pairs are as good as 16; the grid carries it (grid only matches the full battery, pairs only is 2 to 3 times worse). **Saturated.**
- *Weights* (easy, medium): easy 0.095 -> 0.030 from 1 to 5 occasions at noise 0.25 (0.213 -> 0.081 at 0.5, flat after the third); the last steps still gain 10 to 20% each but their intervals include zero. The pairs matter: 4, 8, 16 pairs give 0.057, 0.049, 0.030 on easy (the error roughly halves for four times the pairs); grid only 0.118 against pairs only 0.043: **the weights come from the pairs**.
- *Interaction*: medium 0.076 -> 0.028 (steps of 17 to 35% to 3 occasions, then about 20% with intervals just excluding or including zero); the pairs carry it (pairs only 0.025, grid only 0.078), 4 / 8 / 16 pairs 0.070 / 0.060 / 0.028. Hard 0.286 -> 0.085, still falling 18% at the fifth occasion; grid and pairs are complementary there (grid only 0.176, pairs only 0.236, both 0.085), and the 90th percentile of the error is large for one or two occasions (a failed fit).
- So: the best region needs 2 to 3 grids at most; the weights and the interaction are not yet saturated at 5 occasions and 16 pairs and would not tolerate fewer pairs; the later grids add little for the region (a shorter or later-omitted grid is the saving to consider), the pairs are where the budget should go.

Caveats: static beliefs with independent noise (no learning, optimistic); noise levels assumed; single steps have wide intervals at 25 participants per cell; the learners are four deterministic agents on 10 worlds.


## 10. The picked diagonal maps (2026-12-14; `cx2_recovery.py run --diagonal`, `cx2_classify.py --diagonal`, `cx2_learners.py run --maps diagonal`, `cx2_learning_detect.py`; `figures/value_maps/cx2_recovery_diag*`, `cx2_classify*`, `cx2_classify_nuisance*`, `cx2_learning_detect*`, `cx2_picked_maps.png`)

The three maps of `docs/DECISIONS.md` ("The picked CX2 maps") under the studies of sections 6 to 9; learners: the four of section 8 at one radius (0.25), 20 worlds each, 1200 s, with an item bank of 10 occasions (the session's five, five more with new pairs) read at every test time to 300 s.

**Recovery (section 6 design, 15 participants per cell).** Median error at the middle planted error, noise 0.25: region (shift 0.2) 0.013 / 0.012 / 0.010 (easy / medium / hard; a shift of 0.1 is detected 100% at every noise, false positives 7%); weights (1.5x) 0.057 / 0.044 / not applicable; conjunction (half the interaction) 0.14 / 0.032 / 0.044. The weights are the weak parameter: a 1.25x error is detected 93% / 87% at noise 0.25 and 40% / 47% at noise 0.5 (easy / medium); 1.5x at noise 0.5: easy 100%, medium 87%. The negative control on easy fails by design: the new easy has a 3% interaction, so the calibrated test calls every fully conjunctive easy participant non-additive.

**Additive against conjunctive (`cx2_classify.py`; likelihood of the first k occasions under the two beliefs, balanced error).** Fully specified beliefs: medium and hard 0% error from the first occasion (grid or pairs alone; noise 0.5 pairs alone up to 4%); easy 17 to 27% at one occasion, 4 to 6% at five, both errors under 10% from k = 3 (noise 0.25) or 5 (noise 0.5), the pairs alone never. With a region shift of 0.15 and a weights error of 1.25x in either direction fitted freely: medium 0 to 5%, hard 0 to 12% (both errors under 10% from k = 2 at noise 0.5), easy under 10% from k = 4 (0.25) or 5 (0.5).

**Learners.** Change of the critic's correlation with the truth, 30 to 270 s (share of worlds improving by 0.10 or more): easy +0.10 / +0.05 / +0.11 / +0.09 (25 / 15 / 30 / 35%), medium +0.12 / +0.15 / +0.31 / +0.17 (40 / 70 / 95 / 70%), hard +0.19 / +0.27 / +0.36 / +0.29 (65 / 95 / 100 / 95%) for delta / gp_add / delta2d / gp2d. A test's points track the critic's quality at r = 0.65 to 0.75 (easy at noise 0.5: 0.53).

**How many tests establish learning (`cx2_learning_detect.py`; the slope of the points of the tests against time; null = the same participants with the critic frozen at the middle test's time; threshold at 5% false positives).** Improving participants (quality up by at least 0.10) detected at noise 0.25 / 0.5, shipped schedule: easy 70 / 44%, medium 29 / 19%, hard 56 / 44%; strongly improving (0.30): easy about 98%, medium 48 / 28%, hard 65 / 56%. **The number of tests barely matters** (2 tests detect about as many as 9). At group level, participants for 80% power of a test of the mean trend (noise 0.25 / 0.5): easy 10 to 14 / 24 to 39, medium 29 to 57 / 44 to 112, hard 15 to 18 / 15 to 24. Learning is early: no easy learner and few medium learners improve after 150 s, so a first-half schedule (30 to 150 s) detects as many as the shipped one on medium (36% against 29%). Real flat runs are flagged 12 to 22% of the time on easy and medium (the 5% is by construction on the frozen null), so the detection rates are slightly optimistic.

**Recommendations.** Keep five tests; move one from the second half to the first (30, 60, 90, 150, 270 detects as well as the shipped times) and keep the last at 270 (the final-state estimates; learning speed in people may be slower than in these four learners). Medium is the weak map for establishing learning and for the weights.

**Items and the grid window.** The window is 0.05 to 0.95 for every map (`docs/DECISIONS.md`); the item builder takes a bank size (`cx2_items.build(map, n)`, shift cycling with the occasion).

## 11. Pair information and the structured collections (exploratory, on hold; `cx2_pair_information.py`, `cx2_pair_design_options.py`, `cx2_structured_pairs.py`, `cx2_reversal_sets.py`; `figures/value_maps/cx2_pair_information*`, `cx2_reversal_sets*`)

See `docs/DECISIONS.md`, "Binary pair redesign". The tables there are the record; this section is the pointer for the next session on it: the open items are the allocation and B (B = 20 suggested, medium's weights being the limit), the across- and along-ridge triads, easy's second collection, whether a repeated bush across the pairs of a trio matters, and re-running sections 6, 7 and 10 with the new pairs.

