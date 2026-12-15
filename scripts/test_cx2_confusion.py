"""scripts/cx2_confusion.py: a clear mistake is named by its own model, the true belief is not accused, and the jobs skip what a map cannot show."""

import cx2_confusion as cc


def test_a_clear_displacement_and_a_clear_weight_error_are_named_and_the_truth_is_not_accused():
    assert cc.one(("medium", "displaced", 0.3, 0.25, 0))["chosen"] == "displaced"
    assert cc.one(("medium", "weights", 2.0, 0.25, 0))["chosen"] == "weights"
    assert cc.one(("medium", "none", 0.0, 0.25, 0))["chosen"] == "none"


def test_easy_cannot_show_a_separable_only_belief_and_hard_has_no_weights():
    assert cc.one(("easy", "separable", 0.0, 0.25, 0))["chosen"] == "none"
    todo = cc.jobs(["hard"], 1)
    assert not any(j[1] == "weights" for j in todo) and any(j[1] == "separable" for j in todo)
    assert "rho_weights" not in cc.one(("hard", "none", 0.0, 0.25, 0))


def test_the_truth_participants_are_three_times_as_many_as_a_mistake_cell():
    todo = cc.jobs(["medium"], 2)
    assert sum(j[1] == "none" for j in todo) == 3 * 2 * len(cc.SIGMAS) and sum(j[1:4] == ("displaced", 0.1, 0.25) for j in todo) == 2
