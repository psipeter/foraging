"""scripts/bonus.py: who is paid what, on a small synthetic humans.sqlite (no database, no project data)."""

import sqlite3

import pytest

import bonus
import human_data

ASSETS = None


@pytest.fixture
def root(tmp_path):
    con = sqlite3.connect(tmp_path / human_data.DB_NAME)
    con.executescript(human_data.SCHEMA)

    def person(pid, uid, cashed, session):
        con.execute("insert into payees values (?,?,?,?,?,?,?)", (uid, pid, "2026-12-01T10:00:00+00:00", cashed, "STUDY", session, None))

    def run(rid, uid, exp, finished, points, practice=0):
        con.execute("insert into participants (run_id, participant_id, experiment, status, finished_at, participant) values (?,?,?,?,?,?)", (rid, uid, exp, "finished", finished, uid))
        con.execute("insert into sessions (run_id, session_index, practice, completed, foraging_points, ranking_points) values (?,?,?,?,?,?)", (rid, 0, practice, 1, points, 0))

    person("A", "ua", "2026-12-01T12:00:00+00:00", "SA")
    run("ra1", "ua", "PCX", "2026-12-01T10:30:00+00:00", 3000)
    run("ra2", "ua", "PSC", "2026-12-01T11:00:00+00:00", 2000)
    run("ra3", "ua", "PSP", "2026-12-01T13:00:00+00:00", 9000)                  # finished after the cash-out: not counted
    person("B", "ub", "2026-12-01T12:00:00+00:00", None)
    run("rb1", "ub", "PCX", "2026-12-01T10:30:00+00:00", 1000)
    person("C", "uc", None, "SC")                                                  # confirmed the code, never cashed out
    con.commit()
    return tmp_path


# (the tests state their own first study: PCX here, whatever the shipped design has)
RATE = {"PCX": (1.5, 0.01, 100.0), "PSC": (1.5, 0.01, 100.0), "PSP": (1.5, 0.01, 100.0)}


def test_the_first_studys_fixed_payment_is_prolifics_and_later_studies_add_their_fixed_payment_and_only_runs_finished_before_the_cash_out_count(root):
    table = bonus.compute(root, RATE, first="PCX").set_index("participant")
    assert list(table.index) == ["A", "B"]                                         # C never cashed out
    assert float(table.loc["A", "bonus"]) == pytest.approx(0.30 + (1.5 + 0.20))    # PCX points only; PSC fixed + points; PSP finished too late
    assert float(table.loc["B", "bonus"]) == pytest.approx(0.10)
    assert table.loc["A", "points_PSP"] == 0


def test_a_participant_marked_paid_is_left_out_and_status_lists_everyone_who_confirmed(root):
    bonus.main(["--root", str(root), "mark-paid", "A"])
    assert list(bonus.compute(root, RATE, first="PCX")["participant"]) == ["B"]
    assert list(bonus.compute(root, RATE, first="PCX", include_paid=True)["participant"]) == ["A", "B"]
    assert set(bonus.status(root)["participant"]) == {"A", "B", "C"}


def test_the_rates_are_read_from_the_experiment_assets():
    got = bonus.rates(["PCX", "PSC"])
    assert got["PCX"][1] > 0 and got["PSC"][2] == 100.0


def test_sheet_lists_cash_outs_and_tentatively_the_stopped_and_waits_for_those_still_playing(root):
    con = sqlite3.connect(root / human_data.DB_NAME)
    for pid, last in (("a" * 24, "2026-12-01T12:00:00+00:00"), ("b" * 24, "2026-12-01T12:00:00+00:00"), ("c" * 24, "2026-12-01T14:50:00+00:00"), ("d" * 24, "2026-12-01T14:50:00+00:00")):
        con.execute("insert into payees values (?,?,?,?,?,?,?)", (pid, pid, "2026-12-01T10:00:00+00:00", "2026-12-01T12:00:00+00:00" if pid[0] == "a" else None, "S", "x", None))
        con.execute("insert into participants (run_id, participant_id, experiment, status, started_at, finished_at, last_event, participant) values (?,?,?,?,?,?,?,?)",
                    (f"r{pid[0]}", pid, "PCX", "finished", "2026-12-01T09:00:00+00:00", "2026-12-01T10:30:00+00:00", last, pid))
        con.execute("insert into sessions (run_id, session_index, practice, completed, foraging_points, ranking_points) values (?,?,?,?,?,?)", (f"r{pid[0]}", 0, 0, 1, 1000 if pid[0] != "d" else 0, 0))
    con.execute("update participants set status = 'in_progress', finished_at = null where participant = ?", ("d" * 24,))
    con.commit()
    table, approve, owed = bonus.sheet(root, RATE, first="PCX", as_of="2026-12-01T15:00:00+00:00", idle_minutes=60)
    status = dict(zip(table["prolific_id"], table["bonus_status"]))
    assert status["a" * 24] == "cashed out" and status["b" * 24] == "stopped" and status["c" * 24] == "playing" and status["d" * 24] == "playing, not yet approved"
    assert dict(owed) == {"a" * 24: "0.10", "b" * 24: "0.10"}
    assert approve == ["a" * 24, "b" * 24, "c" * 24]
    bonus.main(["--root", str(root), "mark-paid", "a" * 24])                           # paid in an earlier batch: in the table, in neither list
    table, approve, owed = bonus.sheet(root, RATE, first="PCX", as_of="2026-12-01T15:00:00+00:00", idle_minutes=60)
    assert dict(zip(table["prolific_id"], table["bonus_paid"]))["a" * 24] == "yes"
    assert approve == ["b" * 24, "c" * 24] and dict(owed) == {"b" * 24: "0.10"}


def test_the_shipped_design_pays_a_fixed_amount_for_the_tutorial_and_the_studies_by_their_points():
    got = bonus.rates(["TUT", "PCX", "PSC"])
    assert bonus.FIRST_STUDY == "TUT" and got["TUT"][0] == pytest.approx(2.00) and got["TUT"][1] == 0.0            # the tutorial: the fixed payment Prolific approves, no bonus
    assert got["PCX"] == (0.0, pytest.approx(0.03), 100.0) and got["PSC"] == (0.0, pytest.approx(0.03), 100.0)      # the studies: $0.03 per 100 points, nothing fixed
