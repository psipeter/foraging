"""Statistics for within-session learning of participants on one experiment: is there a trend upward in foraging and in selection? (PI, 2026-12-07; the start of the analysis and statistics scripts for human data.)

    ./venv/bin/python scripts/learning_stats.py [--code PCX] [--since 2026-12-07T21:30] [--out results/learning/stats_PCX] [--boot 2000] [--perm 2000] [--seed 0]

It complements `learning_figure.py` (the figure is descriptive: bin means with a bootstrap band; these are the tests, reported beside it, on the unbinned harvests, encounters and picks). One row per statistic and session
(the sessions of the experiment in the order played, and `all` pooling them), in `<out>.csv`, printed, with `<out>_provenance.json` (command, commit, dirty flag, sha256 of the inputs, constants, seed).

    foraging_gain_slope               the gain over the nearest bush of each harvest (`gain_vs_nearest_rel`, over the world's mean bush value) against time in the session, per 100 s
    selectivity_value_x_time          for each bush that came in range on the way to a harvest, did the participant take it (`enc_took_first`)? A logistic fit on its value (`enc_value_rel`), the time and their product: the
                                      coefficient of the product, the change in the log-odds per unit of value per 100 s: does value predict choice more strongly later? (the more specific test of learning)
    selection_gain_slope              the value of each picked bush above its grid's mean (over the world's mean bush value) against the set (0 to 3): the slope per set, the plotted quantity of row B of the figure
    selection_gain_slope_grid_adjusted  the same with the gain of the grid's best k as a covariate: the grids narrow across sets by design, so this is the improvement beyond what the grids allowed
    foraging_slopes_positive, selection_slopes_positive   the number of participant-sessions whose own slope is above 0 (an exact sign test: the share is the evidence, not a p-value)

Every slope has the participant-session's own intercept (a fixed effect: a participant who is high throughout adds no trend) and is estimated within participants. Interval: 95% percentile interval of `--boot` resamples of
participants (with all their sessions), so participants are the units, not harvests or picks. p (`p_perm`): a within-participant permutation test, `--perm` shuffles of the time (or set) labels inside each participant-session;
it assumes the observations are exchangeable under no trend, which autocorrelation in time makes somewhat optimistic: read the interval first. The grid-adjusted selection slope needs the best-five gain to vary across the
sets other than along a straight line (in a session where it falls steadily with the set it is collinear with the set and the adjusted slope has a very wide interval). With five participants no test over participants can give a two-sided p below
0.0625 and the intervals are wide; the mixed-model versions (random intercept and slope per participant) are for when there are more participants. All random draws come from `--seed`: the same inputs give the same table.
`scripts/test_learning_stats.py` tests the estimators on synthetic tables. Exploratory: nothing is recorded in the results database.
"""

import argparse
import json
import subprocess
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

ROOT = Path(__file__).resolve().parent.parent
LEARNING = ROOT / "results" / "learning"
TIME_UNIT = 100.0                       # seconds: the unit of the time slopes
LOGIT_BOOT, LOGIT_PERM = 300, 300       # the logistic fit is slower: at most this many resamples and shuffles (fewer when --boot / --perm are smaller)


# --- linear estimators with a fixed intercept per participant-session ----------------------------------------------------------------------------------------------
class Group:
    """The rows of one participant in one session: `x` (n x k predictors, the one tested first), `y`, and `unit` (rows of one unit, such as the picks of a set, share a value of the tested predictor and move together)."""

    def __init__(self, participant, x, y, unit=None):
        self.participant = participant
        self.x = np.asarray(x, float).reshape(len(y), -1)
        self.y = np.asarray(y, float)
        self.unit = np.arange(len(self.y)) if unit is None else np.asarray(unit)


def normal_terms(group, x=None):
    """(X'X, X'y) of the group's rows after taking out the group's means: its own intercept."""
    x = group.x if x is None else x
    xc, yc = x - x.mean(axis=0), group.y - group.y.mean()
    return xc.T @ xc, xc.T @ yc


