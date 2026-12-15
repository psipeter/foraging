"""Pilot: Complexity: three sessions of the foraging task, low, medium and high of one knob, in that order (`design/tables/PCX.json`, realised by `cells.py realize design/tables/PCX.json`; designed with
`pilot_report.py`). The participants are told nothing of what varies. Built like FORX (`design/tabled.py`)."""

from design import tabled
from design.common import instruction_page

CODE = "PCX"
TITLE = "Study A"                 # what participants see (the menu, the screens); our name for it is NAME
NAME = "Complexity study"
REQUIRES = ("TUT",)
SHUFFLE_SESSIONS = True           # every participant plays all six sessions (the three base maps and their transposed copies) in an order drawn for them (`session_order.py`, PI 2026-12-08)
ENABLED = False                   # hidden (PI, 2026-12-10), replaced by CX2 as the main experiment (2026-12-11): the design, table, realised cells, assets and files stay; `build_experiment.py` takes it out of the catalog. To offer it again: remove this line and rebuild.
TEMPLATE_SESSION = "FOR_S1"


def instances():
    return tabled.instances_of(CODE)


def groups():
    """Both groups play every session (S1-S3, then M1-M3, the order the shuffle starts from)."""
    base = tabled.groups_of(CODE)
    if not base:
        return base
    names = [i.name for i in tabled.instances_of(CODE, mirrors=True)]
    every = sorted(names, key=lambda n: (n.split("_")[1][0] != "S", n))
    return {g: every for g in base}


def texts():
    return {f"instructions_S{n}.txt": instruction_page() for n in range(1, len(groups()["A"]) // 2 + 1)}
