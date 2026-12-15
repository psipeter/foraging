"""Foraging within a session: the value of the bushes taken against time, with straight-line fits (PI, 2026-12-08).

    ./venv/bin/python scripts/learning_foraging.py --mode paper [--value true|realized] [--rows all patch] [--patch-stat mean|median] [--code PCX] [--since 2026-12-07T21:30] [--out figures/learning/foraging_learning_PCX] [--labels anon|id] [--png]

Rows (`--rows`, in this order; default `all patch`, since 2026-12-09 the first-bush and best-bush rows are hidden, not removed): `patch` (2026-12-09): a dot per patch visit of at least `MIN_VISIT` (3) bushes (a visit the session's end cut short would sit far right and tilt the fits), y the mean (or `--patch-stat median`) true value of the bushes harvested during the visit, at the time of the visit's first harvest: does the value of what is taken from a patch follow the overall trend of row A. Its reference lines are the nearest and MVT foragers' means of the same quantity over their visits.
`all` is row A, `first` row B and `top` row C below.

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
DOT_AREA = 4.0                                    # marker area (points squared, before `scale()`)
ROW_LABELS = {"true": {"all": "Value of harvested bush\n(true points per fruit)", "first": "Value of first harvested bush\nper patch (true points per fruit)", "top": "Value of best bush per patch\n(true points per fruit)", "patch": "{stat} value of bushes harvested\nper patch visit (true points per fruit)"},
              "realized": {"all": "Value of harvested bush\n(realized points per fruit)", "first": "Value of first harvested bush\nper patch (realized points per fruit)", "top": "Value of best bush per patch\n(true points per fruit)", "patch": "{stat} value of bushes harvested\nper patch visit (realized points per fruit)"}}
DEFAULT_ROWS = ("all", "patch")
MIN_VISIT = 3                                      # the `patch` row counts a visit only when it harvested at least this many bushes (2026-12-09: a visit cut by the session's end, one bush, sat far right and tilted the lines, the nearest-bush forager's above all)
ROW_KEYS = ("all", "first", "top", "patch")
LEGEND_TEXT = ("Nearest-bush forager (fit)", "MVT forager (fit)")
STOPPED_TEXT = "* stopped early"
PANEL_TEXT = "In panels: slope per 100 s, p"


# --- the computations (pure: tested on synthetic tables) -------------------------------------------------------------------------------------------------------
def harvest_values(table, code, ids, measure="value"):
    """One row per bush harvested by a participant of `ids` in `code`: run, who, session_index (the play position), slot (the complexity, 0-based), t, first (1 = the first bush of a patch visit), value (true points per fruit; of the bush, or with `measure` "patch_top" of its patch's best bush); from the tidy table of `human_rows`."""
    t = table[(table["code"] == code) & table["who"].isin(ids) & (table["unit"] == "harvest") & (table["measure"] == measure)].dropna(subset=["value"])
    out = t[["run", "who", "session_index", "slot", "t", "first_in_visit", "value"] + (["visit"] if "visit" in t.columns else [])].rename(columns={"first_in_visit": "first"})
    return out.sort_values(["who", "slot", "session_index", "t"]).reset_index(drop=True)


def patch_values(harvests, stat="mean", min_bushes=MIN_VISIT):
    """One row per patch visit of at least `min_bushes` bushes: who, run, session_index, slot, visit, t (its first harvest), n (bushes harvested in it), value (their mean, or the median with `stat`); from `harvests` with a `visit` column (the visit index within a session)."""
    keys = ["who", "run", "session_index", "slot", "visit"]
    g = harvests.groupby(keys, as_index=False).agg(t=("t", "min"), n=("value", "size"), value=("value", stat))
    g = g[g["n"] >= min_bushes]
    return g.sort_values(["who", "slot", "session_index", "t"]).reset_index(drop=True)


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


def agent_points(path, who, key="all", stat="mean", min_bushes=MIN_VISIT):
    """The points of `who` (nearest or mvt) on the session's own world (`same_world` = 1) that a row draws: columns slot (by the complexity; an agents table from before the slots: session index), t, value. `key`: all (every harvest), first (the first bush of a patch visit), top (the best bush of the patch of those), patch (one per patch visit: its first time and the `stat` of its harvests); empty when the file is missing."""
    path = Path(path)
    cols = ["slot", "t", "value"]
    if not path.exists():
        return pd.DataFrame(columns=cols)
    a = pd.read_csv(path)
    a = a[(a["who"] == who) & (a["same_world"] == 1) & (a["unit"] == "harvest") & (a["measure"] == ("patch_top" if key == "top" else "value"))]
    if "slot" not in a.columns:
        a = a.assign(slot=a["session_index"])
    if key in ("first", "top"):
        a = a[a["first_in_visit"] == 1]
    if key == "patch":
        if a.empty or "visit" not in a.columns:
            return pd.DataFrame(columns=cols)
        a = a.groupby(["run", "slot", "visit"], as_index=False).agg(t=("t", "min"), n=("value", "size"), value=("value", stat))
        a = a[a["n"] >= min_bushes]
    return a[cols].reset_index(drop=True)


def agent_lines(points):
    """{slot: (intercept, slope per second)} of the least-squares line through an agent's points of a complexity (none for fewer than three points or one time): the line the agent's dots would have in the panel."""
    out = {}
    for c, g in points.groupby("slot"):
        if len(g) >= fit.MIN_POINTS and g["t"].nunique() >= 2:
            slope, intercept = np.polyfit(g["t"].to_numpy(float), g["value"].to_numpy(float), 1)
            out[int(c)] = (float(intercept), float(slope))
    return out


# --- reading the data ---------------------------------------------------------------------------------------------------------------------------------------------
def load_tables(code, since, agents_path, value, patch_stat="mean"):
    """(harvests, the patches' top bush per visit, the agents' means {'all': {...}, 'first': {...}, 'top': {...}} each {'nearest': {session: v}, 'mvt': ...}, ids, provenance) of the finished runs of `code` started at or after `since`."""
    import human_data
    import learning_measures as lm
    h = human_data.load(exclude=("petertest",))
    ids, _, stopped = lf.batch(h.participants, code, since)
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
    refs = {k: {a: agent_lines(agent_points(agents_path, a, k, patch_stat)) for a in ("nearest", "mvt")} for k in ROW_KEYS}
    inputs = {str(path.relative_to(ROOT) if path.is_relative_to(ROOT) else path): lf.sha256(path) for path in (ROOT / "ForagingData" / human_data.DB_NAME, Path(agents_path)) if path.exists()}
    git = lambda *a: subprocess.run(["git", "-C", str(ROOT), *a], capture_output=True, text=True).stdout.strip()
    prov = {"code": code, "since": since, "value": value, "commit": git("rev-parse", "--short", "HEAD"), "dirty": bool(git("status", "--porcelain", "--untracked-files=no")), "inputs_sha256": inputs,
            "patch_stat": patch_stat, "stopped": sorted(stopped), "constants": {"DURATION": DURATION, "BOOTSTRAP": 1000}, "participants": len(ids)}
    return hv, tops, refs, ids, prov


# --- drawing ------------------------------------------------------------------------------------------------------------------------------------------------------
def draw_figure(hv, tops, refs, ids, labels, code, mode="paper", value="true", rows=DEFAULT_ROWS, patch_stat="mean", stopped=()):
    """A row per key of `rows` (`all`: every harvest; `patch`: the mean or median of a patch visit's harvests; `first`: the first bush of each patch visit; `top`: the best bush of each patch visited) by a column per complexity; returns (the figure, the table of every participant's fit in every panel)."""
    cfg = plots._style(mode)
    if SVG_TEXT_AS_TEXT:
        plt.rcParams["svg.fonttype"] = "none"
    colour, marker = dict(zip(ids, plots.SERIES)), dict(zip(ids, MARKERS))
    n_slots = int(hv["slot"].max()) + 1
    n_rows = len(rows)
    fig, axes = plt.subplots(n_rows, n_slots, figsize=(cfg["width"], n_rows * cfg["panel_height"] * 0.85 + 0.9), sharex=True, sharey="row", squeeze=False, layout="constrained")
    ms, lw_fit = 2.4 * scale(), 1.2 * scale()
    fits = []
    frames = {"all": hv, "first": hv[hv["first"] == 1], "top": tops, "patch": patch_values(hv, patch_stat) if "patch" in rows else None}
    for r, key in enumerate(rows):
        frame = frames[key]
        for c in range(n_slots):
            ax = axes[r, c]
            for name, style in (("nearest", plots.STYLES[1]), ("mvt", plots.STYLES[2])):
                if c in refs.get(key, {}).get(name, {}):
                    a0, b0 = refs[key][name][c]
                    ax.plot([0, DURATION], [a0, a0 + b0 * DURATION], color=REF_INK, lw=1.3 * scale(), ls=style, zorder=4)      # the straight line the agent's own dots would have (no dots drawn)
            f = frame[frame["slot"] == c]
            plots.sns.scatterplot(data=f, x="t", y="value", hue="who", style="who", palette=colour, markers=marker, s=DOT_AREA * scale() ** 2, alpha=DOT_ALPHA, linewidth=0, legend=False, ax=ax, zorder=3)
            fits.append(fit.draw_fits(ax, f, ids, colour, labels, lw_fit, plots._small() * 0.6, row=key, session=c + 1))
            if r == 0:
                ax.set_title(f"{code} complexity {c + 1}", color=TITLE_COLOR)
            plots.sns.despine(ax=ax, top=True, right=True)
            ax.set_xlabel("Time in session (s)" if r == n_rows - 1 else "")
            ax.set_ylabel("")
    spans = [frames[k]["value"].max() for k in rows if k != "top"]
    ticks = [t for t in nice_ticks(0.0, max(spans) if spans else 1.0, n=9) if t >= 0]
    for r, key in enumerate(rows):
        if key == "top":
            tv = [a0 + b0 * x for d in refs["top"].values() for a0, b0 in d.values() for x in (0, DURATION)]
            t = nice_ticks(min(tops["value"].min(), *tv), max(tops["value"].max(), *tv), n=7)      # the best bushes only: their own scale
        else:
            t = ticks
        axes[r, 0].set_yticks(t)
        axes[r, 0].set_ylim(t[0] - (0 if key == "top" else 0.1), t[-1])
        axes[r, 0].set_ylabel(ROW_LABELS[value][key].format(stat=patch_stat.capitalize()))
    axes[0, 0].set_xlim(0, DURATION + 5)
    handles = [Line2D([0], [0], color=colour[p], lw=0, marker=marker[p], markersize=ms, markeredgewidth=0) for p in ids]
    handles += [Line2D([0], [0], color=REF_INK, lw=scale(), ls=plots.STYLES[1]), Line2D([0], [0], color=REF_INK, lw=scale(), ls=plots.STYLES[2])]
    texts = [labels[p] for p in ids] + list(LEGEND_TEXT)
    if stopped:
        handles.append(Line2D([0], [0], lw=0))
        texts.append(STOPPED_TEXT)
    handles.append(Line2D([0], [0], lw=0))
    texts.append(PANEL_TEXT)
    fig.legend(handles, texts, loc="outside lower center", ncols=5, frameon=False, fontsize=plots._small() * 0.8, handlelength=1.4, columnspacing=1.0, labelspacing=0.3)         # below the panels: it never covers data
    return fig, pd.concat(fits, ignore_index=True)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--mode", required=True, choices=sorted(plots.MODES), help="paper (6.5 in wide, 9 pt text) or presentation (10.6 in, 15 pt); required, as in evidence_integration")
    ap.add_argument("--value", choices=["true", "realized"], default="true", help="true bush values (default) or the rewards the fruits actually paid")
    ap.add_argument("--rows", nargs="+", choices=ROW_KEYS, default=list(DEFAULT_ROWS), help="the rows to draw, top to bottom (default all patch)")
    ap.add_argument("--patch-stat", choices=["mean", "median"], default="mean", help="the statistic of a patch visit's harvests in the `patch` row")
    ap.add_argument("--code", default="PCX", help="the experiment")
    ap.add_argument("--since", default="2026-12-07T21:30", help="the finished runs started at or after this UTC time (the batch of participants)")
    ap.add_argument("--out", default=None, help="path without extension (default figures/learning/foraging_learning_<code>[_realized])")
    ap.add_argument("--labels", choices=["anon", "id"], default="anon", help="P1, P2, ... (default) or the shortened Prolific id")
    ap.add_argument("--png", action="store_true", help="also write a PNG preview")
    ap.add_argument("--agents", default=None, help="the nearest and MVT agents' table (default results/learning/agents_<code>_values.csv)")
    args = ap.parse_args(argv)
    agents = Path(args.agents) if args.agents else LEARNING / f"agents_{args.code}_values.csv"
    hv, tops, refs, ids, prov = load_tables(args.code, args.since, agents, args.value, args.patch_stat)
    labels = lf.starred(labels_for(ids, args.labels), prov["stopped"])
    fig, fits = draw_figure(hv, tops, refs, ids, labels, args.code, args.mode, args.value, tuple(args.rows), args.patch_stat, prov["stopped"])
    out = Path(args.out) if args.out else FIGURES / f"foraging_learning_{args.code}{'_realized' if args.value == 'realized' else ''}"
    out.parent.mkdir(parents=True, exist_ok=True)
    for ext in ("svg", "pdf") + (("png",) if args.png else ()):
        fig.savefig(out.with_suffix("." + ext), bbox_inches="tight")
    hv.assign(label=hv["who"].map(labels)).to_csv(f"{out}_harvests.csv", index=False)
    tops.assign(label=tops["who"].map(labels)).to_csv(f"{out}_patches.csv", index=False)
    if "patch" in args.rows:
        patch_values(hv, args.patch_stat).assign(label=lambda d: d["who"].map(labels)).to_csv(f"{out}_patch_values.csv", index=False)
    fits.to_csv(f"{out}_fits.csv", index=False)
    prov.update({"mode": args.mode, "rows": list(args.rows), "labels": labels, "references": {k: {a: {str(i): v for i, v in d.items()} for a, d in r.items()} for k, r in refs.items()}, "command": "learning_foraging.py " + " ".join(argv if argv is not None else sys.argv[1:])})
    Path(f"{out}_provenance.json").write_text(json.dumps(prov, indent=2) + "\n")
    print(f"wrote {out}.svg, .pdf{', .png' if args.png else ''}, _harvests.csv, _patches.csv, _fits.csv, _provenance.json; {len(ids)} participants, {len(hv)} harvests")
    print("labels:", ", ".join(f"{lab} = {w}" for w, lab in labels.items()))


if __name__ == "__main__":
    main()
