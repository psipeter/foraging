"""validate_run.py: a golden session passes every check and each injected fault fails exactly the check that is meant to see it; the real browser runs of 2026-11-13
(scripts/fixtures/runs/) pass; a run folder, JSON output and old formats fail with a message, not a traceback."""

import copy
import json
import math
from pathlib import Path

import numpy as np
import pytest

import replay
import rundata
import validate_run as v
import world as world_mod
from validate_run import FAIL, PASS, SKIP, WARN, Ctx

FIXTURES = Path(__file__).resolve().parent / "fixtures" / "runs"

CONFIG = {"sessionDuration": 20.0, "selectionEvery": 1, "selectionCooldown": 5.0, "selectionMinBushes": 1, "selectionLastSeconds": 3.0, "selectionBonusPerPair": 4,
          "selectionPoolSets": 12, "isPractice": False, "selectionSettleDepth": 0}
FRUIT_REWARD = np.array([[5, 6, 7, 8, 9], [1, 2, 3, 4, 5], [2, 2, 2, 2, 2]])        # three world bushes (ids 0-2); the sets' bushes are ids 3-5
CENTRES = np.array([[-40.0, 0.0], [40.0, 0.0]])                                      # two tiles: x < 0 and x > 0
SET_BUSHES = [{"id": 3, "x": 0, "z": 16, "radius": 2, "shape": 0.1}, {"id": 4, "x": 5, "z": 16, "radius": 2, "shape": 0.2}, {"id": 5, "x": 10, "z": 16, "radius": 2, "shape": 0.3}]


def _x(t):
    """Tile 0 until t = 2, walks to tile 1 by t = 3, back to tile 0 over 9 to 10, to tile 1 over 17 to 18."""
    return float(np.interp(t, [0, 2, 3, 9, 10, 17, 18, 30], [-10, -10, 10, 10, -10, -10, 10, 10]))


def make_traj(end=26.0):
    times = np.round(np.arange(0.1, end + 1e-9, 0.1), 3)
    return np.array([[t, _x(t), 0.0, 0.0, 0.0, 0] for t in times])


def event(t, kind, **kw):
    payload = kw.pop("payload", {})
    return {"t": t, "real": t, "type": kind, "tree_id": kw.get("tree_id", -1), "k": kw.get("k", -1), "reward": kw.get("reward", math.nan),
            "running_total": kw.get("running_total", math.nan), "payload": payload}


def fruit(t, tree, k, reward, total):
    return event(t, "fruit", tree_id=tree, k=k, reward=float(reward), running_total=float(total))


def break_events(n, start, set_end, end, correct, points):
    ev = [event(start, "rank_break_start", payload={"break": n, "pool_index": n - 1, "sets": 1, "switches": 1, "tile": 0 if n == 2 else 1}),
          event(start + 0.3, "rank_set", payload={"break": n, "bushes": SET_BUSHES}),
          event(start + 0.6, "rank_set_start", payload={"break": n, "set": n - 1}), event(start + 0.6, "rank_go", payload={"break": n}),
          fruit(start + 1.0, 3, 0, 0, 0)]       # total patched by `golden`
    ev += [event(set_end, "rank_set_end", payload={"break": n, "correct_pairs": correct, "total_pairs": 3, "points": points, "picked": [3, 4, 5]}),
           event(end, "rank_break_end", payload={"break": n})]
    return ev


def set_row(index, bushes_ranks, correct, points):
    values = {3: 3.0, 4: 2.0, 5: 1.0}
    return {"seq": index, "set_index": index, "pool_index": index, "start_x": 0.0, "start_z": 0.0, "timed_out": 0, "response_time": 2.0, "first_harvest_time": 0.5,
            "points": points, "paused_seconds": 0.0, "set_size": 3, "correct_pairs": correct, "total_pairs": 3,
            "bushes": [{"id": i, "rank": r, "value": values[i], "slot": s} for s, (i, r) in enumerate(bushes_ranks)]}


def golden(second=(13.0, 15.5, 16.0)):
    """A session of 20 foraging seconds with two breaks (3 s each; the second at `second` = start, last set's end, end), two selection sets (3/3 and 2/3 pairs), 16 + 20 points."""
    events = [event(0.0, "session_start"), event(0.5, "pause", payload={"reason": "pointer"}), event(0.6, "resume"),
              fruit(1.0, 0, 0, 5, 5), fruit(1.5, 0, 1, 6, 11), fruit(3.5, 1, 0, 1, 12)]
    events += break_events(1, 4.0, 6.5, 7.0, 3, 12) + [fruit(8.0, 1, 1, 2, 14)]
    events += break_events(2, *second, 2, 8) + [fruit(20.0, 2, 0, 2, 16), event(26.0, "session_end", payload={"foraging_points": 16, "ranking_points": 20})]
    events.sort(key=lambda e: e["t"])
    for e in events:                                # a set bush's fruit keeps the running total
        if e["type"] == "fruit" and e["tree_id"] == 3:
            e["running_total"] = max(f["running_total"] for f in events if f["type"] == "fruit" and f["t"] < e["t"] and f["tree_id"] != 3)
    reseq(events)
    traj = make_traj()
    row = {"name": "T", "config": dict(CONFIG), "completed": True, "foraging_points": 16, "ranking_points": 20, "frame_stats": {"count": len(traj)},
           "world_file": "T.world", "world_sha256": "0" * 64}
    sets = [set_row(0, [(3, 1), (4, 2), (5, 3)], 3, 12), set_row(1, [(4, 1), (3, 2), (5, 3)], 2, 8)]
    return Ctx(row=row, traj=traj, events=events, sets=sets, fruit_reward=FRUIT_REWARD, tile_centres=CENTRES, world_found=True, world_note="synthetic", pool_size=12)


