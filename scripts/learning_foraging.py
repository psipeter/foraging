"""Foraging within a session: the value of the bushes taken against time, with straight-line fits (PI, 2026-12-08).

    ./venv/bin/python scripts/learning_foraging.py --mode paper [--value true|realized] [--code PCX] [--since 2026-12-07T21:30] [--out figures/learning/foraging_learning_PCX] [--labels anon|id] [--png]

Row A: a dot per bush harvested (a bush counts at its first fruit), at the foraging second it was taken. Row B: the same for the first bush harvested on each patch (tile) visit only, where the choice of the bush was
made on arrival (later bushes of a visit are the ones left over). Row C: a dot per patch visit at its first harvest, y the true value of the best bush of the whole patch (`patch_top`, taken or not; its own y scale, the best bushes being all high): do participants go to better patches as the session goes (true values also under `--value realized`; the nearest and MVT foragers' means of the same quantity are the references). A column per session. `--value true` (default): y is the bush's true mean reward per fruit, in points (the world's own `value`, before noise).
`--value realized`: y is the mean of the rewards the fruits actually paid when the participant took them (the pre-drawn per-fruit rewards, `fruits` table), in points per fruit. Dashed and dash-dotted lines are the
nearest-bush forager's and the MVT forager's mean true value on the session's own world (`results/learning/agents_<code>_values.csv`, made by `learning_measures.py agents PCX --agents nearest mvt --worlds 1 --reps 1 --out
results/learning/agents_PCX_values.csv`; the first-visit rows in row B): the expected value, so under `realized` they are the expectation, not a realised mean. Fits (`learning_fit.py`): seaborn `regplot` of each participant's dots (line and 95% band), each participant's slope (per 100 s) and p in the panel; no group line.

Style, anonymity (P1, P2, ... in sorted-id order), vector output and provenance are `learning_figure.py`'s. Writes `<out>.svg`, `.pdf` (and `.png` with --png), the tidy table it draws (`<out>_harvests.csv`, `<out>_patches.csv`), every participant's fit in every panel (`<out>_fits.csv`: slope per 100 s, r², p) and
`<out>_provenance.json`. Exploratory: nothing is recorded in the results database.
"""

import argparse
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

import learning_figure as lf  # noqa: E402
import learning_fit as fit  # noqa: E402
import plots  # noqa: E402
from strategy_plot import MARKERS, SVG_TEXT_AS_TEXT, TITLE_COLOR, labels_for, nice_ticks, scale  # noqa: E402

LEARNING, FIGURES, ROOT = lf.LEARNING, lf.FIGURES, lf.ROOT
SELECTION_TIMES, DURATION, REF_INK, MEAN_INK = lf.SELECTION_TIMES, lf.DURATION, lf.REF_INK, lf.MEAN_INK
DOT_ALPHA = 0.5
DOT_AREA = 9.0                                    # marker area (points squared, before `scale()`)
ROW_LABELS = {"true": ("Value of harvested bush\n(true points per fruit)", "Value of first harvested bush\nper patch (true points per fruit)", "Value of best bush per patch\n(true points per fruit)"),
              "realized": ("Value of harvested bush\n(realized points per fruit)", "Value of first harvested bush\nper patch (realized points per fruit)", "Value of best bush per patch\n(true points per fruit)")}
LEGEND_TEXT = ("Nearest-bush forager", "MVT forager")


# --- the computations (pure: tested on synthetic tables) -------------------------------------------------------------------------------------------------------
def harvest_values(table, code, ids, measure="value"):
    """One row per bush harvested by a participant of `ids` in `code`: run, who, session_index (the play position), slot (the complexity, 0-based), t, first (1 = the first bush of a patch visit), value (true points per fruit; of the bush, or with `measure` "patch_top" of its patch's best bush); from the tidy table of `human_rows`."""
    t = table[(table["code"] == code) & table["who"].isin(ids) & (table["unit"] == "harvest") & (table["measure"] == measure)].dropna(subset=["value"])
    out = t[["run", "who", "session_index", "slot", "t", "first_in_visit", "value"]].rename(columns={"first_in_visit": "first"})
    return out.sort_values(["who", "slot", "session_index", "t"]).reset_index(drop=True)


def realized_values(harvests, fruits):
    """`harvests` with `value` replaced by the mean reward of the fruits taken from the bush (the `fruits` table: run_id, session_index, t, tree_id, reward; a harvest's `t` is its first fruit's time). Harvests with no fruit row are dropped."""
    f = fruits.sort_values("t")
    first = f.drop_duplicates(["run_id", "session_index", "tree_id"]).rename(columns={"t": "t0"})[["run_id", "session_index", "tree_id", "t0"]]
    paid = f.groupby(["run_id", "session_index", "tree_id"], as_index=False)["reward"].mean()
    first = first.merge(paid, on=["run_id", "session_index", "tree_id"])
    first["key"] = first["t0"].round(6)
    h = harvests.assign(key=harvests["t"].round(6))
    m = h.merge(first[["run_id", "session_index", "key", "reward"]], left_on=["run", "session_index", "key"], right_on=["run_id", "session_index", "key"], how="inner")
    return m.drop(columns=["value", "key", "run_id"]).rename(columns={"reward": "value"})


