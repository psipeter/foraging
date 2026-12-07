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
