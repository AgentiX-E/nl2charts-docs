"""Round 334: the first bar on this board that is ours.

Left: Spider4SPARQL dev, execution accuracy, the published systems. Cost is a column rather than an
axis — no system on this board publishes a bill, and an axis would silently drop all of them. This
round the blue bar is filled: 478 of 1,034, answered one call a question for ¥1.31. The reference row
stays hollow, because the benchmark's own published answers are an instrument check, not a score.

Right: what 46.23% is made of. 478 correct, of which 46 answered a question whose gold returns no
rows — two empty result sets compare equal, so execution accuracy cannot tell them apart from skill.
The same subtraction is applied to both rows (numerator out, denominator untouched): 432 / 1,034 =
41.78% here, 47 / 1,030 = 4.56% for the reference row. The three denominators are three assertions,
printed rather than chosen.

Every number is read from this round's dispatch; the competitor numbers are the benchmark paper's own
table, as recorded in `docs/benchmarks.md`.
"""
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

OUT = Path(__file__).resolve().parent / "r334_text2sparql.png"

INK = "#1b1b1b"
MUTED = "#6b6b6b"
GRID = "#dcdcdc"
OURS = "#1f4e79"
PALE = "#7fa5c4"
PROMPTED = "#c98a00"
TRAINED = "#9a9a9a"

# (name, execution accuracy %, kind, cost note)
SYSTEMS = [
    ("SCHEMAFORGE (2025, paper)", 64.18, PROMPTED, "price unpublished"),
    ("AutoGen (2025, paper)", 54.86, PROMPTED, "price unpublished"),
    ("ReAct (2025, paper)", 50.27, PROMPTED, "price unpublished"),
    ("this repo — own arm (dev)", 46.23, OURS, "¥1.31 / 1,034 questions"),
    ("GPT-3.5, 10-shot (paper)", 45.00, PROMPTED, "price unpublished"),
    ("valueNet4SPARQL (fine-tuned)", 42.36, TRAINED, "training cost, unpublished"),
    ("GPT-3.5, 0-shot (paper)", 8.00, PROMPTED, "price unpublished"),
    ("reference row (re-scored)", 11.36, PALE, "¥0 — no model called"),
]


def style(ax: plt.Axes) -> None:
    for side in ("top", "right", "left"):
        ax.spines[side].set_visible(False)
    ax.grid(axis="x", color=GRID, linewidth=0.8, zorder=0)
    ax.tick_params(colors=MUTED, labelsize=7.6)
    ax.tick_params(axis="y", length=0, pad=9)


def left(ax: plt.Axes) -> None:
    rows = list(reversed(SYSTEMS))
    score_max = 70.0
    cost_column = score_max * 1.05
    for position, (name, score, colour, cost) in enumerate(rows):
        filled = colour is OURS
        hollow = colour is PALE
        ax.barh(position, score, height=0.56,
                color=colour if filled else "none",
                edgecolor=colour if hollow else "none",
                linewidth=1.6 if hollow else 0,
                hatch="///" if hollow else None, zorder=3)
        ax.text(score + score_max * 0.012, position, f"{score:.2f}", va="center", fontsize=7.8,
                color=INK if (filled or hollow) else MUTED,
                fontweight="bold" if filled else "normal")
        ax.text(cost_column, position, cost, va="center", ha="left", fontsize=6.2, color=MUTED, style="italic")
    ax.axvline(score_max, color=GRID, linewidth=0.8, zorder=2)
    ax.set_yticks(range(len(rows)))
    ax.set_yticklabels([row[0] for row in rows], fontsize=7.8, color=INK)
    ax.set_xlim(0, score_max * 1.62)
    ax.set_xticks([0, 20, 40, 60])
    ax.set_ylim(-0.7, len(rows) - 0.4)
    ax.set_xlabel("execution accuracy, Spider4SPARQL dev / test 1,034 (%)", fontsize=8.2, color=MUTED)
    ax.set_title("Text2Sparql · the first bar on this board that is ours", fontsize=10, color=INK, loc="left")
    ax.text(0.0, -0.34,
            "filled: this repository's arm, one call per question, scored by the same comparison as the published answers;\n"
            "hollow: the benchmark's own published answers re-scored here. their table is a test split and this is dev,\n"
            "so 46.23 is a level, not a placing — and SCHEMAFORGE's 18-point lead is a mechanism this arm does not have.",
            fontsize=6.6, color=MUTED, transform=ax.transAxes, linespacing=1.5)
    style(ax)


