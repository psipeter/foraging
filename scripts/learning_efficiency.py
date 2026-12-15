"""Foraging efficiency within a session: points earned per second in a sliding window against time, with straight-line fits (PI, 2026-12-09).

    ./venv/bin/python scripts/learning_efficiency.py agents PCX [--out results/learning/agents_PCX_fruits.csv]       (once: the agents' fruits, a few minutes)
    ./venv/bin/python scripts/learning_efficiency.py figure --mode paper [--code PCX] [--since 2026-12-07T21:30] [--window 60] [--step 10] [--out figures/learning/efficiency_PCX] [--labels anon|id] [--png]

One row, a column per complexity (the S and M session of a complexity share it). Efficiency at time c of a session is the reward points of the fruits taken in the foraging seconds [c - W/2, c + W/2), over W (`--window`, 60 s: a patch visit takes about
20 to 25 s, so a window holds two or three visits, which smooths the bush and patch luck); the window slides in `--step` (10 s) steps from W/2 to the end of the session minus W/2, so the first window starts at 0 and the last ends at the session's end. Realised rewards are used (a window holds hundreds of
fruits, so the reward noise averages out); the clock is the foraging clock, which a selection break holds, and walking and standing still count as time.
Dots: one per session and window (the sliding windows overlap, so they are not independent). Lines and the panel legend: `learning_fit.py`'s per-participant fits, made on the **independent** windows only (the ones centred at W/2, 3W/2, ...: five per session), so the p values do not count the same fruit twice; the dots only show the picture.
The nearest-bush and MVT foragers' lines are the straight lines through their own dots (sliding windows of the same sessions, on the session's own world, both S and M) as in `learning_foraging.py`, no normalisation: nearest is the lower and MVT the upper reference.
Needs the agents' fruits (`agents` above: `results/learning/agents_<code>_fruits.csv`, columns who, name, slot, t, reward), made once. Participants of the batch who stopped early are starred (`learning_figure.batch`), their completed sessions only.
Style, anonymity, vector output and provenance are `learning_figure.py`'s. Writes `<out>.svg`, `.pdf` (and `.png` with --png), `<out>_windows.csv` (every window drawn), `<out>_fits.csv` and `<out>_provenance.json`. Exploratory: nothing is recorded in the results database.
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
DURATION, REF_INK = lf.DURATION, lf.REF_INK
WINDOW, STEP = 60.0, 10.0
DOT_AREA, DOT_ALPHA = 3.0, 0.45
Y_LABEL = "Points per second\n(60 s window)"
LEGEND_TEXT = ("Nearest-bush forager (fit)", "MVT forager (fit)")
STOPPED_TEXT = "* stopped early"
PANEL_TEXT = "In panels: slope per 100 s, p (independent windows)"


# --- the computations (pure: tested on synthetic tables) -------------------------------------------------------------------------------------------------------
def window_rates(t, reward, window=WINDOW, step=STEP, duration=DURATION):
    """(window centres, points per second) of one session: the rewards of the fruits taken at times `t` in each window [c - window/2, c + window/2), over `window`, for c from window/2 to duration - window/2 in `step`s."""
    t, reward = np.asarray(t, float), np.asarray(reward, float)
    centres = np.arange(window / 2, duration - window / 2 + 1e-9, step)
    return centres, np.array([reward[(t >= c - window / 2) & (t < c + window / 2)].sum() / window for c in centres])


def rate_table(fruits, window=WINDOW, step=STEP, duration=DURATION):
    """One row per (who, name, slot, session_index, window): `t` (the window's centre), `value` (points per second), `independent` (1 for the centres window/2, 3 window/2, ...: windows that share no fruit). `fruits`: who, name, slot, session_index, t, reward (a session without a fruit has no rows: it is left out)."""
    rows = []
    for (who, name, slot, si), g in fruits.groupby(["who", "name", "slot", "session_index"]):
        centres, rate = window_rates(g["t"], g["reward"], window, step, duration)
        indep = np.isclose(((centres - window / 2) / window) % 1.0, 0.0) | np.isclose(((centres - window / 2) / window) % 1.0, 1.0)
        rows += [dict(who=who, name=name, slot=int(slot), session_index=int(si), t=float(c), value=float(r), independent=int(i)) for c, r, i in zip(centres, rate, indep)]
    return pd.DataFrame(rows, columns=["who", "name", "slot", "session_index", "t", "value", "independent"])


def agent_lines(rates):
    """{agent: {slot: (intercept, slope per second)}} of the straight line through an agent's window rates of a complexity (both its sessions)."""
    out = {}
    for a, ga in rates.groupby("who"):
        out[a] = {}
        for c, g in ga.groupby("slot"):
            if g["t"].nunique() >= 2:
                slope, intercept = np.polyfit(g["t"].to_numpy(float), g["value"].to_numpy(float), 1)
                out[a][int(c)] = (float(intercept), float(slope))
    return out


# --- the agents' fruits -------------------------------------------------------------------------------------------------------------------------------------------
def agent_fruits(codes, log=print):
    """The nearest and MVT foragers' fruits (who, name, slot, session_index, t, reward) on the own world of every session, S and M, of `codes` (as `learning_measures.agent_rows` sets them up)."""
    import agent_benchmark as ab
    import learning_measures as lm
    import patch_foraging
    import sim
    import value_maps
    import world
    from agents import REGISTRY
    rows = []
    for code in codes:
        jobs = [(job[1], value_maps.ValueMap.from_dict(job[4]["map"]), job) for job in ab.jobs_of(code, 1)]
        jobs += [(name.replace("_S", "_M"), vm.mirror(), job) for name, vm, job in list(jobs)]
        for name, vm, (_c, _n, session, duration, cell, _w, _ci) in jobs:
            params = world.load_session(session, session_duration=float(duration), **cell["settings"], **vm.compile())
            seed = int(cell["world_seed"])
            w = world.generate_world(params, seed)
            for who in ("nearest", "mvt"):
                if who == "mvt":
                    res = patch_foraging.run("mvt", w, None)
                else:
                    agent = (lm.local_agents().get(who) or REGISTRY[who])()
                    res = sim.run_episode(agent, w, agent_rng=np.random.default_rng([seed, 0]))
                rows += [dict(who=who, name=name, slot=lm.slot_of(name), session_index=lm.slot_of(name), t=float(t), reward=float(r)) for t, _j, _k, r, _tot in res.fruits]
            log(f"{name}: {len(rows)} fruits so far")
    return pd.DataFrame(rows, columns=["who", "name", "slot", "session_index", "t", "reward"])


# --- reading the data ---------------------------------------------------------------------------------------------------------------------------------------------
def load_tables(code, since, agents_path, window, step):
    """(the participants' window rates, the agents' window rates, ids in sorted order, provenance) of the runs of `code` started at or after `since` (finished, and the stopped ones with a completed session)."""
    import human_data
    import learning_measures as lm
    h = human_data.load(exclude=("petertest",))
    ids, runs, stopped = lf.batch(h.participants, code, since)
    if not ids:
        sys.exit(f"no {code} run started at or after {since}")
    who = h.participants.set_index("run_id")["participant"]
    s = h.sessions[(h.sessions["practice"] == 0) & (h.sessions["completed"] == 1) & (h.sessions["experiment"] == code) & h.sessions["run_id"].isin(runs)][["run_id", "session_index", "name"]]
    f = h.fruits.merge(s, on=["run_id", "session_index"])
    f = f.assign(who=f["run_id"].map(who), slot=f["name"].map(lm.slot_of))
    part = rate_table(f[["who", "name", "slot", "session_index", "t", "reward"]], window, step)
    if not Path(agents_path).exists():
        sys.exit(f"{agents_path} is missing: run `learning_efficiency.py agents {code}` first")
    agents = rate_table(pd.read_csv(agents_path), window, step)
    inputs = {str(p.relative_to(ROOT) if p.is_relative_to(ROOT) else p): lf.sha256(p) for p in (ROOT / "ForagingData" / human_data.DB_NAME, Path(agents_path)) if p.exists()}
    git = lambda *a: subprocess.run(["git", "-C", str(ROOT), *a], capture_output=True, text=True).stdout.strip()
    prov = {"code": code, "since": since, "window": window, "step": step, "commit": git("rev-parse", "--short", "HEAD"), "dirty": bool(git("status", "--porcelain", "--untracked-files=no")), "inputs_sha256": inputs,
            "participants": len(ids), "stopped": sorted(stopped)}
    return part, agents, ids, prov


# --- drawing ------------------------------------------------------------------------------------------------------------------------------------------------------
def draw_figure(part, agents, ids, labels, code, mode="paper", stopped=()):
    """One row, a column per complexity; returns (the figure, the table of every participant's fit in every panel)."""
    cfg = plots._style(mode)
    if SVG_TEXT_AS_TEXT:
        plt.rcParams["svg.fonttype"] = "none"
    colour, marker = dict(zip(ids, plots.SERIES)), dict(zip(ids, MARKERS))
    n_slots = int(part["slot"].max()) + 1
    fig, axes = plt.subplots(1, n_slots, figsize=(cfg["width"], cfg["panel_height"] * 0.85 + 0.9), sharex=True, sharey=True, squeeze=False, layout="constrained")
    ms, lw_fit = 2.4 * scale(), 1.2 * scale()
    lines = agent_lines(agents)
    fits = []
    for c in range(n_slots):
        ax = axes[0, c]
        for name, style in (("nearest", plots.STYLES[1]), ("mvt", plots.STYLES[2])):
            if c in lines.get(name, {}):
                a0, b0 = lines[name][c]
                ax.plot([0, DURATION], [a0, a0 + b0 * DURATION], color=REF_INK, lw=1.3 * scale(), ls=style, zorder=4)
        f = part[part["slot"] == c]
        plots.sns.scatterplot(data=f, x="t", y="value", hue="who", style="who", palette=colour, markers=marker, s=DOT_AREA * scale() ** 2, alpha=DOT_ALPHA, linewidth=0, legend=False, ax=ax, zorder=3)
        fits.append(fit.draw_fits(ax, f[f["independent"] == 1], ids, colour, labels, lw_fit, plots._small() * 0.6, session=c + 1))
        ax.set_title(f"{code} complexity {c + 1}", color=TITLE_COLOR)
        plots.sns.despine(ax=ax, top=True, right=True)
        ax.set_xlabel("Time in session (s)")
        ax.set_ylabel("")
    top = max(part["value"].max(), agents["value"].max())
    ticks = [t for t in nice_ticks(0.0, top, n=9) if t >= 0]
    axes[0, 0].set_yticks(ticks)
    axes[0, 0].set_ylim(-0.1, ticks[-1])
    axes[0, 0].set_ylabel(Y_LABEL)
    axes[0, 0].set_xlim(0, DURATION + 5)
    handles = [Line2D([0], [0], color=colour[p], lw=0, marker=marker[p], markersize=ms, markeredgewidth=0) for p in ids]
    handles += [Line2D([0], [0], color=REF_INK, lw=scale(), ls=plots.STYLES[1]), Line2D([0], [0], color=REF_INK, lw=scale(), ls=plots.STYLES[2])]
    texts = [labels[p] for p in ids] + list(LEGEND_TEXT)
    for extra in ((STOPPED_TEXT,) if stopped else ()) + (PANEL_TEXT,):
        handles.append(Line2D([0], [0], lw=0))
        texts.append(extra)
    fig.legend(handles, texts, loc="outside lower center", ncols=5, frameon=False, fontsize=plots._small() * 0.8, handlelength=1.4, columnspacing=1.0, labelspacing=0.3)
    return fig, pd.concat(fits, ignore_index=True)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="command", required=True)
    a = sub.add_parser("agents")
    a.add_argument("codes", nargs="+")
    a.add_argument("--out", default=None, help="default results/learning/agents_<first code>_fruits.csv")
    g = sub.add_parser("figure")
    g.add_argument("--mode", required=True, choices=sorted(plots.MODES))
    g.add_argument("--code", default="PCX")
    g.add_argument("--since", default="2026-12-07T21:30")
    g.add_argument("--window", type=float, default=WINDOW)
    g.add_argument("--step", type=float, default=STEP)
    g.add_argument("--out", default=None, help="path without extension (default figures/learning/efficiency_<code>)")
    g.add_argument("--labels", choices=["anon", "id"], default="anon")
    g.add_argument("--png", action="store_true")
    g.add_argument("--agents", default=None, help="the agents' fruits (default results/learning/agents_<code>_fruits.csv)")
    args = ap.parse_args(argv)
    if args.command == "agents":
        out = Path(args.out) if args.out else LEARNING / f"agents_{args.codes[0]}_fruits.csv"
        out.parent.mkdir(parents=True, exist_ok=True)
        df = agent_fruits(args.codes)
        df.to_csv(out, index=False)
        print(f"{len(df)} fruits -> {out}")
        return
    path = Path(args.agents) if args.agents else LEARNING / f"agents_{args.code}_fruits.csv"
    part, agents, ids, prov = load_tables(args.code, args.since, path, args.window, args.step)
    labels = lf.starred(labels_for(ids, args.labels), prov["stopped"])
    fig, fits = draw_figure(part, agents, ids, labels, args.code, args.mode, prov["stopped"])
    out = Path(args.out) if args.out else FIGURES / f"efficiency_{args.code}"
    out.parent.mkdir(parents=True, exist_ok=True)
    for ext in ("svg", "pdf") + (("png",) if args.png else ()):
        fig.savefig(out.with_suffix("." + ext), bbox_inches="tight")
    part.assign(label=part["who"].map(labels)).to_csv(f"{out}_windows.csv", index=False)
    fits.to_csv(f"{out}_fits.csv", index=False)
    prov.update({"mode": args.mode, "labels": labels, "command": "learning_efficiency.py " + " ".join(argv if argv is not None else sys.argv[1:])})
    Path(f"{out}_provenance.json").write_text(json.dumps(prov, indent=2) + "\n")
    print(f"wrote {out}.svg, .pdf{', .png' if args.png else ''}, _windows.csv, _fits.csv, _provenance.json; {len(ids)} participants")
    print("labels:", ", ".join(f"{lab} = {w}" for w, lab in labels.items()))


if __name__ == "__main__":
    main()