def reseq(events):
    for i, e in enumerate(events):
        e["seq"] = i


def by_name(results):
    return {r.name: r for r in results}


def failing(ctx):
    return {r.name for r in v.run_checks(ctx) if r.status == FAIL}


def find(events, kind, nth=0):
    return [e for e in events if e["type"] == kind][nth]


def retotal(ctx):
    """Make every fruit's running_total and the session's foraging_points the cumulative sum of the rewards."""
    total = 0.0
    for e in ctx.events:
        if e["type"] == "fruit":
            total += e["reward"]
            e["running_total"] = total
    set_points(ctx, foraging=total)


def set_points(ctx, foraging=None, selection=None):
    """Set the session row's and the session_end payload's totals together."""
    end = find(ctx.events, "session_end")["payload"]
    if foraging is not None:
        ctx.row["foraging_points"] = end["foraging_points"] = foraging
    if selection is not None:
        ctx.row["ranking_points"] = end["ranking_points"] = selection


# --- the golden session -------------------------------------------------------------------------------------------------------------------

def test_the_golden_session_passes_every_check():
    results = v.run_checks(golden())
    assert [r for r in results if r.status in (FAIL, WARN)] == []
    assert by_name(results)["foraging time = sessionDuration"].status == PASS and by_name(results)["break cooldown"].status == PASS


def test_a_session_without_selection_skips_the_selection_checks():
    ctx = golden()
    ctx.row["config"]["selectionEvery"] = 0
    ctx.events = [e for e in ctx.events if not e["type"].startswith("rank_") and e["tree_id"] != 3]
    ctx.sets = None
    set_points(ctx, selection=0)
    reseq(ctx.events)
    results = by_name(v.run_checks(ctx))
    assert results["break rules"].status == SKIP and results["selection pair scores"].status == SKIP and results["rank_break events balanced"].status == SKIP
    assert not [r for r in results.values() if r.status in (FAIL, WARN)]


def test_an_old_interlude_session_fails_as_unsupported():
    ctx = golden()
    ctx.row["config"].update(isInterlude=True, selectionEvery=0)
    ctx.events = [e for e in ctx.events if not e["type"].startswith("rank_")]
    ctx.sets = [set_row(0, [(3, 1), (4, 2), (5, 3)], 3, 0)]            # an Interlude's trial row
    reseq(ctx.events)
    results = v.run_checks(ctx)
    assert [(r.name, r.status) for r in results] == [("format", FAIL)] and "unsupported log format" in results[0].detail


def test_early_prototype_breaks_and_the_final_score_column_fail_as_unsupported():
    ctx = golden()
    ctx.sets = None
    ctx.events = [e for e in ctx.events if e["type"] not in ("rank_set_start", "rank_set_end")]
    assert [r.status for r in v.run_checks(ctx)] == [FAIL] and "early prototype" in v.run_checks(ctx)[0].detail
    ctx = golden()
    ctx.row["final_score"] = ctx.row.pop("foraging_points")
    assert [r.status for r in v.run_checks(ctx)] == [FAIL] and "final_score" in v.run_checks(ctx)[0].detail


# --- one injected fault, one failing check ------------------------------------------------------------------------------------------------

def test_a_wrong_running_total_fails_the_running_total_check():
    ctx = golden()
    find(ctx.events, "fruit", 5)["running_total"] = 17.0
    assert failing(ctx) == {"foraging_points = running_total"}


def test_a_wrong_fruit_reward_fails_the_world_reward_check():
    ctx = golden()
    fruits = [e for e in ctx.events if e["type"] == "fruit" and e["tree_id"] != 3]
    fruits[3]["reward"] = 3.0                                                 # bush 1, fruit 1 pays 2
    retotal(ctx)
    assert failing(ctx) == {"fruit rewards = world's pre-drawn rewards"}


def test_a_wrong_correct_pairs_fails_the_pair_score_check():
    ctx = golden()
    ctx.sets[0]["correct_pairs"], ctx.sets[0]["points"] = 2, 8                # the picks were 3 of 3 pairs
    find(ctx.events, "rank_set_end")["payload"].update(correct_pairs=2, points=8)
    set_points(ctx, selection=16)
    assert failing(ctx) == {"selection pair scores", "selection points"}          # the points are recomputed from the picks too: 8 is not what 3 correct pairs pay


