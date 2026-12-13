"""Round 350: the same 944 answers under a second convention.

The board compares arity first, and that is what makes its row comparable with the published ones. The
round asks a narrower question: how many of the answers that differ *only* in width are the same answer
shown with one column more, where that column exists because the query sorted or grouped by it?

Left panel. The 81 answers whose only difference is width, by the bucket the board already puts them
in. The dark segment is what the rule recovers: 11 of the 33 model-more, 4 of the 17 gold-more, and
nothing from `columns-differ` — where the width is not the whole difference either. The population is
not new; it is a subset of the 52 projection answers the board names, counted another way.

Middle panel. Where the extra column was bound, shed against not shed. `HAVING` is empty: the counts the
answers filter on are filtered inside the group pattern, which is where a join lives, so 67 columns sit
on the far side of a line this rule does not cross, and 22 appear nowhere but the projection.

Right panel. The two numbers on the same population, and what is outside it: 90 questions this machine
cannot compare, 53 of which the board counts correct — which is why the board's count here is 624 and
not 689. A chart that drew 639 against 689 would be comparing two populations and calling it a gain.
"""
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle


OUT = Path(__file__).resolve().parents[1] / "charts" / "r350_auxiliary.png"

INK = "#1b1b1b"
MUTED = "#6b6b6b"
GRID = "#d8d8d8"
OURS = "#b02020"
COOL = "#4a6f8a"
PALE = "#c3c9ce"


def panel_buckets(ax: plt.Axes) -> None:
    rows = [
        ("model\nmore", 33, 11),
        ("gold\nmore", 17, 4),
        ("columns\ndiffer", 27, 0),
        ("returned\nnothing", 4, 0),
    ]
    width = 0.56
    for position, (label, total, recovered) in enumerate(rows):
        ax.add_patch(Rectangle((position - width / 2, 0), width, total, color=PALE, linewidth=0))
        if recovered:
            ax.add_patch(Rectangle((position - width / 2, 0), width, recovered, color=OURS, linewidth=0))
        ax.text(position, total + 0.9, f"{total}", ha="center", va="bottom", fontsize=10, color=INK)
        if recovered:
            ax.text(position, total + 4.4, f"{recovered} recovered", ha="center", va="bottom",
                    fontsize=8.5, color=OURS)
        ax.text(position, -1.6, label, ha="center", va="top", fontsize=8.5, color=MUTED,
                linespacing=1.3)
    ax.set_ylim(0, 46)
    ax.set_xlim(-0.65, len(rows) - 0.35)
    ax.set_xticks([])
    ax.set_yticks([0, 10, 20, 30, 40])
    ax.tick_params(axis="y", colors=MUTED, labelsize=8)
    ax.grid(axis="y", color=GRID, linewidth=0.7)
    ax.set_axisbelow(True)
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    ax.spines["left"].set_color(GRID)
    ax.spines["bottom"].set_visible(False)
    ax.set_title("81 width-only answers, and the 15 that are\nthe same answer one column wider",
                 fontsize=10.5, color=INK, loc="left", pad=10)
    ax.set_ylabel("answers", fontsize=9, color=MUTED)


def panel_binding(ax: plt.Axes) -> None:
    rows = [
        ("GROUP BY", 62, True),
        ("ORDER BY", 42, True),
        ("HAVING", 0, True),
        ("in the pattern", 67, False),
        ("nowhere but SELECT", 22, False),
    ]
    for position, (label, value, shed) in enumerate(rows):
        color = COOL if shed else PALE
        if value:
            ax.barh(position, value, height=0.52, color=color, linewidth=0)
            ax.text(value + 1.5, position, str(value), va="center", fontsize=9,
                    color=INK if shed else MUTED)
        else:
            # A zero here is the finding, not a missing bar: draw the tick so the row cannot be read as
            # "not measured".
            ax.plot([0], [position], marker="|", markersize=9, color=MUTED, linewidth=1.4)
            ax.text(1.5, position, "0", va="center", fontsize=9, color=MUTED)
    ax.set_yticks(range(len(rows)))
    ax.set_yticklabels([row[0] for row in rows], fontsize=8.5, color=INK)
    ax.invert_yaxis()
    ax.set_xlim(0, 78)
    ax.set_xticks([0, 20, 40, 60])
    ax.tick_params(axis="x", colors=MUTED, labelsize=8)
    ax.tick_params(axis="y", length=0)
    ax.grid(axis="x", color=GRID, linewidth=0.7)
    ax.set_axisbelow(True)
    for side in ("top", "right", "left"):
        ax.spines[side].set_visible(False)
    ax.spines["bottom"].set_color(GRID)
    ax.set_title("Where the extra column is bound:\nshed (blue) against not shed (grey)", fontsize=10.5,
                 color=INK, loc="left", pad=10)
    ax.set_xlabel("columns — a filter inside the braces is a join, not a convention",
                  fontsize=8.5, color=MUTED, labelpad=8)


def panel_totals(ax: plt.Axes) -> None:
    stats = [("board's\ncomparison", 624, PALE), ("this\nreading", 639, OURS)]
    for position, (label, value, color) in enumerate(stats):
        ax.add_patch(Rectangle((position - 0.26, 0), 0.52, value, color=color, linewidth=0))
        ax.text(position, value + 14, f"{value}", ha="center", va="bottom", fontsize=12, color=INK)
        ax.text(position, -26, label, ha="center", va="top", fontsize=9, color=MUTED)
    ax.annotate(
        "",
        xy=(1, 690),
        xytext=(0, 690),
        arrowprops={"arrowstyle": "-|>", "color": OURS, "linewidth": 1.4},
    )
    ax.text(0.5, 700, "+15 recovered, 0 lost", ha="center", va="bottom", fontsize=9.5, color=OURS)
    ax.text(0.0, 1.008,
            "944 compared · 90 outside: 84 graph, 6 budget",
            transform=ax.transAxes, ha="left", va="bottom", fontsize=8.2, color=MUTED)
    ax.set_ylim(0, 800)
    ax.set_xlim(-0.68, 1.68)
    ax.set_xticks([])
    ax.set_yticks([0, 200, 400, 600])
    ax.tick_params(axis="y", colors=MUTED, labelsize=8)
    ax.grid(axis="y", color=GRID, linewidth=0.7)
    ax.set_axisbelow(True)
    for side in ("top", "right", "bottom"):
        ax.spines[side].set_visible(False)
    ax.spines["left"].set_color(GRID)
    ax.set_title("The same population, two conventions", fontsize=10.5, color=INK, loc="left", pad=22)
    ax.set_ylabel("equal answers", fontsize=9, color=MUTED)


def main() -> None:
    figure, axes = plt.subplots(1, 3, figsize=(13.2, 4.8))
    figure.patch.set_facecolor("white")
    panel_buckets(axes[0])
    panel_binding(axes[1])
    panel_totals(axes[2])
    figure.subplots_adjust(left=0.055, right=0.985, top=0.83, bottom=0.17, wspace=0.36)
    figure.savefig(OUT, dpi=200, facecolor="white")
    print(f"wrote {OUT}")


if __name__ == "__main__":
    main()
