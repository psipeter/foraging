"""The simulated participants of the CX2 test-sensitivity harness (spec: docs/CX2_SENSITIVITY_SPEC.md; PI, 2026-12-10): a belief about the value map, and the beliefs each goal has to tell apart.

A participant is (belief, noise level sigma, replicate). The belief is a function B(shape, colour) on the unit plane, built from the true map's ANOVA terms (`value_composition.decompose`):
    R = mu + f(shape) + g(colour) + h(shape, colour)
    truth        mu + f + g + h                 additive     mu + f + g                partial(lam)   mu + f + g + lam h
    shape_heavy(k)  mu + k f + g + h            colour_heavy(k)  mu + f + k g + h       (both rescaled about their mean to the truth's SD: a participant who weighs the features differently still
                                                                                          uses the whole value range, so the weights are not read off the spread of their values; PI, 2026-12-10)
    displaced(d, direction)  the truth moved by d (shape, colour) along one of eight directions (edge values held)
Noise is not part of a belief: a tool adds an independent draw of sd sigma x (the map's SD over the unit plane) to every query (`cx2_tools`).
A goal is a *contrast*: the set of candidate beliefs a tool must tell apart, at one error size (displacement d, weight factor k, partial level lam).
"""

import numpy as np

import value_composition as vc

SIGMAS = (0.1, 0.25, 0.5)            # participant noise, in units of the map's SD
REPS = 20                            # simulated participants per (candidate, sigma)
DIRECTIONS = tuple((np.cos(a), np.sin(a)) for a in np.arange(8) * np.pi / 4)
GOALS = ("region", "weights", "conjunction")
SIZES = {"region": (0.1, 0.2, 0.3), "weights": (1.25, 1.5), "conjunction": (0.25, 0.5, 0.75)}
MIDDLE = {"region": 0.2, "weights": 1.5, "conjunction": 0.5}            # the error size drawn in the figures
NOT_APPLICABLE = {("hard", "weights")}                                  # a map whose main effects are about 0 has no weights to tell apart
NULL = {("easy", "conjunction")}                                       # no conjunction in the map: every candidate is the same belief, accuracy must sit at chance


class Belief:
    """A value function on the unit plane stored on the 101 x 101 grid, evaluated at any points by bilinear interpolation (points outside the plane are held at the edge)."""

    def __init__(self, grid):
        self.grid = np.asarray(grid, dtype=float)

    def __call__(self, points):
        p = np.clip(np.asarray(points, dtype=float), 0.0, 1.0) * (vc.GRID - 1)
        i0 = np.minimum(p[..., 0].astype(int), vc.GRID - 2)
        j0 = np.minimum(p[..., 1].astype(int), vc.GRID - 2)
        u, v = p[..., 0] - i0, p[..., 1] - j0
        g = self.grid
        return (g[i0, j0] * (1 - u) * (1 - v) + g[i0 + 1, j0] * u * (1 - v) + g[i0, j0 + 1] * (1 - u) * v + g[i0 + 1, j0 + 1] * u * v)


class Terms:
    """The true map and its ANOVA terms, each a `Belief`, and the scale of the noise (the map's SD)."""

    def __init__(self, fn):
        r = fn(vc.S, vc.C)
        f, g, h, _ = vc.decompose(r)
        self.r = r
        self.mu = float(r.mean())
        self.F, self.G, self.H = (np.broadcast_to(x, r.shape).copy() for x in (f, g, h))
        self.value = Belief(r)
        self.f, self.g, self.h = Belief(self.F), Belief(self.G), Belief(self.H)
        self.sd = float(r.std())
        self.sd_f, self.sd_g = float(self.F.std()), float(self.G.std())

    def combine(self, kf=1.0, kg=1.0, kh=1.0):
        return Belief(self.mu + kf * self.F + kg * self.G + kh * self.H)

    def rescaled(self, belief):
        """The belief with the true map's SD about its own mean."""
        g = belief.grid
        return Belief(g.mean() + (g - g.mean()) * self.sd / g.std())

    def displaced(self, d, direction):
        s, c = vc.S - d * direction[0], vc.C - d * direction[1]
        return Belief(self.value(np.stack([s, c], axis=-1)))


def candidates(terms, goal, size):
    """{name: Belief}: the candidate beliefs of a goal at one error size. 'truth' is always present."""
    if goal == "region":
        out = {"truth": terms.value}
        out.update({f"shift{k}": terms.displaced(size, direction) for k, direction in enumerate(DIRECTIONS)})
        return out
    if goal == "weights":
        return {"truth": terms.value, "shape_heavy": terms.rescaled(terms.combine(kf=size)), "colour_heavy": terms.rescaled(terms.combine(kg=size))}
    if goal == "conjunction":
        return {"truth": terms.value, "additive": terms.combine(kh=0.0), "partial": terms.combine(kh=size)}
    raise ValueError(f"unknown goal {goal!r}")


def contrasts():
    """[(goal, size)] in the order the tables use."""
    return [(goal, size) for goal in GOALS for size in SIZES[goal]]


def applies(map_name, goal):
    return (map_name, goal) not in NOT_APPLICABLE


def is_null(map_name, goal):
    return (map_name, goal) in NULL


def seed_of(*parts):
    """A stable integer seed from names and numbers (not Python's salted hash)."""
    import zlib
    return zlib.crc32("|".join(str(p) for p in parts).encode())