def agent_means(path, who, first_only=False, measure="value"):
    """{session index: the mean of `measure` (the true value of the bushes `who`, nearest or mvt, harvested on the session's own world; or "patch_top") over its harvests (the first of each patch visit with `first_only`); empty when the file is missing."""
    path = Path(path)
    if not path.exists():
        return {}
    a = pd.read_csv(path)
    a = a[(a["who"] == who) & (a["same_world"] == 1) & (a["unit"] == "harvest") & (a["measure"] == measure)]
    if first_only:
        a = a[a["first_in_visit"] == 1]
    return a.groupby(a["slot"] if "slot" in a.columns else a["session_index"])["value"].mean().to_dict()          # by complexity slot (an agents table from before the slots: by session index)


# --- reading the data ---------------------------------------------------------------------------------------------------------------------------------------------
def load_tables(code, since, agents_path, value):
    """(harvests, the patches' top bush per visit, the agents' means {'all': {...}, 'first': {...}, 'top': {...}} each {'nearest': {session: v}, 'mvt': ...}, ids, provenance) of the finished runs of `code` started at or after `since`."""
    import human_data
    import learning_measures as lm
    h = human_data.load(exclude=("petertest",))
    p = h.participants
    p = p[(p["experiment"] == code) & (p["status"] == "finished") & (p["started_at"] >= since)]
    ids = sorted(p["participant"])
    if not ids:
        sys.exit(f"no finished {code} run started at or after {since}")
    table = lm.human_rows(exclude=("petertest",), only=set(ids), log=lambda *_: None)
    hv, tops = harvest_values(table, code, ids), harvest_values(table, code, ids, "patch_top")
    tops = tops[tops["first"] == 1].reset_index(drop=True)
    n = len(hv)
    if value == "realized":
        hv = realized_values(hv, h.fruits)
        if len(hv) < n:
            print(f"{n - len(hv)} of {n} harvests have no fruit row and are left out")
    refs = {k: {a: agent_means(agents_path, a, first_only=(k != "all"), measure=("patch_top" if k == "top" else "value")) for a in ("nearest", "mvt")} for k in ("all", "first", "top")}
    inputs = {str(path.relative_to(ROOT) if path.is_relative_to(ROOT) else path): lf.sha256(path) for path in (ROOT / "ForagingData" / human_data.DB_NAME, Path(agents_path)) if path.exists()}
    git = lambda *a: subprocess.run(["git", "-C", str(ROOT), *a], capture_output=True, text=True).stdout.strip()
    prov = {"code": code, "since": since, "value": value, "commit": git("rev-parse", "--short", "HEAD"), "dirty": bool(git("status", "--porcelain", "--untracked-files=no")), "inputs_sha256": inputs,
            "constants": {"DURATION": DURATION, "BOOTSTRAP": 1000}, "participants": len(ids)}
    return hv, tops, refs, ids, prov


