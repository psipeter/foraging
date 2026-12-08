"""The instruction page of a foraging session."""

def instruction_page():
    """The instruction text of a session of the foraging task (centred like every popup; one-line sentences end without a period)."""
    return "Foraging task\n\nThis is a new world with a **new rule** for points and bushes\nHarvest bushes and take tests to collect **points**\nThe more points you earn, the more ==money== you earn\n\nPress [Enter] to begin"


BONUS_PER_100_POINTS = 0.03      # the main study's bonus (PI, 2026-12-04; $0.05 until 2026-12-09, when the tutorial's fixed pay went to $2.00 and the bonus to $0.04, and later that day to $0.03 with 200 points per test), shown under the total on the end screen of PCX and PSC sessions (`scoreMoneyPer100Points`); the experiments' `paymentBonus` is the same number, set on the experiment asset


SCORE_STAR_HINTS = (          # the hint under the stars, by the number of stars earned ({pct}: percent of the ideal forager's points, {more}: percent above the unselective forager, unused now; PI, 2026-12-07)
    "You earned less than the unselective forager, who takes every nearby bush. To improve, spend more time harvesting from nearby bushes.",
    "You matched the unselective forager, who takes every nearby bush. To improve, be more discerning about which bushes you harvest.",
    "You earned {pct}% of the ideal forager's points. To improve, quickly learn how color and shape affect points, then exploit your knowledge.",
    "You earned {pct}% of the ideal forager's points. To improve, forage more efficiently and test more precisely.",
    "Great job! You earned {pct}% of the ideal forager's points.")


def score_bar_fields(session):
    """The score bar of a session's end screen (`scoreBarMarks`, `scoreStarHints`): the two benchmarks of `session` (the nearest-bush forager with the expected points of random selections and the best true-value forager with perfect selections: "harvest everything" with a human-speed delay per bush visit, the perfect forager without one) from `results/session_benchmarks.json` (`scripts/session_benchmarks.py run`). {} for a session without one (no bar)."""
    import json
    from pathlib import Path
    path = Path(__file__).resolve().parents[2] / "results" / "session_benchmarks.json"
    entry = json.loads(path.read_text()).get(session) if path.exists() else None
    if not entry:
        return {}
    marks = [float(entry["nearest"] + entry.get("selection_random", 0)), float(entry["perfect"] + entry.get("selection_perfect", 0))]          # each arrow is foraging plus selection: random picks for "harvest everything", every pick perfect for "perfect forager"
    fields = {"scoreBarMarks.Array.size": len(marks), **{f"scoreBarMarks.Array.data[{i}]": v for i, v in enumerate(marks)}}
    for name, texts in (("scoreStarHints", SCORE_STAR_HINTS),):
        fields[f"{name}.Array.size"] = len(texts)
        fields.update({f"{name}.Array.data[{i}]": t for i, t in enumerate(texts)})
    return fields
