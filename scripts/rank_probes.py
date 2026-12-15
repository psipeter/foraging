"""Rank-4 probes: four bushes, ranked best to worst, each built from the map's landmarks to answer one question about the learned value function (PI, 2026-12-15; plan: docs/RANK_PROBES_PLAN.md). Exploratory.

    from landmarks import Landmarks
    from rank_probes import peak_set, transect, flank, rectangle
    probe = peak_set(Landmarks(grid), rng)

A probe knows only the landmarks (`landmarks.Landmarks`): nothing here reads a map's parameters. Every item is jittered off the exact landmark (no leakage), items stay in the cube, no two are closer than SEP, and every pair of items
has a true gap of at least GAP of the map's range, except the ties a probe declares on purpose (a plateau: `ties`; the payout already leaves out pairs closer than the tie tolerance).
  peak_set    the high regions of the map (the summit, the additive learner's peak, other maxima; flanks of the summit when the map has one peak) and a low reference.
  transect    four points along a key gradient (an arm of a plus, a ridge), from the peak outward.
  flank       two high points on a plateau (a declared tie), the steep flank below it and the floor: the extent of the good region (not used in the CX2 plan: see docs/RANK_PROBES_PLAN.md).
  rectangle   the four corners of a rectangle in two features, chosen so that an additive belief's order and the true order differ most.
`Probe.implied()` lists the six implied pairs with the true gap and whether an additive belief orders them the same way.
"""

from dataclasses import dataclass, field

import numpy as np

GAP = 0.07                    # least true gap of two items, in shares of the map's range
SEP = 0.10                    # least distance of two items
JIT = 0.03                    # jitter off a landmark
LO, HI = 0.02, 0.98
NEAR_MAX = 0.93               # a point worth at least this share of the range is "near the absolute maximum": it is jittered more (leakage: its exact place would give the maximum away)
JIT_NEAR = (0.05, 0.09)
APART = 0.05                  # least distance between items of different probes of one occasion (so that the drawn points do not sit on one another)


@dataclass
class Probe:
    kind: str
    purpose: str
    items: np.ndarray                              # (4, n)
    roles: list
    true: np.ndarray                               # (4,) normalised true values
    additive: np.ndarray                           # (4,) the additive belief's values
    ties: list = field(default_factory=list)       # [(i, j)] pairs declared a tie
    note: str = ""

    def implied(self):
        """[(i, j, true gap (i minus j), additive belief agrees on the order, tie)] over the six pairs."""
        out = []
        for i in range(4):
            for j in range(i + 1, 4):
                gap = float(self.true[i] - self.true[j])
                out.append((i, j, gap, bool(gap * (self.additive[i] - self.additive[j]) > 0), (i, j) in self.ties))
        return out


def _inside(x):
    return bool((np.asarray(x) >= LO).all() and (np.asarray(x) <= HI).all())


def _jitter(x, rng, scale=JIT):
    v = rng.normal(size=len(x))
    return np.asarray(x) + rng.uniform(0.0, scale) * v / np.linalg.norm(v)


def _jit(L, p, rng, base=JIT):
    """Jitter off a landmark: a radius up to `base`, or `JIT_NEAR` (more) when the point is worth at least NEAR_MAX of the range."""
    p = np.asarray(p, dtype=float)
    radius = rng.uniform(*JIT_NEAR) if L.at(p[None])[0] >= NEAR_MAX else rng.uniform(0.0, base)
    v = rng.normal(size=len(p))
    return p + radius * v / np.linalg.norm(v)


def _clear(items, avoid):
    """True when no item is within APART of a point of `avoid` (the items of the probes placed before in the occasion)."""
    if avoid is None or len(avoid) == 0:
        return True
    return bool(np.linalg.norm(items[:, None] - np.asarray(avoid)[None], axis=-1).min() >= APART)


def _well_spread(items):
    d = np.linalg.norm(items[:, None] - items[None], axis=-1) + np.eye(len(items))
    return d.min() >= SEP


def _gaps_ok(vals, ties=()):
    for i in range(len(vals)):
        for j in range(i + 1, len(vals)):
            if (i, j) not in ties and abs(vals[i] - vals[j]) < GAP:
                return False
    return True