def coefficient(terms):
    """The first coefficient from summed (X'X, X'y) terms (least squares; a pseudo-inverse when the predictors are collinear in the sample)."""
    xtx = sum(t[0] for t in terms)
    xty = sum(t[1] for t in terms)
    return float(np.linalg.lstsq(xtx, xty, rcond=None)[0][0])


def slope(groups):
    return coefficient([normal_terms(g) for g in groups])


def by_participant(groups):
    out = {}
    for g in groups:
        out.setdefault(g.participant, []).append(g)
    return out


def bootstrap_interval(groups, n_boot, rng):
    """95% percentile interval of the coefficient over resamples of participants (each with all its groups)."""
    mine = by_participant(groups)
    terms = {p: [normal_terms(g) for g in gs] for p, gs in mine.items()}
    ids = list(terms)
    draws = []
    for _ in range(n_boot):
        pick = rng.integers(0, len(ids), len(ids))
        draws.append(coefficient([t for i in pick for t in terms[ids[i]]]))
    return tuple(np.percentile(draws, [2.5, 97.5]))


def shuffled(group, rng):
    """The group with the first predictor's values moved between its units (the other predictors stay with their rows)."""
    units = pd.unique(group.unit)
    first = {u: group.x[np.flatnonzero(group.unit == u)[0], 0] for u in units}
    moved = dict(zip(units, rng.permutation([first[u] for u in units])))
    x = group.x.copy()
    x[:, 0] = [moved[u] for u in group.unit]
    return x


def permutation_p(groups, observed, n_perm, rng):
    """Two-sided p of the coefficient against shuffles of the tested predictor between the units of each participant-session."""
    null = np.array([coefficient([normal_terms(g, shuffled(g, rng)) for g in groups]) for _ in range(n_perm)])
    return float((1 + np.sum(np.abs(null) >= abs(observed))) / (1 + n_perm))


def linear_test(groups, n_boot, n_perm, rng):
    est = slope(groups)
    lo, hi = bootstrap_interval(groups, n_boot, rng)
    return {"estimate": est, "ci_low": lo, "ci_high": hi, "p_perm": permutation_p(groups, est, n_perm, rng)}


# --- the logistic test of selectivity --------------------------------------------------------------------------------------------------------------------------
def logit_interaction(frames):
    """The coefficient of value x time in a logistic regression of `took` on value, time and their product, with an intercept per participant-session. `frames`: one data frame per participant-session
    with columns value, time (per TIME_UNIT) and took (0 or 1). A fit that cannot be made (a group that took everything or nothing) gives NaN."""
    from sklearn.linear_model import LogisticRegression
    x = pd.concat(frames, keys=range(len(frames)), names=["g"]).reset_index(level="g")
    if x["took"].nunique() < 2:
        return float("nan")
    dummies = pd.get_dummies(x["g"]).to_numpy(float)
    design = np.column_stack([x["value"], x["time"], x["value"] * x["time"], dummies])
    model = LogisticRegression(C=np.inf, fit_intercept=False, max_iter=1000).fit(design, x["took"])
    return float(model.coef_[0][2])


def logit_test(groups_by_participant, n_boot, n_perm, rng):
    """`groups_by_participant`: {participant: [data frames]}; the interval resamples participants, the p shuffles the time labels between the encounters of each participant-session."""
    frames = [f for fs in groups_by_participant.values() for f in fs]
    est = logit_interaction(frames)
    ids = list(groups_by_participant)
    draws = []
    for _ in range(min(n_boot, LOGIT_BOOT)):
        pick = rng.integers(0, len(ids), len(ids))
        draws.append(logit_interaction([f for i in pick for f in groups_by_participant[ids[i]]]))
    draws = np.array(draws)[~np.isnan(draws)]
    null = []
    for _ in range(min(n_perm, LOGIT_PERM)):
        null.append(logit_interaction([f.assign(time=rng.permutation(f["time"].to_numpy())) for f in frames]))
    null = np.array(null)[~np.isnan(null)]
    p = float((1 + np.sum(np.abs(null) >= abs(est))) / (1 + len(null))) if len(null) else float("nan")
    lo, hi = np.percentile(draws, [2.5, 97.5]) if len(draws) else (float("nan"), float("nan"))
    return {"estimate": est, "ci_low": float(lo), "ci_high": float(hi), "p_perm": p}


