"""Round 348: what the answers that return nothing are actually saying.

Round 347 emptied the `answer-returned-nothing` bucket from 63 to 49 by rewriting names the graph does
not hold. That leaves a population nobody had counted, and the plan refused to spend on the empty-result
turn until it was known. The census classifies every answer that returned nothing, in an order that runs
from the strongest statement about the question to the weakest about the answer.

Left panel. The population, by class. `blank gold` is not a failure — the gold returns no rows on this
graph, so an empty answer may be exactly what the board scores — and it is the class a paid turn loses
points on. `name absent` is a defect in a repair that was supposed to be free. `literal absent` is the
class a turn can plausibly fix, and it is empty.

Right panel. The bucket itself, which the census and the scorer computed independently and which agree
to the question: 22 names plus 27 structures is 49. The probe beside it is the measurement that stops a
round of work: rewriting every absent name that has exactly one same-leaf candidate — the strongest case
a name rule could ever have — across 15 of the 22 rows returned no rows at all, so in those statements
the name was not the only defect.

The purchase this cancels: the empty-result turn was priced at ¥2–3 as a re-dispatch of 1,034 questions.
Its target is 49, it contains no value the graph stores differently, and at this arm's measured rate it
costs about ¥0.07.
"""
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt


OUT = Path(__file__).resolve().parents[1] / "charts" / "r348_empties.png"

INK = "#1b1b1b"
MUTED = "#6b6b6b"
GRID = "#d8d8d8"
OURS = "#b02020"
COOL = "#4a6f8a"
PALE = "#c3c9ce"


def panel_population(ax: plt.Axes) -> None:
    rows = [
        ("blank gold — an empty answer may be right", 110, PALE, "110"),
        ("would not run", 11, COOL, "11"),
        ("name absent — the free repair's gap", 22, OURS, "22"),
        ("literal absent — what a turn can fix", 0, "#7a1b1b", "0"),
        ("structure", 27, COOL, "27"),
        ("gold failed", 0, PALE, "0"),
    ]
    for position, (name, value, colour, tag) in enumerate(reversed(rows)):
        if value == 0:
            # A zero drawn as an absent bar reads as a row nobody measured. A tick at the axis with
            # its count beside it says the class exists and holds nobody, which is the finding.
            ax.plot([0, 0], [position - 0.18, position + 0.18], color=colour, linewidth=2.0, zorder=3)
        else:
            ax.barh(position, value, height=0.44, color=colour, zorder=3)
        ax.text(max(value, 0) + 2, position, tag, ha="left", va="center", fontsize=7.4, color=INK)
        ax.text(-3, position, name, ha="right", va="center", fontsize=7.0, color=INK)
    ax.set_xlim(0, 128)
    ax.set_ylim(-0.55, len(rows) - 0.45)
    ax.set_yticks([])
    ax.set_xticks([0, 25, 50, 75, 100])
    ax.tick_params(axis="x", labelsize=6.6, colors=MUTED)
    for spine in ("top", "right", "left"):
        ax.spines[spine].set_visible(False)
    ax.spines["bottom"].set_color(GRID)
    ax.set_title("170 answers returned nothing: the class a turn can fix holds nobody",
                 fontsize=8.2, color=INK, loc="left", pad=6)


def panel_bucket(ax: plt.Axes) -> None:
    ax.barh(1, 22, height=0.40, color=OURS, zorder=3)
    ax.barh(1, 27, left=22, height=0.40, color=COOL, zorder=3)
    ax.text(11, 1, "22", ha="center", va="center", fontsize=8.0, color="white", fontweight="bold")
    ax.text(35.5, 1, "27", ha="center", va="center", fontsize=8.0, color="white", fontweight="bold")
    ax.text(-2, 1.32, "the bucket the scorer counts", ha="right", va="center", fontsize=7.0, color=INK)
    ax.text(49 + 2, 1, "49", ha="left", va="center", fontsize=8.4, color=INK, fontweight="bold")

    # The probe, drawn as what it recovered: nothing, out of fifteen rows and twenty-seven rewrites.
    ax.barh(-0.6, 15, height=0.40, color=PALE, zorder=3)
    ax.text(7.5, -0.6, "15 rows rewritten", ha="center", va="center", fontsize=7.2, color=INK)
    ax.plot([0, 0], [-1.47, -1.23], color=OURS, linewidth=2.0, zorder=3)
    ax.text(1.5, -1.35, "0 came back with rows", ha="left", va="center", fontsize=7.2, color=OURS, fontweight="bold")
    ax.text(-2, -0.6, "27 names, one candidate each", ha="right", va="center", fontsize=7.0, color=MUTED)
    ax.text(-2, -1.35, "what they recovered", ha="right", va="center", fontsize=7.0, color=MUTED)

    ax.set_xlim(0, 62)
    ax.set_ylim(-1.9, 1.75)
    ax.set_yticks([])
    ax.set_xticks([0, 15, 30, 45])
    ax.tick_params(axis="x", labelsize=6.6, colors=MUTED)
    for spine in ("top", "right", "left"):
        ax.spines[spine].set_visible(False)
    ax.spines["bottom"].set_color(GRID)
    ax.set_title("the bucket is 22 names + 27 structures, and a better name rule buys zero",
                 fontsize=8.2, color=INK, loc="left", pad=6)


def main() -> None:
    figure, (left, right) = plt.subplots(
        1, 2, figsize=(11.2, 3.7),
        gridspec_kw={"width_ratios": [1.15, 1.0], "left": 0.20, "right": 0.985, "wspace": 0.55},
    )
    panel_population(left)
    panel_bucket(right)
    figure.suptitle(
        "Round 348 — 49 empty answers, decomposed: no value is spelled wrongly, and no name rule recovers a row",
        fontsize=10.0, color=INK, x=0.012, ha="left", y=1.06,
    )
    handles = [
        plt.Rectangle((0, 0), 1, 1, color=OURS),
        plt.Rectangle((0, 0), 1, 1, color=COOL),
        plt.Rectangle((0, 0), 1, 1, color=PALE),
    ]
    figure.legend(handles, ["free repair's remaining gap", "structural", "not a failure / not recovered"],
                  loc="lower left", bbox_to_anchor=(0.012, -0.05), ncol=3, frameon=False,
                  fontsize=6.6, handlelength=1.0, handleheight=0.7, columnspacing=1.2)
    figure.text(
        0.012, -0.115,
        "The empty-result turn was priced at ¥2–3 as a 1,034-question re-dispatch. Its target is 49, "
        "and at this arm's measured rate it costs about ¥0.07. 0 dispatches this round.",
        fontsize=6.9, color=MUTED, ha="left",
    )
    figure.savefig(OUT, dpi=200, bbox_inches="tight", facecolor="white")
    print(f"wrote {OUT}")


if __name__ == "__main__":
    main()