def _probe(L, kind, purpose, items, roles, ties=(), note=""):
    items = np.asarray(items, dtype=float)
    return Probe(kind, purpose, items, list(roles), L.at(items), L.additive_at(items), list(ties), note)


def _perp(u, rng):
    v = rng.normal(size=len(u))
    v = v - (v @ u) * u
    return v / np.linalg.norm(v)


# ---- peaks and decoys

def peak_set(L, rng, names=("shape", "colour"), roles=None, low_near=None, away_from=None, avoid=None):
    """Three regions and a low reference. By default the regions are, in the order tried, the summit, the additive peak (if at least 0.12 from the summit) and the other maxima, and a map with fewer than three gets flanks of the summit at a distance of 0.12 to 0.22.
    `roles` names the three regions instead, from 'summit', 'additive peak (decoy)', 'local peak', 'ridge crossing' (where the ridge meets the additive learner's arm; a point 0.3 along the ridge when there is none): a probe without the summit tests the lesser regions.
    `low_near` (a point) draws the low reference within 0.14 of it, `away_from` (an earlier peak set) sends the flanks in directions at least 60 degrees from that probe's flanks."""
    pk = L.maxima()
    S, A = pk[0]["point"], L.additive_peak()
    avail = {"summit": S, "additive peak (decoy)": A}
    if len(pk) > 1:
        avail["local peak"] = pk[1]["point"]
    cross = L.crossings()
    avail["ridge crossing"] = cross[0][0] if cross else L.ridge_point()
    if roles is not None:
        pool = [(name, avail[name]) for name in roles]
    else:
        pool = [("summit", S)]
        if np.linalg.norm(A - S) >= 0.12:
            pool.append(("additive peak (decoy)", A))
        pool += [("local peak", q["point"]) for q in pk[1:]]
    low_zone = np.argwhere(L.Vn <= 0.25) / (L.G - 1.0)
    if low_near is not None:                                  # the lower half of the cells within 0.14 of the point (at most 0.55 of the range)
        cells = np.argwhere(np.linalg.norm(L.points_grid() - np.asarray(low_near), axis=-1) <= 0.14)
        vals_ = L.Vn[tuple(cells.T)]
        low_zone = cells[vals_ <= min(0.55, np.median(vals_))] / (L.G - 1.0)
    dirs = L.candidate_directions()
    if away_from is not None:
        before = [(it - S) / np.linalg.norm(it - S) for it, role in zip(away_from.items, away_from.roles) if role.startswith("flank")]
        dirs = [d for d in dirs if all(np.degrees(np.arccos(np.clip(d @ b, -1, 1))) >= 60.0 for b in before)] or dirs
    for attempt in range(3000):
        wide = JIT * (1 + attempt // 600)                     # (a landmark already used by an earlier probe is jittered wider, to stand clear of its points)
        if len(pool) > 3:
            pick = [0] + list(rng.choice(range(1, len(pool)), 2, replace=False))
            chosen = [pool[i] for i in pick]
        else:
            chosen = list(pool)
        while len(chosen) < 3:
            chosen.append(("flank of the summit", S + rng.uniform(0.12, 0.22) * dirs[rng.integers(len(dirs))]))
        low = low_zone[rng.integers(len(low_zone))]
        items = np.array([_jit(L, p, rng, wide) for _, p in chosen] + [low])
        if not (_inside(items) and _well_spread(items) and _clear(items, avoid) and L.is_relevant(items[:3]).all()):
            continue
        vals = L.at(items)
        if _gaps_ok(vals) and vals[3] < vals[:3].min() - GAP and np.linalg.norm(items[:3] - low, axis=1).min() >= 0.2:
            names_ = [r[0] for r in chosen] + ["low reference"]
            if "summit" not in names_:
                purpose = "The lesser regions, without the global maximum: the local peak, the additive learner's peak and a point along the ridge. Reads how the secondary regions are ordered, which shows what a participant who has not found the summit, or who holds a decoy, believes; the low reference anchors the noise floor."
            elif "ridge crossing" in names_:
                purpose = "Regions along the ridge: the global maximum, the additive learner's peak, a point where the ridge crosses the additive learner's arm and a low point. Reads whether the ridge is known away from its summit and how it ranks against the additive peak."
            elif any("decoy" in n or "local" in n for n in names_):
                purpose = "Peaks and decoys: which high region is best? Reads whether the participant heads for the true summit or for another maximum (the additive learner's peak, a local peak); the low reference anchors the noise floor."
            else:
                purpose = "Summit and its flanks: does the participant know how value falls away from the peak in different directions? The low reference anchors the noise floor."
            return _probe(L, "peaks", purpose, items, names_)
    raise RuntimeError("no peak set found")


# ---- gradients

def transect(L, rng, origin="summit", which=0, names=("shape", "colour"), avoid=None):
    """Four points along the `which`-th key direction (`Landmarks.key_directions`: 0 .. n-1 the feature axes, n the diagonal; or "ridge": along the crest, toward the side on which the value falls) from the summit (or the additive peak), from the peak outward: the true values fall at every step by at least 0.05 and in total by at least 0.2."""
    o = L.summit() if origin == "summit" else L.additive_peak()
    if which == "ridge":
        d = L.crest_direction(o)
        run, dname = L._run(o, d, 0.5), "ridge"
    else:
        dirs = L.key_directions(o, reach=0.5)
        d, _, run, dname = dirs[min(which, len(dirs) - 1)]
    for attempt in range(3000):
        stage = attempt // 1000                                                       # (a flat-topped map needs smaller steps between points: relaxed after 1000 and 2000 attempts)
        min_step, min_total = (0.05, 0.04, 0.03)[stage], (0.2, 0.15, 0.1)[stage]
        t0, step = rng.uniform(0.0, (0.08, 0.15, 0.2)[stage]), rng.uniform(0.06, 0.2)
        if t0 + 3 * step > run:
            continue
        base = o + (t0 + step * np.arange(4))[:, None] * d
        items = np.array([_jit(L, p + rng.uniform(0.0, 0.015) * _perp(d, rng), rng, 0.015 * (1 + stage)) for p in base])
        if not (_inside(items) and _well_spread(items) and _clear(items, avoid) and L.is_relevant(items[:2]).all()):
            continue
        vals = L.at(items)
        if (-np.diff(vals) >= min_step).all() and vals[0] - vals[3] >= min_total:
            what = f"the {names[int(dname.split()[1])]} axis" if dname.startswith("axis") else ("the ridge" if dname == "ridge" else "the diagonal")
            purpose = (f"Gradient along {what}: four points from the global maximum out along the ridge's crest. Reads whether the ridge's taper is known (how value changes along it, not across it)." if dname == "ridge" else
                       f"Gradient along {what}: four points from the peak outward. Reads whether the direction in which value falls is known, and whether it falls at the rate the map does.")
            return _probe(L, "transect", purpose, items, [f"step {k}" for k in range(4)], note=what + (" (small steps: the map is flat-topped here)" if stage else ""))
    raise RuntimeError("no transect found")


# ---- edge and plateau

def flank(L, rng):
    """Two high points that are about equal (the plateau: a declared tie), a point on the steep flank below them and a point on the floor."""
    gm = L.gradient()
    mid = (L.Vn >= 0.4) & (L.Vn <= 0.7) & L.relevant()
    cut = np.quantile(gm[mid], 0.5)
    cand = np.argwhere(mid & (gm >= cut))
    grads = np.gradient(L.Vn)
    for attempt in range(4000):
        crest_min = 0.8 if attempt < 2500 else 0.7
        idx = tuple(cand[rng.integers(len(cand))])
        g = np.array([gr[idx] for gr in grads])
        if np.linalg.norm(g) < 1e-9:
            continue
        u = -g / np.linalg.norm(g)
        E = np.array(idx) / (L.G - 1.0)
        perp = _perp(u, rng)
        c1 = E - rng.uniform(0.1, 0.22) * u + rng.uniform(0.0, 0.1) * perp
        c2 = E - rng.uniform(0.1, 0.22) * u - rng.uniform(0.08, 0.16) * perp
        fl = _jitter(E, rng, 0.02)
        floor = E + rng.uniform(0.12, 0.28) * u
        items = np.array([c1, c2, fl, floor])
        if not (_inside(items) and _well_spread(items)):
            continue
        v = L.at(items)
        if v[0] >= crest_min and v[1] >= crest_min and abs(v[0] - v[1]) <= 0.06 and v[0] - v[2] >= GAP and v[1] - v[2] >= GAP and v[2] - v[3] >= GAP and v[3] <= 0.3:
            purpose = "Edge of the good region: two high points on the plateau (about equal), a point on the steep flank and a point on the floor. Reads whether the extent of the good region is known; the plateau pair is a near-tie, expected to be ranked at random."
            return _probe(L, "flank", purpose, items, ["plateau", "plateau", "flank", "floor"], ties=[(0, 1)])
    raise RuntimeError("no flank probe found")


# ---- interaction

def rectangle(L, rng, features=(0, 1), names=("shape", "colour"), other_rects=None, avoid=None):
    """The four corners (low, low), (high, low), (low, high), (high, high) of a rectangle in `features` (the other features held at the summit), chosen among 30000 random rectangles for the disagreement of the additive and true orders (the number of the six pairs it orders
    oppositely) and then the size of the interaction contrast, with every corner pair clearly apart in true value, jittered off the exact rectangle (which also breaks the exact diagonal rule of additive beliefs: the probe is scored by likelihood)."""
    i, j = features
    S = L.summit()
    N = 30000
    sides = rng.uniform(0.15, 0.5, (N, 2))
    lows = rng.uniform(0.04, 0.96, (N, 2))
    ok = (lows + sides <= HI).all(axis=1)
    lows, sides = lows[ok], sides[ok]
    highs = lows + sides
    corners = np.empty((len(lows), 4, L.n))
    corners[:] = S
    for k, (a, b) in enumerate(((0, 0), (1, 0), (0, 1), (1, 1))):
        corners[:, k, i] = (lows, highs)[a][:, 0]
        corners[:, k, j] = (lows, highs)[b][:, 1]
    vt, va = L.at(corners), L.additive_at(corners)
    pair_idx = [(a, b) for a in range(4) for b in range(a + 1, 4)]
    gaps = np.stack([np.abs(vt[:, a] - vt[:, b]) for a, b in pair_idx], axis=1)
    discord = np.stack([(((vt[:, a] - vt[:, b]) * (va[:, a] - va[:, b]) <= 0) & (np.abs(vt[:, a] - vt[:, b]) >= 0.12) & (np.abs(va[:, a] - va[:, b]) >= 0.05)).astype(float) for a, b in pair_idx], axis=1).sum(axis=1)       # (decisive disagreements: a clear true gap against an additive belief that also takes a side)
    contrast = np.abs(vt[:, 0] + vt[:, 3] - vt[:, 1] - vt[:, 2])
    relevant = np.stack([L.is_relevant(corners[:, k]) for k in range(4)], axis=1).sum(axis=1) >= 3
    good = (gaps.min(axis=1) >= GAP) & relevant & (vt.mean(axis=1) >= 0.4)
    if other_rects:
        for c in other_rects:
            good &= np.linalg.norm(corners.mean(axis=1) - c.mean(axis=0), axis=1) >= 0.1
    idx = np.flatnonzero(good)
    if not len(idx):
        raise RuntimeError("no rectangle found")
    top = idx[np.argsort(-(discord[idx] + contrast[idx]))[:30]]
    for attempt in range(300):
        c = corners[rng.choice(top)]
        items = np.array([_jit(L, p, rng, 0.02 * (1 + attempt // 100)) for p in c])
        if not (_inside(items) and _clear(items, avoid)):
            continue
        vals = L.at(items)
        if _gaps_ok(vals):
            probe = _probe(L, "rectangle", "", items, ["low, low", "high, low", "low, high", "high, high"])
            n_dis = sum((not agree) and abs(gap) >= 0.12 and abs(probe.additive[i] - probe.additive[j]) >= 0.05 for i, j, gap, agree, tie in probe.implied())
            probe.purpose = (f"Interaction rectangle ({names[i]} x {names[j]}): four corners of a rectangle. Reads additive against conjunctive learning: the additive and true orders clearly differ on {n_dis} of the six pairs." if n_dis >= 2 else
                             f"Interaction rectangle ({names[i]} x {names[j]}), a control: the map has almost no interaction here, so an additive learner and the truth rank it alike; a participant who ranks it otherwise is adding structure that is not there.")
            return probe
    raise RuntimeError("no rectangle found")
