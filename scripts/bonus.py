"""Who has cashed out and what the bonus is, from the downloaded data (docs/DECISIONS.md, "Prolific: one shared code, the bonus at cash out"). Nothing is paid
automatically: this lists and computes, the person pays through Prolific.

    ./venv/bin/python scripts/database.py download            # first: refresh ForagingData/humans.sqlite
    ./venv/bin/python scripts/bonus.py status                  # everyone who has confirmed the code or cashed out, and what is unpaid
    ./venv/bin/python scripts/bonus.py compute [--out bonus.csv]    # the unpaid cash-outs: points per study and the bonus; writes the Prolific bulk file too
    ./venv/bin/python scripts/bonus.py sheet [--out DIR] [--idle-minutes 60]   # participants.csv, approve.txt, bonus.txt (ids one per line; `id,amount`) for the bulk approve and bonus
    ./venv/bin/python scripts/bonus.py mark-paid <Prolific ID> ...  # record that these were paid (the ledger ForagingData/bonus_paid.csv), so compute leaves them out

The rule (the menu's payment fields of each experiment's ExperimentConfig asset): the first experiment (the tutorial, $2.00 fixed) is what Prolific approves automatically, so it is
not in the bonus (and, a practice, has no points). Every other experiment the participant finished pays its `paymentFinish` (0 now) plus `paymentBonus` dollars per `paymentBonusPoints`
(0.04 per 100) on its points. Only runs finished before `cashed_out_at` count, and only completed non-practice sessions (foraging plus selection points). A
participant with no Prolific session id is listed without a submission id (Prolific's bonus box wants the session/submission id, not the participant id).
"""

import argparse
import csv
import re
import sys
from datetime import datetime, timezone
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path

import pandas as pd

import human_data
from world import PROJECT_ROOT

ASSETS = PROJECT_ROOT / "Assets" / "ScriptableObjects" / "Experiments"
FIRST_STUDY = "TUT"                                  # the tutorial: its fixed payment ($2.00) is Prolific's automatic one (PI, 2026-12-04; it was PCX)
LEDGER = "bonus_paid.csv"


def rates(codes, assets=ASSETS):
    """{code: (paymentFinish, paymentBonus, paymentBonusPoints)} read from each experiment's ExperimentConfig asset."""
    out = {}
    for code in codes:
        text = (Path(assets) / code / f"{code}.asset").read_text()
        out[code] = tuple(float(re.search(rf"^\s*{field}:\s*([-\d.eE]+)", text, re.M).group(1)) for field in ("paymentFinish", "paymentBonus", "paymentBonusPoints"))
    return out


