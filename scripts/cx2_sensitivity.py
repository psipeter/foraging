"""Test sensitivity of the CX2 maps (spec: docs/CX2_SENSITIVITY_SPEC.md; PI, 2026-12-10): for each map, goal, tool, design and noise level, how often the maximum-likelihood belief is the one the simulated participant holds.

    ./venv/bin/python scripts/cx2_sensitivity.py run [--maps easy medium hard] [--tools topk morph binary estimate] [--reps 20] [--out figures/value_maps/cx2_sensitivity]
    ./venv/bin/python scripts/cx2_sensitivity.py dynamics [same options]                 (goal 4: recover the occasion at which a participant's belief turns from additive to the truth)
    ./venv/bin/python scripts/cx2_sensitivity.py figures --out ...                       (redraw the figures from a written table)
    ./venv/bin/python scripts/cx2_sensitivity.py battery [--reps 100] [--out ...]        (the shipped battery of cx2_items: accuracy per occasion and pooled)

A goal is a set of candidate beliefs at one error size (`cx2_pool.candidates`): where the best region is (truth against the map displaced by d), the feature weights (truth against the shape-heavy and colour-heavy), the conjunction
(truth against additive and partial). Every participant of the pool (each candidate x sigma x `--reps` replicates) answers the design's fixed item set (`cx2_tools`); the classifier picks the candidate under which the responses are
most probable, with sigma fitted from the same responses. Columns of the table:
    acc        share assigned to the belief they hold (balanced over the candidates), chance = 1 / candidates      detect   balanced accuracy of "truth or not"
    auc_truth  how well the log-likelihood of the truth minus the best wrong belief separates truth participants from the others (0.5 = chance)
    acc_truth  the share of the truth participants named truth (balanced accuracy can hide that a participant with the true weights sits between two wrong ones and is identified at about chance)
    se         standard error of acc over the `ITEM_DRAWS` item sets (each design is scored on that many draws of its items, and the numbers are their means)
A map with nothing to tell apart (`NULL`) must sit at chance in acc and in acc_truth (a classifier that always answers "truth" would show in acc_truth only): those rows are the harness's own check.
`battery` scores the shipped item sets of `cx2_items` (per occasion, and the binary pairs of the five occasions pooled for the weights). Exploratory: nothing is recorded in the results database.
Dynamics: T = 5 occasions with a fresh item set (a parallel form) each; the belief is additive before the onset occasion and the truth from it (onset 0 = truth throughout, T = never); sigma is shared across the occasions.
"""

import argparse
import csv
import json
import subprocess
from datetime import date
from pathlib import Path

import numpy as np
from scipy.stats import rankdata

import cx2_maps
import cx2_pool as pool
import cx2_tools as tools
import figure_paths

INK, MUTED = cx2_maps.INK, cx2_maps.MUTED
LINE_COLORS = ("#1c4f8a", "#d4551f", "#2a9d8f", "#8f2410", "#7a5195")            # one per variant drawn (the best 5)
OCCASIONS = 5
ITEM_DRAWS = 5                   # item sets drawn per design (the pairs vary with the seed): a design is scored on the mean of these
JITTER = 1e-8                    # breaks exact ties between identical beliefs at random


def auc(positive, negative):
    """P(a positive scores above a negative), ties half."""
    scores = np.concatenate([positive, negative])
    ranks = rankdata(scores)
    n_pos, n_neg = len(positive), len(negative)
    return float((ranks[:n_pos].sum() - n_pos * (n_pos + 1) / 2) / (n_pos * n_neg))


def evaluate(terms, items, goal, size, seed, reps=pool.REPS, sigmas=pool.SIGMAS):
    """One row per noise level: how well the candidates of (goal, size) are told apart by the items (one item set, or a list of item sets answered by the same participant: a battery)."""
    parts = list(items) if isinstance(items, (list, tuple)) else [items]
    cands = pool.candidates(terms, goal, size)
    names = list(cands)
    beliefs = [cands[n] for n in names]
    grid = tools.SIGMA_GRID * terms.sd
    truth = names.index("truth")
    rows = []
    for sigma in sigmas:
        scores, true = [], []
        for ci, name in enumerate(names):
            rng = np.random.default_rng(pool.seed_of(seed, goal, size, sigma, name))
            ll = 0.0
            for part in parts:
                resp = tools.respond(part, cands[name], sigma * terms.sd, rng, reps)
                ll = ll + tools.loglik(part, beliefs, resp, grid)
            ll = ll.max(axis=2)
            scores.append(ll + JITTER * rng.random(ll.shape))
            true += [ci] * reps
        ll, true = np.concatenate(scores), np.array(true)
        guess = ll.argmax(axis=1)
        hit = guess == true
        acc = float(np.mean([hit[true == c].mean() for c in range(len(names))]))
        detect = 0.5 * (hit[true == truth].mean() + (guess[true != truth] != truth).mean())
        margin = ll[:, truth] - np.delete(ll, truth, axis=1).max(axis=1)
        rows.append({"sigma": sigma, "acc": acc, "se": float(np.sqrt(acc * (1 - acc) / len(true))), "detect": float(detect),
                     "auc_truth": auc(margin[true == truth], margin[true != truth]), "chance": 1.0 / len(names), "participants": len(true), "acc_truth": float(hit[true == truth].mean())})
    return rows