def test_wrong_points_fail_the_points_check():
    ctx = golden()
    ctx.sets[0]["points"] = 13                                                # 3 pairs x 4 = 12
    find(ctx.events, "rank_set_end")["payload"]["points"] = 13
    set_points(ctx, selection=21)
    assert failing(ctx) == {"selection points"}


def test_a_set_end_event_that_differs_from_the_row_fails():
    ctx = golden()
    find(ctx.events, "rank_set_end", 1)["payload"]["total_pairs"] = 2
    assert failing(ctx) == {"rank_set_end = row"}


def test_ranking_points_must_equal_the_sum_of_the_sets():
    ctx = golden()
    ctx.row["ranking_points"] = 19
    assert failing(ctx) == {"ranking_points = sum of set points", "session_end payload = session row"}


def test_a_practice_session_pays_no_points():
    ctx = golden()
    ctx.row["config"]["isPractice"] = True
    assert failing(ctx) == {"selection points"}


def test_a_missing_rank_set_end_fails_the_set_events_check():
    ctx = golden()
    ctx.events.remove(find(ctx.events, "rank_set_end", 1))
    reseq(ctx.events)
    assert failing(ctx) == {"selection set events"}


def test_unbalanced_break_events_fail_the_balance_check():
    ctx = golden()
    ctx.events.insert(find(ctx.events, "rank_break_start").get("seq") + 1, event(4.0, "rank_break_start", payload={"break": 1}))
    reseq(ctx.events)
    assert failing(ctx) == {"rank_break events balanced"}


def test_an_event_seq_gap_fails_the_seq_check():
    ctx = golden()
    ctx.events.remove(find(ctx.events, "pause"))
    assert failing(ctx) == {"events seq contiguous"}


def test_time_going_back_fails_the_clock_check_except_at_a_resume():
    ctx = golden()
    find(ctx.events, "resume")["t"] = 0.2
    assert failing(ctx) == {"events t non-decreasing"}
    ctx = golden()
    ctx.events.insert(7, event(0.1, "session_resume"))
    reseq(ctx.events)
    assert "events t non-decreasing" not in failing(ctx)


def test_a_break_inside_the_cooldown_fails_the_cooldown_check():
    assert failing(golden(second=(10.5, 13.0, 13.5))) == {"break cooldown"}      # 3.5 foraging seconds after the first break ended, cooldown 5


def test_movement_during_a_break_fails_the_stillness_check():
    ctx = golden()
    ctx.traj[(ctx.traj[:, 0] > 5.0) & (ctx.traj[:, 0] <= 5.5), 1] += 2.0
    assert failing(ctx) == {"player still during a break"}


def test_walking_after_the_last_set_is_allowed_and_a_little_momentum_at_the_start_too():
    ctx = golden()
    ctx.traj[(ctx.traj[:, 0] > 6.6) & (ctx.traj[:, 0] <= 7.0), 1] += 2.0         # after the set's end: the player is free
    ctx.traj[(ctx.traj[:, 0] > 4.0) & (ctx.traj[:, 0] <= 4.1), 1] += 0.1         # one frame of momentum
    assert failing(ctx) == set()


def test_a_world_fruit_during_a_break_fails_the_break_fruit_check():
    ctx = golden()
    ctx.events.append(fruit(5.5, 0, 2, 7, 19))
    ctx.events.sort(key=lambda e: e["t"])
    reseq(ctx.events)
    retotal(ctx)
    assert failing(ctx) == {"no foraging fruit during a break"}


def test_a_break_without_a_tile_change_fails():
    ctx = golden()
    ctx.traj[:, 1] = np.where(ctx.traj[:, 0] < 9.0, -10.0, ctx.traj[:, 1])       # the player never leaves the first tile before break 1
    ctx.traj[(ctx.traj[:, 0] > 7.0) & (ctx.traj[:, 0] < 17.0), 1] = 10.0
    assert "break after a patch switch" in failing(ctx)


def test_a_break_before_enough_bushes_were_harvested_fails():
    ctx = golden()
    ctx.row["config"]["selectionMinBushes"] = 3
    assert failing(ctx) == {"bushes between breaks"}


def test_a_break_right_after_another_without_a_bush_harvested_between_them_fails():
    ctx = golden()
    ctx.events = [e for e in ctx.events if not (e["type"] == "fruit" and e["t"] == 8.0)]                  # the only fruit between break 1 and break 2
    reseq(ctx.events)
    assert "bushes between breaks" in failing(ctx)
    ctx.row["config"]["selectionMinBushes"] = 0
    assert "bushes between breaks" not in failing(ctx)