def cents(x):
    return Decimal(str(x)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def paid(root):
    path = Path(root) / LEDGER
    return set(pd.read_csv(path)["participant"]) if path.exists() else set()


def compute(root, rate, first=FIRST_STUDY, include_paid=False, uncashed=()):
    """One row per participant who cashed out (and is unpaid unless `include_paid`), plus the participants named in `uncashed` (participant ids who have not cashed out:
    every run they finished counts): participant, session_id, cashed_out_at, points_<code> and bonus_<code> per study, bonus (dollars, a Decimal rounded to the cent).
    `rate` is `rates(...)`."""
    import sqlite3
    con = sqlite3.connect(Path(root) / human_data.DB_NAME)
    payees = pd.read_sql("select * from payees order by cashed_out_at", con)
    payees = payees[payees["cashed_out_at"].notna() | payees["participant_id"].isin(list(uncashed))]
    runs = pd.read_sql("select run_id, participant_id, experiment, status, finished_at from participants where status = 'finished'", con)
    points = pd.read_sql("select run_id, sum(coalesce(foraging_points, 0) + coalesce(ranking_points, 0)) as points from sessions where completed = 1 and practice = 0 group by run_id", con)
    runs = runs.merge(points, on="run_id", how="left").fillna({"points": 0.0})
    done = paid(root)
    rows = []
    for p in payees.itertuples():
        if p.participant in done and not include_paid:
            continue
        mine = runs[(runs["participant_id"] == p.participant_id) & ((pd.to_datetime(runs["finished_at"], utc=True, format="ISO8601") <= pd.Timestamp(p.cashed_out_at) if pd.notna(p.cashed_out_at) else True))]
        row = {"participant": p.participant, "session_id": p.session_id, "cashed_out_at": p.cashed_out_at}
        total = Decimal(0)
        for code, (finish, per, per_points) in rate.items():
            got = mine[mine["experiment"] == code]
            pts = float(got["points"].sum()) if len(got) else 0.0
            amount = Decimal(0)
            if len(got):
                amount = Decimal(str(pts)) / Decimal(str(per_points)) * Decimal(str(per)) + (Decimal(0) if code == first else Decimal(str(finish)))
            row[f"points_{code}"] = pts
            row[f"bonus_{code}"] = cents(amount)
            total += amount
        row["bonus"] = cents(total)
        rows.append(row)
    return pd.DataFrame(rows)


def status(root):
    import sqlite3
    con = sqlite3.connect(Path(root) / human_data.DB_NAME)
    people = pd.read_sql("select participant, code_confirmed_at, cashed_out_at, session_id from payees where code_confirmed_at is not null or cashed_out_at is not null order by coalesce(cashed_out_at, code_confirmed_at)", con)
    done = paid(root)
    people["paid"] = people["participant"].isin(done)
    return people


PROLIFIC_ID = re.compile(r"^[0-9a-f]{24}$")            # a Prolific participant id; anything else (a test name) is never approved or paid


IDLE_MINUTES = 60          # no server write for this long, and not cashed out: the participant has probably stopped


def sheet(root, rate, first=FIRST_STUDY, idle_minutes=IDLE_MINUTES, as_of=None):
    """The table for approving and bonusing, the Prolific ids to approve (finished the first study and confirmed the code) and the (id, amount) lines of the bulk bonus. A participant marked paid (`mark-paid`) is in the table but in neither list.
    Bonus status of an approved participant: `cashed out` (listed), `stopped` (no cash-out and no server write for `idle_minutes` before `as_of`, the time of the download:
    listed tentatively, every finished run counts) or `playing` (not listed yet: wait). `as_of` defaults to the download's time (humans.sqlite's modification time)."""
    import sqlite3
    db = Path(root) / human_data.DB_NAME
    as_of = pd.Timestamp(as_of) if as_of is not None else pd.Timestamp(db.stat().st_mtime, unit="s", tz="UTC")
    con = sqlite3.connect(db)
    runs = pd.read_sql("select participant, participant_id, experiment, status, started_at, last_event from participants", con)
    payees = pd.read_sql("select participant_id, code_confirmed_at, cashed_out_at from payees", con).set_index("participant_id")
    done = paid(root)
    people = []
    for pid, mine in runs.groupby("participant"):
        uid = mine["participant_id"].iloc[0]
        who = payees.loc[uid] if uid in payees.index else None
        confirmed = who is not None and pd.notna(who["code_confirmed_at"])
        cashed = who is not None and pd.notna(who["cashed_out_at"])
        finished_first = bool(((mine["experiment"] == first) & (mine["status"] == "finished")).any())
        last = pd.to_datetime(mine["last_event"].fillna(mine["started_at"]), utc=True, format="ISO8601").max()
        idle = (as_of - last).total_seconds() / 60 if pd.notna(last) else float("inf")      # a participant with no timestamp at all counts as long idle
        valid = bool(PROLIFIC_ID.match(str(pid)))
        approved = valid and finished_first and confirmed
        status = ("cashed out" if cashed else "stopped" if idle >= idle_minutes else "playing") if approved else ("playing" if valid and not cashed and idle < idle_minutes else "")
        people.append(dict(prolific_id=pid, uid=uid, start_time=mine["started_at"].min(), finished_first=finished_first, confirmed=who["code_confirmed_at"] if confirmed else "no",
                           cashed=who["cashed_out_at"] if cashed else "no", last_activity=last.isoformat() if pd.notna(last) else "", idle_min=idle, valid=valid, approved=approved, status=status))
    ready = [x["uid"] for x in people if x["status"] in ("cashed out", "stopped")]
    bonus = compute(root, rate, first=first, include_paid=True, uncashed=ready).set_index("participant")["bonus"]
    rows, owed, approve = [], [], []
    for x in people:
        pid = x["prolific_id"]
        listed = x["status"] in ("cashed out", "stopped") and pid in bonus.index
        amount = f"{bonus[pid]:.2f}" if listed else ""
        if x["approved"] and pid not in done:          # a participant already paid (in the ledger) was approved and bonused in an earlier batch: not listed again
            approve.append(pid)
        if listed and pid not in done and float(amount) > 0:
            owed.append((pid, amount))
        note = {"stopped": "TENTATIVE: not cashed out, no activity for %.0f min" % x["idle_min"], "playing": "wait: still playing (last activity %.0f min ago)" % x["idle_min"]}.get(x["status"], "")
        rows.append({"prolific_id": pid, "start_time": x["start_time"], f"finished_{first}": "yes" if x["finished_first"] else "no", "submitted_code": x["confirmed"], "cashed_out": x["cashed"],
                     "last_activity": x["last_activity"], "bonus_status": ("playing, not yet approved" if x["status"] == "playing" and not x["approved"] else x["status"]) or "not approved", "bonus": amount, "bonus_paid": "yes" if pid in done else "",
                     "note": note or ("" if x["valid"] else "NOT A PROLIFIC ID")})
    return pd.DataFrame(rows).sort_values("start_time"), approve, owed


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--root", default=str(human_data.DATA_DIR), help="the folder with humans.sqlite (default ForagingData)")
    sub = ap.add_subparsers(dest="command", required=True)
    sub.add_parser("status")
    c = sub.add_parser("compute")
    c.add_argument("--out", help="write the table as CSV here (the Prolific bulk file goes beside it, <out>.prolific.csv)")
    c.add_argument("--include-paid", action="store_true")
    c.add_argument("--studies", nargs="*", default=["TUT", "PCX", "PSC"], help="the experiments in menu order (the first one's fixed payment is Prolific's; the others pay their points)")
    h = sub.add_parser("sheet", help="the approval and bonus table, and the two Prolific bulk files")
    h.add_argument("--out", help="folder for the files (default <root>/payments)")
    h.add_argument("--studies", nargs="*", default=["TUT", "PCX", "PSC"])
    h.add_argument("--force", action="store_true", help="write approve.txt and bonus.txt even when someone is still playing or the download is old")
    h.add_argument("--idle-minutes", type=float, default=IDLE_MINUTES, help="not cashed out and no server write for this long = stopped (default %d)" % IDLE_MINUTES)
    m = sub.add_parser("mark-paid")
    m.add_argument("participant", nargs="+")
    args = ap.parse_args(argv)
    if args.command == "status":
        print(status(args.root).to_string(index=False))
    elif args.command == "compute":
        table = compute(args.root, rates(args.studies), first=args.studies[0], include_paid=args.include_paid)
        print(table.to_string(index=False) if len(table) else "nobody has cashed out who is unpaid")
        if args.out and len(table):
            table.to_csv(args.out, index=False)
            with open(args.out + ".prolific.csv", "w", newline="") as f:
                w = csv.writer(f)
                for r in table.itertuples():
                    if r.session_id and r.bonus > 0:
                        w.writerow([r.session_id, f"{r.bonus:.2f}"])
            missing = [r.participant for r in table.itertuples() if not r.session_id]
            if missing:
                print("no Prolific session id for:", ", ".join(map(str, missing)), "(not in the bulk file)", file=sys.stderr)
    elif args.command == "sheet":
        table, approve, owed = sheet(args.root, rates(args.studies), first=args.studies[0], idle_minutes=args.idle_minutes)
        out = Path(args.out) if args.out else Path(args.root) / "payments"
        out.mkdir(parents=True, exist_ok=True)
        table.to_csv(out / "participants.csv", index=False)
        print(table.to_string(index=False))
        stale = (pd.Timestamp.now(tz="UTC") - pd.Timestamp((Path(args.root) / human_data.DB_NAME).stat().st_mtime, unit="s", tz="UTC")).total_seconds() / 60
        waiting = [r.prolific_id for r in table.itertuples() if r.bonus_status.startswith("playing")]
        tentative = [r.prolific_id for r in table.itertuples() if r.bonus_status == "stopped" and r.bonus_paid != "yes"]
        why = ([f"the last download was {stale:.0f} minutes ago (download again first)"] if stale > 10 else []) + ([f"{len(waiting)} still playing: {', '.join(waiting)}"] if waiting else [])
        if tentative:
            print("\nTENTATIVE (not cashed out, stopped playing), listed in bonus.txt:", ", ".join(tentative))
        if why and not args.force:
            for name in ("approve.txt", "bonus.txt"):
                (out / name).unlink(missing_ok=True)                    # never leave an earlier batch's file to be uploaded by mistake
            print("\nNOT READY, no approve.txt or bonus.txt written: " + "; ".join(why) + f"\nparticipants.csv written to {out}")
        else:
            (out / "approve.txt").write_text("".join(f"{pid}\n" for pid in approve))
            (out / "bonus.txt").write_text("".join(f"{pid},{amount}\n" for pid, amount in owed))
            print(f"\nREADY{' (forced: ' + '; '.join(why) + ')' if why else ''}: wrote {out}/approve.txt ({len(approve)} ids), bonus.txt ({len(owed)} rows, ${sum(float(a) for _, a in owed):.2f}), participants.csv")
    else:
        path = Path(args.root) / LEDGER
        new = not path.exists()
        with open(path, "a", newline="") as f:
            w = csv.writer(f)
            if new:
                w.writerow(["participant", "paid_at"])
            for pid in args.participant:
                w.writerow([pid, datetime.now(timezone.utc).isoformat()])
        print(f"recorded {len(args.participant)} as paid in {path}")


if __name__ == "__main__":
    main()
