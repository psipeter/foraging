"""Harvest strategy of participants and agents in one plot: how many bushes are taken per patch visit against how much better than the nearest bush the ones taken are.

    ./venv/bin/python scripts/strategy_plot.py --mode paper [--out figures/learning/strategy_scores] [--labels anon|id] [--png]
    ./venv/bin/python scripts/strategy_plot.py --mode presentation

Reads the tidy tables of `learning_measures.py`: `results/learning/humans.csv` (`learning_measures.py humans`) and the agent files (`learning_measures.py agents PCX`, `... agents PSC PSP --worlds 1`,
which run the agents on the participants' own worlds: only those rows, `same_world` = 1, are used). One session or run is one point:
    x  bushes harvested per patch visit    harvests divided by tile visits (a visit is a run of harvests in one tile; `patch_left` rows, one per harvest)
    y  value gained over the nearest bush  mean of `gain_vs_nearest_rel`: (value of the bush taken - value of the nearest bush left in the tile) / the world's mean bush value; 0 = no better than the nearest
A participant is a coloured marker per session with a shaded region (the legend only names the markers) holding `LEVEL` of the density of those sessions; the learner is the same in grey (one point per run); the MVT agent (the patch-leaving benchmark; one run per world, so its spread is between worlds) is the open stars. The nearest-bush agent is not drawn (`DRAWN_AGENTS`).

Style follows evidence_integration's conventions: `--mode` is required (no default) and sets the width and text sizes (`plots.MODES`, the same two modes); output is vector (SVG, PDF) unless `--png`;
axis ticks are round numbers padded just beyond the data (`nice_ticks`); participants are anonymous (P1, P2, ...) unless `--labels id`, because a Prolific ID does not belong in a figure.
Tweak the constants below; `draw` takes the two tables and an axis, so a panel can be reused.
"""

import argparse
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from matplotlib.lines import Line2D  # noqa: E402

import plots  # noqa: E402
import figure_paths

ROOT = Path(__file__).resolve().parent.parent
LEARNING = ROOT / "results" / "learning"
HUMANS = LEARNING / "humans.csv"
AGENTS = [LEARNING / "agents_PCX.csv", LEARNING / "agents_PSC_PSP.csv"]
MEASURES = ("gain_vs_nearest_rel", "patch_left")

# --- what is drawn and how (change these) ---------------------------------------------------------------------------------------------------------------------
LEVEL = 0.68                        # share of a group's density inside its shaded region
BANDWIDTH = {"participant": 1.0, "learner": 2.2, "mvt": 1.5}   # kdeplot `bw_adjust`; the learner's runs repeat on each world, so they need more smoothing
KDE_CUT, X_CLIP = 2.5, (0.0, 9.2)   # how far the density extends past the data; a tile holds about 9 bushes, so more than that is impossible
DRAWN_AGENTS = ("learner", "mvt")
AGENT_NAME = {"learner": "Learning agent", "mvt": "MVT agent"}
AGENT_INK = {"learner": "#3a3a3a", "mvt": "#6b6b6b"}            # agents are grey, participants take the project palette
MARKERS = ["o", "s", "^", "D", "v", "P", "X", "h"]
X_LABEL = "Bushes harvested per patch visit"
Y_LABEL = "Value gained over nearest bush\n(÷ mean bush value)"
TITLE = "Harvest strategy: selectivity for value vs. bushes taken per patch"
FILL_ALPHA, EDGE_ALPHA, POINT_ALPHA = 0.16, 0.85, 0.9
TITLE_COLOR = "0.3"
Y_ROOM = 0.25                       # the axis extends this far below the lowest tick, so a region that reaches below its sessions is not cut off
SVG_TEXT_AS_TEXT = True             # SVG text stays editable text (as paths it cannot be edited in an SVG editor)


