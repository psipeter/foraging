"""Value maps: a session's reward function as a specification over the (shape, colour) plane (docs/SESSION_FACTORS_PLAN.md, milestone 2).

A `ValueMap` is a sum of Gaussian bumps (the one primitive: placeable, stretchable, rotatable), a noise map (flat: the fixed per-fruit SD) and an equaliser (a gain on the whole
map). It serialises to JSON, evaluates on arrays, is described by continuous descriptors (sparsity, effective weights, interaction, nonlinearity, range), and compiles to the
reward fields `world.py` reads (`bumps`) and to the field settings `build_experiment.py` writes. The reward complexity ladder (additive, multiplicative, non-separable) has one
constructor each; the seed draws what a knob does not fix (the corner or centre, the tilt, which feature has the long axis).

`cx2` writes the three CX2 maps of the feature-learning study with the same primitive (a one-feature bump is a bump with a very wide spread along the other feature, a hole a bump of negative height). `diagonal` writes the three picked diagonal maps (2026-12-14) with two optional terms of the bump, `tilt` (the height rises along the bump's long axis) and `flat` (a bump in one feature alone), so that they are exact.
The value map is the expected bush reward before per-fruit noise; moisture never pays. Descriptors are computed on a uniform grid over the unit plane.
"""

import json
from dataclasses import asdict, dataclass, field

import numpy as np

from world import bush_value

GRID = 101


@dataclass(frozen=True)
class Bump:
    """A Gaussian bump (`world.bush_value`'s `bumps`): `width` along the axis turned `angle` degrees from the shape axis, `width_color` along the other (0 = round).
    Two optional terms (PI, 2026-12-14; both 0 / False reproduce the plain bump exactly): `tilt` multiplies the height by max(0, 1 + tilt * u / width), u the offset from the centre along the `width` axis (a bump whose height rises along its long axis); `flat` drops the second axis
    altogether, so the value depends only on u (a Gaussian in one feature, constant along the other; the spread `width_color` is ignored)."""
    center_shape: float = 0.5
    center_color: float = 0.5
    width: float = 0.2
    width_color: float = 0.0
    angle: float = 0.0
    height: float = 1.0
    tilt: float = 0.0
    flat: bool = False

    @classmethod
    def from_asset(cls, b):
        """A bump from one entry of a session's reward function (the serialized, camel-case names)."""
        return cls(b["centerShape"], b["centerColor"], b["width"], b.get("widthColor") or 0.0, b.get("angle", 0.0), b["height"], float(b.get("tilt") or 0.0), bool(b.get("flat")))


