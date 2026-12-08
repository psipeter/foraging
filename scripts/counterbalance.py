"""Counterbalance of which feature dominates the value map (PI and the lab's PI, 2026-12-02).

Every participant is in group A or B. Down the whole progression (TUT, PCX S1-3, PSC S1-3, in that fixed order; PSP S1-3 followed until 2026-12-04, when sparsity was disabled) the dominant feature of the value map alternates from session to session:
group A shape, colour, shape, ...; group B colour, shape, colour, ... The **dominant** feature is the one the map is narrower along (the value changes faster along it); a map with no such
feature (round, or a 45 degree diagonal) is *neutral* and only has its peak mirrored. A group's session is the base realised cell (`<code>_S<n>`) or its **transposed** copy (`<code>_M<n>`,
`ValueMap.transposed`: shape and colour swapped everywhere), whichever has the dominant feature the group's pattern asks for (a neutral session: B the base, A the copy).
The transposition keeps Gini, interaction and nonlinearity, the world seed, the gain and the tile layout; only the features trade places.

    ./venv/bin/python scripts/counterbalance.py check        # the alternation, read from the built session assets
    ./venv/bin/python scripts/counterbalance.py figure [out.png]   # the ten maps of both groups
"""

import sys
from pathlib import Path

import numpy as np

import world
import figure_paths

SEQUENCE = [("TUT", 1)] + [(code, n) for code in ("PCX", "PSC") for n in (1, 2, 3)]          # (PSP, sparsity, is disabled: design/PSP.py ENABLED, 2026-12-04; it came after PSC, so no other session moves)
GROUPS = ("A", "B")
NEUTRAL_RATIO = 1.15            # spreads along the two features within 15 percent of each other: no dominant feature


def spreads(bump):
    """(spread along shape, spread along colour) of a bump (`width` along the axis turned `angle` degrees from the shape axis, `width_color` along the other; 0 = round)."""
    w, wc = float(bump["width"]), float(bump.get("widthColor") or bump.get("width_color") or 0.0) or float(bump["width"])
    th = np.radians(float(bump.get("angle") or 0.0))
    return float(np.hypot(w * np.cos(th), wc * np.sin(th))), float(np.hypot(w * np.sin(th), wc * np.cos(th)))


def dominant(bumps):
    """'shape' or 'colour' (the feature the map is narrower along), or None for a neutral map. `bumps` as the session's reward function lists them (camel-case keys) or `value_maps.Bump` fields."""
    ss, sc = 0.0, 0.0
    for b in bumps:
        b = b if isinstance(b, dict) else b.__dict__
        key = {"widthColor": b.get("widthColor", b.get("width_color"))}
        a, c = spreads({**b, **key})
        ss, sc = ss + a, sc + c
    if max(ss, sc) / min(ss, sc) < NEUTRAL_RATIO:
        return None
    return "shape" if ss < sc else "colour"


def target(group, position):
    """The dominant feature a group's pattern asks for at a position of SEQUENCE (A starts with shape)."""
    return ("shape", "colour")[(position + (group == "B")) % 2]


def pick(group, position, base_dominance):
    """'S' (the base cell) or 'M' (its transposed copy) for a group at a position, given the base cell's dominant feature (None = neutral)."""
    if base_dominance is None:
        return "S" if group == "B" else "M"
    return "S" if base_dominance == target(group, position) else "M"


def names(code, n, group, base_dominance):
    return f"{code}_{pick(group, SEQUENCE.index((code, n)), base_dominance)}{n}"


def check():
    ok = True
    for group in GROUPS:
        row = []
        for i, (code, n) in enumerate(SEQUENCE):
            kinds = {}
            for kind in "SM":
                try:
                    kinds[kind] = world.load_session(f"{code}_{kind}{n}")
                except FileNotFoundError:
                    kinds[kind] = None
            base = kinds["S"]
            dom = dominant(base.reward_function["bumps"]) if base is not None else None
            name = names(code, n, group, dom)
            p = world.load_session(name)
            got = dominant(p.reward_function["bumps"])
            want = target(group, i)
            neutral = dom is None
            good = neutral or got == want
            ok &= good
            row.append(f"{name}:{'-' if got is None else got[0]}{'' if good else '!'}")
        print(f"group {group}:", " ".join(row))
    print("alternation holds" if ok else "ALTERNATION BROKEN")
    return 0 if ok else 1


def figure(out):
    """The ten sessions' maps of both groups in two rows (a contour at half the peak over the map; the dominant feature in each title)."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    import value_maps
    fig, axes = plt.subplots(2, len(SEQUENCE), figsize=(2.1 * len(SEQUENCE), 4.9), sharex=True, sharey=True, layout="constrained", squeeze=False)
    for row, group in enumerate(GROUPS):
        for col, (code, n) in enumerate(SEQUENCE):
            base = world.load_session(f"{code}_S{n}")
            name = names(code, n, group, dominant(base.reward_function["bumps"]))
            bumps = tuple(value_maps.Bump(b["centerShape"], b["centerColor"], b["width"], b["widthColor"], b.get("angle", 0.0), b["height"]) for b in world.load_session(name).reward_function["bumps"])
            axis, field = value_maps.ValueMap(bumps).grid()
            ax = axes[row, col]
            ax.imshow(field.T, origin="lower", extent=(0, 1, 0, 1), cmap="Blues", vmin=0, vmax=9)
            ax.contour(axis, axis, field.T, levels=[0.5 * field.max()], colors="k", linewidths=0.8)
            dom = dominant([b.__dict__ for b in bumps])
            ax.set_title(f"{name}\n{'neutral' if dom is None else dom + '-dominant'}", fontsize=8)
            ax.set_aspect("equal")
            if col == 0:
                ax.set_ylabel(f"group {group}\ncolour", fontsize=8)
            if row == 1:
                ax.set_xlabel("shape", fontsize=8)
    Path(out).parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out, dpi=100)
    print(out)


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "figure":
        figure(sys.argv[2] if len(sys.argv) > 2 else str(figure_paths.figure_path("value_maps", "counterbalance_maps.png")))
    else:
        sys.exit(check())
