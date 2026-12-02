"""human_data.py against a fake database: the tidy tables, the raw layout, incremental downloads and the participant filter."""

import base64
import re

import numpy as np
import pandas as pd
import pytest

import human_data as hd
import rundata
import trajectory_codec as codec


RUN_A, RUN_B, RUN_C = ("%08d-0000-4000-8000-000000000000" % i for i in (1, 2, 3))


def run_row(run_id, participant, signature, status="finished", n_sessions=2, last="2026-11-03 10:20:00+00", feedback=None):
    return {"run_id": run_id, "status": status, "platform": "WebGLPlayer", "build_commit": "abc", "build_commits": ["abc"], "build_dirty": False,
            "unity_version": "6000", "started_at": "2026-11-03 10:00:00+00", "finished_at": "2026-11-03 10:18:30+00" if status == "finished" else None,
            "participant": participant, "signature": signature, "consent_version": "v1", "feedback": feedback, "n_sessions": n_sessions,
            "last_event": last, "participant_id": "pp-" + run_id[:8], "experiment": "FOR"}


def session_row(run_id, index, name):
    return {"run_id": run_id, "session_index": index, "name": name, "is_practice": False, "world_seed": 1,
            "world_file": None, "world_sha256": None,
            "config": {"sessionDuration": 90}, "camera": {}, "display": {"width": 1920}, "frame_stats": {"count": 100, "meanMs": 9.5, "maxMs": 30},
            "started_at": "2026-11-03 10:00:00+00", "ended_at": "2026-11-03 10:01:30.5+00", "completed": True, "foraging_points": 12.0, "ranking_points": 10.0}


def event_row(run_id, index, seq, type_, reward=None, total=None, payload=None):
    return {"run_id": run_id, "session_index": index, "seq": seq, "t": seq * 1.5, "real": seq * 1.5, "type": type_, "tree_id": 3 if reward is not None else None,
            "k": 0 if reward is not None else None, "reward": reward, "running_total": total, "payload": payload, "received_at": "2026-11-03 10:00:05+00"}


def set_row(run_id, index, seq, correct, total=1):
    row = {c: None for c in rundata.SELECTION_COLUMNS}
    row.update(run_id=run_id, session_index=index, seq=seq, set_index=seq, pool_index=seq + 5, set_size=2, correct_pairs=int(correct), total_pairs=total,
               points=10.0 if correct else 0.0, bushes=[{"id": 100 + seq, "slot": 0, "shape": 0.5, "color": 0.25, "moisture": 0.5, "value": 1.0, "rank": 1,
                                                       "start_time": 1.0, "finish_time": 2.0, "fruits": 3}])
    return row


class FakeServer:
    """What `database.py` passes to `download` as its query function, for for the queries the download makes; counts the data queries."""

    def __init__(self):
        self.runs, self.tables, self.calls, self.payees = [], {name: [] for name, _, _ in hd.TABLES}, [], []

    def add(self, run, session_rows, events, sets=()):
        self.runs.append(run)
        self.tables["sessions"] += session_rows
        self.tables["events"] += events
        self.tables["sets"] += list(sets)
        for s in session_rows:
            frames = np.column_stack([np.arange(1, 6) * 0.1, np.arange(5), np.zeros(5), np.zeros(5), np.zeros(5), np.zeros(5)])
            self.tables["trajectory"].append({"run_id": run["run_id"], "session_index": s["session_index"], "first_seq": 0,
                                              "data": base64.b64encode(codec.encode(frames, 0)).decode()})

    def __call__(self, sql):
        if "from public.runs" in sql:
            return list(self.runs)
        if "from public.participants" in sql:
            return list(self.payees)
        self.calls.append(sql)
        name = next(n for n, select, _ in hd.TABLES if sql.startswith(select))
        page = [r for r in self.tables[name] if r["run_id"] in sql]
        limit, offset = map(int, re.search(r"limit (\d+) offset (\d+)", sql).groups())
        return page[offset:offset + limit]


@pytest.fixture
def server(monkeypatch):
    fake = FakeServer()
    monkeypatch.setattr(hd, "PAGE", 3)      # pages of 3 rows: every table is read in several queries
    fake.add(run_row(RUN_A, "Peter_test", "Peter D", feedback="fun"),
             [session_row(RUN_A, 0, "FOR_S1"), session_row(RUN_A, 1, "FOR_S2")],
             [event_row(RUN_A, 0, 0, "session_start"), event_row(RUN_A, 0, 1, "fruit", 5.0, 5.0), event_row(RUN_A, 0, 2, "fruit", 0.0, 5.0),
              event_row(RUN_A, 0, 3, "teleport", payload={"x": 1}), event_row(RUN_A, 1, 0, "rank_set_end")],
             [set_row(RUN_A, 0, 0, True), set_row(RUN_A, 0, 1, False)])
    fake.add(run_row(RUN_B, "p7788", "Alice Smith"), [session_row(RUN_B, 0, "FOR_S1"), session_row(RUN_B, 1, "FOR_S2")],
             [event_row(RUN_B, 0, 0, "fruit", 3.0, 3.0)], [set_row(RUN_B, 0, 0, True)])
    fake.add(run_row(RUN_C, "someone", "xx PETER xx", status="in_progress", n_sessions=1), [session_row(RUN_C, 0, "FOR_S1")], [])
    return fake