@dataclass(frozen=True)
class ValueMap:
    bumps: tuple
    noise: dict = field(default_factory=lambda: {"type": "flat", "sd": 0.6})      # the fixed per-fruit SD; no other type is compiled yet (path B)
    equaliser: dict = field(default_factory=lambda: {"type": "gain", "value": 1.0})  # a transform of the map: only a gain so far (docs/SESSION_FACTORS_PLAN.md, 7.3)

    def to_dict(self):
        return {"bumps": [asdict(b) for b in self.bumps], "noise": self.noise, "equaliser": self.equaliser}

    def to_json(self):
        return json.dumps(self.to_dict(), sort_keys=True)

    @classmethod
    def from_dict(cls, d):
        return cls(tuple(Bump(**b) for b in d["bumps"]), d["noise"], d["equaliser"])

    @classmethod
    def from_json(cls, text):
        return cls.from_dict(json.loads(text))

    def transposed(self):
        """The mirror of the map about the line shape = colour: every bump's centre and spreads swap between the two features (an axis-aligned bump swaps its two widths, a turned one is turned to 90 degrees minus its angle).
        Gini, interaction and nonlinearity are unchanged (the counterbalance of which feature dominates: `counterbalance.py`)."""
        def flip(b):
            if b.flat or b.tilt != 0.0:                                    # the general rule (the bump's own width axis turned to 90 degrees minus its angle); u, the tilt and the flat axis go with it
                return Bump(b.center_color, b.center_shape, b.width, b.width_color, 90.0 - b.angle, b.height, b.tilt, b.flat)
            if b.angle == 0.0:
                return Bump(b.center_color, b.center_shape, b.width_color or b.width, b.width if b.width_color else 0.0, 0.0, b.height)
            return Bump(b.center_color, b.center_shape, b.width, b.width_color, 90.0 - b.angle, b.height)
        return ValueMap(tuple(flip(b) for b in self.bumps), self.noise, self.equaliser)

    def is_self_mirror(self, tol=1e-6):
        """True when `transposed` leaves the map as it is: every bump axis-aligned, round or lying on the diagonal (the same centre coordinate and spread along shape and colour): a round Gaussian in the corner (1, 1)."""
        return all(b.angle == 0.0 and not b.flat and b.tilt == 0.0 and abs(b.center_shape - b.center_color) < tol and abs(b.width - (b.width_color or b.width)) < tol for b in self.bumps)

    def reflected_colour(self):
        """The map reflected in colour (colour -> 1 - colour; a turned bump is turned the other way): Gini, interaction and nonlinearity are unchanged."""
        return ValueMap(tuple(Bump(b.center_shape, 1.0 - b.center_color, b.width, b.width_color, -b.angle, b.height, b.tilt, b.flat) for b in self.bumps), self.noise, self.equaliser)

    def mirror(self):
        """The map of a mirror session (`<code>_M<n>`): the transposed map (shape and colour swapped), or, for a map that equals its own transpose (a round corner Gaussian: the copy would be the same session), the map reflected
        in colour (the corner (1, 1) becomes (1, 0)), so that the copy is another map of the same complexity (PI, 2026-12-08)."""
        return self.reflected_colour() if self.is_self_mirror() else self.transposed()

    def gain(self):
        if self.equaliser["type"] != "gain":
            raise NotImplementedError(f"equaliser {self.equaliser['type']!r} is not built")
        return float(self.equaliser["value"])

    def compile(self):
        """The `load_session` overrides that make `world.py` generate this map: {"reward_function": ..., "reward_std": ...}."""
        if self.noise["type"] != "flat":
            raise NotImplementedError(f"noise {self.noise['type']!r} needs path B (the world generator draws a flat SD)")
        gain = self.gain()
        bumps = [{"centerShape": b.center_shape, "centerColor": b.center_color, "width": b.width, "widthColor": b.width_color, "angle": b.angle, "height": gain * b.height, "tilt": b.tilt, "flat": b.flat} for b in self.bumps]
        return {"reward_function": {"bumps": bumps}, "reward_std": float(self.noise["sd"])}

    def fields(self):
        """The SessionConfig field settings (serialized names, dotted paths) that give a session this map: what a design module passes on to `build_experiment.py`."""
        compiled = self.compile()
        out = {"rewardStd": compiled["reward_std"], "rewardFunction.bumps.Array.size": len(self.bumps)}
        for i, b in enumerate(compiled["reward_function"]["bumps"]):
            out.update({f"rewardFunction.bumps.Array.data[{i}].{name}": value for name, value in b.items()})
        return out

    def describe(self):
        """What a session's logged design (`designJson`) says of its reward: the map and its descriptors."""
        return {"value_map": self.to_dict(), "value_map_descriptors": {k: round(v, 4) for k, v in self.descriptors().items()}}

    def evaluate(self, shape, color):
        """The map at (shape, colour) (arrays broadcast), by the same function the generator calls."""
        return bush_value(self.compile()["reward_function"], np.asarray(shape, float), np.asarray(color, float))

    def grid(self, n=GRID):
        """(axis, R) with R[i, j] = the map at shape axis[i], colour axis[j]."""
        axis = np.linspace(0.0, 1.0, n)
        return axis, self.evaluate(axis[:, None], axis[None, :])

    def descriptors(self, n=GRID):
        return descriptors(*self.grid(n))


# --------------------------------------------------------------------------------------------------
# Descriptors
# --------------------------------------------------------------------------------------------------

