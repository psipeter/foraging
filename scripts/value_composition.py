"""Value Composition: what a value map is made of (PI, 2026-12-09; cut to the decomposition 2026-12-10).

    ./venv/bin/python scripts/value_composition.py describe PCX_S1 PCX_S2 ...                               (the composition of shipped sessions' maps)

A map R(shape, colour) on the unit plane is split into its main effects and what is left (a functional ANOVA under the uniform measure, which is the distribution of the world's bushes: the pool is an even cover of the plane):
    R = mean + f(shape) + g(colour) + h(shape, colour)       f, g the row and column means minus the mean; h the interaction (zero for an additive map)
f, g and h are orthogonal, so the variance of R is exactly V_f + V_g + V_h. The composition is that split as shares (w_shape, w_color, w_conjunction in the CX2 figures), with two derived numbers:
    omega        V_f / (V_f + V_g)        the weighting: how much of the main-effect variance lies on shape (0.5 equal; the amplitude ratio sd_f / sd_g is `amp_ratio`)
    interaction  V_h / (V_f + V_g + V_h)   the separability: 0 additive; it is `value_maps.descriptors`' `interaction` (1 - R^2 of the best additive fit)
Composition depends on the map alone: no test, no learner. The CX2 maps (`cx2_maps.py`) and the test harness (`cx2_pool.py`) use it; the constructor and the 24-map suite that built maps with a chosen composition
(ramps and bumps, `build`, `suite`; 2026-12-09) were removed on 2026-12-10, since the CX2 maps are written directly (DECISIONS, "The CX2 maps and the test battery"). Exploratory: nothing is recorded in the results database.
"""

import argparse
from pathlib import Path
import sys

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))

GRID = 101
AX = np.linspace(0.0, 1.0, GRID)
S, C = np.meshgrid(AX, AX, indexing="ij")


def decompose(r):
    """(f, g, h, shares) of a grid r[shape, colour] on the uniform plane: f and g the row- and column-mean profiles (shapes (n, 1) and (1, n)), h the interaction (n, n), shares the variance shares (shape, colour, interaction)."""
    mu = r.mean()
    f = r.mean(axis=1, keepdims=True) - mu
    g = r.mean(axis=0, keepdims=True) - mu
    h = r - mu - f - g
    v = np.array([np.mean(f ** 2), np.mean(g ** 2), np.mean(h ** 2)])
    return f, g, h, (v / v.sum() if v.sum() > 1e-15 else np.full(3, np.nan))


def composition(r):
    """The composition of the map on the grid `r[shape, colour]` (any map: a CX2 map, a shipped session's): the variances and shares of f, g, h, omega, interaction, the amplitude ratio and the descriptors of its range."""
    from value_maps import gini
    f, g, h, share = decompose(r)
    vf, vg, vh = float(np.mean(f ** 2)), float(np.mean(g ** 2)), float(np.mean(h ** 2))
    i, j = np.unravel_index(int(np.argmax(r)), r.shape)
    return {"var_f": vf, "var_g": vg, "var_h": vh, "share_f": float(share[0]), "share_g": float(share[1]), "share_h": float(share[2]),
            "omega": vf / (vf + vg) if vf + vg > 1e-15 else 0.5, "interaction": float(share[2]), "amp_ratio": float(np.sqrt(vf / vg)) if vg > 1e-15 else float("inf"),
            "mean": float(r.mean()), "min": float(r.min()), "max": float(r.max()), "gini": gini(r), "fraction_above_half_max": float(np.mean(r >= 0.5 * r.max())) if r.max() > 0 else 0.0,
            "peak_shape": float(AX[i]), "peak_colour": float(AX[j])}


def session_fn(name):
    """A shipped session's value map as a function (shape, colour) -> value, in the session's own points (the gain included)."""
    import value_maps
    import world
    sess = world.load_session(name)
    bumps = tuple(value_maps.Bump(b["centerShape"], b["centerColor"], b["width"], b["widthColor"], b.get("angle", 0.0), b["height"]) for b in sess.reward_function["bumps"])
    return value_maps.ValueMap(bumps).evaluate


def of_session(name):
    """The composition of a shipped session's value map (by `value_maps.ValueMap` on the same grid)."""
    return composition(session_fn(name)(S, C))


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("cmd", choices=["describe"])
    ap.add_argument("sessions", nargs="*")
    a = ap.parse_args(argv)
    for name in a.sessions or ["PCX_S1", "PCX_S2", "PCX_S3"]:
        c = of_session(name)
        print(f"{name}: shape {100 * c['share_f']:.0f}%  colour {100 * c['share_g']:.0f}%  interaction {100 * c['share_h']:.0f}%  omega {c['omega']:.2f}  amp_ratio {c['amp_ratio']:.2f}  gini {c['gini']:.2f}")


if __name__ == "__main__":
    main()
