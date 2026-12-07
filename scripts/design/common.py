"""The instruction page of a foraging session."""

def instruction_page():
    """The instruction text of a session of the foraging task (centred like every popup; one-line sentences end without a period)."""
    return "Foraging task\n\nThis is a new world with **new rules** for points and bushes\nHarvest bushes and take tests to collect **points**\nThe more points you earn, the more ==money== you earn\n\nPress [Enter] to begin"


SCORE_BAR_LABELS = ("harvest everything", "perfect forager")      # the arrows of the end screen's score bar (PI, 2026-12-04): the nearest-bush forager and the marginal-value forager with perfect knowledge of the values (replaced "AI with learning", which participants beat by too much to be motivating)


def score_bar_fields(session):
    """The score bar of a session's end screen (`scoreBarMarks`, `scoreBarLabels`): the two benchmarks of `session` (the nearest-bush forager and the marginal-value forager, each with a human-speed delay per bush visit) from `results/session_benchmarks.json` (`scripts/session_benchmarks.py run`). {} for a session without one (no bar)."""
    import json
    from pathlib import Path
    path = Path(__file__).resolve().parents[2] / "results" / "session_benchmarks.json"
    entry = json.loads(path.read_text()).get(session) if path.exists() else None
    if not entry:
        return {}
    marks = [float(entry[k]) for k in ("nearest", "mvt")]
    return {"scoreBarMarks.Array.size": len(marks), **{f"scoreBarMarks.Array.data[{i}]": v for i, v in enumerate(marks)},
            "scoreBarLabels.Array.size": len(marks), **{f"scoreBarLabels.Array.data[{i}]": label for i, label in enumerate(SCORE_BAR_LABELS)}}
