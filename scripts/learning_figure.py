"""Within-session learning of participants on one experiment: foraging selectivity and selection accuracy over time, a column per complexity (PI, 2026-12-07; per session until 2026-12-08: the order is shuffled now and a participant plays an S and an M session of each complexity, which share a column).

    ./venv/bin/python scripts/learning_figure.py --mode paper [--code PCX] [--since 2026-12-07T21:30] [--out figures/learning/within_session_PCX] [--labels anon|id] [--png]

Row A, foraging: the gain over the nearest bush (`learning_measures.py`, `gain_vs_nearest_rel`: the value of the bush taken minus the value of the nearest bush left in its tile, over the world's mean bush value; 0 = no
better than the nearest) in bins of `BIN` foraging seconds. Row B, selection: the value of each picked bush minus the mean of its grid, over the same mean bush value (`pick_gain` of one pick), at the scheduled time of each
selection (`SELECTION_TIMES`): a dot per pick and a line through a participant's set means. Dashed: 0 (the nearest-bush forager in A, random picks in B). Dash-dotted: the MVT forager's mean gain on the session's own world in A
(`results/learning/agents_<code>.csv`, the rows with `same_world` = 1), the gain of the grid's best k bushes in B (the mean over the participants: it follows the grids as they narrow). Thick line and band: the mean and the 95%
bootstrap interval (`plots.ERRORBAR`, seed 0) across participants, one value per participant and bin or set, so participants are the units, not harvests or picks.

Style is the project's (`strategy_plot.py`, `plots.py`): `--mode` is required (`plots.MODES`), vector output (SVG with editable text, PDF) unless `--png`, participants anonymous (P1, P2, ... in sorted-id order, the same labels,
colours (`plots.SERIES`) and markers as `strategy_plot.py`), reference lines in `plots.STYLES`, round-number ticks (`nice_ticks`). Tweak the constants below.

Reproducible: the figure is a deterministic function of its inputs and the constants. Inputs: the participant data downloaded by `database.py download` (`ForagingData/humans.sqlite` and the run folders; read through
`human_data` and `learning_measures.human_rows`) and the agents' table made by `learning_measures.py agents PCX` (see its docstring). Next to the figure it writes the tidy tables it draws (`<out>_foraging.csv`, `<out>_picks.csv`)
and `<out>_provenance.json` (the command's arguments, the commit and whether the tree was dirty, the sha256 of each input file, the label of each participant). `scripts/test_learning_figure.py` tests the computations on
synthetic tables. Exploratory: nothing is recorded in the results database.
"""

import argparse
import hashlib
import json
import subprocess
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from matplotlib.lines import Line2D  # noqa: E402

import plots  # noqa: E402
from strategy_plot import MARKERS, SVG_TEXT_AS_TEXT, TITLE_COLOR, labels_for, nice_ticks, scale  # noqa: E402
import figure_paths

ROOT = Path(__file__).resolve().parent.parent
LEARNING = ROOT / "results" / "learning"          # the tables the figures read (the agents' and the participants' tidy tables)
FIGURES = figure_paths.figure_dir("learning")          # where the figures and their sidecars are written (figures/learning, from 2026-12-08)

# --- what is drawn and how (change these) ---------------------------------------------------------------------------------------------------------------------
BIN = 30.0                                         # seconds of foraging per bin of row A
DURATION = 300.0                                   # the sessions' foraging seconds (PCX since 2026-12-08; 180 before; the last bin takes any harvest after it)
SELECTION_TIMES = (30.0, 90.0, 150.0, 210.0, 270.0)   # the scheduled foraging clock of the five selections (design/tabled.py SCHEDULES, PCX since 2026-12-08): where row B draws set 1 to 5; a session's own `selectionTimes` replace them
MEAN_INK = "#1a1a1a"                               # the mean across participants; participants take the project palette, references are grey
REF_INK = "#7a7a7a"
LINE_ALPHA, DOT_ALPHA, BAND_ALPHA = 0.8, 0.45, 0.15
DOT_JITTER = 2.0                                   # seconds between the picks of a set along the time axis (so the dots do not sit on one another)
BOOTSTRAP = 2000
ROW_LABELS = ("A  gain over the nearest bush\n(÷ mean bush value)", "B  picked bush above its grid's mean\n(÷ mean bush value)")
X_LABEL = "Time in session (s)"
LEGEND_TEXT = ("Mean, 95% interval", "Nearest bush (A) / random picks (B)", "MVT forager (A) / best picks (B)")