# --- building the groups from the tidy tables -----------------------------------------------------------------------------------------------------------------
def foraging_groups(table, code, ids):
    """One Group per participant-session (the sessions of one complexity, S and M, are in one slot): the gain over the nearest bush of each harvest against its time (per TIME_UNIT)."""
    t = table[(table["code"] == code) & table["who"].isin(ids) & (table["unit"] == "harvest") & (table["measure"] == "gain_vs_nearest_rel")].dropna(subset=["value"])
    return {s: [Group(w, g["t"] / TIME_UNIT, g["value"]) for (w, _), g in x.groupby(["who", "session_index"])] for s, x in t.groupby("slot")}          # a slot is a complexity: a participant's S and M session are two groups (an intercept each), one participant for the bootstrap


def selection_groups(picks, adjusted=False):
    """One Group per participant-session: the gain of each pick against the set (0 to 3), the picks of a set moving together; `adjusted` adds the best-k gain of the grid as a covariate."""
    out = {}
    for s, x in picks.groupby("slot"):
        gs = []
        for (w, _), g in x.groupby(["who", "session_index"]):
            cols = [g["set"]] + ([g["bestk"]] if adjusted else [])
            gs.append(Group(w, np.column_stack(cols), g["pick"], unit=g["set"].to_numpy()))
        out[s] = gs
    return out


def selectivity_frames(table, code, ids):
    """{session: {participant: [frame]}}: for each encounter, its value (over the world's mean), the time of the harvest it was on the way to (per TIME_UNIT) and whether it was the bush taken."""
    t = table[(table["code"] == code) & table["who"].isin(ids) & (table["unit"] == "encounter") & table["measure"].isin(["enc_value_rel", "enc_took_first"])]
    wide = t.pivot_table(index=["who", "session_index", "slot", "unit_index", "t"], columns="measure", values="value").reset_index().dropna()
    wide = wide.rename(columns={"enc_value_rel": "value", "enc_took_first": "took"}).assign(time=lambda d: d["t"] / TIME_UNIT)
    out = {}
    for (s, w, _), g in wide.groupby(["slot", "who", "session_index"]):
        out.setdefault(s, {}).setdefault(w, []).append(g[["value", "time", "took"]].reset_index(drop=True))
    return out


def sign_count(groups):
    """(participant-sessions with a positive own slope, participant-sessions, exact two-sided p of that count against a fair coin)."""
    s = [slope([g]) for g in groups]
    s = [v for v in s if np.isfinite(v)]
    k = int(sum(v > 0 for v in s))
    return k, len(s), float(stats.binomtest(k, len(s), 0.5).pvalue) if s else float("nan")


def pooled(by_session):
    """All sessions together: the groups of every session (a participant's groups stay together for the bootstrap)."""
    return [g for gs in by_session.values() for g in gs]


def run_all(table, picks, code, ids, n_boot, n_perm, seed):
    """The statistics table: one row per statistic and session (`1`, `2`, ..., and `all`)."""
    rng = np.random.default_rng(seed)
    rows = []

    def add(name, unit, session, res, n_participants, n_obs):
        rows.append({"statistic": name, "unit": unit, "session": session, "estimate": res["estimate"], "ci_low": res["ci_low"], "ci_high": res["ci_high"], "p_perm": res["p_perm"],
                     "n_participants": n_participants, "n_obs": n_obs})

    fg, sg, sga = foraging_groups(table, code, ids), selection_groups(picks), selection_groups(picks, adjusted=True)
    for name, unit, by in (("foraging_gain_slope", "per 100 s", fg), ("selection_gain_slope", "per set", sg), ("selection_gain_slope_grid_adjusted", "per set", sga)):
        for s in sorted(by):
            add(name, unit, str(s + 1), linear_test(by[s], n_boot, n_perm, rng), len({g.participant for g in by[s]}), sum(len(g.y) for g in by[s]))
        add(name, unit, "all", linear_test(pooled(by), n_boot, n_perm, rng), len({g.participant for g in pooled(by)}), sum(len(g.y) for g in pooled(by)))
    sel = selectivity_frames(table, code, ids)
    for s in sorted(sel):
        add("selectivity_value_x_time", "log-odds per unit value per 100 s", str(s + 1), logit_test(sel[s], n_boot, n_perm, rng), len(sel[s]), sum(len(f) for fs in sel[s].values() for f in fs))
    merged = {}
    for by_participant_ in sel.values():
        for w, fs in by_participant_.items():
            merged.setdefault(w, []).extend(fs)
    add("selectivity_value_x_time", "log-odds per unit value per 100 s", "all", logit_test(merged, n_boot, n_perm, rng), len(merged), sum(len(f) for fs in merged.values() for f in fs))
    for name, by in (("foraging_slopes_positive", fg), ("selection_slopes_positive", sg)):
        k, n, p = sign_count(pooled(by))
        rows.append({"statistic": name, "unit": f"{k} of {n} participant-sessions", "session": "all", "estimate": k / n if n else float("nan"), "ci_low": float("nan"), "ci_high": float("nan"), "p_perm": p,
                     "n_participants": len(ids), "n_obs": n})
    return pd.DataFrame(rows)