def gini(values):
    """Gini coefficient of the non-negative `values` (0 = all equal, towards 1 = everything in one place); 0 for an all-zero array."""
    v = np.sort(np.clip(np.ravel(values), 0.0, None))
    total = v.sum()
    if total <= 0.0:
        return 0.0
    n = len(v)
    return float(2.0 * np.sum(np.arange(1, n + 1) * v) / (n * total) - (n + 1.0) / n)


def _unexplained(r, fit):
    """The share of R's variance a fit leaves unexplained (1 - R^2); 0 for a constant map."""
    total = float(np.sum((r - r.mean()) ** 2))
    return 0.0 if total <= 1e-12 else float(np.sum((r - fit) ** 2) / total)


LOG_FLOOR = 0.01        # the log is taken where the map is at least this share of its maximum (a Gaussian's tail has no information left)


def log_interaction(r):
    """1 - R^2 of the best f(shape) + g(colour) fit to log R, over the cells where R >= LOG_FLOOR * max: 0 for a map that is a product of a function of each feature
    (a Gaussian whose axes are the features' axes, the wide corner one of the additive rung included), above 0 when the features are coupled in the product too (a turned Gaussian). The additive
    and the multiplicative rung are therefore told apart by the raw `interaction` (near 0 for additive), not by this one. 0 for a map with no positive cells."""
    n = r.shape[0]
    rows, cols = np.nonzero(r >= LOG_FLOOR * r.max()) if r.max() > 0 else (np.array([], int), np.array([], int))
    if len(rows) < 3:
        return 0.0
    y = np.log(r[rows, cols])
    design = np.zeros((len(y), 2 * n))
    design[np.arange(len(y)), rows] = 1.0
    design[np.arange(len(y)), n + cols] = 1.0
    return _unexplained(y, design @ np.linalg.lstsq(design, y, rcond=None)[0])


def descriptors(axis, r):
    """The continuous descriptors of the map `r` on the grid `axis` x `axis` (docs/SESSION_FACTORS_PLAN.md, 3)."""
    gs, gc = np.gradient(r, axis, axis)
    ms, mc = float(np.mean(np.abs(gs))), float(np.mean(np.abs(gc)))
    additive = r.mean(axis=1, keepdims=True) + r.mean(axis=0, keepdims=True) - r.mean()            # the least-squares f(shape) + g(colour) on a full grid
    s, c = np.meshgrid(axis, axis, indexing="ij")
    design = np.column_stack([np.ones(r.size), s.ravel(), c.ravel()])
    plane = (design @ np.linalg.lstsq(design, r.ravel(), rcond=None)[0]).reshape(r.shape)
    return {"gini": gini(r), "fraction_above_half_max": float(np.mean(r >= 0.5 * r.max())) if r.max() > 0 else 0.0,
            "effective_weight_shape": ms, "effective_weight_color": mc, "effective_weight_total": ms + mc, "shape_share": ms / (ms + mc) if ms + mc > 0 else 0.5,
            "interaction": _unexplained(r, additive), "log_interaction": log_interaction(r), "nonlinearity": _unexplained(r, plane),
            "min": float(r.min()), "max": float(r.max()), "mean": float(r.mean()), "range": float(r.max() - r.min())}


# --------------------------------------------------------------------------------------------------
# The ladder: one constructor per rung. `scale` is about the best bush's pay; the seed draws the nuisance.
# --------------------------------------------------------------------------------------------------

def wide_corner(corner=(1.0, 1.0), shape_share=0.5, base=0.7, scale=4.0, std=0.6):
    """The additive rung: a wide Gaussian in a `corner` of the plane (a corner coordinate 1 means that feature pays more when higher, 0 when lower). Its spreads are `base` at the
    geometric mean, unequal along the two axes (spread ratio ((1 - share) / share) ** 0.5, an approximation) so that about `shape_share` of the slope lies on shape: the share the descriptors
    measure is `shape_share` 0.71 for a request of 0.75, 0.58 for 0.6. Its raw `interaction` stays below 0.04 over `shape_share` 0.3 to 0.7; a wider `base` is closer to a plane and lower in range."""
    ws, wc = round(base * ((1.0 - shape_share) / shape_share) ** 0.25, 4), round(base * (shape_share / (1.0 - shape_share)) ** 0.25, 4)       # (rounded: a session asset stores them as float32)
    return ValueMap((Bump(float(corner[0]), float(corner[1]), ws, wc, 0.0, scale),), {"type": "flat", "sd": std})


