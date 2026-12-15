"""scripts/cx2_rank_items.py: the rank-4 occasions of the CX2 battery (docs/RANK_PROBES_PLAN.md, B1) are deterministic, inside the cube, and carry the designed contrasts with the true order."""

import numpy as np
import pytest

import cx2_items
import cx2_rank_items as ri


@pytest.fixture(scope="module")
def occasions():
    return {name: ri.build_map(name) for name in ("easy", "medium", "hard")}


def test_every_occasion_has_the_grid_and_the_planned_probes(occasions):
    for name, occ in occasions.items():
        assert len(occ) == ri.OCCASIONS
        for o in occ:
            assert len(o["grid"]["nodes"]) == 81 and len(o["grid"]["best_picks"]) == cx2_items.K
            assert [p["kind"] for p in o["probes"]] == [k for k, _ in ri.PLAN[name]] and len(o["probes"]) == ri.PROBES


def test_items_are_four_distinct_points_inside_the_cube_and_the_true_values_match_the_map(occasions):
    import cx2_recovery as rec
    for name, occ in occasions.items():
        with ri.diagonal_maps():
            terms = rec.model(name).terms
        lo, span = float(terms.r.min()), float(terms.r.max() - terms.r.min())
        for o in occ:
            for p in o["probes"]:
                items = np.array(p["items"])
                assert items.shape == (4, 2) and items.min() >= 0.0 and items.max() <= 1.0
                assert len({tuple(i) for i in items.round(3)}) == 4
                assert np.array(p["true"]) == pytest.approx((terms.value(items) - lo) / span, abs=2e-3)


def test_the_same_probes_for_everyone(occasions):
    assert ri.build_map("medium") == occasions["medium"]


def test_contrasts_name_the_true_order_and_a_known_measure(occasions):
    measures = {"anchor", "peak order", "decoy", "gradient", "interaction"}
    seen = set()
    for occ in occasions.values():
        for o in occ:
            for p in o["probes"]:
                for better, worse, m in p["contrasts"]:
                    assert m in measures and p["true"][better] > p["true"][worse]
                    seen.add(m)
    assert seen == measures