def mean_rows(draws):
    """One row per noise level from the rows of several item draws: the means, and `se` the standard error of acc across the draws (the binomial one when there is a single draw)."""
    out = []
    for k in range(len(draws[0])):
        rows = [d[k] for d in draws]
        row = {key: float(np.mean([r[key] for r in rows])) for key in ("acc", "detect", "auc_truth", "acc_truth")}
        row.update(sigma=rows[0]["sigma"], chance=rows[0]["chance"], participants=sum(r["participants"] for r in rows), item_draws=len(rows),
                   se=float(np.std([r["acc"] for r in rows], ddof=1) / np.sqrt(len(rows))) if len(rows) > 1 else rows[0]["se"])
        out.append(row)
    return out


def sweep(map_names=tuple(cx2_maps.MAPS), tool_names=tools.TOOLS, reps=pool.REPS, log=print):
    table = []
    for name in map_names:
        terms = pool.Terms(cx2_maps.MAPS[name])
        for tool in tool_names:
            for design in tools.designs(tool):
                seeds = [pool.seed_of(name, tools.label(design), d) for d in range(ITEM_DRAWS)]
                try:
                    draws = [tools.make_items(terms, design, seed) for seed in seeds]
                except tools.NotApplicable:
                    continue
                x, variant = tools.main_knob(design)
                for goal, size in pool.contrasts():
                    if not pool.applies(name, goal):
                        continue
                    for row in mean_rows([evaluate(terms, items, goal, size, seed, reps) for items, seed in zip(draws, seeds)]):
                        table.append({"map": name, "goal": goal, "size": size, "null": pool.is_null(name, goal), "tool": tool, "design": tools.label(design), "x": x, "variant": variant, **row})
            log(f"{name} {tool}: {len(table)} rows")
    return table


def battery(map_names=tuple(cx2_maps.MAPS), reps=pool.REPS, log=print):
    """The shipped item sets (`cx2_items`) scored at the smallest error size of each goal: the mean over the five occasions (one occasion: the top-k grid and the 16 pairs answered by the same participant),
    and, for the weights, the binary pairs of the five occasions pooled (a participant whose belief is the same on every occasion)."""
    import cx2_items
    table = []
    for name in map_names:
        terms = pool.Terms(cx2_maps.MAPS[name])
        occasions = cx2_items.build(name)
        parts = [cx2_items.occasion_items(o) for o in occasions]
        for goal in pool.GOALS:
            if not pool.applies(name, goal):
                continue
            size = pool.SIZES[goal][0]
            scopes = {"occasion": [evaluate(terms, p, goal, size, pool.seed_of(name, "battery", t), reps) for t, p in enumerate(parts)]}
            if goal == "weights":
                scopes["pooled"] = [evaluate(terms, [p[1] for p in parts], goal, size, pool.seed_of(name, "pooled"), reps)]
            for scope, draws in scopes.items():
                for row in mean_rows(draws):
                    table.append({"map": name, "goal": goal, "size": size, "null": pool.is_null(name, goal), "scope": scope, **row})
        log(f"{name}: {len(table)} rows")
    return table


def recover_onset(terms, forms, sigma, reps, key):
    """(exact, within one occasion): how often the onset of the additive-to-truth step is recovered, over every onset 0 .. T for participants of noise `sigma`, given one item set per occasion."""
    add, truth = terms.combine(kh=0.0), terms.value
    grid = tools.SIGMA_GRID * terms.sd
    onsets = list(range(len(forms) + 1))
    exact, near = [], []
    for t0 in onsets:
        ll_t = []
        for t, items in enumerate(forms):
            rng = np.random.default_rng(pool.seed_of(key, sigma, t0, t))
            resp = tools.respond(items, add if t < t0 else truth, sigma * terms.sd, rng, reps)
            ll_t.append(tools.loglik(items, [add, truth], resp, grid))                              # (reps, 2, sigmas)
        total = np.stack([sum(ll_t[t][:, 0] if t < c else ll_t[t][:, 1] for t in range(len(forms))) for c in onsets], axis=1)            # (reps, onsets, sigmas)
        rng = np.random.default_rng(pool.seed_of(key, "tie", sigma, t0))
        guess = (total.max(axis=2) + JITTER * rng.random((reps, len(onsets)))).argmax(axis=1)
        exact.append((guess == t0).mean())
        near.append((abs(guess - t0) <= 1).mean())
    return float(np.mean(exact)), float(np.mean(near))


