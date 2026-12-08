"""grid_schedule: every session's plan keeps the schedule, the peak walk and the orientation rules, and fits the map."""
import numpy as np
import pytest

import dense_grid as d
import grid_schedule as g

SESSIONS = [f"{c}_S{k}" for c in ("PCX", "PSC") for k in (1, 2, 3)]          # (PSP is hidden)


def test_fits_agrees_with_a_direct_check_of_the_25_points():
    world, ratio = d.load_world("PSC_S1")
    rng = np.random.default_rng(3)
    for _ in range(40):
        i, j, s = int(rng.integers(5)), int(rng.integers(5)), float(rng.uniform(0.06, 0.25))
        cells = d.grid_cells(world.peak, i, j, s, ratio)
        direct = bool(((cells >= d.MARGIN - 1e-9) & (cells <= 1 - d.MARGIN + 1e-9)).all())
        assert g.fits(world, i, j, s, ratio) == direct                       # (this peak is not on the map's edge)


@pytest.mark.parametrize("zoom", [0.75, 0.85])
@pytest.mark.parametrize("session", SESSIONS)
def test_the_plan_has_an_even_shrink_a_small_walk_and_changing_orientations(session, zoom):
    world, ratio = d.load_world(session)
    ratio = float(np.clip(ratio, *g.RATIO_RANGE))
    grids = g.plan_session(session, zoom=zoom)
    assert len(grids) == 5
    s = np.array([x["s"] for x in grids])
    assert np.allclose(s[1:] / s[:-1], zoom ** 0.25) and s[-1] / s[0] == pytest.approx(zoom)          # one factor every step, ending at `zoom` of the first
    assert all(x["ratio"] == pytest.approx(grids[0]["ratio"]) and x["colour_step"] == pytest.approx(x["s"] * x["ratio"]) for x in grids)       # the ratio is constant
    if g.family_transform(world) is None:
        assert grids[0]["ratio"] == pytest.approx(ratio)          # (a session of the map family plays the base map's plan turned: its ratio is the base's or its inverse)
    for x in grids:
        cells = x["cells"]
        assert ((cells >= -1e-9) & (cells <= 1 + 1e-9)).all()
        assert np.allclose(cells[x["index"][0] * d.N + x["index"][1]], world.peak)                       # the peak is the (i, j)-th point
        inside = (cells >= d.MARGIN - 1e-9) & (cells <= 1 - d.MARGIN + 1e-9)
        assert (inside | np.isclose(cells, world.peak[None, :])).all()                                  # every point is inside the margins (the peak on the edge excepted)
    for a, b in zip(grids, grids[1:]):
        assert max(abs(a["index"][0] - b["index"][0]), abs(a["index"][1] - b["index"][1])) <= 1          # one row and/or one column, or a stay
        assert (a["flip_shape"], a["flip_color"]) != (b["flip_shape"], b["flip_color"])                  # an axis flips every selection
    assert len({(x["flip_shape"], x["flip_color"]) for x in grids}) >= 3
    assert g.plan_session(session, zoom=zoom)[2]["index"] == grids[2]["index"]                          # the same plan every run
    assert min(grids[-1]["s"], grids[-1]["colour_step"]) >= (0.09 if zoom == 0.75 else 0.115)          # the last grid is not finer than this


def test_a_peak_in_the_corner_stays_and_the_walk_otherwise_moves():
    assert {x["index"] for x in g.plan_session("PCX_S1")} == {(4, 4)}          # the corner peak fits one index only
    grids = g.plan_session("PCX_S3")
    assert sum(a["index"] != b["index"] for a, b in zip(grids, grids[1:])) == 4                       # where it can move, it moves every selection


def test_the_window_moves_less_than_the_old_plans_largest_jump():
    for session in SESSIONS:
        old = d.plans(session)["balanced"]
        centres = np.array([x["cells"].mean(0) for x in old])
        old_max = np.linalg.norm(np.diff(centres, axis=0), axis=1).max()
        assert g.jumps(g.plan_session(session)).max() <= max(old_max, 0.25)


def test_the_first_grid_is_broad_and_has_the_fewest_stays_among_the_broad_ones():
    world, ratio = d.load_world(g.FAMILY_BASE)
    ratio = float(np.clip(ratio, *g.RATIO_RANGE))
    first = g.plan_session(g.FAMILY_BASE)[0]["s"]
    spacing = [float(s1) for s1 in np.arange(g.S1_MAX, g.S1_MIN - 1e-9, -g.S1_STEP) if g.walk(world, g.spacings(float(s1)), ratio)[0] is not None]
    assert first >= g.BROAD_SHARE * max(spacing) - 1e-9                                                  # within BROAD_SHARE of the broadest first grid for which any path exists


def test_the_sessions_of_the_map_family_play_the_base_plan_turned_and_reflected():
    base = g.plan_session(g.FAMILY_BASE)
    for session in ("PSC_S2", "PSC_S3", "PCX_S2", "PSC_M1", "PCX_M2"):
        world, _ = d.load_world(session)
        turned, fs, fc = g.family_transform(world)
        for a, b in zip(g.plan_session(session), base):
            cells = np.array(a["cells"])
            cells[:, 0] = 1 - cells[:, 0] if fs else cells[:, 0]
            cells[:, 1] = 1 - cells[:, 1] if fc else cells[:, 1]
            cells = cells[:, ::-1] if turned else cells
            key = lambda c: c[np.lexsort((c[:, 1], c[:, 0]))]
            assert np.allclose(key(cells), key(np.array(b["cells"])), atol=1e-9)                       # the same 25 points once turned back
            assert np.allclose(np.sort(a["values"]), np.sort(b["values"]), atol=1e-6)                  # and the same values on the stage
    assert g.family_transform(d.load_world("PCX_S1")[0]) is None and g.family_transform(d.load_world("PCX_S3")[0]) is None


