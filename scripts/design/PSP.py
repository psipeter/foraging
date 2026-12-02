"""Pilot: Sparsity: three sessions of the foraging task, low, medium and high of one knob, in that order (`design/tables/PSP.json`, realised by `cells.py realize design/tables/PSP.json`; designed with
`pilot_report.py`). The participants are told nothing of what varies. Built like FORX (`design/tabled.py`)."""

from design import tabled
from design.common import instruction_page

CODE = "PSP"
TITLE = "Study C"                 # what participants see (the menu, the screens); our name for it is NAME
NAME = "Sparsity study"
REQUIRES = ("PCX", "PSC")
TEMPLATE_SESSION = "FOR_S1"


def instances():
    return tabled.instances_of(CODE)


def groups():
    return tabled.groups_of(CODE)


def texts():
    return {f"instructions_S{n}.txt": instruction_page() for n in range(1, len(groups()["A"]) + 1)}
