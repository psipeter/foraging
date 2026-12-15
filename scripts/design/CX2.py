"""CX2: the feature-learning study's three maps (PI, 2026-12-10), one session each in the order easy, medium, hard (`design/tables/CX2.json`, realised by `cells.py realize design/tables/CX2.json`): an additive plus
(w_shape 0.80, w_color 0.20, w_conjunction 0.00), an equal plus with a hole at its crossing (0.35 / 0.35 / 0.29) and two opposite bumps (0.04 / 0.04 / 0.92), `value_maps.cx2`; the participants are told nothing of what varies.
Built like PCX (`design/tabled.py`), with five selections (the schedule of PCX) in place of the battery of `scripts/cx2_items.py` (a pair-test screen, not built). Offered in the catalog while `ENABLED` is True."""

from design import tabled
from design.common import instruction_page

CODE = "CX2"
TITLE = "Study D"                 # what participants see (the menu, the screens); our name for it is NAME
NAME = "Feature-learning study"
REQUIRES = ("TUT",)
ENABLED = True                    # the main experiment (PI, 2026-12-11), in place of PCX: offered in the catalog; set False to hide it (the design, table, realised cells, assets and files stay)
TEMPLATE_SESSION = "FOR_S1"


def instances():
    return tabled.instances_of(CODE)


def texts():
    return {f"instructions_S{n}.txt": instruction_page() for n in range(1, len(instances()) + 1)}
