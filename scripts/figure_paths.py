"""Where figures go (PI, 2026-12-08): one root folder, `figures/`, with a folder per topic, so that what a script draws is easy to find. Scripts take their default output from here.

    figures/value_maps/    the value maps: examples, the half-peak region, the counterbalance's ten maps, every session's map with its selection grids (session_maps.py, counterbalance.py, map_region.py, value_map_examples.py)
    figures/pilots/        the pilots' design figures: trends, selection grids and their schedules and plans, harvest rules, the grid simulators (pilot_figures.py, grid_schedule.py, dense_grid.py, selection_plus.py, ...)
    figures/learning/      figures of the participants' data: within-session learning, value against time, strategy scores (learning_figure.py, learning_foraging.py, learning_selection.py, strategy_plot.py)
    figures/fine_grid/     the fine selection grid's analyses: lattices, skill resolution, picks and information, the grids' sensitivity (fine_grid.py, pick_information.py, grid_sensitivity.py)
    figures/agents/        simulated agents: the battery, the analysis of the results database, the pilot previews (battery.py, analysis.py, pilot_report.py)
    figures/mockups/       mockups of screens and other design pictures made for a decision
    figures/screenshots/   screenshots of the game and the Editor kept for the record
    figures/_scratch/      throwaway renders (git ignores it): sets of candidate screenshots, previews

A figure script writes its tidy tables, its provenance and its text summary next to the image, under the same name (`<out>.png`, `<out>.csv`, `<out>_provenance.json`, `<out>_summary.txt`). Analysis tables that other scripts READ (the agents' and
the participants' tidy tables, the results database, run data) stay under `results/` and `ForagingData/`. `scripts/figure_index.py` writes `figures/INDEX.md`, a list of every file with its size and date.
"""

from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FIGURES = ROOT / "figures"
TOPICS = ("value_maps", "pilots", "learning", "fine_grid", "agents", "mockups", "screenshots", "_scratch")


def figure_dir(topic):
    """The folder of a topic (not created: a script creates it when it writes)."""
    if topic not in TOPICS:
        raise ValueError(f"unknown figure topic {topic!r}: one of {', '.join(TOPICS)}")
    return FIGURES / topic


def figure_path(topic, name):
    """`figures/<topic>/<name>` (not created)."""
    return figure_dir(topic) / name
