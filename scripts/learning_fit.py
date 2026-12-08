"""One straight-line fit per participant for the learning scatters (`learning_foraging.py`, `learning_selection.py`; PI, 2026-12-08): no group line.

Each participant's dots in a panel get `seaborn.regplot` (its least-squares line and 95% confidence band, seaborn's defaults: 1000 bootstrap resamples, here with seed 0) in the participant's colour, and the panel lists each
participant's slope (per `TIME_UNIT` = 100 seconds, in the y units of the panel) and p (two-sided, scipy `linregress`: the test that the slope is 0, the points taken as independent) in the participant's colour. `fits_table` has the same
numbers and r^2 as a table. A participant with fewer than three points or one distinct time has no fit (two points always give r^2 = 1). Five participants in nine panels are 45 tests: none is corrected for multiplicity, and harvests
close in time are not independent (the p of a foraging panel is optimistic), so read the p values as a guide to which lines are worth a closer test (`learning_stats.py`), not as a verdict.
"""

import numpy as np
import pandas as pd
from scipy import stats

import plots

TIME_UNIT = 100.0
MIN_POINTS = 3


def fit_of(g, x="t", y="value"):
    """(n, slope per TIME_UNIT, r^2, p) of one participant's points, or None without a fit."""
    if len(g) < MIN_POINTS or g[x].nunique() < 2:
        return None
    r = stats.linregress(g[x], g[y])
    return len(g), float(r.slope) * TIME_UNIT, float(r.rvalue) ** 2, float(r.pvalue)


def fits_table(frame, ids, labels, x="t", y="value", **keys):
    """One row per participant of `ids` (sorted order) with a fit: the `keys` (the panel), who, label, n, slope (per TIME_UNIT), r2, p."""
    rows = []
    for w in ids:
        f = fit_of(frame[frame["who"] == w], x, y)
        if f is not None:
            rows.append({**keys, "who": w, "label": labels[w], "n": f[0], "slope": f[1], "r2": f[2], "p": f[3]})
    return pd.DataFrame(rows, columns=[*keys, "who", "label", "n", "slope", "r2", "p"])


def p_text(p):
    return "p<0.001" if p < 0.001 else f"p={p:.3f}"


def draw_fits(ax, frame, ids, colour, labels, lw, size, x="t", y="value", **keys):
    """regplot of each participant's points (line and band only: the dots are drawn by the caller), the slope and p of each in the corner of `ax`; returns `fits_table` of the panel."""
    table = fits_table(frame, ids, labels, x, y, **keys)
    for w in table["who"]:
        plots.sns.regplot(data=frame[frame["who"] == w], x=x, y=y, scatter=False, ci=95, seed=0, color=colour[w], line_kws={"lw": lw}, truncate=True, ax=ax)
    for i, r in enumerate(table.itertuples()):
        ax.text(0.03, 0.97 - i * 0.075, f"{r.label}  {r.slope:+.2f} per {TIME_UNIT:.0f} s  {p_text(r.p)}", transform=ax.transAxes, ha="left", va="top", fontsize=size, color=colour[r.who],
                bbox={"facecolor": "white", "alpha": 0.75, "edgecolor": "none", "pad": 0.8}, zorder=7)
    ax.set_xlabel("")
    ax.set_ylabel("")
    return table
