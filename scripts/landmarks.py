"""Landmarks of a value map: where a participant's knowledge of the map matters (PI, 2026-12-15; plan: docs/RANK_PROBES_PLAN.md). Exploratory.

    from landmarks import Landmarks
    L = Landmarks(grid)         # grid: the map on a regular lattice, shape (G,) * n_features, features scaled to [0, 1]

The finder reads the value array and nothing else, for any number of features (the figures here use n = 2). It reports
  maxima(...)           the local maxima by value, each with its prominence (how far one must descend before reaching a higher peak);
  additive_peak()       the peak of the best additive belief (the sum of the main effects): where an additive learner heads, the decoy of a conjunctive map;
  key_directions(p)     the directions in which value stays highest away from a point (the arms of a plus, a ridge): the gradients that define the map's shape;
  gradient()            the gradient's magnitude over the lattice (steep flanks, edges);
  crossings()           where the ridge's axis (through the summit) crosses the axis-aligned line through the additive peak, one per feature (the ridge against each arm of the additive learner's plus);
  ridge_point(...)      a point along the ridge's crest from the summit;
  relevant()            the policy-relevant region: the union of the high-value region, the neighbourhoods of the prominent maxima and the steep flanks near them (no single metric: each part is a keyword);
  at(points)            the normalised value (0 = the map's lowest, 1 = its highest) of any points, by multilinear interpolation.
Values are normalised by the array's own range, so the finder is scale free.
"""

import numpy as np
from scipy import ndimage


