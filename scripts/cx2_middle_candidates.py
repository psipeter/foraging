"""Candidate middle-rung maps for CX2 (PI, 2026-12-14): an additive learner should tell the good parts of the map from the bad, but only a conjunctive learner should find the region of the peak, and the rule behind that should be definable (no random hotspot).

    ./venv/bin/python scripts/cx2_middle_candidates.py [--out figures/value_maps/cx2_middle_candidates]

Every family is a short rule over (shape s, colour c) on the unit plane, scaled 0 to 1. Per candidate the table gives
    w_conj          the ANOVA share of the shape x colour conjunction (`value_composition.composition`)
    add_r           the correlation of the best additive map (row means + column means) with the truth: how well the good and bad parts can be told apart without the conjunction
    add_score       the game's top-k score (k = 8, 9 x 9 grid over 0.05 to 0.95, grid mean as baseline, floored at 0) of an additive learner that knows the additive map exactly
    add_best        the true value of the additive map's best bush, as a share of the peak
    basin           the share of the plane within 10% of the peak (the region a participant has to find; resolution)
    edge            the distance of the peak to the nearest edge
Exploratory: numerical maps only, nothing is compiled to the game. Writes `<out>.png` and `<out>_summary.txt`.
"""

import argparse
from pathlib import Path

import numpy as np

import cx2_maps
import figure_paths
import value_composition as vc

b, unit = cx2_maps.bump, cx2_maps.unit
S, C = vc.S, vc.C
NODES = np.linspace(0.05, 0.95, 9)
K = 8


def tilt_xor(tilt, short_height=0.7):
    """Rule: reward sits on a diagonal pair of (shape, colour) corners (the conjunction), plus a main effect: higher colour is better."""
    def f(s, c):
        return unit(b(s, 0.2, 0.16) * b(c, 0.8, 0.16) + short_height * b(s, 0.8, 0.26) * b(c, 0.2, 0.26) + tilt * c)
    return f


def trade_off_ridge(offset, along=0.3, across=0.12):
    """Rule: shape and colour trade off (value depends on shape + colour = const); the peak is at `offset` along that ridge, off the centre, so the best mix is not the middle."""
    def f(s, c):
        u, v = (s + c - 1.0) / np.sqrt(2), (c - s) / np.sqrt(2)
        return unit(b(u, 0.0, across) * b(v, offset, along))
    return f


def reversal(main, flip=0.15):
    """Rule: colour is good (a main effect); the preferred shape flips with colour (high shape for high colour, low shape for low colour), so only the conjunction says which shape."""
    def f(s, c):
        return unit(main * b(c, 0.75, 0.25) + np.tanh((s - 0.5) / flip) * np.tanh((c - 0.5) / flip))
    return f


def gated_plus(gate=0.12, hole=0.0):
    """Rule: colour matters only where shape is high (a gate), shape always matters (a plus whose colour arm exists only on one side), no hole."""
    def f(s, c):
        g = 1.0 / (1.0 + np.exp(-(s - 0.5) / gate))
        return unit(b(s, 0.7, 0.2) + g * b(c, 0.7, 0.15) * 1.0 - hole)
    return f


def ring_with_phase(radius=0.3, width=0.1, phase=np.pi / 4, depth=0.5):
    """Rule: the good bushes are intermediate on both features at once (a ring about the centre, 'neither extreme'), brightest toward one direction `phase`."""
    def f(s, c):
        x, y = s - 0.5, c - 0.5
        r, th = np.hypot(x, y), np.arctan2(y, x)
        return unit(b(r, radius, width) * (1.0 + depth * np.cos(th - phase)))
    return f


def ramped_plus(width=0.12, ramp_s=0.8, ramp_c=0.8, arm_c_weight=1.0):
    """Rule: a plus whose arms rise away from the crossing (the value grows along each arm, saturating before the edge), so the best bushes are at the arm ends; an additive learner learns 'higher on both features' and lands in the off-arm corner."""
    def f(s, c):
        up_s = 0.35 + 0.65 / (1.0 + np.exp(-(s - 0.6) / 0.12))
        up_c = 0.35 + 0.65 / (1.0 + np.exp(-(c - 0.55) / 0.12))
        return unit(ramp_s * b(c, 0.5, width) * up_s + arm_c_weight * ramp_c * b(s, 0.5, width) * up_c)
    return f


def wide_tilt_xor(tilt, width=0.22, short_height=0.8):
    """Tilted XOR with wide lobes (a basin a participant can resolve)."""
    def f(s, c):
        return unit(b(s, 0.25, width) * b(c, 0.75, width) + short_height * b(s, 0.75, width) * b(c, 0.25, width) + tilt * c)
    return f


def soft_xor(kappa, wf=0.2, wg=0.2, ratio=1.0, tilt=0.0):
    """Rule: either feature in its good range pays, both together pay less: v = f(s) + ratio g(c) - kappa (1 + ratio) f g (kappa 0 is the additive plus, 1 the exclusive-or), with a small tilt toward high colour to break ties. The 'hole' at the crossing is as wide as the arms, set by the rule rather than by a separate parameter."""
    def f(s, c):
        fs, gc = b(s, 0.3, wf), b(c, 0.7, wg)
        return unit(fs + ratio * gc - kappa * (1.0 + ratio) * fs * gc + tilt * c)
    return f