def dynamics(map_names=tuple(cx2_maps.MAPS), tool_names=tools.TOOLS, reps=pool.REPS, log=print):
    """Goal 4: for each design, how well the onset occasion of the additive-to-truth step is recovered (exactly and within one occasion)."""
    table = []
    for name in map_names:
        terms = pool.Terms(cx2_maps.MAPS[name])
        for tool in tool_names:
            for design in tools.designs(tool):
                try:
                    forms = [tools.make_items(terms, design, pool.seed_of(name, tools.label(design), t)) for t in range(OCCASIONS)]
                except tools.NotApplicable:
                    continue
                x, variant = tools.main_knob(design)
                for sigma in pool.SIGMAS:
                    exact, near = recover_onset(terms, forms, sigma, reps, (name, tools.label(design)))
                    table.append({"map": name, "null": pool.is_null(name, "conjunction"), "tool": tool, "design": tools.label(design), "x": x, "variant": variant, "sigma": sigma,
                                  "exact": exact, "within1": near, "chance_exact": 1.0 / (OCCASIONS + 1)})
            log(f"{name} {tool}: {len(table)} rows")
    return table


# ---------------------------------------------------------------- figures

def _pyplot():
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    return plt


def figure_goal(table, map_name, goal, out):
    """Accuracy against each tool's main knob (rows: noise levels; columns: tools) at the middle error size."""
    plt = _pyplot()
    rows = [r for r in table if r["map"] == map_name and r["goal"] == goal and r["size"] == pool.MIDDLE[goal]]
    fig, axes = plt.subplots(len(pool.SIGMAS), len(tools.TOOLS), figsize=(13, 7.6), sharey=True, layout="constrained", squeeze=False)
    for i, sigma in enumerate(pool.SIGMAS):
        for j, tool in enumerate(tools.TOOLS):
            ax = axes[i, j]
            sel = [r for r in rows if r["tool"] == tool and r["sigma"] == sigma]
            variants = sorted({r["variant"] for r in sel}, key=lambda v: (-max(r["acc"] for r in sel if r["variant"] == v), v))[:5]
            for color, v in zip(LINE_COLORS, variants):
                pts = sorted((r["x"], r["acc"]) for r in sel if r["variant"] == v)
                ax.plot(*zip(*pts), "-o", ms=3, lw=1.4, color=color, label=v)
            if sel:
                ax.axhline(sel[0]["chance"], color=MUTED, lw=0.8, ls="--")
            ax.set_ylim(0, 1.02)
            ax.tick_params(labelsize=8, colors=MUTED)
            for side in ("top", "right"):
                ax.spines[side].set_visible(False)
            if sel:
                ax.legend(fontsize=6.5, frameon=False, loc="lower right")
            if i == 0:
                ax.set_title(tool, fontsize=11, color=INK, loc="left", fontweight="bold")
            if j == 0:
                ax.set_ylabel(f"noise {sigma} SD\naccuracy", fontsize=9, color=INK)
            if i == len(pool.SIGMAS) - 1:
                ax.set_xlabel({"topk": "grid size m", "morph": "number of morphs", "binary": "pairs", "estimate": "bushes estimated"}[tool], fontsize=9, color=INK)
    null = " (null: nothing to tell apart, chance expected)" if pool.is_null(map_name, goal) else ""
    fig.suptitle(f"{map_name} map, goal: {goal}, error size {pool.MIDDLE[goal]}{null}; dashed = chance", fontsize=10, color=MUTED, x=0.01, ha="left")
    Path(out).parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out, dpi=150, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    return out