def test_download_writes_the_tidy_tables_and_the_raw_layout(server, tmp_path):
    server.payees = [{"participant_id": "pp-1", "participant": "p7788", "code_confirmed_at": "2026-12-01T10:00:00Z", "cashed_out_at": None, "study_id": "S", "session_id": "X", "study_group": "B"}]
    assert hd.download(server, tmp_path, log=lambda *_: None) == (3, 0)
    con = hd.sqlite3.connect(tmp_path / hd.DB_NAME)
    assert con.execute("select participant, code_confirmed_at, cashed_out_at, session_id, study_group from payees").fetchall() == [("p7788", "2026-12-01T10:00:00+00:00", None, "X", "B")]
    con.close()
    h = hd.load(tmp_path)
    assert set(h.participants["participant"]) == {"Peter_test", "p7788", "someone"}
    a = h.participants.set_index("run_id").loc[RUN_A]
    assert (a.signature, a.status, a.n_sessions, a.n_completed, a.feedback, a.on_server) == ("Peter D", "finished", 2, 2, "fun", 1)
    assert a.minutes == pytest.approx(18.5)
    s = h.sessions.set_index(["run_id", "session_index"])
    assert s.loc[(RUN_A, 0), ["name", "duration_s", "n_fruits", "wall_s"]].tolist() == ["FOR_S1", 90.0, 2, 90.5]
    assert s.loc[(RUN_A, 0), ["n_sets", "n_correct_pairs", "n_total_pairs"]].tolist() == [2, 1, 2]
    assert s.loc[(RUN_A, 1), "n_sets"] == 0 and s.loc[(RUN_A, 0), "mean_frame_ms"] == 9.5
    assert s.loc[(RUN_A, 0), ["foraging_points", "ranking_points"]].tolist() == [12.0, 10.0] and "final_score" not in s.columns
    assert len(h.events) == 6 and list(h.fruits["reward"][h.fruits.run_id == RUN_A]) == [5.0, 0.0]
    assert h.events.set_index(["run_id", "session_index", "seq"]).loc[(RUN_A, 0, 3), "payload"] == '{"x": 1}'
    assert len(h.ranking_sets) == 3 and h.ranking_sets["correct_pairs"].sum() == 2
    traj = h.trajectory(RUN_A, 0)
    assert len(traj) == 5 and list(traj.columns) == ["t", "x", "z", "yaw", "pitch", "keys"] and traj["t"].iloc[-1] == pytest.approx(0.5)
    log = rundata.read_session(tmp_path / RUN_A / "00")                  # the raw layout reads like a local log
    assert log["session"]["name"] == "FOR_S1" and [e["type"] for e in log["events"]][:2] == ["session_start", "fruit"] and len(log["traj"]) == 5
    assert (a.experiment, a.participant_id) == ("FOR", "pp-" + RUN_A[:8]) and set(s["experiment"]) == {"FOR"}
    run_json = rundata.json.loads((tmp_path / RUN_A / "run.json").read_text())
    assert run_json["experiment"] == "FOR" and run_json["participant"] == "Peter_test" and run_json["signature"] == "Peter D" and "token_hash" not in run_json


def test_exclude_matches_the_id_or_the_signed_name_in_any_case_and_leaves_every_table(server, tmp_path):
    hd.download(server, tmp_path, log=lambda *_: None)
    h = hd.load(tmp_path, exclude=["peter"])
    assert list(h.participants["participant"]) == ["p7788"]             # "Peter_test" by ID, "xx PETER xx" by signature
    for table in (h.sessions, h.events, h.fruits, h.ranking_sets):
        assert set(table["run_id"]) <= {RUN_B}
    assert list(hd.load(tmp_path, status="finished").participants["participant"]) == ["Peter_test", "p7788"]
    assert hd.load(tmp_path, exclude=["peter", "alice", "SOME"]).participants.empty


def test_a_second_download_reads_only_the_run_list_and_a_changed_run_replaces_its_rows(server, tmp_path):
    hd.download(server, tmp_path, log=lambda *_: None)
    server.calls.clear()
    assert hd.download(server, tmp_path, log=lambda *_: None) == (0, 0) and server.calls == []
    # the in-progress run uploaded more and finished
    server.runs[2] = run_row(RUN_C, "someone", "xx PETER xx", n_sessions=1, last="2026-11-03 10:30:00+00")
    server.tables["events"] += [event_row(RUN_C, 0, 0, "fruit", 1.0, 1.0), event_row(RUN_C, 0, 1, "fruit", 2.0, 3.0)]
    assert hd.download(server, tmp_path, log=lambda *_: None) == (1, 0)
    assert all(RUN_C in q and RUN_A not in q for q in server.calls)
    assert hd.download(server, tmp_path, log=lambda *_: None) == (0, 0)
    assert hd.download(server, tmp_path, everything=True, log=lambda *_: None) == (3, 0)
    h = hd.load(tmp_path)
    assert h.fruits.groupby("run_id").size().to_dict() == {RUN_A: 2, RUN_B: 1, RUN_C: 2} and len(h.events) == 8
    assert h.participants.set_index("run_id").loc[RUN_C, "status"] == "finished"


def test_a_run_the_server_no_longer_has_is_kept_and_marked(server, tmp_path):
    hd.download(server, tmp_path, log=lambda *_: None)
    server.runs = server.runs[:1]
    assert hd.download(server, tmp_path, log=lambda *_: None) == (0, 2)
    h = hd.load(tmp_path)
    assert h.participants.set_index("run_id")["on_server"].to_dict() == {RUN_A: 1, RUN_B: 0, RUN_C: 0} and RUN_B in set(h.sessions["run_id"])


def test_load_before_a_download_says_what_to_do(tmp_path):
    with pytest.raises(FileNotFoundError, match="download"):
        hd.load(tmp_path)


def test_the_picks_of_a_set_come_one_row_per_bush(server, tmp_path):
    hd.download(server, tmp_path, log=lambda *_: None)
    p = hd.load(tmp_path).picks()
    assert len(p) == 3 and set(p["set_index"]) == {0, 1} and set(p["pool_index"]) == {5, 6} and set(p["bush_id"]) == {100, 101}