def additive(seed, scale=4.0, shape_share=0.5, base=0.7, std=0.6):
    """`wide_corner` with the nuisance drawn from the seed: the corner (so each feature's direction) and which feature carries `shape_share`."""
    rng = np.random.default_rng(seed)
    corner, swap = rng.integers(0, 2, size=2), bool(rng.integers(2))
    return wide_corner(corner, 1.0 - shape_share if swap else shape_share, base, scale, std)


def gaussian(center_shape=0.5, center_color=0.5, across=0.2, aspect=1.0, angle=0.0, scale=4.0, std=0.6):
    """The core primitive as a map: a Gaussian placed at the centre, `across` its short axis and `aspect` times that along its long axis (`Bump.width` is the long one), turned `angle` degrees from the shape axis,
    `scale` high. Its separability is a matter of its parameters (`descriptors`): axis-aligned (angle 0 or 90) it is multiplicative (`log_interaction` 0, whatever the
    centre and aspect); turned it is not separable (`log_interaction` grows with the angle and the aspect); wide, in a corner or along an edge, it approaches an additive map."""
    return ValueMap((Bump(center_shape, center_color, across * aspect, across, angle, scale),), {"type": "flat", "sd": std})


def multiplicative(seed, scale=4.0, across=0.2, aspect=3.0, std=0.6):
    """A stretched Gaussian whose axes are the features' axes (a product of one bump per feature): the seed draws the centre and which feature has the long axis."""
    rng = np.random.default_rng(seed)
    return gaussian(float(rng.uniform(0.35, 0.65)), float(rng.uniform(0.35, 0.65)), across, aspect, float(rng.choice([0.0, 90.0])), scale, std)


def nonseparable(seed, scale=4.0, across=0.2, aspect=3.0, std=0.6):
    """The same Gaussian turned (25 to 65 degrees either way): rotation alone is the difference to `multiplicative`; the seed draws the centre and the tilt."""
    rng = np.random.default_rng(seed)
    angle = float(rng.uniform(25.0, 65.0) * rng.choice([-1.0, 1.0]))
    return gaussian(float(rng.uniform(0.35, 0.65)), float(rng.uniform(0.35, 0.65)), across, aspect, angle, scale, std)


# --------------------------------------------------------------------------------------------------
# The CX2 maps (the feature-learning study, PI 2026-12-10): three maps of rising conjunction, written with the one primitive
# --------------------------------------------------------------------------------------------------

RIDGE_SPREAD = 50.0       # the spread of a one-feature bump along the other feature: over the unit plane it varies by 0.005% (a Gaussian bump, not a new primitive: `world.bush_value` and `RewardBump.Evaluate` need no change)
CX2_MAPS = ("easy", "medium", "hard")


def ridge(feature, centre, width, height=1.0):
    """A bump that depends on one feature alone (a Gaussian in `feature`, "shape" or "colour", constant along the other): a plus is two of them. Heights may be negative (a hole, summed with the others)."""
    if feature == "shape":
        return Bump(centre, 0.5, width, RIDGE_SPREAD, 0.0, height)
    if feature == "colour":
        return Bump(0.5, centre, RIDGE_SPREAD, width, 0.0, height)
    raise ValueError(f"feature must be 'shape' or 'colour', not {feature!r}")


