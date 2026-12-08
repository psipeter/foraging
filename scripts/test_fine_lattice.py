"""scripts/fine_lattice.py: the production lattice of the fine selection grid, on a synthetic map (peak placement, limits, orientation, mirror) and on the real sessions' maps (a node on every peak, a mirror session is the exact transpose)."""

import numpy as np
import pytest

import dense_grid as d
import fine_lattice as fl


class World:
    """One Gaussian bump (width 0.2 along shape, 0.3 along colour, height 6) on the unit square."""
    vmax = 6.0

    def __init__(self, peak):
        self.peak = np.array(peak, float)

    def value(self, points):
        p = np.asarray(points) - self.peak
        return 6.0 * np.exp(-(p[..., 0] ** 2 / (2 * 0.2 ** 2) + p[..., 1] ** 2 / (2 * 0.3 ** 2)))


def test_the_chosen_lattice_has_a_node_on_the_peak_inside_the_range_and_is_the_same_every_time():
    world = World((0.5, 0.5))
    limit, so, co, cells = fl.choose_lattice(world, 9, 9)
    assert limit == fl.LIMITS[0] and cells.shape == (81, 2)
    assert cells[so["index"] * 9 + co["index"]] == pytest.approx(world.peak)
    assert cells.min() >= fl.MARGIN - 1e-9 and cells.max() <= 1 - fl.MARGIN + 1e-9
    assert np.array_equal(cells, fl.choose_lattice(world, 9, 9)[3])


def test_the_limits_relax_in_order_and_a_peak_no_limit_can_reach_gives_none(monkeypatch):
    world, _ = d.load_world("PCX_S3")                              # its peak needs 15% stretch and 85% coverage for nine nodes
    assert fl.choose_lattice(world, 9, 9)[0] == (0.15, 0.85)
    monkeypatch.setattr(fl, "LIMITS", ((0.0, 0.95),))
    assert fl.choose_lattice(World((0.5, 0.4137)), 9, 9) is None


def test_every_selection_has_the_same_lattice_and_the_orientation_changes_each_time():
    world = World((0.5, 0.5))
    grids = fl.lattice_grids("SYN_S1", world, 4, 9, 9)
    assert len(grids) == 4 and all(g["nodes"] == (9, 9) for g in grids)
    assert all(np.array_equal(g["cells"], grids[0]["cells"]) and np.array_equal(g["values"], grids[0]["values"]) for g in grids)
    flips = [(g["flip_shape"], g["flip_color"]) for g in grids]
    assert all(a != b for a, b in zip(flips, flips[1:])) and len(set(flips)) >= 3
    g = grids[0]
    assert g["values"].max() == pytest.approx(world.vmax) and g["values"][g["index"][0] * 9 + g["index"][1]] == pytest.approx(world.vmax)
    assert g["ratio"] == pytest.approx(g["colour_step"] / g["s"]) and 0 < g["inside"] < 81 and len(g["top"]) == fl.TOP


def test_an_impossible_lattice_is_an_error_naming_the_session(monkeypatch):
    monkeypatch.setattr(fl, "LIMITS", ((0.0, 0.95),))
    with pytest.raises(ValueError, match="SYN_S1"):
        fl.lattice_grids("SYN_S1", World((0.5, 0.4137)), 4, 9, 9)


@pytest.mark.parametrize("session", ["PCX_S1", "PCX_S2", "PCX_S3", "PSC_S1", "PSC_S2", "PSC_S3", "PSP_S1", "PSP_S2", "PSP_S3"])
def test_every_pilot_map_has_a_nine_by_nine_lattice_with_a_node_on_its_peak(session):
    world, _ = d.load_world(session)
    grids = fl.plan_fine(session, 4)
    assert len(grids) == 4 and grids[0]["nodes"] == (9, 9) and grids[0]["cells"].shape == (81, 2)
    assert max(g["values"].max() for g in grids) == pytest.approx(world.vmax, abs=1e-3)


@pytest.mark.parametrize("base", ["PCX_S2", "PCX_S3", "PSP_S1"])
def test_a_mirror_session_plays_the_exact_transpose_of_its_base_lattice(base):
    mirror = base.replace("_S", "_M")
    a, b = fl.plan_fine(base, 4), fl.plan_fine(mirror, 4)
    for ga, gb in zip(a, b):
        ca, cb = ga["cells"].reshape(9, 9, 2), gb["cells"].reshape(9, 9, 2)
        assert np.allclose(cb, ca.transpose(1, 0, 2)[:, :, ::-1]) and np.allclose(gb["values"].reshape(9, 9), ga["values"].reshape(9, 9).T)
        assert (gb["flip_shape"], gb["flip_color"]) == (ga["flip_color"], ga["flip_shape"]) and gb["index"] == ga["index"][::-1]
        assert gb["s"] == pytest.approx(ga["colour_step"]) and gb["stretch"] == ga["stretch"][::-1]