def test_a_break_in_the_last_seconds_is_noticed():
    ctx = golden()
    ctx.row["config"]["sessionDuration"] = 20.0
    ctx.row["config"]["selectionLastSeconds"] = 11.0                               # break 2 starts with 10 s left
    results = by_name(v.run_checks(ctx))
    assert results["no break in the last seconds"].status == WARN                # a harvest bout may have delayed the start: undecidable
    ctx.row["config"]["sessionDuration"] = 10.0
    assert "no break in the last seconds" in failing(ctx) or "foraging time = sessionDuration" in failing(ctx)


def test_the_foraging_time_must_be_the_session_duration_and_a_reduced_run_only_warns():
    ctx = golden()
    ctx.row["config"]["sessionDuration"] = 30.0
    ctx.row["config"]["selectionLastSeconds"] = 3.0
    assert failing(ctx) == {"foraging time = sessionDuration"}
    ctx.events.insert(1, event(0.0, "run_modes", payload={"short": 0.3}))
    reseq(ctx.events)
    results = by_name(v.run_checks(ctx))
    assert results["foraging time = sessionDuration"].status == WARN


def scheduled(schedule=(1, 2)):
    """The golden session under a selectionLeavings schedule: a qualifying leaving at t = 2.5 (number 1) and at 9.5 (number 2), each due, and the leaving number in the break starts."""
    ctx = golden()
    ctx.row["config"]["selectionLeavings"] = list(schedule)
    ctx.events += [event(2.5, "rank_leaving", payload={"n": 1, "tile": 1, "due": True}), event(9.5, "rank_leaving", payload={"n": 2, "tile": 0, "due": True})]
    for n, e in enumerate([e for e in ctx.events if e["type"] == "rank_break_start"], start=1):
        e["payload"]["leaving"] = n
    ctx.events.sort(key=lambda e: e["t"])
    reseq(ctx.events)
    return ctx


def test_a_session_on_a_leaving_schedule_passes():
    results = by_name(v.run_checks(scheduled()))
    assert results["scheduled leavings"].status == PASS
    assert failing(scheduled()) == set()


def test_a_break_at_the_wrong_leaving_fails_the_schedule_check():
    ctx = scheduled((1, 4))
    assert "scheduled leavings" in failing(ctx)            # (and the player left once since break 1, not the three the schedule asks for)


def test_leaving_numbers_that_skip_fail_the_schedule_check():
    ctx = scheduled()
    find(ctx.events, "rank_leaving", 1)["payload"]["n"] = 3
    assert "scheduled leavings" in failing(ctx)


def test_more_breaks_than_the_schedule_fail():
    assert "scheduled leavings" in failing(scheduled((1,)))


def interrupted():
    """The golden session whose second break was cut short by a reload and played again: the first try (start 13.0, its set shown, no scored set), the resume at 14.0 with the
    break's aborted end, and the same break, marked resumed, from 14.0 to 16.0 as the golden second break."""
    ctx = golden(second=(14.0, 15.5, 16.0))
    again = next(i for i, e in enumerate(ctx.events) if e["type"] == "rank_break_start" and e["payload"]["break"] == 2)
    ctx.events[again]["payload"]["resumed"] = True
    first_try = [event(13.0, "rank_break_start", payload={"break": 2, "pool_index": 1, "sets": 1, "switches": 1, "tile": 0, "leaving": 2, "resumed": False}),
                 event(13.3, "rank_set", payload={"break": 2, "bushes": SET_BUSHES}), event(13.6, "rank_set_start", payload={"break": 2, "set": 1}),
                 event(14.0, "session_resume", payload={"gap_s": 30.0}), event(14.0, "rank_break_end", payload={"break": 2, "aborted": True})]
    ctx.events[again:again] = first_try
    reseq(ctx.events)
    return ctx


def test_a_break_cut_short_by_a_reload_and_played_again_passes():
    ctx = interrupted()
    results = by_name(v.run_checks(ctx))
    assert [r for r in results.values() if r.status == FAIL] == []
    assert results["selection set events"].status == PASS and results["rank_break events balanced"].status == PASS


def test_a_try_cut_short_without_the_aborted_end_fails_the_balance_check():
    ctx = interrupted()
    ctx.events.remove(next(e for e in ctx.events if e["type"] == "rank_break_end" and e["payload"].get("aborted")))
    reseq(ctx.events)
    assert "rank_break events balanced" in failing(ctx)


def test_the_pool_must_be_played_in_order_wrapping_at_its_size():
    ctx = golden()
    ctx.sets[1]["pool_index"] = 5
    assert failing(ctx) == {"pool order"}
    ctx = golden()
    ctx.sets[0]["pool_index"], ctx.sets[1]["pool_index"], ctx.pool_size = 1, 0, 2
    assert "pool order" in failing(ctx)                                         # starts at 1 without a resume
    ctx.events.insert(1, event(0.0, "session_resume"))
    reseq(ctx.events)
    assert "pool order" not in failing(ctx)                                     # a resumed session continues the pool anywhere, wrapping