# --- constant mode (PI, 2026-12-08): one spacing per session, the peak still walks, the grids' values stay level ---------------------------------------------------

class GaussWorld:
    """A synthetic map: one round Gaussian bump (`peak`, width 0.25, height 6) on the unit square."""
    vmax = 6.0

    def __init__(self, peak):
        self.peak = np.array(peak, float)

    def value(self, points):
        return 6.0 * np.exp(-np.sum((np.asarray(points) - self.peak) ** 2, axis=-1) / (2 * 0.25 ** 2))


def constant_plan(peak, tolerance=g.CONSTANT_TOL, selections=4):
    world = GaussWorld(peak)
    return world, g.plan_session("SYN_S1", selections, world=world, ratio=1.0, mode="constant", tolerance=tolerance)


def stats_of(grids):
    mean = [float(np.mean(x["values"])) for x in grids]
    return mean, [float(np.sort(x["values"])[-5:].mean()) - m for x, m in zip(grids, mean)]


def test_a_constant_plan_has_one_spacing_a_king_walk_without_stay_or_revisit_and_level_values_within_the_tolerance():
    world, grids = constant_plan((0.5, 0.45))
    assert len({round(x["s"], 9) for x in grids}) == 1 and len(grids) == 4
    path = [x["index"] for x in grids]
    assert len(set(path)) == 4 and all(max(abs(a[0] - b[0]), abs(a[1] - b[1])) == 1 for a, b in zip(path, path[1:]))
    mean, head = stats_of(grids)
    assert g.spread(mean) <= g.CONSTANT_TOL and g.spread(head) <= g.CONSTANT_TOL
    assert all(g.fits(world, *x["index"], x["s"], 1.0) for x in grids)
    assert all(a != b for a, b in zip([(x["flip_shape"], x["flip_color"]) for x in grids], [(x["flip_shape"], x["flip_color"]) for x in grids][1:]))        # the orientation changes every selection


def test_the_spacing_is_the_largest_on_the_grid_for_which_a_level_walk_exists():
    world, grids = constant_plan((0.5, 0.45))
    s = grids[0]["s"]
    for larger in np.arange(s + g.S1_STEP, g.S1_MAX + 1e-9, g.S1_STEP):
        stats = g.cell_stats(world, 1.0, float(larger))
        assert len(stats) < 4 or not g.level_walks(stats, 4, g.CONSTANT_TOL)
    assert g.level_walks(g.cell_stats(world, 1.0, s), 4, g.CONSTANT_TOL)


def test_a_tighter_tolerance_gives_a_spacing_no_larger_and_levels_no_looser():
    _, loose = constant_plan((0.5, 0.45), 0.10)
    _, tight = constant_plan((0.5, 0.45), 0.02)
    assert tight[0]["s"] <= loose[0]["s"] + 1e-9
    assert g.spread(stats_of(tight)[0]) <= 0.02 + 1e-9


def test_a_peak_in_the_maps_corner_repeats_one_grid_with_a_warning_and_the_orientation_still_changes():
    world, grids = constant_plan((1.0, 1.0))
    assert {x["index"] for x in grids} == {(4, 4)} and any("no walk" in w for w in grids[0]["warnings"])
    assert np.allclose(grids[0]["values"], grids[3]["values"]) and len({(x["flip_shape"], x["flip_color"]) for x in grids}) == 4


def test_the_zoom_mode_is_the_default_and_an_unknown_mode_is_refused():
    assert g.plan_session("PCX_S3", 4)[0]["s"] > g.plan_session("PCX_S3", 4)[-1]["s"]
    with pytest.raises(ValueError):
        g.plan_session("PCX_S3", 4, mode="other")


def test_the_real_pilot_sessions_in_constant_mode_keep_one_spacing_level_values_and_the_corner_session_repeats():
    s3 = g.plan_session("PCX_S3", 4, mode="constant")
    mean, head = stats_of(s3)
    assert len({round(x["s"], 9) for x in s3}) == 1 and g.spread(mean) <= g.CONSTANT_TOL and g.spread(head) <= g.CONSTANT_TOL and len({x["index"] for x in s3}) == 4
    s1 = g.plan_session("PCX_S1", 4, mode="constant")
    assert {x["index"] for x in s1} == {(4, 4)} and any("no walk" in w for w in s1[0]["warnings"])
    m2 = g.plan_session("PCX_M2", 4, mode="constant")                                         # a mirror session is the exact transpose of its base
    base = g.plan_session("PCX_S2", 4, mode="constant")
    assert [x["index"] for x in m2] == [(x["index"][1], x["index"][0]) for x in base] and any("mean value differs" in w for w in m2[0]["warnings"])


def test_the_interior_option_keeps_the_peak_off_the_grids_border_where_a_level_walk_exists_and_says_so_where_it_does_not():
    inside = g.plan_session("PCX_S3", 4, mode="constant", interior=True)
    assert all(0 < x["index"][0] < 4 and 0 < x["index"][1] < 4 for x in inside)
    family = g.plan_session("PSC_S1", 4, mode="constant", interior=True)
    assert any("no level walk keeps the peak off the grid's border" in w for w in family[0]["warnings"])
    assert family[0]["s"] == pytest.approx(g.plan_session("PSC_S1", 4, mode="constant")[0]["s"])
    assert any("border of the grid at every selection" in w for w in g.plan_session("PSC_S1", 4, mode="constant")[0]["warnings"])