def figure_summary(table, out, sigma=0.25):
    """The best design's accuracy of each tool for each (map, goal) at the middle error size and one noise level."""
    plt = _pyplot()
    cols = [(m, g) for m in cx2_maps.MAPS for g in pool.GOALS if pool.applies(m, g)]
    best = np.full((len(tools.TOOLS), len(cols)), np.nan)
    chance = []
    for j, (m, g) in enumerate(cols):
        sel = [r for r in table if r["map"] == m and r["goal"] == g and r["size"] == pool.MIDDLE[g] and r["sigma"] == sigma]
        chance.append(sel[0]["chance"] if sel else np.nan)
        for i, t in enumerate(tools.TOOLS):
            vals = [r["acc"] for r in sel if r["tool"] == t]
            best[i, j] = max(vals) if vals else np.nan
    fig, ax = plt.subplots(figsize=(1.2 * len(cols) + 2.5, 3.6), layout="constrained")
    im = ax.imshow(best, cmap="Blues", vmin=0, vmax=1, aspect="auto")
    for i in range(best.shape[0]):
        for j in range(best.shape[1]):
            if not np.isnan(best[i, j]):
                ax.text(j, i, f"{best[i, j]:.2f}", ha="center", va="center", fontsize=9, color="white" if best[i, j] > 0.6 else INK)
    ax.set_xticks(range(len(cols)), [f"{m}\n{g}{chr(10) + '(null)' if pool.is_null(m, g) else ''}\nchance {c:.2f}" for (m, g), c in zip(cols, chance)], fontsize=8, color=INK)
    ax.set_yticks(range(len(tools.TOOLS)), tools.TOOLS, fontsize=9, color=INK)
    fig.colorbar(im, ax=ax, shrink=0.8).set_label("accuracy of the best design", fontsize=9, color=INK)
    fig.suptitle(f"Best design per tool: noise {sigma} SD, middle error size", fontsize=10, color=MUTED, x=0.01, ha="left")
    Path(out).parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out, dpi=150, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    return out


def figures(table, out):
    out = Path(out)
    paths = [figure_summary(table, out.with_name(out.name + "_summary.png"))]
    for m in cx2_maps.MAPS:
        for g in pool.GOALS:
            if pool.applies(m, g) and any(r["map"] == m and r["goal"] == g for r in table):
                paths.append(figure_goal(table, m, g, out.with_name(f"{out.name}_{m}_{g}.png")))
    return paths


# ---------------------------------------------------------------- files

def _commit():
    try:
        return subprocess.run(["git", "rev-parse", "--short", "HEAD"], capture_output=True, text=True, cwd=figure_paths.ROOT).stdout.strip()
    except OSError:
        return ""


def write_table(table, path):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(table[0]))
        w.writeheader()
        w.writerows(table)
    return path


TEXT_COLUMNS = ("map", "goal", "tool", "design", "variant")


def read_table(path):
    """A table written by `write_table`, with numbers and booleans converted back."""
    with open(path) as f:
        rows = list(csv.DictReader(f))
    for r in rows:
        for k, v in r.items():
            if k in TEXT_COLUMNS:
                continue
            r[k] = (v == "True") if v in ("True", "False") else float(v)
    return rows


def best_summary(table, sigma=0.25):
    lines = []
    for m in cx2_maps.MAPS:
        for g in pool.GOALS:
            for t in tools.TOOLS:
                sel = [r for r in table if r["map"] == m and r["goal"] == g and r["tool"] == t and r["size"] == pool.MIDDLE[g] and r["sigma"] == sigma]
                if sel:
                    b = max(sel, key=lambda r: r["acc"])
                    lines.append(f"{m:7s} {g:12s} {t:9s} best acc {b['acc']:.2f} (chance {b['chance']:.2f}, auc {b['auc_truth']:.2f})  {b['design']}")
    return "\n".join(lines) + "\n"


def run(out, maps, tool_names, reps):
    out = Path(out)
    table = sweep(maps, tool_names, reps)
    write_table(table, out.with_suffix(".csv"))
    figures(table, out)
    out.with_name(out.name + "_summary.txt").write_text(best_summary(table))
    out.with_name(out.name + "_provenance.json").write_text(json.dumps({"script": "scripts/cx2_sensitivity.py", "date": date.today().isoformat(), "commit": _commit(), "maps": list(maps), "tools": list(tool_names),
                                                                        "reps": reps, "sigmas": list(pool.SIGMAS), "spec": "docs/CX2_SENSITIVITY_SPEC.md"}, indent=2))
    return table


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("cmd", choices=["run", "dynamics", "figures", "battery"])
    ap.add_argument("--maps", nargs="+", default=list(cx2_maps.MAPS), choices=list(cx2_maps.MAPS))
    ap.add_argument("--tools", nargs="+", default=list(tools.TOOLS), choices=list(tools.TOOLS))
    ap.add_argument("--reps", type=int, default=pool.REPS)
    ap.add_argument("--out", default=str(figure_paths.figure_path("value_maps", "cx2_sensitivity")))
    a = ap.parse_args(argv)
    out = Path(a.out)
    if a.cmd == "run":
        table = run(out, a.maps, a.tools, a.reps)
        print(best_summary(table), end="")
    elif a.cmd == "battery":
        print(write_table(battery(a.maps, a.reps), out.with_name("cx2_battery.csv")))
    elif a.cmd == "dynamics":
        path = write_table(dynamics(a.maps, a.tools, a.reps), out.with_name(out.name + "_dynamics.csv"))
        print(path)
    else:
        print(figures(read_table(out.with_suffix(".csv")), out))


if __name__ == "__main__":
    main()
