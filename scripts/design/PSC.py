"""Pilot: Spacing: three sessions of the foraging task, low, medium and high of one knob, in that order (`design/tables/PSC.json`, realised by `cells.py realize design/tables/PSC.json`; designed with
`pilot_report.py`). The participants are told nothing of what varies. Built like FORX (`design/tabled.py`)."""

from design import tabled
from design.common import instruction_page

CODE = "PSC"
TITLE = "Study B"                 # what participants see (the menu, the screens); our name for it is NAME
NAME = "Spacing study"
REQUIRES = ("PCX",)
ENABLED = False                   # hidden for the next pilot iteration (PI, 2026-12-08): the menu offers TUT and PCX only. The design, table, realised cells, assets and files stay; `build_experiment.py` takes it out of the catalog; it stays in `counterbalance.SEQUENCE` (it comes after PCX, so the alternation of TUT and PCX does not change). To bring it back: remove this line and rebuild.
TEMPLATE_SESSION = "FOR_S1"


def instances():
    return tabled.instances_of(CODE)


def groups():
    return tabled.groups_of(CODE)


def texts():
    return {f"instructions_S{n}.txt": instruction_page() for n in range(1, len(groups()["A"]) + 1)}