def nice_ticks(lo, hi, n=5, pad_low=True):
    """Round-number ticks that pad slightly beyond [lo, hi] at both ends with the steps between them even (evidence_integration's convention, `utils/plot_style.nice_ticks`);
    `pad_low=False` starts exactly at `lo` (a count that cannot go below 0)."""
    if hi <= lo:
        return [lo]

    def nice(x, round_result):
        exp = np.floor(np.log10(x))
        f = x / 10 ** exp
        steps = (1.5, 3, 7) if round_result else (1, 2, 5)
        nf = next((v for v, bound in zip((1, 2, 5), steps) if (f < bound if round_result else f <= bound)), 10)
        return nf * 10 ** exp

    step = nice(nice(hi - lo, False) / max(n - 1, 1), True)
    a, b = np.floor(lo / step) * step, np.ceil(hi / step) * step
    if not pad_low:
        a = lo
    elif a >= lo:
        a -= step
    if b <= hi:
        b += step
    return [round(a + i * step, 10) for i in range(int(round((b - a) / step)) + 1)]


# --- data -------------------------------------------------------------------------------------------------------------------------------------------------------
def session_values(rows):
    """One row per (source, who, code, name, run): `per_visit` (harvests / tile visits) and `gain` (mean `gain_vs_nearest_rel`) from the harvest rows of `learning_measures.py`."""
    keys = ["source", "who", "code", "name", "run"]
    rows = rows[(rows["unit"] == "harvest") & rows["measure"].isin(MEASURES)]
    out = []
    for key, g in rows.groupby(keys):
        left = g[g["measure"] == "patch_left"]
        out.append(dict(zip(keys, key), gain=g[g["measure"] == "gain_vs_nearest_rel"]["value"].astype(float).mean(), per_visit=len(left) / left["visit"].nunique()))
    return pd.DataFrame(out, columns=keys + ["gain", "per_visit"])


def load(humans=HUMANS, agents=AGENTS):
    """(participants, agents) tables of `session_values`; the agents only on the participants' own worlds."""
    for path in [humans, *agents]:
        if not Path(path).exists():
            sys.exit(f"{path} is missing: make it with learning_measures.py (humans, or agents PCX / agents PSC PSP --worlds 1; see the module docstring)")
    h = pd.read_csv(humans, low_memory=False)
    a = pd.concat([pd.read_csv(p, low_memory=False) for p in agents], ignore_index=True)
    return session_values(h), session_values(a[a["same_world"] == 1])


def labels_for(people, kind="anon"):
    """{participant: legend label}: P1, P2, ... in sorted-id order, or the shortened id."""
    ids = sorted(people)
    return {w: (f"P{i + 1}" if kind == "anon" else w[:6] + "…" + w[-3:]) for i, w in enumerate(ids)}


# --- drawing ----------------------------------------------------------------------------------------------------------------------------------------------------
def region(ax, x, y, color, bw, ls="-", z=1):
    """Shaded region holding `LEVEL` of the 2-D kernel density of the points (seaborn `kdeplot`); nothing for fewer than three points."""
    if len(x) < 3:
        return
    d = pd.DataFrame({"x": np.asarray(x, float), "y": np.asarray(y, float)})
    kw = dict(data=d, x="x", y="y", color=color, bw_adjust=bw, cut=KDE_CUT, clip=(X_CLIP, (None, None)), ax=ax)
    try:
        plots.sns.kdeplot(levels=[1 - LEVEL, 1.0], fill=True, alpha=FILL_ALPHA, zorder=z, **kw)
        plots.sns.kdeplot(levels=[1 - LEVEL], fill=False, alpha=EDGE_ALPHA, linewidths=1.1 * scale(), linestyles=ls, zorder=z + 0.1, **kw)
    except (ValueError, np.linalg.LinAlgError) as e:          # all points equal, or collinear
        print(f"no region drawn ({e})")


def scale():
    """Sizes of markers and lines grow with the mode's text size (1 in paper mode)."""
    return plt.rcParams["font.size"] / 9.0


def draw(ax, people, agents, colour, marker):
    """The participants' sessions and regions and the agents' runs and regions on `ax`; `colour` and `marker` are dicts by participant."""
    for who, g in people.groupby("who"):
        region(ax, g["per_visit"], g["gain"], colour[who], BANDWIDTH["participant"], z=1.5)
        ax.scatter(g["per_visit"], g["gain"], s=18 * scale() ** 2, color=colour[who], marker=marker[who], alpha=POINT_ALPHA, linewidths=0, zorder=4)
    for name in DRAWN_AGENTS:
        r = agents[agents["who"] == name]
        if r.empty:
            continue
        region(ax, r["per_visit"], r["gain"], AGENT_INK[name], BANDWIDTH[name], ls="--", z=1)
        if name == "mvt":
            ax.scatter(r["per_visit"], r["gain"], marker="*", s=38 * scale() ** 2, facecolor="white", edgecolor=AGENT_INK[name], linewidths=0.9 * scale(), zorder=3)
        else:
            ax.scatter(r["per_visit"], r["gain"], s=11 * scale() ** 2, color=AGENT_INK[name], alpha=0.8, linewidths=0, zorder=3)
    ax.axhline(0, color="#bbbbbb", lw=0.6, zorder=0)
    plots.sns.despine(ax=ax, top=True, right=True)