def tapered_xor(kappa, ratio=0.85, wf=0.2, wg=0.2, taper=0.3):
    """Soft XOR whose arms fade away from the middle of the map (arm strength a Gaussian of the other feature, centred off the hole), so the arms end inside the map and the best bush is the rim of the hole on the stronger side."""
    def f(s, c):
        fs, gc = b(s, 0.3, wf), b(c, 0.7, wg)
        t_c, u_s = b(c, 0.55, taper), b(s, 0.5, taper)
        return unit(fs * t_c + ratio * gc * u_s - kappa * (1.0 + ratio) * fs * gc * np.sqrt(t_c * u_s))
    return f


def current():
    return cx2_maps.medium


def candidates():
    out = {"current: plus + hole": current()}
    for t in (0.3, 0.6, 1.0):
        out[f"tilted XOR, tilt {t}"] = tilt_xor(t)
    for off in (0.15, 0.25):
        for al in (0.25, 0.35):
            out[f"trade-off ridge, peak {off} along, spread {al}"] = trade_off_ridge(off, along=al)
    for m in (0.6, 1.0):
        out[f"reversal, main effect {m}"] = reversal(m)
    for w in (0.1, 0.15):
        out[f"ramped plus, arm width {w}"] = ramped_plus(w)
    for t in (0.2, 0.4, 0.7):
        out[f"wide tilted XOR, tilt {t}"] = wide_tilt_xor(t)
    for kappa in (0.6, 0.8, 1.0):
        for ratio, tilt in ((1.0, 0.0), (0.8, 0.1)):
            out[f"soft XOR kappa {kappa}, arm ratio {ratio}, tilt {tilt}"] = soft_xor(kappa, ratio=ratio, tilt=tilt)
    for kappa in (0.5, 0.65, 0.8):
        for taper in (0.25, 0.4):
            out[f"tapered XOR kappa {kappa}, taper {taper}"] = tapered_xor(kappa, taper=taper)
    out["gated plus"] = gated_plus()
    out["ring, brightest toward high colour"] = ring_with_phase(phase=np.pi / 2)
    return out


def score(true_nodes, picked, k=K):
    """The game's top-k score: (sum of the picked true values - k x mean) / (sum of the best k - k x mean), floored at 0."""
    best = np.sort(true_nodes)[-k:].sum() - k * true_nodes.mean()
    return float(max(0.0, (true_nodes[picked].sum() - k * true_nodes.mean()) / best))


def measure(fn):
    r = fn(S, C)
    comp = vc.composition(r)
    add = r.mean(1, keepdims=True) + r.mean(0, keepdims=True) - r.mean()
    i, j = np.unravel_index(add.argmax(), r.shape)
    node_true = fn(*np.meshgrid(NODES, NODES, indexing="ij")).ravel()
    node_true = (node_true - r.min()) / (r.max() - r.min())
    ni = np.argmin(np.abs(vc.AX[:, None] - NODES[None]), axis=0)
    add_nodes = np.array([add[a, c] for a in ni for c in ni])
    pk = np.unravel_index(r.argmax(), r.shape)
    return {"w": (comp["share_f"], comp["share_g"], comp["share_h"]), "add_r": float(np.corrcoef(add.ravel(), r.ravel())[0, 1]), "add_score": score(node_true, np.argsort(-add_nodes)[:K]),
            "add_best": float(r[i, j] / r.max()), "basin": float((r >= 0.9 * r.max()).mean()), "edge": float(min(min(vc.AX[pk[0]], 1 - vc.AX[pk[0]]), min(vc.AX[pk[1]], 1 - vc.AX[pk[1]]))), "ties": int((r >= r.max() - 1e-9).sum())}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--out", default=str(figure_paths.figure_path("value_maps", "cx2_middle_candidates")))
    a = ap.parse_args(argv)
    cands = candidates()
    lines = ["candidate middle rungs (the rows to look at: add_r high, add_score low, w_conj about 0.15 to 0.4, one interior peak, a basin big enough to resolve)",
             f"{'candidate':52s} {'w_shape/colour/conj':20s} add_r  add_score  add_best  basin  edge  ties"]
    for name, fn in cands.items():
        m = measure(fn)
        lines.append(f"{name:52s} {m['w'][0]:.2f}/{m['w'][1]:.2f}/{m['w'][2]:.2f}        {m['add_r']:.2f}   {m['add_score']:.2f}       {m['add_best']:.2f}     {m['basin']:.3f}  {m['edge']:.2f}  {m['ties']}")
    text = "\n".join(lines)
    Path(str(a.out) + "_summary.txt").write_text(text + "\n")
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    n = len(cands)
    cols = 4
    fig, axes = plt.subplots(-(-n // cols), cols, figsize=(3.2 * cols, 3.3 * -(-n // cols)), squeeze=False)
    for ax, (name, fn) in zip(axes.ravel(), cands.items()):
        r = fn(S, C)
        ax.imshow(r.T, origin="lower", extent=(0, 1, 0, 1), cmap=plt.matplotlib.colors.ListedColormap(cx2_maps.COLORS) if False else "Blues", vmin=0, vmax=1)
        ax.contour(vc.AX, vc.AX, r.T, levels=[0.5, 0.9], colors="white", linewidths=0.8)
        ax.set_title(name, fontsize=7)
        ax.set_xticks([0, 0.5, 1])
        ax.set_yticks([0, 0.5, 1])
    for ax in axes.ravel()[n:]:
        ax.set_axis_off()
    fig.tight_layout()
    fig.savefig(str(a.out) + ".png", dpi=150)
    print(text)
    print(str(a.out) + ".png")


if __name__ == "__main__":
    main()