# --- reading the data and writing the results -------------------------------------------------------------------------------------------------------------------
def load(code, since):
    """(the tidy table of learning_measures.human_rows, the picks table of learning_figure.pick_rows, the Prolific ids in sorted order, the run ids) of the finished runs of `code` started at or after `since`."""
    import human_data
    import learning_figure as lf
    import learning_measures as lm
    h = human_data.load(exclude=("petertest",))
    p = h.participants
    p = p[(p["experiment"] == code) & (p["status"] == "finished") & (p["started_at"] >= since)]
    ids, runs = sorted(p["participant"]), set(p["run_id"])
    if not ids:
        sys.exit(f"no finished {code} run started at or after {since}")
    table = lm.human_rows(exclude=("petertest",), only=set(ids), log=lambda *_: None)
    return table, lf.pick_rows(h, code, runs), ids


def provenance(args, ids):
    import human_data
    import learning_figure as lf
    git = lambda *a: subprocess.run(["git", "-C", str(ROOT), *a], capture_output=True, text=True).stdout.strip()
    db = ROOT / "ForagingData" / human_data.DB_NAME
    return {"command": "learning_stats.py " + " ".join(sys.argv[1:]), "code": args.code, "since": args.since, "commit": git("rev-parse", "--short", "HEAD"), "dirty": bool(git("status", "--porcelain", "--untracked-files=no")),
            "inputs_sha256": {str(db.relative_to(ROOT)): lf.sha256(db)} if db.exists() else {}, "constants": {"boot": args.boot, "perm": args.perm, "seed": args.seed, "TIME_UNIT": TIME_UNIT, "LOGIT_BOOT": LOGIT_BOOT, "LOGIT_PERM": LOGIT_PERM},
            "participants": len(ids)}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--code", default="PCX")
    ap.add_argument("--since", default="2026-12-07T21:30", help="the finished runs started at or after this UTC time (the batch of participants)")
    ap.add_argument("--out", default=None, help="path without extension (default results/learning/stats_<code>); writes .csv and _provenance.json")
    ap.add_argument("--boot", type=int, default=2000, help="participant-resampling bootstrap draws")
    ap.add_argument("--perm", type=int, default=2000, help="within-participant permutations")
    ap.add_argument("--seed", type=int, default=0)
    args = ap.parse_args(argv)
    table, picks, ids = load(args.code, args.since)
    result = run_all(table, picks, args.code, ids, args.boot, args.perm, args.seed)
    out = Path(args.out) if args.out else LEARNING / f"stats_{args.code}"
    out.parent.mkdir(parents=True, exist_ok=True)
    result.to_csv(f"{out}.csv", index=False)
    Path(f"{out}_provenance.json").write_text(json.dumps(provenance(args, ids), indent=2) + "\n")
    with pd.option_context("display.width", 220, "display.max_columns", 20, "display.float_format", "{:.3f}".format):
        print(result.to_string(index=False))
    print(f"\nwrote {out}.csv and _provenance.json ({len(ids)} participants)")


if __name__ == "__main__":
    main()