class Landmarks:
    def __init__(self, grid):
        self.R = np.asarray(grid, dtype=float)
        self.n = self.R.ndim
        self.G = self.R.shape[0]
        self.lo = float(self.R.min())
        self.range = float(self.R.max() - self.R.min())
        self.Vn = (self.R - self.lo) / self.range
        self.ax = np.linspace(0.0, 1.0, self.G)
        mu = self.Vn.mean()
        add = np.full(self.Vn.shape, mu)
        for k in range(self.n):
            other = tuple(i for i in range(self.n) if i != k)
            shape = [1] * self.n
            shape[k] = self.G
            add = add + (self.Vn.mean(axis=other) - mu).reshape(shape)
        self.add = add                                                    # the additive part (grand mean plus the main effects), in the same normalised units
        self._peaks = None
        self._mask = None

    # ---- values

    def at(self, points, arr=None):
        arr = self.Vn if arr is None else arr
        p = np.clip(np.asarray(points, dtype=float), 0.0, 1.0) * (self.G - 1)
        return ndimage.map_coordinates(arr, p.reshape(-1, self.n).T, order=1, mode="nearest").reshape(p.shape[:-1])

    def additive_at(self, points):
        return self.at(points, self.add)

    def points_grid(self):
        return np.stack(np.meshgrid(*[self.ax] * self.n, indexing="ij"), axis=-1)

    # ---- maxima

    def _prominence(self, idx, value):
        """Height of `idx` above the highest level at which its connected region still contains a higher cell (the global maximum: above the map's lowest)."""
        if value >= self.Vn.max() - 1e-12:
            return value - float(self.Vn.min())
        structure = np.ones((3,) * self.n)
        lo, hi = float(self.Vn.min()), value
        for _ in range(18):
            mid = 0.5 * (lo + hi)
            labels, _ = ndimage.label(self.Vn >= mid, structure=structure)
            comp = labels == labels[tuple(idx)]
            if (self.Vn[comp] > value + 1e-9).any():
                lo = mid
            else:
                hi = mid
        return value - lo

    def maxima(self, min_prominence=0.05, min_separation=0.12):
        """[{'point', 'value', 'prominence'}] by value, descending; peaks within `min_separation` of a higher one are merged into it."""
        if self._peaks is None:
            size = max(3, (self.G // 12) | 1)
            keep = (self.Vn == ndimage.maximum_filter(self.Vn, size=size, mode="nearest")) & (self.Vn > self.Vn.min() + 0.03)
            cand = sorted((tuple(i) for i in np.argwhere(keep)), key=lambda i: -self.Vn[i])
            out = []
            for idx in cand:
                point = np.array(idx) / (self.G - 1.0)
                if any(np.linalg.norm(point - q["point"]) < min_separation for q in out):
                    continue
                prom = self._prominence(idx, float(self.Vn[idx]))
                if prom >= min_prominence:
                    out.append({"point": point, "value": float(self.Vn[idx]), "prominence": prom})
            self._peaks = out
        return self._peaks

    def summit(self):
        return self.maxima()[0]["point"]

    def additive_peak(self):
        return np.array(np.unravel_index(self.add.argmax(), self.add.shape)) / (self.G - 1.0)

    # ---- gradients

    def gradient(self):
        return np.sqrt(sum(g ** 2 for g in np.gradient(self.Vn))) * (self.G - 1)

    def candidate_directions(self):
        if self.n == 2:
            return [np.array([np.cos(a), np.sin(a)]) for a in np.radians(np.arange(0, 360, 15))]
        out = []
        for i in range(self.n):
            for s in (1.0, -1.0):
                v = np.zeros(self.n)
                v[i] = s
                out.append(v)
            for j in range(i + 1, self.n):
                for si in (1.0, -1.0):
                    for sj in (1.0, -1.0):
                        v = np.zeros(self.n)
                        v[i], v[j] = si, sj
                        out.append(v / np.sqrt(2.0))
        return out

    def _run(self, origin, d, reach):
        room = np.inf
        for k in range(self.n):
            if d[k] > 1e-9:
                room = min(room, (1.0 - origin[k]) / d[k])
            elif d[k] < -1e-9:
                room = min(room, origin[k] / -d[k])
        return min(reach, room)

    def key_directions(self, origin, reach=0.35, count=3, min_angle=40.0, mode="fall"):
        """Directions from `origin`, each (direction, score, the distance it runs inside the cube, name), in two modes.
        'fall' (default): one per feature axis (the sign along which the value falls most, steadily, over `reach`: the arms of a plus, the marginal gradients) followed by the steepest steady fall along a diagonal (the gradient of a conjunction); names 'axis k' and 'diagonal'.
        'crest': the directions along which the value stays highest (the axis of a ridge), best first, each at least `min_angle` degrees from the ones before, up to `count`; name 'crest'."""
        origin = np.asarray(origin, dtype=float)
        rows = []
        for d in self.candidate_directions():
            run = self._run(origin, d, reach)
            if run < (0.3 if mode == "crest" else 0.15):                     # (a ridge's axis needs room to be seen: a short run along a wall would win on a mean over few points)
                continue
            v = self.at(origin + np.linspace(0.0, run, 8)[:, None] * d)
            rows.append((d, run, float(v[0] - v[-1]), bool((np.diff(v) <= 1e-9).all()), float(v[1:].mean())))
        if mode == "crest":
            chosen = []
            for d, run, drop, steady, mean in sorted(rows, key=lambda r: -r[4]):
                if all(np.degrees(np.arccos(np.clip(d @ c[0], -1, 1))) >= min_angle for c in chosen):
                    chosen.append((d, mean, run, "crest"))
                if len(chosen) == count:
                    break
            return chosen
        axis = lambda d: np.abs(d).max() > 0.999
        out = []
        for k in range(self.n):
            side = [r for r in rows if axis(r[0]) and abs(r[0][k]) > 0.999]
            if side:
                d, run, drop, steady, _ = max(side, key=lambda r: (r[3], r[2]))
                out.append((d, drop, run, f"axis {k}"))
        diag = [r for r in rows if np.abs(r[0]).max() <= 0.9]                        # (at least about 26 degrees off every axis)
        if diag:
            d, run, drop, steady, _ = max(diag, key=lambda r: (r[3], r[2]))
            out.append((d, drop, run, "diagonal"))
        return out

    def crest_direction(self, origin=None):
        """The ridge's axis through `origin` (default the summit): the direction along which the value stays highest, signed toward the side on which it falls most (so that a transect along it has something to rank)."""
        o = self.summit() if origin is None else np.asarray(origin, dtype=float)
        d = self.key_directions(o, reach=0.5, count=1, mode="crest")[0][0]
        drops = []
        for sign in (1.0, -1.0):
            run = self._run(o, sign * d, 0.5)
            v = self.at(o + np.linspace(0.0, run, 8)[:, None] * sign * d)
            drops.append(float(v[0] - v[-1]) if run >= 0.2 else -1.0)
        return d if drops[0] >= drops[1] else -d

    def crossings(self, min_distance=0.15, min_value=0.5):
        """[(point, feature k, value)]: where the line through the summit along the ridge meets the line (the other features free) through the additive peak at feature k, kept when inside the cube, at least `min_distance` from the summit and the additive peak, and worth at least `min_value`."""
        S, A, d = self.summit(), self.additive_peak(), self.crest_direction()
        out = []
        for k in range(self.n):
            if abs(d[k]) < 0.3:
                continue
            point = S + (A[k] - S[k]) / d[k] * d
            if point.min() < 0.06 or point.max() > 0.94:                      # (a crossing at the edge of the cube cannot be jittered)
                continue
            v = float(self.at(point[None])[0])
            if np.linalg.norm(point - S) >= min_distance and np.linalg.norm(point - A) >= min_distance and v >= min_value:
                out.append((point, k, v))
        return out

    def ridge_point(self, distance=0.3):
        """The point `distance` from the summit along the ridge's crest (toward the side on which it falls)."""
        S = self.summit()
        d = self.crest_direction()
        return np.clip(S + min(distance, self._run(S, d, distance)) * d, 0.0, 1.0)

    # ---- the policy-relevant region

    def relevant(self, high=0.6, near=0.12, flank=0.3, steep=0.6):
        """Boolean lattice: value at least `high` of the range; within `near` of a prominent maximum; or a steep flank (gradient in the top `1 - steep` share of the mid-value cells) within `flank` of a prominent maximum.
        Each part is a keyword: the definition is to be tuned (there is no single metric)."""
        if self._mask is None:
            pts = self.points_grid()
            dist = np.min([np.linalg.norm(pts - q["point"], axis=-1) for q in self.maxima()], axis=0)
            gm = self.gradient()
            mid = self.Vn >= 0.35
            steep_cut = np.quantile(gm[mid], steep) if mid.any() else np.inf
            self._mask = (self.Vn >= high) | (dist <= near) | (mid & (gm >= steep_cut) & (dist <= flank))
        return self._mask

    def is_relevant(self, points):
        return self.at(points, self.relevant().astype(float)) >= 0.5