def legends(ax, people_labels, colour, marker, agents):
    """One column in the empty upper right of the axes: the participants, then the agents drawn; markers only (the regions take their marker's colour)."""
    entries = [Line2D([0], [0], marker=marker[w], color="none", markerfacecolor=colour[w], markeredgecolor="k", markeredgewidth=0.5, markersize=6.5 * scale(), label=lab)
               for w, lab in people_labels.items()]
    for name in DRAWN_AGENTS:
        if (agents["who"] == name).any():
            ink, star = AGENT_INK[name], name == "mvt"
            entries.append(Line2D([0], [0], marker="*" if star else "o", color="none", markerfacecolor="white" if star else ink, markeredgecolor=ink,
                                  markersize=(8 if star else 4.5) * scale(), label=AGENT_NAME[name]))
    ax.legend(handles=entries, loc="upper right", ncol=1, frameon=True, framealpha=0.9, fontsize=plt.rcParams["legend.fontsize"], handletextpad=0.3, labelspacing=0.35, borderaxespad=0.2)


def figure(people, agents, mode="paper", label_kind="anon"):
    """The whole figure: returns (fig, {participant: label})."""
    cfg = plots._style(mode)
    if SVG_TEXT_AS_TEXT:
        plt.rcParams["svg.fonttype"] = "none"
    ids = sorted(people["who"].unique())
    colour = dict(zip(ids, plots.SERIES))
    marker = dict(zip(ids, MARKERS))
    fig, ax = plt.subplots(figsize=(cfg["width"], cfg["panel_height"] * 1.5 + 0.3), layout="constrained")
    draw(ax, people, agents, colour, marker)
    both = pd.concat([people, agents])
    xt, yt = nice_ticks(0, both["per_visit"].max(), pad_low=False), nice_ticks(both["gain"].min(), both["gain"].max(), n=9)
    ax.set_xticks(xt)
    ax.set_yticks(yt)
    ax.set_xlim(xt[0], xt[-1])
    ax.set_ylim(yt[0] - Y_ROOM, yt[-1])
    ax.set_xlabel(X_LABEL)
    ax.set_ylabel(Y_LABEL)
    labels = labels_for(ids, label_kind)
    legends(ax, labels, colour, marker, agents)
    ax.set_title(TITLE, color=TITLE_COLOR)                              # centred over the axes, regular weight, grey: as evidence_integration titles its panels
    return fig, labels


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--mode", required=True, choices=sorted(plots.MODES), help="paper (6.5 in wide, 9 pt text) or presentation (10.6 in, 15 pt); required, as in evidence_integration")
    ap.add_argument("--out", default=str(figure_paths.figure_path("learning", "strategy_scores")), help="path without extension; writes <out>.svg and <out>.pdf (and .png with --png)")
    ap.add_argument("--labels", choices=["anon", "id"], default="anon", help="P1, P2, ... (default) or the shortened Prolific id")
    ap.add_argument("--png", action="store_true", help="also write a PNG preview")
    ap.add_argument("--humans", default=str(HUMANS))
    ap.add_argument("--agents", nargs="*", default=[str(p) for p in AGENTS])
    args = ap.parse_args(argv)
    people, agents = load(args.humans, args.agents)
    fig, labels = figure(people, agents, args.mode, args.labels)
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    for ext in ("svg", "pdf") + (("png",) if args.png else ()):
        fig.savefig(out.with_suffix("." + ext), bbox_inches="tight")
    print(f"wrote {out}.svg, .pdf{', .png' if args.png else ''}; {len(people)} participant sessions, {len(agents)} agent runs")
    if args.labels == "anon":
        print("labels:", ", ".join(f"{lab} = {w}" for w, lab in labels.items()))


if __name__ == "__main__":
    main()
