"""Round 333: the fourth field, drawn for the first time — and the reference row taken apart.

Two panels, because two different claims are usually collapsed into one number here.

Left: Spider4SPARQL dev, execution accuracy, the published systems. Cost is a column rather than an
axis: no system on this board publishes a bill, and an axis would silently drop all of them. The
repository has no arm on this board yet, so the only blue bar is the *reference row* — the benchmark's
own published GPT-3.5 zero-shot answers, re-scored by this harness — and it is drawn hollow with the
word "not our arm" on it, because a reference row is an instrument check, not a score.

Right: what that 10.78% is made of. 111 correct answers, of which 68 answered a question whose gold
returns no rows: two empty result sets compare equal, so execution accuracy cannot tell them apart
from skill. Removing those 68 gives 4.17%. The three denominators (1,030 scored, 962 read, 1,030
minus blank golds) are three different assertions, and the panel prints all three instead of choosing
the flattering one.

Every number is read from `eval/out/sparql4-replay.json` of this round's ¥0 dispatch; the competitor
numbers are the benchmark paper's own table, as recorded in `docs/benchmarks.md`. No model was called
to draw this.
"""
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

OUT = Path(__file__).resolve().parent / "r333_text2sparql.png"

INK = "#1b1b1b"
MUTED = "#6b6b6b"
GRID = "#dcdcdc"
OURS = "#1f4e79"
PROMPTED = "#c98a00"
TRAINED = "#9a9a9a"

# (name, execution accuracy %, kind, cost note)
SYSTEMS = [
    ("SCHEMAFORGE (2025, paper)", 64.18, PROMPTED, "price unpublished"),
    ("AutoGen (2025, paper)", 54.86, PROMPTED, "price unpublished"),
    ("ReAct (2025, paper)", 50.27, PROMPTED, "price unpublished"),
    ("GPT-3.5, 10-shot (paper)", 45.00, PROMPTED, "price unpublished"),
    ("valueNet4SPARQL (fine-tuned)", 42.36, TRAINED, "training cost, unpublished"),
    ("GPT-3.5, 0-shot (paper)", 8.00, PROMPTED, "price unpublished"),
    ("this repository — own arm", None, OURS, "not measured yet (~¥25 planned)"),
    ("reference row, re-scored here", 10.78, OURS, "¥0 — no model called"),
]


def style(ax: plt.Axes) -> None:
    for side in ("top", "right", "left"):
        ax.spines[side].set_visible(False)
    ax.grid(axis="x", color=GRID, linewidth=0.8, zorder=0)
    ax.tick_params(colors=MUTED, labelsize=7.6)
    ax.tick_params(axis="y", length=0)


def left(ax: plt.Axes) -> None:
    rows = list(reversed(SYSTEMS))
    score_max = 70.0
    cost_column = score_max * 1.05
    for position, (name, score, colour, cost) in enumerate(rows):
        if score is not None:
            ours = colour is OURS
            ax.barh(position, score, height=0.56, color=colour if not ours else "none",
                    edgecolor=colour if ours else "none", linewidth=1.6 if ours else 0,
                    hatch="///" if ours else None, zorder=3)
            ax.text(score + score_max * 0.012, position, f"{score:.2f}", va="center", fontsize=7.6,
                    color=INK if ours else MUTED)
        else:
            # A capability with no reading: the label sits where the bar would start, and the row is
            # not filled — an empty bar would read as zero.
            ax.text(0.9, position, "no reading yet", va="center", fontsize=7.2, color=OURS, style="italic")
        ax.text(cost_column, position, cost, va="center", ha="left", fontsize=6.2, color=MUTED, style="italic")
    ax.axvline(score_max, color=GRID, linewidth=0.8, zorder=2)
    ax.set_yticks(range(len(rows)))
    ax.set_yticklabels([row[0] for row in rows], fontsize=7.8, color=INK)
    ax.set_xlim(0, score_max * 1.62)
    ax.set_xticks([0, 20, 40, 60])
    ax.set_ylim(-0.7, len(rows) - 0.4)
    ax.set_xlabel("execution accuracy, Spider4SPARQL dev / test 1,034 (%)", fontsize=8.2, color=MUTED)
    ax.set_title("Text2Sparql · the paper's table, plus one instrument check", fontsize=10, color=INK, loc="left")
    ax.text(0.0, -0.20,
            "the only blue bar is the benchmark's own published answers re-scored by this harness (hollow: not our arm);\n"
            "this repository has not yet generated an answer on this board, so its row says so rather than showing 0",
            fontsize=6.6, color=MUTED, transform=ax.transAxes, linespacing=1.5)
    style(ax)


