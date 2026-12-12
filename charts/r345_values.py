"""Round 345: what the 64 `values-differ` answers actually did, and the base rate that decides the rule.

The previous round left a sentence in the plan: "`values-differ` 58 二分（漏约束 / 换谓词），只对'漏约束'
写规则". A rule for that half was priced at ¥2. This figure is the count that was taken before paying,
and it says two things that the sentence could not.

Left panel. The 64 answers that ran, compared as *predicate sets* with the two spellings of one
property normalised to one key. 43 substituted a property, 13 use exactly the gold's predicates, 4 are
the gold's plan with a predicate missing, 4 add one. The "missing constraint" population is 4 — the
number the plan was going to buy a rule for was 58, which is the count of answers whose sets are not
*equal* and therefore includes every substitution and every filter difference.

Right panel. The same relation, counted on the 630 answers the board scores correct: 58 of them also
drop a predicate and are right anyway, 113 substitute a property and are right. Dropping a constraint
is a habit with a 58 : 4 record, and a sentence that forbids it would be a sentence written against
fourteen correct answers for every one it could fix. Round 343 measured the same shape on the
projection bucket — 258 right to 29 wrong, 8.9 : 1 — and cancelled a dispatch on it. This one is
14.5 : 1, and cancels the same way.

The numbers are `eval/baseline/spider4sparql-failures.json`'s bucket table replayed with the census in
`eval/text2sparql/values.ts`; the replay is free (no model, the answers are a file) and reproduces all
twelve buckets of the committed table exactly.
"""
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

OUT = Path(__file__).resolve().parents[1] / "charts" / "r345_values_census.png"

INK = "#1b1b1b"
MUTED = "#6b6b6b"
GRID = "#d8d8d8"
OURS = "#b02020"
COOL = "#4a6f8a"
PALE = "#9aa5ad"

RELATIONS = [
    ("substituted a property", 43, COOL, "mixed"),
    ("same predicates, another value", 13, PALE, "equal"),
    ("dropped a predicate", 4, OURS, "subset"),
    ("added a predicate", 4, PALE, "superset"),
]

BASE_RATE = [
    ("dropped a predicate, and was right", 58, GRID),
    ("dropped a predicate, and was wrong", 4, OURS),
]

# The reference the decision is read against: round 343's projection census on the same board.
PROJECTION = (258, 29)


def style(ax: plt.Axes) -> None:
    for side in ("top", "right", "left"):
        ax.spines[side].set_visible(False)
    ax.grid(axis="x", color=GRID, linewidth=0.8, zorder=0)
    ax.tick_params(colors=MUTED, labelsize=7.4)
    ax.tick_params(axis="y", length=0)


def panel(ax: plt.Axes, rows, title: str, note: str, width: float) -> None:
    rows = list(reversed(rows))
    for position, (name, value, colour, *_rest) in enumerate(rows):
        ax.barh(position, value, height=0.5, color=colour, zorder=3)
        ax.text(value + width * 0.015, position, f"{value}", va="center", fontsize=8.2,
                color=INK if colour is OURS else MUTED, fontweight="bold" if colour is OURS else "normal")
    ax.set_yticks([])
    for position, row in enumerate(rows):
        ax.text(-0.018, position, row[0], transform=ax.get_yaxis_transform(), ha="right", va="center",
                fontsize=7.8, color=INK if row[2] is OURS else MUTED)
    ax.set_xlim(0, width)
    ax.set_ylim(-0.6, len(rows) - 0.4)
    ax.set_title(title, fontsize=9.6, color=INK, loc="left", pad=8)
    # TransAxes rather than data coordinates: the note has to sit under whatever the axis ends up
    # being, and a data y of -1.02 put it in the middle of the plot the first time this was drawn.
    ax.text(0, -0.22, note, transform=ax.transAxes, fontsize=6.6, color=MUTED, va="top", linespacing=1.5)


def main() -> None:
    figure, (left, right) = plt.subplots(
        1, 2, figsize=(10.8, 4.5),
        gridspec_kw={"width_ratios": [1.0, 1.0], "left": 0.235, "right": 0.975, "wspace": 1.12},
    )
    style(left)
    style(right)

    panel(
        left, RELATIONS,
        "the 64 answers that ran and differed by value",
        "predicate sets compared with both spellings of one property normalised —\n"
        "the plan called this population 58; the missing-constraint half is 4",
        52,
    )
    panel(
        right, BASE_RATE,
        "the same relation, on the 630 answers the board scores correct",
        "58 : 4 — a sentence forbidding the drop would be written against fourteen\n"
        "correct answers for every wrong one it could reach",
        78,
    )
    # The reference is a ratio, not a position on this axis: `PROJECTION` counts answers, and the
    # first draft drew it at x=258 on an axis that stops at 78. It belongs in the note.
    right.text(0, -0.32,
               f"round 343's projection bucket had the same shape: {PROJECTION[0]} right to "
               f"{PROJECTION[1]} wrong, 8.9 : 1, and its dispatch was cancelled the same way",
               transform=right.transAxes, fontsize=6.4, color=OURS, va="top", linespacing=1.5)

    figure.suptitle(
        "Round 345 — the missing-constraint half of `values-differ` is 4 answers, not 58",
        fontsize=10.4, color=INK, x=0.012, ha="left", y=1.0,
    )
    figure.text(
        0.012, -0.20,
        "Spider4SPARQL dev, 1,034 questions; 972 replayed from round 342's answer file (sha256 f24ebdc7…), "
        "630 correct, 64 `values-differ`.\n"
        "Reproduced from `eval/baseline/spider4sparql-failures.json` with the census in `eval/text2sparql/values.ts`; "
        "no model was called.",
        fontsize=6.4, color=MUTED, ha="left", linespacing=1.7,
    )
    figure.savefig(OUT, dpi=220, bbox_inches="tight", facecolor="white")
    print(f"wrote {OUT}")


if __name__ == "__main__":
    main()