def cx2(name, peak=6.0, std=0.6):
    """A CX2 map (`cx2_maps.py` is the harness's own copy: `test_value_maps.py` checks that the two agree up to a constant): a sum of bumps whose highest bush pays `peak` at gain 1.
    easy    an off-centre plus, two one-feature bumps (shape near 0.3, colour near 0.7), shape twice colour: separable
    medium  an equal plus with a hole (a round bump of negative height) at its crossing: main effects and a conjunction; the best bush is four-way tied, one on each side of the hole
    hard    two round bumps at opposite interior corners, a tall narrow one at (0.2, 0.8) and a short wide one (70% of its height) at (0.8, 0.2): conjunction almost alone
    The map has no baseline: its lowest bush pays a little above 0, the constant the harness's maps scale away (the variance shares are the same)."""
    if name == "easy":
        bumps = [ridge("shape", 0.3, 0.2, 2.0), ridge("colour", 0.7, 0.2, 1.0)]
    elif name == "medium":
        axis = np.linspace(0.0, 1.0, GRID)
        plus = np.exp(-0.5 * ((axis[:, None] - 0.3) / 0.2) ** 2) + np.exp(-0.5 * ((axis[None, :] - 0.7) / 0.2) ** 2)
        span = float(plus.max() - plus.min())                                    # the plus has range 1 before the hole is cut: the hole (height 0.8) is then 80% of the plus's range
        bumps = [ridge("shape", 0.3, 0.2, 1.0 / span), ridge("colour", 0.7, 0.2, 1.0 / span), Bump(0.3, 0.7, 0.12, 0.0, 0.0, -0.8)]
    elif name == "hard":
        bumps = [Bump(0.2, 0.8, 0.16, 0.0, 0.0, 1.0), Bump(0.8, 0.2, 0.26, 0.0, 0.0, 0.7)]
    else:
        raise ValueError(f"unknown CX2 map {name!r}: one of {', '.join(CX2_MAPS)}")
    raw = ValueMap(tuple(bumps), {"type": "flat", "sd": std})
    scale = float(peak) / float(raw.grid(201)[1].max())                       # the 201-point grid holds every tied best bush of the maps (multiples of 0.005)
    return ValueMap(tuple(Bump(b.center_shape, b.center_color, b.width, b.width_color, b.angle, round(b.height * scale, 6)) for b in bumps), {"type": "flat", "sd": std})


# --------------------------------------------------------------------------------------------------
# The diagonal maps (PI, 2026-12-14): a one-feature bump on each feature plus a tilted diagonal ridge, written exactly with the tilt and flat terms of the bump
# --------------------------------------------------------------------------------------------------

DIAGONAL_PARAMS = {   # the picked maps (PI, 2026-12-14; searched by `cx2_additive_diagonal.py`, picked in `cx2_diag_grid.py`): f(shape) + g(colour) + a diagonal ridge, see `cx2_maps.diagonal_function`
    "diag_easy": {"a_s": 0.648537696149634, "s0": 0.3287953493418878, "w_s": 0.27005367038939176, "a_c": 0.6974485349294122, "c0": 0.801762643797865, "w_c": 0.27880867098683404, "kind": 'anti', "offset": 0.2506238629355269, "w_d": 0.13931437214326134, "amp": 0.3945618277939043, "t0": 0.10690784332698433, "w_t": 0.17812705900192327, "grad": 0.23360054755607185},
    "diag_medium": {"a_s": 0.0314013565965211, "s0": 0.40238861029494, "w_s": 0.17394634483007232, "a_c": 0.3442081141686497, "c0": 0.18973627832799944, "w_c": 0.25377380467659105, "kind": 'main', "offset": 0.02626073902207532, "w_d": 0.13581692434931603, "amp": 0.4124579269605262, "t0": 0.25161408891775344, "w_t": 0.4100547212335707, "grad": 0.3722996867185018},
    "diag_hard": {"a_s": 0.7237276226920452, "s0": 0.22760095985203277, "w_s": 0.2610809158552847, "a_c": 0.6468586575156156, "c0": 0.7832325028542144, "w_c": 0.21078555210757466, "kind": 'main', "offset": 0.29586881598968645, "w_d": 0.13459811666076738, "amp": 1.3209211879237124, "t0": 0.0548516360030169, "w_t": 0.4205532060847522, "grad": -0.47259971928161093},
}
DIAGONAL_MAPS = tuple(DIAGONAL_PARAMS)