# --- the computations (pure: tested on synthetic tables) -------------------------------------------------------------------------------------------------------
def foraging_bins(table, code, ids, bin_s=BIN, duration=DURATION):
    """One row per participant, complexity slot and bin: `gain`, the mean gain over the nearest bush of the harvests in the bin, and `t`, the bin's middle. `table` is the tidy table of `learning_measures.human_rows`."""
    t = table[(table["code"] == code) & table["who"].isin(ids) & (table["unit"] == "harvest") & (table["measure"] == "gain_vs_nearest_rel")].dropna(subset=["value"]).copy()
    t["bin"] = np.minimum((t["t"] // bin_s).astype(int), int(duration // bin_s) - 1)
    out = t.groupby(["who", "slot", "bin"], as_index=False)["value"].mean().rename(columns={"value": "gain"})          # the S and M session of a complexity (a participant plays both) are averaged in a bin
    out["t"] = (out["bin"] + 0.5) * bin_s
    return out


def pick_values(grid, ranked, world_mean, k=10):
    """(the gain of each pick, the gain of the grid's best k bushes), both the value minus the grid's mean over `world_mean`. `grid`: the values of every bush of the set; `ranked`: those of the picks, best rank first; `k`: the picks a selection asks for."""
    grid = np.asarray(grid, float)
    mean = grid.mean()
    bestk = (np.sort(grid)[-k:].mean() - mean) / world_mean
    return [(float(v) - mean) / world_mean for v in ranked], float(bestk)


def mvt_gain(path):
    """{session name: the MVT forager's mean gain over the nearest bush} on the sessions' own worlds (`same_world` = 1) from the agents' table; empty when the file is missing."""
    path = Path(path)
    if not path.exists():
        return {}
    a = pd.read_csv(path)
    a = a[(a["who"] == "mvt") & (a["same_world"] == 1) & (a["measure"] == "gain_vs_nearest_rel")]
    return a.groupby("name")["value"].mean().to_dict()


def reference_for(ref, slot):
    """The MVT forager's gain for the complexity at `slot` (0 = the first): the agents' table names the base sessions S1, S2, ... (None when it has none)."""
    names = [n for n in sorted(ref) if n.endswith(f"S{slot + 1}")]
    return ref[names[0]] if names else None


# --- reading the data -------------------------------------------------------------------------------------------------------------------------------------------
def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def batch(participants, code, since):
    """(Prolific ids in sorted order, their run ids, the ids that stopped early) of the runs of `code` started at or after `since`: the finished ones, and (2026-12-09) the unfinished ones with a completed session, who are the stopped (the figures star them and draw their completed sessions only)."""
    p = participants[(participants["experiment"] == code) & (participants["started_at"] >= since)]
    done = p[p["status"] == "finished"]
    part = p[(p["status"] != "finished") & (p["n_completed"] >= 1)]
    keep = pd.concat([done, part])
    return sorted(set(keep["participant"])), set(keep["run_id"]), set(part["participant"]) - set(done["participant"])


def starred(labels, stopped):
    """`labels` with a * after each stopped participant's."""
    return {w: lab + ("*" if w in stopped else "") for w, lab in labels.items()}


def pick_rows(h, code, runs):
    """One row per pick (see `pick_values`) of the sessions of `runs`: columns who, session_index, name, set, t (the scheduled time of the set), order (1 = the best rank), pick, bestk, value (the pick's own value in points per fruit), grid_mean, bestk_value (the mean of its grid and of the grid's best k)."""
    import learning_measures as lm
    import replay
    import rundata
    from world import read_unity_world
    picks = h.picks()
    who = h.participants.set_index("run_id")["participant"]
    rows = []
    s = h.sessions[(h.sessions["practice"] == 0) & (h.sessions["completed"] == 1) & (h.sessions["experiment"] == code) & h.sessions["run_id"].isin(runs)]
    for r in s.itertuples():
        folder = ROOT / "ForagingData" / r.run_id / f"{r.session_index:02d}"
        data = rundata.read_session(folder)
        row = data["session"]
        header, _ = read_unity_world(replay.find_world_file(row["world_file"], row["world_sha256"], replay.DATA_DIR / "_worlds"))
        lay = lm.layout_of_header(header, row["config"], data["traj"][0][1:3] if len(data["traj"]) else (0.0, 0.0), r.duration_s)
        p = picks[(picks["run_id"] == r.run_id) & (picks["session_index"] == r.session_index)]
        for (_, set_index), g in p.groupby(["seq", "set_index"]):
            ranked = g[g["rank"].notna()].sort_values("rank")
            cfg = row["config"] if isinstance(row["config"], dict) else {}
            k = int(cfg.get("selectionPicks") or 10)
            times = [float(x) for x in (cfg.get("selectionTimes") or [])] or list(SELECTION_TIMES)
            gains, bestk = pick_values(g["value"], ranked["value"], lay.mean_value, k)
            t = times[min(int(set_index), len(times) - 1)]
            grid = g["value"].to_numpy(float)
            rows += [{"who": who[r.run_id], "session_index": int(r.session_index), "slot": lm.slot_of(r.name), "name": r.name, "set": int(set_index), "t": t, "order": j + 1, "pick": v, "bestk": bestk, "k": k,
                      "value": float(x), "grid_mean": float(grid.mean()), "bestk_value": float(np.sort(grid)[-k:].mean())} for j, (v, x) in enumerate(zip(gains, ranked["value"]))]
    return pd.DataFrame(rows, columns=["who", "session_index", "slot", "name", "set", "t", "order", "pick", "bestk", "k", "value", "grid_mean", "bestk_value"])


def load_tables(code, since, agents_path):
    """(foraging bins, picks, MVT gains by session, Prolific ids in sorted order, provenance dict) of the finished runs of `code` started at or after `since`."""
    import human_data
    import learning_measures as lm
    h = human_data.load(exclude=("petertest",))
    p = h.participants
    p = p[(p["experiment"] == code) & (p["status"] == "finished") & (p["started_at"] >= since)]
    ids, runs = sorted(p["participant"]), set(p["run_id"])
    if not ids:
        sys.exit(f"no finished {code} run started at or after {since}")
    table = lm.human_rows(exclude=("petertest",), only=set(ids), log=lambda *_: None)
    fb, pk, ref = foraging_bins(table, code, ids), pick_rows(h, code, runs), mvt_gain(agents_path)
    inputs = {str(path.relative_to(ROOT) if path.is_relative_to(ROOT) else path): sha256(path) for path in (ROOT / "ForagingData" / human_data.DB_NAME, Path(agents_path)) if path.exists()}
    git = lambda *a: subprocess.run(["git", "-C", str(ROOT), *a], capture_output=True, text=True).stdout.strip()
    prov = {"code": code, "since": since, "commit": git("rev-parse", "--short", "HEAD"), "dirty": bool(git("status", "--porcelain", "--untracked-files=no")), "inputs_sha256": inputs,
            "constants": {"BIN": BIN, "DURATION": DURATION, "SELECTION_TIMES": list(SELECTION_TIMES), "BOOTSTRAP": BOOTSTRAP, "errorbar": list(plots.ERRORBAR)}, "participants": len(ids)}
    return fb, pk, ref, ids, prov


# --- drawing ----------------------------------------------------------------------------------------------------------------------------------------------------
def draw_figure(fb, pk, ref, ids, labels, code, mode="paper"):
    """The figure from the two tidy tables, the MVT gains and the participants' ids (sorted: the order fixes colours and markers); returns the figure."""
    cfg = plots._style(mode)
    if SVG_TEXT_AS_TEXT:
        plt.rcParams["svg.fonttype"] = "none"
    colour, marker = dict(zip(ids, plots.SERIES)), dict(zip(ids, MARKERS))
    n_slots = int(max(fb["slot"].max(), pk["slot"].max())) + 1
    fig, axes = plt.subplots(2, n_slots, figsize=(cfg["width"], 2 * cfg["panel_height"] * 0.85 + 0.9), sharex="row", sharey="row", squeeze=False, layout="constrained")
    ms, lw_thin, lw_mean = 3.2 * scale(), 0.9 * scale(), 2.2 * scale()
    for c in range(n_slots):
        a, b = axes[0, c], axes[1, c]
        f, k = fb[fb["slot"] == c], pk[pk["slot"] == c]
        for t in SELECTION_TIMES[:-1]:
            a.axvline(t, color="#dddddd", lw=0.8 * scale(), ls=":", zorder=0)
        a.axhline(0, color=REF_INK, lw=scale(), ls=plots.STYLES[1], zorder=1)
        g_ref = reference_for(ref, c)
        if g_ref is not None:
            a.axhline(g_ref, color=REF_INK, lw=scale(), ls=plots.STYLES[2], zorder=1)
        for pid, g in f.groupby("who"):
            a.plot(g["t"], g["gain"], color=colour[pid], lw=lw_thin, alpha=LINE_ALPHA, marker=marker[pid], ms=ms, markeredgewidth=0, zorder=2)
        plots.sns.lineplot(data=f, x="t", y="gain", errorbar=plots.ERRORBAR, n_boot=BOOTSTRAP, seed=0, color=MEAN_INK, lw=lw_mean, ax=a, zorder=4, err_kws={"alpha": BAND_ALPHA})
        b.axhline(0, color=REF_INK, lw=scale(), ls=plots.STYLES[1], zorder=1)
        best = k.groupby("t")["bestk"].mean()
        b.plot(best.index, best.values, color=REF_INK, lw=scale(), ls=plots.STYLES[2], zorder=1)
        for pid, g in k.groupby("who"):
            jitter = (g["order"].to_numpy() - (len(g["order"].unique()) + 1) / 2.0) * DOT_JITTER * 5.0 / max(len(g["order"].unique()), 5)
            b.scatter(g["t"] + jitter, g["pick"], s=6 * scale() ** 2, color=colour[pid], alpha=DOT_ALPHA, linewidths=0, zorder=2)
            m = g.groupby("t")["pick"].mean()
            b.plot(m.index, m.values, color=colour[pid], lw=lw_thin, alpha=LINE_ALPHA, marker=marker[pid], ms=ms, markeredgewidth=0, zorder=3)
        sm = k.groupby(["who", "t"], as_index=False)["pick"].mean()
        plots.sns.lineplot(data=sm, x="t", y="pick", errorbar=plots.ERRORBAR, n_boot=BOOTSTRAP, seed=0, color=MEAN_INK, lw=lw_mean, marker="o", ms=1.3 * ms, ax=b, zorder=4, err_kws={"alpha": BAND_ALPHA})
        a.set_title(f"{code} complexity {c + 1}", color=TITLE_COLOR)
        for ax in (a, b):
            plots.sns.despine(ax=ax, top=True, right=True)
            ax.set_xlabel("")
            ax.set_ylabel("")
        b.set_xlabel(X_LABEL)
    for r, (frame, col, extra) in enumerate(((fb, "gain", [0.0] + list(ref.values())), (pk, "pick", [0.0] + list(pk["bestk"])))):
        ticks = nice_ticks(min(frame[col].min(), *extra), max(frame[col].max(), *extra), n=9)
        axes[r, 0].set_yticks(ticks)
        axes[r, 0].set_ylim(ticks[0], ticks[-1])
        axes[r, 0].set_ylabel(ROW_LABELS[r])
    axes[1, 0].set_xticks([0, *SELECTION_TIMES])
    axes[0, 0].set_xlim(0, DURATION + 5)
    handles = [Line2D([0], [0], color=colour[p], lw=lw_thin, marker=marker[p], markersize=ms, markeredgewidth=0) for p in ids]
    handles += [Line2D([0], [0], color=MEAN_INK, lw=lw_mean), Line2D([0], [0], color=REF_INK, lw=scale(), ls=plots.STYLES[1]), Line2D([0], [0], color=REF_INK, lw=scale(), ls=plots.STYLES[2])]
    fig.legend(handles, [labels[p] for p in ids] + list(LEGEND_TEXT), loc="outside lower center", ncols=4, frameon=False, fontsize=plots._small())
    return fig


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--mode", required=True, choices=sorted(plots.MODES), help="paper (6.5 in wide, 9 pt text) or presentation (10.6 in, 15 pt); required, as in evidence_integration")
    ap.add_argument("--code", default="PCX", help="the experiment")
    ap.add_argument("--since", default="2026-12-07T21:30", help="the finished runs started at or after this UTC time (the batch of participants)")
    ap.add_argument("--out", default=None, help="path without extension (default figures/learning/within_session_<code>); writes .svg, .pdf, _foraging.csv, _picks.csv and _provenance.json (and .png with --png)")
    ap.add_argument("--labels", choices=["anon", "id"], default="anon", help="P1, P2, ... (default) or the shortened Prolific id")
    ap.add_argument("--png", action="store_true", help="also write a PNG preview")
    ap.add_argument("--agents", default=None, help="the agents' tidy table (default results/learning/agents_<code>.csv)")
    args = ap.parse_args(argv)
    agents = Path(args.agents) if args.agents else LEARNING / f"agents_{args.code}.csv"
    fb, pk, ref, ids, prov = load_tables(args.code, args.since, agents)
    labels = labels_for(ids, args.labels)
    fig = draw_figure(fb, pk, ref, ids, labels, args.code, args.mode)
    out = Path(args.out) if args.out else FIGURES / f"within_session_{args.code}"
    out.parent.mkdir(parents=True, exist_ok=True)
    for ext in ("svg", "pdf") + (("png",) if args.png else ()):
        fig.savefig(out.with_suffix("." + ext), bbox_inches="tight")
    fb.assign(label=fb["who"].map(labels)).to_csv(f"{out}_foraging.csv", index=False)
    pk.assign(label=pk["who"].map(labels)).to_csv(f"{out}_picks.csv", index=False)
    prov.update({"mode": args.mode, "labels": labels, "command": "learning_figure.py " + " ".join(argv if argv is not None else sys.argv[1:])})
    Path(f"{out}_provenance.json").write_text(json.dumps(prov, indent=2) + "\n")
    print(f"wrote {out}.svg, .pdf{', .png' if args.png else ''}, _foraging.csv, _picks.csv, _provenance.json; {len(ids)} participants, {len(pk)} picks")
    print("labels:", ", ".join(f"{lab} = {w}" for w, lab in labels.items()))


if __name__ == "__main__":
    main()