def composition(ax: plt.Axes) -> None:
    """478 correct answers, split by whether the question had an answer at all."""
    ax.barh(0, 432, height=0.5, color=OURS, zorder=3)
    ax.barh(0, 46, left=432, height=0.5, color="#b7c9d8", zorder=3)
    ax.text(216, 0, "432 with rows", ha="center", va="center", fontsize=7.4, color="white")
    ax.text(432 + 23, 0, "46", ha="center", va="center", fontsize=6.8, color=INK)
    ax.text(486, 0, "9.6%", va="center", fontsize=8.0, color=MUTED, style="italic")
    ax.set_yticks([0])
    ax.set_yticklabels(["478 correct"], fontsize=7.8, color=INK)
    ax.set_xlim(0, 520)
    ax.set_xticks([0, 125, 250, 375, 500])
    ax.set_ylim(-0.6, 0.6)
    ax.set_xlabel("answers", fontsize=8.0, color=MUTED)
    ax.set_title("478 correct answers, split by whether the gold returns anything", fontsize=9.4, color=INK, loc="left")
    style(ax)


def denominators(ax: plt.Axes) -> None:
    """The same 478 under three denominators, against the reference row under the same rule."""
    readings = [
        ("our arm: of 1,034", 46.23, OURS),
        ("our arm: of 965 run", 49.53, "#3d6f9c"),
        ("our arm: blank out", 41.78, "#b7c9d8"),
        ("reference: of 1,030", 11.36, PALE),
        ("reference: blank out", 4.56, "#d5e0ea"),
    ]
    rows = list(reversed(readings))
    for index, (label, value, colour) in enumerate(rows):
        ax.barh(index, value, height=0.52, color=colour, zorder=3)
        ax.text(value + 0.6, index, f"{value:.2f}%", va="center", fontsize=7.4, color=INK)
    ax.set_yticks(range(len(rows)))
    ax.set_yticklabels([row[0] for row in rows], fontsize=7.2, color=INK)
    ax.set_xlim(0, 58)
    ax.set_xticks([0, 15, 30, 45])
    ax.set_ylim(-0.7, len(rows) - 0.35)
    ax.set_xlabel("the same rule applied to both rows: numerator out, denominator untouched (%)",
                  fontsize=7.8, color=MUTED)
    ax.set_title("three denominators for our arm, and the same rule on the reference row",
                 fontsize=9.0, color=INK, loc="left")
    style(ax)


def main() -> None:
    figure = plt.figure(figsize=(15.4, 7.0))
    left_ax = figure.add_axes([0.225, 0.345, 0.35, 0.49])
    top_ax = figure.add_axes([0.675, 0.625, 0.30, 0.14])
    bottom_ax = figure.add_axes([0.675, 0.115, 0.30, 0.36])
    left(left_ax)
    composition(top_ax)
    denominators(bottom_ax)
    figure.suptitle("the board now has a reading of ours: 46.23% for ¥1.31 — and the two corrections that sit beside it",
                    fontsize=11.5, color=INK, x=0.012, ha="left")
    figure.text(0.012, 0.015,
                "readings: 478 EA / 46.23% of 1,034 (49.53% of the 965 read), 487 wrong, 69 unread; 46 of the 478 answered a question whose gold returns no rows.\n"
                "gold replay 848 rows / 118 blank / 68 failed; conformance 130 pairs name an absent predicate (68 with a blank gold); budget stopped 7.\n"
                "cost ¥1.31 for 1,034 calls = ¥0.0013 a question (1,182,844 prompt tokens, 925,056 of them cached, + 94,877 completion).\n"
                "the reference row moved 10.78 → 11.36 because both sides now pass the same prefix normaliser: six answers declare no prefix and are correct under it.",
                fontsize=6.5, color=MUTED, family="monospace", linespacing=1.5)
    figure.savefig(OUT, dpi=200, facecolor="white")
    print(f"wrote {OUT}")


if __name__ == "__main__":
    main()