def diagonal_bumps(p):
    """The three bumps of a diagonal map (parameters as in `DIAGONAL_PARAMS`), heights unscaled: a flat bump in shape, a flat bump in colour (its width axis turned 90 degrees onto colour), and the ridge, a bump turned +-45 degrees whose
    `width` (along the ridge) and `width_color` (across it) are the ridge's spreads, centred where the ridge's axis crosses its taper, and tilted by the gradient along the ridge. Exact: the map is the sum of these (up to a constant, as every map here: no baseline)."""
    root2 = float(np.sqrt(2.0))
    if p["kind"] == "main":                         # across = (shape - colour - offset) / sqrt 2, along = (shape + colour - 1) / sqrt 2
        centre, angle = ((1.0 + p["offset"] + p["t0"] * root2) / 2.0, (1.0 - p["offset"] + p["t0"] * root2) / 2.0), 45.0
    else:                                           # across = (shape + colour - 1 - offset) / sqrt 2, along = (shape - colour) / sqrt 2
        centre, angle = ((1.0 + p["offset"] + p["t0"] * root2) / 2.0, (1.0 + p["offset"] - p["t0"] * root2) / 2.0), -45.0
    return [Bump(p["s0"], 0.5, p["w_s"], 0.0, 0.0, p["a_s"], 0.0, True), Bump(0.5, p["c0"], p["w_c"], 0.0, 90.0, p["a_c"], 0.0, True),
            Bump(centre[0], centre[1], p["w_t"], p["w_d"], angle, p["amp"], p["grad"], False)]


def diagonal(name, peak=6.0, std=0.6):
    """A diagonal map (`cx2_maps.diagonal_function` is the harness's numeric copy: `test_value_maps.py` checks that the two agree up to a constant and a scale): a sum of bumps whose highest bush pays `peak` at gain 1, no baseline."""
    if name not in DIAGONAL_PARAMS:
        raise ValueError(f"unknown diagonal map {name!r}: one of {', '.join(DIAGONAL_MAPS)}")
    bumps = diagonal_bumps(DIAGONAL_PARAMS[name])
    scale = float(peak) / float(ValueMap(tuple(bumps)).grid(201)[1].max())
    return ValueMap(tuple(Bump(b.center_shape, b.center_color, b.width, b.width_color, b.angle, round(b.height * scale, 9), b.tilt, b.flat) for b in bumps), {"type": "flat", "sd": std})


# --------------------------------------------------------------------------------------------------
# Calibration: the Gaussian that has a stated sparsity and complexity, and the gain that equalises the points earnable
# --------------------------------------------------------------------------------------------------

SEARCH_GRID = 41          # the grid of the search (the final map is checked on GRID)
ALIGNED_LOG_MAX = 0.05    # an axis-aligned map has a log interaction at most this (0 up to rounding), a rotated one at least ROTATED_LOG_MIN
ROTATED_LOG_MIN = 0.10
SEARCH = {"de_maxiter": 60, "de_popsize": 12, "nm_maxiter": 150}        # the effort of `calibrate_map` (a test lowers it)


MULTIPLICATIVE_SHARE_OF_CAP = 0.9                       # the multiplicative rung asks for this share of the interaction an axis-aligned Gaussian of that Gini can reach: as interactive as that family gets
ALIGNED_CAP = ((0.2, 0.06), (0.4, 0.12), (0.6, 0.21), (0.8, 0.37))        # what an axis-aligned Gaussian can reach, by Gini (docs/SESSION_FACTORS_PLAN.md, the reachable region)
NONSEPARABLE_INTERACTION = 0.4                          # the interaction asked of the non-separable rung unless a cell says otherwise
CLASS_KLASS = {"additive": "corner", "multiplicative": "aligned", "nonseparable": "rotated", "round": "round", "stretched": "stretched"}      # the family each rung of the ladder is searched in


CORNER_STRETCHES = (1.0, 2.0, 3.0)                      # the additive rung's Gaussian is round or stretched 2:1 or 3:1 (PI, 2026-11-17); the long axis (shape or colour) is a nuisance


def corner_aspect(stretch, long_shape):
    """The ratio of the shape width to the colour width of a stretched corner Gaussian: `stretch` times longer along shape when `long_shape`, else along colour."""
    return float(stretch) if long_shape else 1.0 / float(stretch)


