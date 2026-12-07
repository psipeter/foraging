"""The counterbalance of the dominant feature (`counterbalance.py`): the transposition is exact and keeps the descriptors, and the shipped design alternates for both groups."""

import numpy as np

import counterbalance as cb
import value_maps as vm
from design import tabled


def _map(angle=0.0, width=0.5, width_color=0.25, center=(0.3, 0.7)):
    return vm.ValueMap((vm.Bump(center[0], center[1], width, width_color, angle, 4.0),))


def test_transposed_map_is_the_mirror_about_the_diagonal():
    rng = np.random.default_rng(0)
    a, b = rng.random((2, 200))
    for angle in (0.0, 30.0, 46.5, 80.0):
        m = _map(angle)
        assert np.allclose(m.evaluate(a, b), m.transposed().evaluate(b, a))
    d, t = _map().descriptors(), _map().transposed().descriptors()
    assert all(abs(d[k] - t[k]) < 1e-9 for k in ("gini", "interaction", "nonlinearity"))


def test_transposing_twice_returns_the_map_and_swaps_the_dominant_feature():
    m = _map(0.0)
    assert cb.dominant(m.compile()["reward_function"]["bumps"]) == "colour"
    assert cb.dominant(m.transposed().compile()["reward_function"]["bumps"]) == "shape"
    assert m.transposed().transposed() == m
    assert cb.dominant(_map(45.0, 0.3, 0.15).compile()["reward_function"]["bumps"]) is None
    assert cb.dominant(_map(0.0, 0.3, 0.0).compile()["reward_function"]["bumps"]) is None


def test_targets_alternate_and_groups_are_opposite():
    for g in cb.GROUPS:
        assert all(cb.target(g, i) != cb.target(g, i + 1) for i in range(len(cb.SEQUENCE) - 1))
    assert all(cb.target("A", i) != cb.target("B", i) for i in range(len(cb.SEQUENCE)))
    assert cb.target("A", 0) == "shape" and cb.target("B", 0) == "colour"


def test_shipped_design_alternates_for_both_groups():
    sequence = {g: [] for g in cb.GROUPS}
    for code in ("TUT", "PCX", "PSC"):          # PSP is hidden; the tutorial's S2 is not in the sequence (it alternates inside the tutorial)
        groups = tabled.groups_of(code) if code != "TUT" else __import__("design.TUT", fromlist=["groups"]).groups()
        assert groups["A"] != groups["B"]
        for g in cb.GROUPS:
            sequence[g] += groups[g][:1] if code == "TUT" else groups[g]
    assert all(len(v) == len(cb.SEQUENCE) for v in sequence.values())
    for g in cb.GROUPS:
        for name, (code, n) in zip(sequence[g], cb.SEQUENCE):
            inst = next(i for i in (tabled.instances_of(code) if code != "TUT" else __import__("design.TUT", fromlist=["instances"]).instances()) if i.name == name)
            dom = cb.dominant(inst.design["value_map"]["bumps"])
            assert dom is None or dom == cb.target(g, cb.SEQUENCE.index((code, n))), (g, name)
