"""Round 347: an empty answer is a name the graph does not hold, and rewriting it is free.

Sixty-three answers returned no rows. Thirty of them wrote an IRI the graph does not hold: a class
spelled the published ontology's way (`…/concert#concert` for a graph whose class is `…/concert`), a
property under the wrong owner, or a column spelled at table level. The statement is legal, it runs,
and it matches nothing — the store does not complain, so the empty table is indistinguishable from a
question that has no answer, which is why this sat inside the `answer-returned-nothing` bucket for
rounds and read as "the model cannot answer".

Left panel. The funnel, with the four counts that must never be collapsed into one number: 32
statements are proposed a rewrite, 15 stop being empty once only the name changes, 11 of those return
the gold's rows, and 1 goes the other way. Printing "+10" alone cannot tell "the rule rarely fires"
from "the rule fires and the rewrite fails".

Right panel. Where the five buckets moved. The moves sum to zero: 14 questions leave the empty bucket,
11 arrive in `equal`, three arrive still wrong in a projection or value bucket, and question 1,033
leaves `equal` for `row-count-differs` because its gold is blank and its answer is now five rows.

The point of the figure is the price. This repair is a lookup against the schema the prompt was built
from, so no model is called: the +10 is paired inside one answer file (11 won, 1 lost, exact McNemar
p = 0.0063), which is the first mechanism on this board that is both free and significant.
"""
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt


OUT = Path(__file__).resolve().parents[1] / "charts" / "r347_vocabulary.png"

INK = "#1b1b1b"
MUTED = "#6b6b6b"
GRID = "#d8d8d8"
OURS = "#b02020"
COOL = "#4a6f8a"
PALE = "#c3c9ce"

TOTAL = 1034


def panel_funnel(ax: plt.Axes) -> None:
    rows = [
        ("asked and scored", TOTAL, PALE, "1,034"),
        ("returned no rows", 63, COOL, "63"),
        ("named something absent", 32, COOL, "32 proposed"),
        ("stopped being empty", 15, OURS, "15 adopted"),
        ("returned the gold's rows", 11, OURS, "11 gained"),
        ("a blank gold, now answered", 1, "#7a1b1b", "1 lost"),
    ]
    for position, (name, value, colour, tag) in enumerate(reversed(rows)):
        ax.barh(position, value, height=0.44, color=colour, zorder=3)
        label = f"{value:,}"
        ax.text(value + 14, position, f"{label}  {tag}" if tag != f"{value:,}" else label,
                ha="left", va="center", fontsize=7.4, color=INK if colour is not PALE else MUTED)
        ax.text(-16, position, name, ha="right", va="center", fontsize=7.2, color=INK)
    ax.set_xlim(0, TOTAL * 0.62)
    ax.set_ylim(-0.55, len(rows) - 0.45)
    ax.set_yticks([])
    ax.set_xticks([0, 250, 500, 750, 1000])
    ax.tick_params(axis="x", labelsize=6.6, colors=MUTED)
    for spine in ("top", "right", "left"):
        ax.spines[spine].set_visible(False)
    ax.spines["bottom"].set_color(GRID)
    ax.set_title("four counts, not one net: 32 proposed, 15 adopted, 11 gained, 1 lost",
                 fontsize=8.2, color=INK, loc="left", pad=6)


def panel_buckets(ax: plt.Axes) -> None:
    moves = [
        ("equal", 677, 687),
        ("answer-returned-nothing", 63, 49),
        ("values-differ", 64, 66),
        ("row-count-differs", 84, 85),
        ("columns-projection:model-more", 32, 33),
    ]
    for position, (name, before, after) in enumerate(reversed(moves)):
        delta = after - before
        colour = OURS if delta > 0 else COOL
        ax.barh(position, delta, height=0.42, color=colour, zorder=3)
        if delta < 0:
            ax.text(delta + 0.5, position, f"{delta:+d}", ha="left", va="center", fontsize=7.2,
                    color="white", fontweight="bold", zorder=4)
        else:
            ax.text(delta + 0.5, position, f"{delta:+d}", ha="left", va="center", fontsize=7.2,
                    color=colour, fontweight="bold")
        ax.text(-15.5, position, f"{name}", ha="right", va="center", fontsize=6.9, color=INK)
        ax.text(-2.0, position + 0.34, f"{before} → {after}", ha="right", va="center", fontsize=6.2, color=MUTED)
    ax.axvline(0, color=MUTED, linewidth=0.7, zorder=2)
    ax.set_xlim(-19, 13)
    ax.set_ylim(-0.55, len(moves) - 0.40)
    ax.set_yticks([])
    ax.set_xticks([-15, -10, -5, 0, 5, 10])
    ax.tick_params(axis="x", labelsize=6.6, colors=MUTED)
    for spine in ("top", "right", "left"):
        ax.spines[spine].set_visible(False)
    ax.spines["bottom"].set_color(GRID)
    ax.set_title("the moves sum to zero: +10 in `equal`, −14 in the empty bucket", fontsize=8.2,
                 color=INK, loc="left", pad=6)


def main() -> None:
    figure, (left, right) = plt.subplots(
        1, 2, figsize=(11.0, 3.7),
        gridspec_kw={"width_ratios": [1.12, 1.0], "left": 0.135, "right": 0.985, "wspace": 0.86},
    )
    panel_funnel(left)
    panel_buckets(right)
    figure.suptitle(
        "Round 347 — 63 empty answers, 30 misspelled names, and +10 questions for zero calls",
        fontsize=10.2, color=INK, x=0.012, ha="left", y=1.06,
    )
    handles = [
        plt.Rectangle((0, 0), 1, 1, color=OURS),
        plt.Rectangle((0, 0), 1, 1, color=COOL),
        plt.Rectangle((0, 0), 1, 1, color=PALE),
    ]
    figure.legend(handles, ["became correct", "left the empty bucket, still wrong", "the board"],
                  loc="lower left", bbox_to_anchor=(0.012, -0.05), ncol=3, frameon=False,
                  fontsize=6.6, handlelength=1.0, handleheight=0.7, columnspacing=1.2)
    figure.text(
        0.012, -0.115,
        "65.47% → 66.44% (687/1,034), judgeable 68.69% (599/872), 0 dispatches. "
        "Paired inside one answer file: 11 won, 1 lost, exact McNemar p = 0.0063.",
        fontsize=6.9, color=MUTED, ha="left",
    )
    figure.savefig(OUT, dpi=200, bbox_inches="tight", facecolor="white")
    print(f"wrote {OUT}")


if __name__ == "__main__":
    main()