def aligned_cap(gini):
    return float(np.interp(gini, [g for g, _ in ALIGNED_CAP], [c for _, c in ALIGNED_CAP]))


def default_interaction(name, gini):
    """The interaction asked of a rung of the ladder at a Gini: additive None (the smallest its corner allows), multiplicative a share of what an aligned map can reach, non-separable 0.4."""
    return {"additive": None, "multiplicative": MULTIPLICATIVE_SHARE_OF_CAP * aligned_cap(gini), "nonseparable": NONSEPARABLE_INTERACTION, "round": None, "stretched": None}[name]


def _gaussian_from(x, rotated, scale, std):
    centre_shape, centre_color, across, aspect = x[:4]
    return gaussian(float(centre_shape), float(centre_color), float(across), float(aspect), float(x[4]) if rotated else 0.0, scale, std)


def calibrate_map(gini, interaction, klass="aligned", scale=4.0, std=0.6, tol=(0.02, 0.02), share=(0.25, 0.75), seed=0, corner=(1.0, 1.0), aspect=1.0, center=(0.0, 1.0), at=(0.5, 0.5), angle=(15.0, 75.0)):
    """The Gaussian map whose Gini is `gini` and raw interaction `interaction` (each within `tol`), found by a search over the family of `gaussian` (a centre anywhere (or within `center`: one (lowest, highest) for both coordinates, or one for shape and one for colour), a short axis 0.05 to 1.5,
    an aspect 1 to 6, and for `klass` "rotated" an angle within `angle` (default 15 to 75 degrees; positive turns the long axis from the shape axis towards colour: (40, 50) a diagonal, which gives a compact map of aspect about 2 at an interaction of 0.4, where the full range can return a long thin ridge reaching the edges); "aligned" maps have axes along the features, a log interaction of 0, and are additive or multiplicative according to
    the interaction asked: near 0 additive, larger multiplicative). Both features must pay: the share of the slope on shape lies within `share`. Raises ValueError, naming the closest map found,
    when the pair is not reachable (`map_region.py` shows the region). `klass` "corner" is the additive rung proper: the Gaussian centred exactly on a corner of the plane (`corner`, each coordinate 0 or 1:
    that feature pays more when it is higher (1) or lower (0)), so both features pay monotonically; its widths have the ratio `aspect` (shape over colour; `corner_aspect`) and their size is solved for the Gini; the interaction and the shape share are what that gives (`interaction` is ignored). The gain is not touched: `scale` is the peak and the equaliser (`solve_gain`) sets the level afterwards."""
    from scipy.optimize import differential_evolution, minimize
    rotated = klass == "rotated"
    at_corner = klass in ("corner", "round", "stretched")
    if at_corner:                                                                 # "round": a symmetric Gaussian centred exactly at `at` (shape, colour); "stretched": the same stretched by `aspect` (shape width over colour width, axes on the features)
        centre, aspect = {"corner": (corner, aspect), "round": (at, 1.0), "stretched": (at, aspect)}[klass]
        build = lambda x: ValueMap((Bump(float(centre[0]), float(centre[1]), float(x[0]) * aspect ** 0.5, float(x[0]) / aspect ** 0.5, 0.0, scale),), {"type": "flat", "sd": std})
        bounds = [(0.08, 3.0)] if klass == "corner" else [(0.05, 1.5)]            # the one width left once the centre and the aspect are fixed: the Gini decides it
    else:
        build = lambda x: _gaussian_from(x, rotated, scale, std)
        ranges = (center, center) if np.ndim(center) == 1 else center
        bounds = [tuple(float(x) for x in ranges[0]), tuple(float(x) for x in ranges[1]), (0.05, 1.5), (1.0, 6.0)] + ([tuple(float(x) for x in angle)] if rotated else [])
    if at_corner:                                                                 # one width left once the aspect is fixed: the Gini decides it, the interaction and shares follow
        from scipy.optimize import brentq
        best = build([brentq(lambda w: build([w]).descriptors()["gini"] - gini, *bounds[0], xtol=1e-5)])
        d = best.descriptors()
        if abs(d["gini"] - gini) > tol[0]:
            raise ValueError(f"no {klass} Gaussian at {tuple(centre)} of aspect {aspect:.2f} with Gini {gini}: the closest has Gini {d['gini']:.3f}")
        return best

    def loss(x, n):
        d = build(x).descriptors(n)
        penalty = (60.0 * max(0.0, share[0] - d["shape_share"], d["shape_share"] - share[1])) ** 2
        penalty += (10.0 * (max(0.0, ROTATED_LOG_MIN - d["log_interaction"]) if rotated else max(0.0, d["log_interaction"] - ALIGNED_LOG_MAX))) ** 2
        if interaction is None:                                                  # the smallest interaction the Gini allows: the Gini first, then the interaction pushed down
            return 100.0 * ((d["gini"] - gini) / tol[0]) ** 2 + d["interaction"] / tol[1] + penalty
        return ((d["gini"] - gini) / tol[0]) ** 2 + ((d["interaction"] - interaction) / tol[1]) ** 2 + penalty

    found = differential_evolution(loss, bounds, args=(SEARCH_GRID,), seed=seed, maxiter=SEARCH["de_maxiter"], popsize=SEARCH["de_popsize"], tol=1e-6, polish=False)
    found = minimize(loss, found.x, args=(GRID,), method="Nelder-Mead", bounds=bounds, options={"maxiter": SEARCH["nm_maxiter"], "xatol": 1e-4, "fatol": 1e-6})
    best = build(found.x)
    d = best.descriptors()
    if abs(d["gini"] - gini) > tol[0] or (interaction is not None and abs(d["interaction"] - interaction) > tol[1]) or not share[0] - 0.01 <= d["shape_share"] <= share[1] + 0.01:
        raise ValueError(f"no {klass} Gaussian with Gini {gini} and interaction {interaction} (within {tol}, shape share {share}): the closest has Gini {d['gini']:.3f}, interaction {d['interaction']:.3f}, share {d['shape_share']:.2f}")
    return best


