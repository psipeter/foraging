"""Who has cashed out and what the bonus is, from the downloaded data (docs/DECISIONS.md, "Prolific: one shared code, the bonus at cash out"). Nothing is paid
automatically: this lists and computes, the person pays through Prolific.

    ./venv/bin/python scripts/database.py download            # first: refresh ForagingData/humans.sqlite
    ./venv/bin/python scripts/bonus.py status                  # everyone who has confirmed the code or cashed out, and what is unpaid
    ./venv/bin/python scripts/bonus.py compute [--out bonus.csv]    # the unpaid cash-outs: points per study and the bonus; writes the Prolific bulk file too
    ./venv/bin/python scripts/bonus.py mark-paid <Prolific ID> ...  # record that these were paid (the ledger ForagingData/bonus_paid.csv), so compute leaves them out

The rule (the menu's payment fields of each study's ExperimentConfig asset): the first study's fixed payment is what Prolific approves automatically, so it is
not in the bonus; its points pay `paymentBonus` dollars per `paymentBonusPoints`. Every other study the participant finished pays its `paymentFinish` plus
the same rate on its points. Only runs finished before `cashed_out_at` count, and only completed non-practice sessions (foraging plus selection points). A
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
FIRST_STUDY = "PCX"                                  # its fixed payment is Prolific's automatic one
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


def compute(root, rate, first=FIRST_STUDY, include_paid=False):
    """One row per participant who cashed out (and is unpaid unless `include_paid`): participant, session_id, cashed_out_at, points_<code> and bonus_<code> per
    study, bonus (dollars, a Decimal rounded to the cent). `rate` is `rates(...)`."""
    import sqlite3
    con = sqlite3.connect(Path(root) / human_data.DB_NAME)
    payees = pd.read_sql("select * from payees where cashed_out_at is not null order by cashed_out_at", con)
    runs = pd.read_sql("select run_id, participant_id, experiment, status, finished_at from participants where status = 'finished'", con)
    points = pd.read_sql("select run_id, sum(coalesce(foraging_points, 0) + coalesce(ranking_points, 0)) as points from sessions where completed = 1 and practice = 0 group by run_id", con)
    runs = runs.merge(points, on="run_id", how="left").fillna({"points": 0.0})
    done = paid(root)
    rows = []
    for p in payees.itertuples():
        if p.participant in done and not include_paid:
            continue
        mine = runs[(runs["participant_id"] == p.participant_id) & (pd.to_datetime(runs["finished_at"], utc=True, format="ISO8601") <= pd.Timestamp(p.cashed_out_at))]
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


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--root", default=str(human_data.DATA_DIR), help="the folder with humans.sqlite (default ForagingData)")
    sub = ap.add_subparsers(dest="command", required=True)
    sub.add_parser("status")
    c = sub.add_parser("compute")
    c.add_argument("--out", help="write the table as CSV here (the Prolific bulk file goes beside it, <out>.prolific.csv)")
    c.add_argument("--include-paid", action="store_true")
    c.add_argument("--studies", nargs="*", default=["PCX", "PSC", "PSP"], help="the studies that pay (the first one's fixed payment is Prolific's)")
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