def test_a_missing_world_warns_where_it_is_needed():
    ctx = golden()
    ctx.fruit_reward = ctx.tile_centres = None
    ctx.world_found, ctx.world_note = False, "no such file"
    results = by_name(v.run_checks(ctx))
    assert results["fruit rewards = world's pre-drawn rewards"].status == WARN and results["break after a patch switch"].status == WARN
    assert results["world file hash"].status == WARN and not [r for r in results.values() if r.status == FAIL]


def test_a_trajectory_with_the_wrong_frame_count_fails():
    ctx = golden()
    ctx.row["frame_stats"]["count"] += 3
    assert failing(ctx) == {"trajectory frame count"}


# --- loading from disk, the run folder, the command line ---------------------------------------------------------------------------------

def test_a_written_session_loads_and_validates(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr("replay.DATA_DIR", tmp_path)
    monkeypatch.setattr("replay.WORLD_DIR", tmp_path / "none")
    wfile = tmp_path / "FIX_T0_seed1.world"
    world_mod.export_unity(world_mod.make_world("FIX_T0", 1), wfile)
    sha = replay._sha256(wfile)
    (tmp_path / "_worlds").mkdir()
    (tmp_path / "_worlds" / f"{sha[:8]}_FIX_T0_seed1.world").write_bytes(wfile.read_bytes())
    row = {"name": "FIX_T0", "config": {"sessionDuration": 1.0}, "completed": True, "foraging_points": 0, "world_file": "FIX_T0_seed1.world", "world_sha256": sha,
           "frame_stats": {"count": 2}}
    traj = np.array([[0.01, 0.0, 0.0, 0.0, 0.0, 0], [0.02, 0.0, 0.0, 0.0, 0.0, 0]])
    events = [{"t": 0.01, "type": "session_start"}, {"t": 0.02, "type": "session_end", "payload": {"foraging_points": 0}}]
    folder = rundata.write_session(tmp_path, "run1", 0, row, traj, events)
    ctx = v.load_ctx(folder)
    assert ctx.world_found and ctx.fruit_reward is not None
    assert not [r for r in v.validate_session(folder) if r.status == FAIL]
    assert v.session_folders(tmp_path / "run1") == [folder]
    assert v.main([str(folder)]) == 0
    assert "PASS" in capsys.readouterr().out
    assert v.main([str(tmp_path / "run1"), "--json"]) == 0
    assert json.loads(capsys.readouterr().out)["summary"]["FAIL"] == 0


def test_an_unreadable_session_is_one_fail_an_old_header_says_unsupported(tmp_path):
    folder = tmp_path / "run" / "00"
    folder.mkdir(parents=True)
    (folder / "session.json").write_text(json.dumps({"config": {}, "world_file": "x.world", "world_sha256": "0" * 64}))
    (folder / "events.csv").write_text("a,b\n0,0.0\n")
    (folder / "trajectory.csv").write_text("seq,t,x,z,yaw,pitch,keys\n")
    results = v.validate_session(folder)
    assert [r.status for r in results] == [FAIL] and "unsupported log format" in results[0].detail


# --- the real browser runs of 2026-11-13 --------------------------------------------------------------------------------------------------

@pytest.mark.parametrize("run", ["0ef0ba46", "d0a5fb74"])
def test_the_real_browser_runs_pass(run):
    results = v.validate_session(FIXTURES / run / "00")
    assert [r for r in results if r.status == FAIL] == []
    names = by_name(results)
    assert names["world file hash"].status == PASS and names["foraging_points = running_total"].status == PASS
    assert names["selection pair scores"].status == PASS and names["break after a patch switch"].status == PASS


def test_a_fault_in_a_real_run_is_found(tmp_path):
    import shutil
    shutil.copytree(FIXTURES / "d0a5fb74", tmp_path / "run")
    shutil.copytree(FIXTURES / "_worlds", tmp_path / "_worlds")
    path = tmp_path / "run" / "00" / "session.json"
    row = json.loads(path.read_text())
    row["foraging_points"] += 1
    path.write_text(json.dumps(row))
    assert v.main([str(tmp_path / "run")]) == 1


def test_a_weighted_points_mode_is_recomputed_from_the_picks_and_an_unknown_mode_fails():
    ctx = golden()
    ctx.config["selectionPointsMode"] = "pair_mean_value"
    assert failing(ctx) == {"selection points"}                                  # the golden rows hold the per-pair points (12 and 8)
    for row, ev, points in ((ctx.sets[0], find(ctx.events, "rank_set_end", 0), 24.0), (ctx.sets[1], find(ctx.events, "rank_set_end", 1), 14.0)):
        row["points"] = ev["payload"]["points"] = points                       # set 0: all 3 pairs, means 2.5 + 2 + 1.5, times 4; set 1: two pairs, means 1.5 + 2, times 4
    set_points(ctx, selection=38.0)
    assert failing(ctx) == set()
    ctx.config["selectionPointsMode"] = "by_rank"
    assert failing(ctx) == {"selection pair scores", "selection points", "rank_set_end = row"}


# --- the dense (top-k) scoring ------------------------------------------------------------------------------------------------------------

def dense_ctx(picked_ids, points, correct, logged_values=None):
    """One dense selection set of 25 bushes (values 0..24, id = value), the picks in rank order, the row's and the rank_set_end event's score."""
    values = logged_values or {i: float(i) for i in range(25)}
    bushes = [{"id": i, "slot": i, "value": values[i], "rank": picked_ids.index(i) + 1 if i in picked_ids else None} for i in range(25)]
    row = {"seq": 0, "set_index": 0, "pool_index": 0, "points": points, "correct_pairs": correct, "total_pairs": 5, "bushes": bushes}
    end = event(5.0, "rank_set_end", payload={"correct_pairs": correct, "total_pairs": 5, "points": points})
    config = dict(CONFIG, selectionDesign="dense", selectionPicks=5, selectionTopKPoints=100.0, selectionPaid="all", isPractice=False)
    ctx = golden()
    ctx.row["config"] = config
    ctx.sets, ctx.events, ctx.pool_size = [row], [end], 1
    return ctx


def dense_results(ctx):
    return {r.name: r for r in v._check_dense_sets(ctx, ("pairs", "points", "events"))}


def test_the_dense_score_is_recomputed_from_the_picks_and_the_best_five_score_100():
    r = dense_results(dense_ctx([24, 23, 22, 21, 20], 100.0, 5))
    assert r["pairs"].status == PASS and r["points"].status == PASS and r["events"].status == PASS
    assert dense_results(dense_ctx([24, 23, 22, 21, 20], 90.0, 5))["points"].status == FAIL               # a wrong score is found
    assert dense_results(dense_ctx([24, 23, 22, 21, 20], 100.0, 4))["pairs"].status == FAIL               # a wrong hit count is found


def test_a_selection_cut_short_is_scored_on_the_picks_made_against_the_baseline_of_five_average_bushes():
    # picks 24, 23, 22: sum 69; five random bushes average 5 * 12 = 60; the best five sum 110: score 100 * (69 - 60) / (110 - 60) = 18
    assert dense_results(dense_ctx([24, 23, 22], 18.0, 3))["points"].status == PASS
    assert dense_results(dense_ctx([24, 23, 22], 100.0 * (69 - 60 + 12 + 12) / 50, 3))["points"].status == FAIL      # a missing pick counted as an average bush


def test_the_logged_values_are_rounded_to_four_decimals_so_a_hundredth_of_a_point_is_tolerated():
    values = {i: round(i + 0.00004 * (i % 3), 4) for i in range(25)}
    picked = [24, 23, 22, 21, 20]
    exact = 100.0 * (sum(i + 0.00004 * (i % 3) for i in picked) - 5 * np.mean([i + 0.00004 * (i % 3) for i in range(25)])) / (110 - 5 * 12)
    assert dense_results(dense_ctx(picked, round(exact, 4), 5, values))["points"].status == PASS
    assert dense_results(dense_ctx(picked, round(exact, 4) + 0.5, 5, values))["points"].status == FAIL


def test_a_practice_session_pays_no_dense_points():
    ctx = dense_ctx([24, 23, 22, 21, 20], 0.0, 5)
    ctx.row["config"]["isPractice"] = True
    assert dense_results(ctx)["points"].status == PASS


def test_a_log_with_the_pre_rename_ranking_config_keys_is_unsupported_not_misread():
    ctx = golden()
    ctx.row["config"]["rankingEvery"] = 1
    assert "ranking*" in ctx.unsupported and failing(ctx) == {"format"}
    assert replay.old_ranking_config({"rankingEvery": 1}) and not replay.old_ranking_config({"selectionEvery": 1, "rankScale": 3})


def test_a_selection_skipped_while_the_participant_was_away_is_not_a_missing_break():
    # three selections are scheduled, two were played; the third was missed entirely during an `away` and logged `rank_skipped`
    ctx = golden()
    ctx.config["selectionTimes"] = [4.0, 10.0, 12.0]
    assert by_name(v.run_checks(ctx))["scheduled breaks"].status == FAIL                    # a break is missing
    ctx.events.append(event(17.0, "rank_skipped", payload={"n": 3, "scheduled": 12.0}))
    ctx.events.sort(key=lambda e: e["t"])
    reseq(ctx.events)
    assert by_name(v.run_checks(ctx))["scheduled breaks"].status == PASS


def _grouped(name, index, group, source="server"):
    ctx = golden()
    ctx.row = dict(ctx.row, name=name, session_index=index)
    ctx.events = ctx.events + [event(0.1, "study_group", payload={"group": group, "source": source})]
    return v.check_study_group(ctx)[0]


def test_the_study_group_check_follows_the_groups_session_lists():
    # PSC is counterbalanced and not shuffled (PCX is: below); group A plays PSC_M1, PSC_M2, PSC_M3 and B PSC_S1, PSC_S2, PSC_S3
    assert _grouped("PSC_M2", 1, "A").status == PASS
    assert _grouped("PSC_S2", 1, "B").status == PASS and _grouped("PSC_S1", 0, "B").status == PASS
    assert _grouped("PSC_S2", 1, "A").status == FAIL                   # the other group's map
    assert _grouped("PSC_M2", 0, "A").status == FAIL                   # the right list, the wrong position
    assert _grouped("PSC_M2", 1, "A", "override").status == WARN       # a developer's choice is not an assignment
    assert _grouped("PSC_M2", 1, "C").status == FAIL
    assert v.check_study_group(golden())[0].status == SKIP             # no event: a log from before the groups
    ctx = golden()
    ctx.events = ctx.events + [event(0.1, "study_group", payload={"group": "A", "source": "server"})]
    assert v.check_study_group(ctx)[0].status == SKIP                  # session "T": not a counterbalanced experiment


def _ordered(name, index, order):
    ctx = golden()
    ctx.row = dict(ctx.row, name=name, session_index=index)
    if order is not None:
        ctx.events = ctx.events + [event(0.1, "session_order", payload={"order": order, "index": index})]
    return v.check_study_group(ctx)[0]


def test_a_shuffled_experiment_is_checked_against_its_logged_session_order():
    good = ["PCX_S1", "PCX_M3", "PCX_S2", "PCX_M1", "PCX_M2", "PCX_S3"]
    assert _ordered("PCX_S2", 2, good).status == PASS
    assert _ordered("PCX_S2", 1, good).status == FAIL                                                     # not at its position
    assert _ordered("PCX_S2", 2, None).status == FAIL                                                     # no session_order event
    assert _ordered("PCX_S1", 0, ["PCX_S1", "PCX_M1", "PCX_S2", "PCX_M2", "PCX_S3", "PCX_M3"]).status == FAIL   # S1 and M1 are next to each other
    assert _ordered("PCX_S1", 0, good[:5]).status == FAIL                                                 # a session is missing


# --- the untimed start (clockHeldAtStart) ---------------------------------------------------------------------------------------------------

def untimed_ctx(events, held=True, duration=120.0):
    import numpy as np
    ev = [{"type": k, "t": t, "payload": p} for t, k, p in events]
    return v.Ctx(row={"config": {"clockHeldAtStart": held, "sessionDuration": duration}, "completed": True}, traj=np.zeros((0, 4)), events=ev, sets=None, truncated=[])


def test_the_clock_start_passes_when_the_timed_part_is_the_session_duration():
    ctx = untimed_ctx([(0, "session_start", {}), (40, "hint_shown", {"id": "bout:4"}), (40, "hint_dismissed", {"id": "bout:4"}), (40, "clock_start", {"hint": "bout:4"}), (160, "session_end", {})])
    results = by_name(v.check_clock_start(ctx))
    assert results["clock start"].status == PASS and results["timed part = sessionDuration"].status == PASS


def test_a_wrong_timed_part_fails():
    ctx = untimed_ctx([(40, "hint_dismissed", {"id": "bout:4"}), (40, "clock_start", {"hint": "bout:4"}), (130, "session_end", {})])
    assert by_name(v.check_clock_start(ctx))["timed part = sessionDuration"].status == FAIL


def test_a_completed_untimed_session_that_never_started_its_clock_fails_and_a_timed_session_skips():
    assert by_name(v.check_clock_start(untimed_ctx([(0, "session_start", {}), (120, "session_end", {})])))["clock start"].status == FAIL
    assert by_name(v.check_clock_start(untimed_ctx([(0, "session_start", {}), (120, "session_end", {})], held=False)))["clock start"].status == SKIP


def test_a_selection_break_before_the_clock_start_is_part_of_the_untimed_start():
    ctx = untimed_ctx([(10, "rank_break_start", {"break": 1}), (20, "rank_break_end", {"break": 1}), (40, "hint_dismissed", {"id": "x"}), (40, "clock_start", {"hint": "x"}), (160, "session_end", {})])
    results = by_name(v.check_clock_start(ctx))
    assert results["clock start"].status == PASS and results["timed part = sessionDuration"].status == PASS       # the break is not subtracted twice


# --- the pair picker's choices (docs/PAIR_PICKER_PLAN.md): two bushes, one pick, selectionChoicePoints when it is the one worth more

def choice_ctx(values, picked_id, points, correct, total=1, extra=None):
    bushes = [{"id": i, "slot": i, "value": values[i], "rank": 1 if i == picked_id else None} for i in range(2)]
    row = {"seq": 0, "set_index": 0, "pool_index": 0, "points": points, "correct_pairs": correct, "total_pairs": total, "bushes": bushes}
    end = event(5.0, "rank_set_end", payload={"correct_pairs": correct, "total_pairs": total, "points": points})
    ctx = golden()
    ctx.row["config"] = {**dict(CONFIG, selectionDesign="dense", selectionPicks=8, selectionTopKPoints=200.0, selectionPaid="all", isPractice=False, selectionChoicePoints=10.0), **(extra or {})}
    ctx.sets, ctx.events, ctx.pool_size = [row], [end], 1
    return ctx


def test_a_correct_choice_pays_the_choice_points_and_a_wrong_one_or_a_miss_pays_nothing():
    assert all(r.status == PASS for r in dense_results(choice_ctx([4.0, 2.0], 0, 10.0, 1)).values())
    wrong = dense_results(choice_ctx([4.0, 2.0], 1, 0.0, 0))
    assert wrong["pairs"].status == PASS and wrong["points"].status == PASS
    miss = dense_results(choice_ctx([4.0, 2.0], None, 0.0, 0))                                            # no bush ranked: the time ran out
    assert miss["pairs"].status == PASS and miss["points"].status == PASS


def test_a_choice_row_that_disagrees_with_its_picks_is_found():
    assert dense_results(choice_ctx([4.0, 2.0], 1, 10.0, 0))["points"].status == FAIL                    # paid for a wrong choice
    assert dense_results(choice_ctx([4.0, 2.0], 0, 0.0, 1))["points"].status == FAIL                     # a correct choice paid nothing
    assert dense_results(choice_ctx([4.0, 2.0], 1, 0.0, 1))["pairs"].status == FAIL                      # the hit count says right for a wrong pick
    assert dense_results(choice_ctx([4.0, 3.97], 1, 10.0, 1))["points"].status == PASS                   # within the tie either bush is correct
    assert dense_results(choice_ctx([4.0, 2.0], 0, 0.0, 1, extra={"isPractice": True}))["points"].status == PASS      # a practice session pays 0


def test_a_breaks_choices_pay_at_most_the_choice_max_and_it_counts_each_break_alone():
    def row(i, pool_index, points):
        bushes = [{"id": 0, "slot": 0, "value": 4.0, "rank": 1}, {"id": 1, "slot": 1, "value": 2.0, "rank": None}]
        return {"seq": i, "set_index": pool_index, "pool_index": pool_index, "points": points, "correct_pairs": 1, "total_pairs": 1, "bushes": bushes}

    def ctx_of(points):
        ctx = choice_ctx([4.0, 2.0], 0, 10.0, 1, extra={"selectionChoiceMax": 25.0})
        ctx.sets = [row(i, i, p) for i, p in enumerate(points)]
        ctx.events = [event(1.0, "rank_break_start", payload={"break": 1, "pool_index": 0}), event(2.0, "rank_break_start", payload={"break": 2, "pool_index": 3})]
        ctx.events += [event(5.0 + i, "rank_set_end", payload={"correct_pairs": 1, "total_pairs": 1, "points": p}) for i, p in enumerate(points)]
        ctx.pool_size = len(points)
        return ctx

    assert dense_results(ctx_of([10.0, 10.0, 5.0, 10.0]))["points"].status == PASS           # the third choice of break 1 is cut to the 5 left; break 2 starts again from 0
    assert dense_results(ctx_of([10.0, 10.0, 10.0, 10.0]))["points"].status == FAIL          # paid past the cap


# --- the rank sets (docs/RANK_PROBES_PLAN.md): four bushes ranked in order, selectionRankPoints a correct pair

def rank_ctx(values, ranked, points, correct, total=6, extra=None):
    bushes = [{"id": i, "slot": i, "value": values[i], "rank": ranked.index(i) + 1 if i in ranked else None} for i in range(4)]
    row = {"seq": 0, "set_index": 0, "pool_index": 0, "points": points, "correct_pairs": correct, "total_pairs": total, "bushes": bushes}
    end = event(5.0, "rank_set_end", payload={"correct_pairs": correct, "total_pairs": total, "points": points})
    ctx = golden()
    ctx.row["config"] = {**dict(CONFIG, selectionDesign="dense", selectionPicks=8, selectionTopKPoints=200.0, selectionPaid="all", isPractice=False, selectionRankPoints=4.0), **(extra or {})}
    ctx.sets, ctx.events, ctx.pool_size = [row], [end], 1
    return ctx


def test_a_rank_set_pays_the_rank_points_per_correct_pair_and_an_unfinished_one_only_the_pairs_ranked():
    values = [4.0, 3.0, 2.0, 1.0]
    assert all(r.status == PASS for r in dense_results(rank_ctx(values, [0, 1, 2, 3], 24.0, 6)).values())
    assert all(r.status == PASS for r in dense_results(rank_ctx(values, [1, 0, 2, 3], 20.0, 5)).values())             # one pair swapped
    assert all(r.status == PASS for r in dense_results(rank_ctx(values, [0, 1], 4.0, 1)).values())                   # timed out after two
    assert dense_results(rank_ctx(values, [0, 1, 2, 3], 20.0, 6))["points"].status == FAIL                          # paid for five
    assert dense_results(rank_ctx(values, [3, 2, 1, 0], 0.0, 6))["pairs"].status == FAIL                            # the hit count says right for the reverse order
