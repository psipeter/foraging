"""Selection within a session: the summed value of the bushes picked at each selection (10 of the 81 of a 9x9 lattice since 2026-12-08) against time, with straight-line fits (PI, 2026-12-08).

    ./venv/bin/python scripts/learning_selection.py --mode paper [--code PCX] [--since 2026-12-07T21:30] [--out figures/learning/test_learning_PCX] [--labels anon|id] [--png]

One row, a column per complexity (the S and M session of a complexity share it; the play order is shuffled). A dot per participant and selection: the sum of the true values (points per fruit) of the bushes the participant picked, at the scheduled time of the selection (`SELECTION_TIMES`; the
participants are spread a few seconds apart so the dots do not sit on one another). A picked bush has no realized fruit values (a break pays nothing, no fruit is drawn), so there is no `--value realized` here.
Dashed: the sum a random pick earns (k times the mean of the grid, k the picks of a selection); dash-dotted: the sum of the grid's best k bushes (the ceiling); both averaged over the participants' grids of the set (the grids of
a set are the same for everyone of a session). Fits (`learning_fit.py`): seaborn `regplot` of each participant's dots (line and 95% band) and each participant's slope (per 100 s) and p in the panel (one point per selection, five a session: weak evidence); no group line.
Style, anonymity, vector output and provenance are `learning_figure.py`'s. Writes `<out>.svg`, `.pdf` (and `.png` with --png), the tidy table it draws (`<out>_picks.csv`: a row per participant, session and set), every participant's fit in every panel (`<out>_fits.csv`) and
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
DOT_ALPHA = 0.7
DOT_AREA = 7.0                                   # marker area (points squared, before `scale()`)
DOT_JITTER = 2.0                                  # seconds between participants along the time axis
Y_LABEL = "Sum of the picked bushes'\nvalues (true points per fruit)"
LEGEND_TEXT = ("Random picks", "Best picks")
STOPPED_TEXT = "* stopped early"
PANEL_TEXT = "In panels: slope per 100 s, p"


# --- the computations (pure: tested on synthetic tables) -------------------------------------------------------------------------------------------------------
def set_sums(pk):
    """One row per participant, session and set from `learning_figure.pick_rows`: `value` (the sum of the picks' true values), `random` (k times the grid's mean), `best` (k times the mean of the grid's best k), `t`; k is the picks a selection asks for (`k` of the picks table); a selection with fewer picks than k (a timeout) is left out."""
    g = pk.groupby(["who", "session_index", "slot", "set", "t"], as_index=False).agg(value=("value", "sum"), n=("value", "size"), k=("k", "first"), grid_mean=("grid_mean", "first"), bestk_value=("bestk_value", "first"))
    g["random"], g["best"] = g["k"] * g["grid_mean"], g["k"] * g["bestk_value"]
    return g[g["n"] == g["k"]].drop(columns=["n", "k", "grid_mean", "bestk_value"]).reset_index(drop=True)


def references(sums):
    """{(complexity slot, set): (the mean random-pick sum, the mean best-k sum)} over the participants."""
    g = sums.groupby(["slot", "set"])[["random", "best"]].mean()
    return {k: (float(r.random), float(r.best)) for k, r in g.iterrows()}


# --- reading the data ---------------------------------------------------------------------------------------------------------------------------------------------
def load_tables(code, since):
    """(the set sums, ids in sorted order, provenance) of the finished runs of `code` started at or after `since`."""
    import human_data
    h = human_data.load(exclude=("petertest",))
    ids, runs, stopped = lf.batch(h.participants, code, since)
    if not ids:
        sys.exit(f"no finished {code} run started at or after {since}")
    sums = set_sums(lf.pick_rows(h, code, runs))
    inputs = {str((ROOT / "ForagingData" / human_data.DB_NAME).relative_to(ROOT)): lf.sha256(ROOT / "ForagingData" / human_data.DB_NAME)}
    git = lambda *a: subprocess.run(["git", "-C", str(ROOT), *a], capture_output=True, text=True).stdout.strip()
    prov = {"code": code, "since": since, "commit": git("rev-parse", "--short", "HEAD"), "dirty": bool(git("status", "--porcelain", "--untracked-files=no")), "inputs_sha256": inputs,
            "constants": {"SELECTION_TIMES": list(SELECTION_TIMES), "DOT_JITTER": DOT_JITTER, "BOOTSTRAP": 1000}, "participants": len(ids), "stopped": sorted(stopped)}
    return sums, ids, prov


# --- drawing ------------------------------------------------------------------------------------------------------------------------------------------------------
def draw_figure(sums, ids, labels, code, mode="paper", stopped=()):
    """A row of panels, a column per session; returns (the figure, the table of every participant's fit in every panel)."""
    cfg = plots._style(mode)
    if SVG_TEXT_AS_TEXT:
        plt.rcParams["svg.fonttype"] = "none"
    colour, marker = dict(zip(ids, plots.SERIES)), dict(zip(ids, MARKERS))
    n_slots = int(sums["slot"].max()) + 1
    fig, axes = plt.subplots(1, n_slots, figsize=(cfg["width"], cfg["panel_height"] * 0.85 + 0.9), sharex=True, sharey=True, squeeze=False, layout="constrained")
    ms, lw_fit = 2.4 * scale(), 1.2 * scale()
    fits = []
    refs = references(sums)
    offset = {w: (i - (len(ids) - 1) / 2) * DOT_JITTER for i, w in enumerate(ids)}
    sums = sums.assign(x=sums["t"] + sums["who"].map(offset))
    for c in range(n_slots):
        ax = axes[0, c]
        ks = sorted(k for s, k in refs if s == c)
        for j, style in ((0, plots.STYLES[1]), (1, plots.STYLES[2])):
            ax.plot([SELECTION_TIMES[k] for k in ks], [refs[(c, k)][j] for k in ks], color=REF_INK, lw=scale(), ls=style, zorder=1)
        f = sums[sums["slot"] == c]
        plots.sns.scatterplot(data=f, x="x", y="value", hue="who", style="who", palette=colour, markers=marker, s=DOT_AREA * scale() ** 2, alpha=DOT_ALPHA, linewidth=0, legend=False, ax=ax, zorder=3)
        fits.append(fit.draw_fits(ax, f, ids, colour, labels, lw_fit, plots._small() * 0.6, x="x", session=c + 1))
        ax.set_title(f"{code} complexity {c + 1}", color=TITLE_COLOR)
        plots.sns.despine(ax=ax, top=True, right=True)
        ax.set_xlabel("Time in session (s)")
        ax.set_ylabel("")
    top = max(sums["value"].max(), *[v for pair in refs.values() for v in pair])
    ticks = [t for t in nice_ticks(0.0, top, n=9) if t >= 0]
    axes[0, 0].set_yticks(ticks)
    axes[0, 0].set_ylim(-0.1, ticks[-1])
    axes[0, 0].set_ylabel(Y_LABEL)
    axes[0, 0].set_xticks(list(SELECTION_TIMES))
    axes[0, 0].set_xlim(SELECTION_TIMES[0] - 12, SELECTION_TIMES[-1] + 12)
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
    ap.add_argument("--code", default="PCX", help="the experiment")
    ap.add_argument("--since", default="2026-12-07T21:30", help="the finished runs started at or after this UTC time (the batch of participants)")
    ap.add_argument("--out", default=None, help="path without extension (default figures/learning/test_learning_<code>)")
    ap.add_argument("--labels", choices=["anon", "id"], default="anon", help="P1, P2, ... (default) or the shortened Prolific id")
    ap.add_argument("--png", action="store_true", help="also write a PNG preview")
    args = ap.parse_args(argv)
    sums, ids, prov = load_tables(args.code, args.since)
    labels = lf.starred(labels_for(ids, args.labels), prov["stopped"])
    fig, fits = draw_figure(sums, ids, labels, args.code, args.mode, prov["stopped"])
    out = Path(args.out) if args.out else FIGURES / f"test_learning_{args.code}"
    out.parent.mkdir(parents=True, exist_ok=True)
    for ext in ("svg", "pdf") + (("png",) if args.png else ()):
        fig.savefig(out.with_suffix("." + ext), bbox_inches="tight")
    sums.assign(label=sums["who"].map(labels)).to_csv(f"{out}_picks.csv", index=False)
    fits.to_csv(f"{out}_fits.csv", index=False)
    prov.update({"mode": args.mode, "labels": labels, "command": "learning_selection.py " + " ".join(argv if argv is not None else sys.argv[1:])})
    Path(f"{out}_provenance.json").write_text(json.dumps(prov, indent=2) + "\n")
    print(f"wrote {out}.svg, .pdf{', .png' if args.png else ''}, _picks.csv, _fits.csv, _provenance.json; {len(ids)} participants, {len(sums)} selections")
    print("labels:", ", ".join(f"{lab} = {w}" for w, lab in labels.items()))


if __name__ == "__main__":
    main()
