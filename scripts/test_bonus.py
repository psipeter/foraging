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


RATE = {"PCX": (1.5, 0.01, 100.0), "PSC": (1.5, 0.01, 100.0), "PSP": (1.5, 0.01, 100.0)}


def test_the_first_studys_fixed_payment_is_prolifics_and_later_studies_add_their_fixed_payment_and_only_runs_finished_before_the_cash_out_count(root):
    table = bonus.compute(root, RATE).set_index("participant")
    assert list(table.index) == ["A", "B"]                                         # C never cashed out
    assert float(table.loc["A", "bonus"]) == pytest.approx(0.30 + (1.5 + 0.20))    # PCX points only; PSC fixed + points; PSP finished too late
    assert float(table.loc["B", "bonus"]) == pytest.approx(0.10)
    assert table.loc["A", "points_PSP"] == 0


def test_a_participant_marked_paid_is_left_out_and_status_lists_everyone_who_confirmed(root):
    bonus.main(["--root", str(root), "mark-paid", "A"])
    assert list(bonus.compute(root, RATE)["participant"]) == ["B"]
    assert list(bonus.compute(root, RATE, include_paid=True)["participant"]) == ["A", "B"]
    assert set(bonus.status(root)["participant"]) == {"A", "B", "C"}


def test_the_rates_are_read_from_the_experiment_assets():
    got = bonus.rates(["PCX", "PSC"])
    assert got["PCX"][1] > 0 and got["PSC"][2] == 100.0
