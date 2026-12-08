"""The shuffled session order (`session_order.py`): never two sessions of one complexity next to each other, the same for the same participant, different between participants, and the values the C# twin (`SessionOrder.cs`) was checked against."""

import session_order as so

NAMES = [f"PCX_{k}{n}" for k in "SM" for n in (1, 2, 3)]
KEYS = [so.key_of(n) for n in NAMES]


def test_key_is_the_complexity():
    assert [so.key_of(n) for n in ("PCX_S2", "PCX_M2", "PCX_S10")] == ["2", "2", "10"]


def test_no_two_sessions_of_one_complexity_are_adjacent_and_every_session_plays_once():
    for pid in (f"p{i}" for i in range(300)):
        order = so.play_order(NAMES, pid, "PCX")
        assert sorted(order) == sorted(NAMES)
        assert all(so.key_of(a) != so.key_of(b) for a, b in zip(order, order[1:]))


def test_deterministic_per_participant_and_different_between_them():
    assert so.play_order(NAMES, "p1", "PCX") == so.play_order(NAMES, "p1", "PCX")
    assert len({tuple(so.play_order(NAMES, f"p{i}", "PCX")) for i in range(50)}) > 20


def test_matches_the_csharp_twin():
    assert so.permutation(KEYS, "p1|PCX") == [0, 5, 1, 3, 4, 2]
    assert so.permutation(KEYS, "7c1e9d0a-1111-2222-3333-444455556666|PCX") == [2, 1, 0, 4, 5, 3]


def test_the_start_is_not_biased_to_the_base_sessions():
    firsts = [so.play_order(NAMES, f"q{i}", "PCX")[0][4] for i in range(600)]
    assert 0.4 < firsts.count("S") / len(firsts) < 0.6
