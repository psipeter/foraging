"""The rank-4 probes of one test occasion drawn on the three CX2 value maps (PI, 2026-12-15; plan: docs/RANK_PROBES_PLAN.md). Exploratory: nothing here is used by `cx2_items` or the game.

    ./venv/bin/python scripts/cx2_rank_probes.py [--seed 0] [--out figures/value_maps/cx2_rank_probes]

For each map: the landmarks (`landmarks.Landmarks`: the summit *, the additive learner's peak x, other maxima o), the region taken as policy-relevant (dotted outline: the high-value region, the neighbourhoods of the maxima and the steep flanks near them), and six rank-4 probes
(`rank_probes`): peak sets (red), gradient transects (orange), interaction rectangles (purple); the flank probe (green) is not in the plan. The text beside each map says what each probe is meant to discern, not the answer.
Writes `<out>.png` and `<out>_summary.txt` (each probe's items, true values and the six implied pairs: the true gap and whether an additive belief orders the pair the same way).
"""

import argparse
import textwrap
from pathlib import Path

import numpy as np

import cx2_maps
import cx2_pool as pool
import cx2_recovery as rec
import figure_paths
import cx2_rank_items as rank_items
import rank_probes as rp
from landmarks import Landmarks

MAPS = ("easy", "medium", "hard")
COLOURS = {"peaks": "#e63946", "transect": "#f4a261", "flank": "#2a9d8f", "rectangle": "#6a4c93"}
PLAN, MAKERS = rank_items.PLAN, rank_items.MAKERS
LINESTYLES = ("-", "--", ":", "-.")             # within a colour (a kind of probe) each probe has its own line style and marker
MARKERS = ("o", "s", "^", "D")


def build(name, seed, tries=20):
    """One occasion of probes (`cx2_rank_items.build` on the diagonal maps)."""
    cx2_maps.use_diagonal()
    return rank_items.build(name, seed, tries)


def styles(probes):
    """[(linestyle, marker)] of each probe: the n-th probe of a kind takes the n-th style."""
    seen, out = {}, []
    for p in probes:
        k = seen.get(p.kind, 0)
        seen[p.kind] = k + 1
        out.append((LINESTYLES[k % len(LINESTYLES)], MARKERS[k % len(MARKERS)]))
    return out


def place_labels(probes, fixed):
    """The number of each probe goes beside one of its items, at the spot (30 degree steps, 0.04 to 0.08 away) farthest from every drawn point, fixed mark and earlier label."""
    pts = np.vstack([p.items for p in probes] + [np.array(fixed)])
    taken, out = [], []
    for p in probes:
        best, best_score = None, -np.inf
        for it in p.items:
            for ang in np.radians(np.arange(0, 360, 30)):
                for r in (0.04, 0.06, 0.08):
                    c = it + r * np.array([np.cos(ang), np.sin(ang)])
                    if c.min() < 0.03 or c.max() > 0.97:
                        continue
                    d_pts = np.linalg.norm(pts - c, axis=1)
                    d_pts = d_pts[d_pts > 1e-9].min()
                    d_lab = min([np.linalg.norm(c - t) for t in taken], default=1.0)
                    score = min(d_pts, d_lab) - 0.25 * r
                    if score > best_score:
                        best, best_score = (c, it), score
        taken.append(best[0])
        out.append(best)
    return out