# --- drawing ------------------------------------------------------------------------------------------------------------------------------------------------------
def draw_figure(hv, tops, refs, ids, labels, code, mode="paper", value="true"):
    """Three rows (all harvests; first bush of each patch visit; the best bush of each patch visited) by a column per complexity; returns (the figure, the table of every participant's fit in every panel)."""
    cfg = plots._style(mode)
    if SVG_TEXT_AS_TEXT:
        plt.rcParams["svg.fonttype"] = "none"
    colour, marker = dict(zip(ids, plots.SERIES)), dict(zip(ids, MARKERS))
    n_slots = int(hv["slot"].max()) + 1
    fig, axes = plt.subplots(3, n_slots, figsize=(cfg["width"], 3 * cfg["panel_height"] * 0.85 + 0.9), sharex=True, sharey="row", squeeze=False, layout="constrained")
    ms, lw_fit = 3.2 * scale(), 1.2 * scale()
    fits = []
    frames = (hv, hv[hv["first"] == 1], tops)
    for r, (frame, key) in enumerate(zip(frames, ("all", "first", "top"))):
        for c in range(n_slots):
            ax = axes[r, c]
            for t in SELECTION_TIMES[:-1]:
                ax.axvline(t, color="#dddddd", lw=0.8 * scale(), ls=":", zorder=0)
            for name, style in (("nearest", plots.STYLES[1]), ("mvt", plots.STYLES[2])):
                if c in refs[key][name]:
                    ax.axhline(refs[key][name][c], color=REF_INK, lw=scale(), ls=style, zorder=1)
            f = frame[frame["slot"] == c]
            plots.sns.scatterplot(data=f, x="t", y="value", hue="who", style="who", palette=colour, markers=marker, s=DOT_AREA * scale() ** 2, alpha=DOT_ALPHA, linewidth=0, legend=False, ax=ax, zorder=3)
            fits.append(fit.draw_fits(ax, f, ids, colour, labels, lw_fit, plots._small() * 0.85, row=key, session=c + 1))
            if r == 0:
                ax.set_title(f"{code} complexity {c + 1}", color=TITLE_COLOR)
            plots.sns.despine(ax=ax, top=True, right=True)
            ax.set_xlabel("Time in session (s)" if r == 2 else "")
            ax.set_ylabel("")
    ticks = [t for t in nice_ticks(0.0, max(hv["value"].max(), tops["value"].max()), n=9) if t >= 0]
    low = min(tops["value"].min(), *[v for d in refs["top"].values() for v in d.values()])
    top_ticks = nice_ticks(low, max(tops["value"].max(), *[v for d in refs["top"].values() for v in d.values()]), n=7)      # row C spans only the best bushes: its own scale
    for r in range(3):
        t = top_ticks if r == 2 else ticks
        axes[r, 0].set_yticks(t)
        axes[r, 0].set_ylim(t[0] - (0 if r == 2 else 0.1), t[-1])
        axes[r, 0].set_ylabel(ROW_LABELS[value][r])
    axes[0, 0].set_xlim(0, DURATION + 5)
    handles = [Line2D([0], [0], color=colour[p], lw=0, marker=marker[p], markersize=ms, markeredgewidth=0) for p in ids]
    handles += [Line2D([0], [0], color=REF_INK, lw=scale(), ls=plots.STYLES[1]), Line2D([0], [0], color=REF_INK, lw=scale(), ls=plots.STYLES[2])]
    fig.legend(handles, [labels[p] for p in ids] + list(LEGEND_TEXT), loc="outside lower center", ncols=4, frameon=False, fontsize=plots._small())
    return fig, pd.concat(fits, ignore_index=True)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--mode", required=True, choices=sorted(plots.MODES), help="paper (6.5 in wide, 9 pt text) or presentation (10.6 in, 15 pt); required, as in evidence_integration")
    ap.add_argument("--value", choices=["true", "realized"], default="true", help="true bush values (default) or the rewards the fruits actually paid")
    ap.add_argument("--code", default="PCX", help="the experiment")
    ap.add_argument("--since", default="2026-12-07T21:30", help="the finished runs started at or after this UTC time (the batch of participants)")
    ap.add_argument("--out", default=None, help="path without extension (default figures/learning/foraging_learning_<code>[_realized])")
    ap.add_argument("--labels", choices=["anon", "id"], default="anon", help="P1, P2, ... (default) or the shortened Prolific id")
    ap.add_argument("--png", action="store_true", help="also write a PNG preview")
    ap.add_argument("--agents", default=None, help="the nearest and MVT agents' table (default results/learning/agents_<code>_values.csv)")
    args = ap.parse_args(argv)
    agents = Path(args.agents) if args.agents else LEARNING / f"agents_{args.code}_values.csv"
    hv, tops, refs, ids, prov = load_tables(args.code, args.since, agents, args.value)
    labels = labels_for(ids, args.labels)
    fig, fits = draw_figure(hv, tops, refs, ids, labels, args.code, args.mode, args.value)
    out = Path(args.out) if args.out else FIGURES / f"foraging_learning_{args.code}{'_realized' if args.value == 'realized' else ''}"
    out.parent.mkdir(parents=True, exist_ok=True)
    for ext in ("svg", "pdf") + (("png",) if args.png else ()):
        fig.savefig(out.with_suffix("." + ext), bbox_inches="tight")
    hv.assign(label=hv["who"].map(labels)).to_csv(f"{out}_harvests.csv", index=False)
    tops.assign(label=tops["who"].map(labels)).to_csv(f"{out}_patches.csv", index=False)
    fits.to_csv(f"{out}_fits.csv", index=False)
    prov.update({"mode": args.mode, "labels": labels, "references": {k: {a: {str(i): v for i, v in d.items()} for a, d in r.items()} for k, r in refs.items()}, "command": "learning_foraging.py " + " ".join(argv if argv is not None else sys.argv[1:])})
    Path(f"{out}_provenance.json").write_text(json.dumps(prov, indent=2) + "\n")
    print(f"wrote {out}.svg, .pdf{', .png' if args.png else ''}, _harvests.csv, _patches.csv, _fits.csv, _provenance.json; {len(ids)} participants, {len(hv)} harvests")
    print("labels:", ", ".join(f"{lab} = {w}" for w, lab in labels.items()))


if __name__ == "__main__":
    main()