def map_proxies(valuemap, quantile=0.9):
    """The proxies for the points earnable that need nothing but the map (uniform feature plane): the mean and the median bush value, the mean per-fruit pay (the rounding and the clamp at 0 of
    `max(0, round(N(R, sd)))` included, the sum over the whole points the noise can give) and the `quantile` of the bush values (what a good forager collects)."""
    _, r = valuemap.grid()
    sd = float(valuemap.noise["sd"])
    z = np.arange(0, int(np.ceil(r.max() + 6.0 * sd)) + 2)
    from math import erf, sqrt
    cdf = np.vectorize(erf)((z[None, :] + 0.5 - r.reshape(-1, 1)) / (sd * sqrt(2.0))) * 0.5 + 0.5        # P(rounded draw <= z), the clamp at 0 puts the mass below 0.5 on 0
    pmf = np.diff(np.concatenate([np.zeros((cdf.shape[0], 1)), cdf], axis=1), axis=1)
    return {"mean_bush_value": float(r.mean()), "median_bush_value": float(np.median(r)), "mean_fruit_pay": float((pmf * z[None, :]).sum(axis=1).mean()),
            f"q{int(100 * quantile)}_bush_value": float(np.quantile(r, quantile))}


LADDER = {"additive": additive, "multiplicative": multiplicative, "nonseparable": nonseparable}


def main():
    import argparse
    ap = argparse.ArgumentParser(description="Descriptors of the ladder's value maps.")
    ap.add_argument("--seeds", type=int, default=5)
    args = ap.parse_args()
    for name, make in LADDER.items():
        rows = [make(seed).descriptors() for seed in range(args.seeds)]
        print(f"{name}: " + ", ".join(f"{k} {np.mean([r[k] for r in rows]):.3f}±{np.std([r[k] for r in rows]):.3f}" for k in ("gini", "interaction", "log_interaction", "nonlinearity", "shape_share", "mean", "max")))


if __name__ == "__main__":
    main()