def draw(ax, L, probes, name):
    ax.imshow(L.Vn.T, origin="lower", extent=(0, 1, 0, 1), cmap="Blues", vmin=0, vmax=1, alpha=0.75)
    ax.contour(L.ax, L.ax, L.relevant().T.astype(float), levels=[0.5], colors="#52606d", linewidths=1.0, linestyles=":")
    fixed = [q["point"] for q in L.maxima()] + [L.additive_peak()]
    for q in L.maxima():
        ax.plot(*q["point"], "o", mfc="none", mec="k", markersize=9, markeredgewidth=1.4, zorder=6)
    ax.plot(*L.summit(), "*", color="k", markersize=14, zorder=7)
    ax.plot(*L.additive_peak(), "x", color="k", markersize=10, markeredgewidth=2, zorder=7)
    sty = styles(probes)
    for k, (p, (ls, mk)) in enumerate(zip(probes, sty), start=1):
        c = COLOURS[p.kind]
        if p.kind == "peaks":
            for a in (1, 2, 3):
                ax.plot(*zip(p.items[0], p.items[a]), ls, color=c, linewidth=1.3, alpha=0.7, zorder=3)
        else:
            order = [0, 1, 3, 2, 0] if p.kind == "rectangle" else [0, 1, 2, 3]
            ax.plot(p.items[order, 0], p.items[order, 1], ls, color=c, linewidth=1.8, alpha=0.9, zorder=3)
        ax.plot(p.items[:, 0], p.items[:, 1], mk, color=c, markeredgecolor="k", markeredgewidth=0.5, markersize=6.5, zorder=5)
    for k, (p, (pos, item)) in enumerate(zip(probes, place_labels(probes, fixed)), start=1):
        c = COLOURS[p.kind]
        ax.plot([item[0], pos[0]], [item[1], pos[1]], "-", color=c, linewidth=0.8, alpha=0.8, zorder=7)
        ax.text(pos[0], pos[1], str(k), fontsize=9.5, fontweight="bold", ha="center", va="center", zorder=8, bbox=dict(boxstyle="round,pad=0.12", fc="white", ec=c, lw=1.1, alpha=0.95))
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.set_aspect("equal")
    ax.set_xlabel("shape")
    ax.set_ylabel("colour")
    ax.set_title(name, fontsize=12, fontweight="bold", loc="left")
    return sty


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--out", default=str(figure_paths.figure_path("value_maps", "cx2_rank_probes")))
    a = ap.parse_args(argv)
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, axes = plt.subplots(3, 2, figsize=(15.5, 17.5), gridspec_kw={"width_ratios": [1, 1.25], "wspace": 0.02, "hspace": 0.12})
    lines = []
    for r, name in enumerate(MAPS):
        L, probes = build(name, a.seed)
        sty = draw(axes[r, 0], L, probes, name)
        tx = axes[r, 1]
        tx.axis("off")
        y = 1.0
        for k, (p, (ls, mk)) in enumerate(zip(probes, sty), start=1):
            head = f"{k}. {p.kind}"
            body = textwrap.fill(p.purpose, 88)
            n = body.count("\n") + 1
            tx.plot([0.0, 0.035], [y - 0.014] * 2, ls, color=COLOURS[p.kind], linewidth=1.8, transform=tx.transAxes, clip_on=False)
            tx.plot([0.0175], [y - 0.014], mk, color=COLOURS[p.kind], markeredgecolor="k", markeredgewidth=0.5, markersize=5.5, transform=tx.transAxes, clip_on=False)
            tx.text(0.045, y, head, fontsize=10, fontweight="bold", color=COLOURS[p.kind], va="top", transform=tx.transAxes)
            tx.text(0.17, y, body, fontsize=8.6, va="top", transform=tx.transAxes)
            y -= 0.04 + 0.034 * n
        sm = L.maxima()
        lines.append(f"{name}: maxima {[(np.round(q['point'], 2).tolist(), round(q['value'], 2), round(q['prominence'], 2)) for q in sm]}; additive peak {np.round(L.additive_peak(), 2).tolist()}; relevant region {100 * L.relevant().mean():.0f}% of the map")
        for k, p in enumerate(probes, start=1):
            lines.append(f"  {k}. {p.kind}: items {[(role, np.round(it, 2).tolist(), round(float(v), 2)) for role, it, v in zip(p.roles, p.items, p.true)]}")
            imp = p.implied()
            lines.append(f"     pairs: " + "  ".join(f"{i + 1}-{j + 1} gap {g:+.2f}{' (tie)' if tie else ''} additive {'agrees' if ag else 'DISAGREES'}" for i, j, g, ag, tie in imp))
        lines.append("")
    handles = [plt.Line2D([0], [0], color=c, lw=3, label=k) for k, c in COLOURS.items() if any(k == kind for plan in PLAN.values() for kind, _ in plan)]
    handles += [plt.Line2D([0], [0], marker="*", color="k", lw=0, markersize=11, label="summit"), plt.Line2D([0], [0], marker="x", color="k", lw=0, markersize=8, markeredgewidth=2, label="additive learner's peak"),
                plt.Line2D([0], [0], marker="o", mfc="none", mec="k", lw=0, markersize=8, label="maxima found"), plt.Line2D([0], [0], color="#52606d", lw=1.2, ls=":", label="policy-relevant region (draft)")]
    fig.legend(handles=handles, loc="lower center", ncol=8, fontsize=8, frameon=False)
    fig.suptitle(textwrap.fill("Rank-4 probes of one test occasion (6 probes of 4 bushes each: peak sets, then transects, then rectangles). Landmarks may repeat across probes and occasions; every item is jittered off its landmark, more near the maximum; probes of one colour differ in line style and marker.", 150), fontsize=10, y=0.99)
    fig.subplots_adjust(left=0.04, right=0.99, top=0.95, bottom=0.05)
    fig.savefig(a.out + ".png", dpi=110)
    Path(a.out + "_summary.txt").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))
    print(a.out + ".png")


if __name__ == "__main__":
    main()