def composition(ax: plt.Axes) -> None:
    """111 correct answers, split by whether the question had an answer at all."""
    ax.barh(0, 43, height=0.5, color=OURS, zorder=3)
    ax.barh(0, 68, left=43, height=0.5, color="#b7c9d8", zorder=3)
    ax.text(21.5, 0, "43 with rows", ha="center", va="center", fontsize=7.4, color="white")
    ax.text(43 + 34, 0, "68 with a blank gold", ha="center", va="center", fontsize=7.4, color=INK)
    ax.text(113, 0, "61%", va="center", fontsize=8.0, color=MUTED, style="italic")
    ax.set_yticks([0])
    ax.set_yticklabels(["111 correct"], fontsize=7.8, color=INK)
    ax.set_xlim(0, 120)
    ax.set_xticks([0, 25, 50, 75, 100])
    ax.set_ylim(-0.6, 0.6)
    ax.set_xlabel("answers", fontsize=8.0, color=MUTED)
    ax.set_title("111 correct answers, split by whether the gold returns anything", fontsize=9.4, color=INK, loc="left")
    style(ax)


def denominators(ax: plt.Axes) -> None:
    """The same row under the three denominators; none of them is the paper's 8%."""
    readings = [
        ("of 1,030 scored", 10.78, OURS),
        ("of 962 read (68 unread)", 11.54, "#7fa5c4"),
        ("of 1,030, blank golds out", 4.17, "#b7c9d8"),
    ]
    rows = list(reversed(readings))
    for index, (label, value, colour) in enumerate(rows):
        ax.barh(index, value, height=0.46, color=colour, zorder=3)
        ax.text(value + 0.25, index, f"{value:.2f}%", va="center", fontsize=7.8, color=INK)
    ax.set_yticks(range(len(rows)))
    ax.set_yticklabels([row[0] for row in rows], fontsize=7.6, color=INK)
    ax.set_xlim(0, 14)
    ax.set_xticks([0, 4, 8, 12])
    ax.set_ylim(-0.65, len(rows) - 0.35)
    ax.set_xlabel("the same 111 correct answers, as a rate (%)", fontsize=8.0, color=MUTED)
    ax.set_title("three denominators, three assertions — the paper's 8% is none of them", fontsize=9.4, color=INK, loc="left")
    style(ax)


def main() -> None:
    figure = plt.figure(figsize=(15.4, 7.0))
    left_ax = figure.add_axes([0.215, 0.255, 0.36, 0.565])
    top_ax = figure.add_axes([0.665, 0.585, 0.31, 0.16])
    bottom_ax = figure.add_axes([0.665, 0.145, 0.31, 0.30])
    left(left_ax)
    composition(top_ax)
    denominators(bottom_ax)
    figure.suptitle("the fourth field, read for the first time: a board about the archive before it is a board about the model",
                    fontsize=11.5, color=INK, x=0.012, ha="left")
    figure.text(0.012, 0.015,
                "readings: run 48746010608 / local b275855 + round-333 fix — 20/20 graphs on disk (1 empty: orchestra, 0 bytes), gold replay 848 rows / 118 blank / 68 failed (wta_1 truncated at 2,228,224 chars),\n"
                "conformance 130 pairs name an absent predicate (68 of them with a blank gold), statement budget stopped 6 (world_1 pair 764 would not return in any budget: 16m40s on 38,148 triples).\n"
                "cost: ¥0 — no model was called for any reading in this figure. competitors: the paper's own table; none publishes a bill, so their column says unpublished rather than ¥0.",
                fontsize=6.5, color=MUTED, family="monospace", linespacing=1.5)
    figure.savefig(OUT, dpi=200, facecolor="white")
    print(f"wrote {OUT}")


if __name__ == "__main__":
    main()
