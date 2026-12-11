"""Round 335: the bar moved, and the move is paired inside one dispatch.

Left: Spider4SPARQL dev, execution accuracy, the published systems. Cost is a column rather than an
axis — no system on this board publishes a bill, and an axis would silently drop all of them. Two blue
bars now: 53.77 (556 of 1,034, ¥1.33 of which the repair is ¥0.11) and 46.23 (478, the arm alone it
replaced). The reference row stays hollow, because the benchmark's own published answers are an
instrument check, not a score.

The gap between the two blue bars is 7.54pp and is NOT the repair's effect: they are two dispatches.
The effect is paired inside one dispatch — 481 before, 556 after, 75 right only after, 0 only before,
exact McNemar p < 0.001 — which is +7.25pp. The footer says both.

Right: what 53.77% is made of. 556 correct, of which 51 answered a question whose gold returns no rows
— two empty result sets compare equal, so execution accuracy cannot tell them apart from skill. The
same subtraction is applied to both rows (numerator out, denominator untouched): 505 / 1,034 = 48.84%
here, 47 / 1,030 = 4.56% for the reference row. The three denominators are three assertions, printed
rather than chosen.

Every number is read from this round's dispatch; the competitor numbers are the benchmark paper's own
table, as recorded in `docs/benchmarks.md`.
"""
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

OUT = Path(__file__).resolve().parent / "r335_text2sparql.png"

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
    ("this repo — with repair (dev)", 53.77, OURS, "¥1.33 / 1,034 (repair ¥0.11)"),
    ("ReAct (2025, paper)", 50.27, PROMPTED, "price unpublished"),
    ("this repo — arm alone (dev)", 46.23, "#3d6f9c", "¥1.31 / 1,034 questions"),
    ("GPT-3.5, 10-shot (paper)", 45.00, PROMPTED, "price unpublished"),
    ("valueNet4SPARQL (fine-tuned)", 42.36, TRAINED, "training cost, unpublished"),
    ("reference row (re-scored)", 11.36, PALE, "¥0 — no model called"),
    ("GPT-3.5, 0-shot (paper)", 8.00, PROMPTED, "price unpublished"),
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
        # Two blues are filled: the shipped arm and the arm it replaced. Only the re-scored
        # reference row is hollow, because an instrument check must never look like an arm.
        filled = colour in (OURS, "#3d6f9c")
        hollow = colour is PALE
        ax.barh(position, score, height=0.56,
                color=colour if filled else "none",
                edgecolor=colour if hollow else "none",
                linewidth=1.6 if hollow else 0,
                hatch="///" if hollow else None, zorder=3)
        ax.text(score + score_max * 0.012, position, f"{score:.2f}", va="center", fontsize=7.8,
                color=INK if (filled or hollow) else MUTED,
                fontweight="bold" if colour is OURS else "normal")
        ax.text(cost_column, position, cost, va="center", ha="left", fontsize=6.2, color=MUTED, style="italic")
    ax.axvline(score_max, color=GRID, linewidth=0.8, zorder=2)
    ax.set_yticks(range(len(rows)))
    ax.set_yticklabels([row[0] for row in rows], fontsize=7.8, color=INK)
    ax.set_xlim(0, score_max * 1.62)
    ax.set_xticks([0, 20, 40, 60])
    ax.set_ylim(-0.7, len(rows) - 0.4)
    ax.set_xlabel("execution accuracy, Spider4SPARQL dev / test 1,034 (%)", fontsize=8.2, color=MUTED)
    ax.set_title("Text2Sparql · the shipped arm, and the arm it replaced", fontsize=10, color=INK, loc="left")
    ax.text(0.0, -0.34,
            "filled: this repository's shipped arm, one call a question plus a repair that may only replace an answer that did not run;\n"
            "pale blue: the same arm without the repair (round 334). hollow: the benchmark's own published answers re-scored here.\n"
            "their table is a test split and this is dev, so both blues are levels, not placings — and the distance between them is two dispatches.",
            fontsize=6.6, color=MUTED, transform=ax.transAxes, linespacing=1.5)
    style(ax)


def composition(ax: plt.Axes) -> None:
    """556 correct answers, split by whether the question had an answer at all."""
    ax.barh(0, 505, height=0.5, color=OURS, zorder=3)
    ax.barh(0, 51, left=505, height=0.5, color="#b7c9d8", zorder=3)
    ax.text(252, 0, "505 with rows", ha="center", va="center", fontsize=7.4, color="white")
    ax.text(505 + 23, 0, "51", ha="center", va="center", fontsize=6.8, color=INK)
    ax.text(556, 0, "9.2%", va="center", fontsize=8.0, color=MUTED, style="italic")
    ax.set_yticks([0])
    ax.set_yticklabels(["556 correct"], fontsize=7.8, color=INK)
    ax.set_xlim(0, 600)
    ax.set_xticks([0, 150, 300, 450, 600])
    ax.set_ylim(-0.6, 0.6)
    ax.set_xlabel("answers", fontsize=8.0, color=MUTED)
    ax.set_title("556 correct answers, split by whether the gold returns anything", fontsize=9.4, color=INK, loc="left")
    style(ax)


def denominators(ax: plt.Axes) -> None:
    """The same 556 under three denominators, against the reference row under the same rule."""
    readings = [
        ("our arm: of 1,034", 53.77, OURS),
        ("our arm: of 965 run", 57.62, "#3d6f9c"),
        ("our arm: blank out", 48.84, "#b7c9d8"),
        ("reference: of 1,030", 11.36, PALE),
        ("reference: blank out", 4.56, "#d5e0ea"),
    ]
    rows = list(reversed(readings))
    for index, (label, value, colour) in enumerate(rows):
        ax.barh(index, value, height=0.52, color=colour, zorder=3)
        ax.text(value + 0.6, index, f"{value:.2f}%", va="center", fontsize=7.4, color=INK)
    ax.set_yticks(range(len(rows)))
    ax.set_yticklabels([row[0] for row in rows], fontsize=7.2, color=INK)
    ax.set_xlim(0, 68)
    ax.set_xticks([0, 20, 40, 60])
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
    figure.suptitle("the board moved 481 → 556 on 75 pairs for ¥0.11 — and 7.54pp of visible gap is two dispatches, not the repair",
                    fontsize=11.5, color=INK, x=0.012, ha="left")
    figure.text(0.012, 0.015,
                "readings: 556 EA / 53.77% of 1,034 (57.62% of the 965 read), 409 wrong, 69 unread; 51 of the 556 answered a question whose gold returns no rows.\n"
                "paired inside one dispatch: 481 both right / 0 only before the repair / 75 only after / 409 neither, 7.77% discordant, exact McNemar p < 0.001.\n"
                "cost ¥1.33 for 1,110 calls (1,034 answers + 76 repairs): 1,290,176 prompt tokens (1,065,844 cached) + 104,408 completion; the repair is ¥0.11.\n"
                "the zero in the before-only column is the constraint: an answer that ran is never replaced, so the gain cannot be anything but the after-only column.\n"
                "arm alone (the ablation row): 478 / 46.23% for ¥1.31, and 483 / 46.71% on a second dispatch, 41 pairs apart (4.24%, p = 0.533).",
                fontsize=6.3, color=MUTED, family="monospace", linespacing=1.5)
    figure.savefig(OUT, dpi=200, facecolor="white")
    print(f"wrote {OUT}")


if __name__ == "__main__":
    main()
