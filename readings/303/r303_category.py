"""Round 303: the pie and the heatmap read the question.

Left: the two channels that had never read a word of the question, before and after. The heatmap's
second lane gained 12 dev questions and 21 test ones against none lost on either split; the pie's
category gained 8 and 3 against one and two. The heatmap gains more for a structural reason — its
second lane has no competitor, while the pie's category competes with a cap that is an admission
condition, and the cap wins.

Middle: the census that separates the two ways a grouping can be wrong. `gold2xours1` is a chart with
nowhere to put its second column; `gold1xours1` is a chart that chose a different one. Every question
of the split lands in exactly one cell, and the cells add up to the 563 / 547 the channel reading
prints — which is how a reader checks that the census and the number it explains are the same
population.

Right: the three readings that moved, as before -> after, on both splits. `x` and `color` are absent
because neither rule touches them; that absence is the reading saying the change was about a second
category and not about an axis.

Numbers measured 2026-12-08 by `pnpm bench:present:channels --split {dev,test}` (before and after) and
`pnpm bench:present:shapes --split {dev,test}` (after); the per-channel before counts come from a
candidate plan applied to the product's own profiles before the rule was written. No model called, ¥0.
"""
from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

HERE = Path(__file__).resolve().parent

INK = "#1b1b1b"
MUTED = "#6b6b6b"
GRID = "#dcdcdc"
BASE = "#1f4e79"
WARN = "#c98a00"
GOOD = "#2e6b3a"
BAD = "#b3261e"

# (channel, dev before, dev after, test before, test after)
CHANNELS = [
    ("the heatmap's\nsecond lane", 55, 67, 57, 78),
    ("the pie's\ncategory", 93, 100, 104, 105),
]

# (shape, dev hit, dev miss, test hit, test miss)
CENSUS = [
    ("gold2xours2", 160, 137, 161, 105),
    ("gold1xours1", 125, 49, 124, 67),
    ("gold1xours2", 0, 28, 0, 30),
    ("gold2xours1", 0, 17, 0, 12),
    ("gold0xours0", 15, 0, 15, 0),
    ("gold1xours0", 0, 12, 0, 24),
    ("gold0xours1", 0, 10, 0, 4),
    ("gold0xours2", 0, 10, 0, 5),
]

# (reading, dev before, dev after, test before, test after)
READINGS = [
    ("ingredients", 38.4, 40.3, 40.8, 44.6),
    ("groupings", 49.9, 53.3, 50.8, 54.8),
    ("y", 71.6, 74.9, 71.4, 77.5),
]

FOOTNOTE = (
    "priced and refused:  the axis that skips a key  +16/−22 dev, +15/−14 test (the fourth version of that rule to fail its own split test)\n"
    "                    the pie that ignores its cap   +12/−2 dev, +7/−3 test — four questions better on each split, refused because fifteen slices are not a pie"
)


def style(ax: plt.Axes, axis: str = "x") -> None:
    for side in ("top", "right", "left"):
        ax.spines[side].set_visible(False)
    ax.grid(axis=axis, color=GRID, linewidth=0.8, zorder=0)
    ax.tick_params(colors=MUTED, labelsize=8)
    ax.tick_params(axis="y", length=0)


def draw_channels(ax: plt.Axes) -> None:
    width = 0.19
    rows = list(enumerate(CHANNELS))[::-1]
    for position, (label, dev_before, dev_after, test_before, test_after) in rows:
        bars = (
            (-1.5, dev_before, BASE, 0.25, "dev before"),
            (-0.5, dev_after, BASE, 1.0, "dev after"),
            (0.5, test_before, WARN, 0.25, "test before"),
            (1.5, test_after, WARN, 1.0, "test after"),
        )
        for offset, value, colour, alpha, _ in bars:
            ax.bar(position + offset * width, value, width=width * 0.92, color=colour, alpha=alpha, zorder=3)
            ax.text(position + offset * width, value + 1.6, str(value), ha="center", fontsize=7.8, color=colour if alpha > 0.5 else MUTED)
    ax.set_xticks([position for position, _ in rows])
    ax.set_xticklabels([row[0] for row in CHANNELS][::-1], fontsize=8.8, color=INK)
    ax.set_xlim(-0.62, len(CHANNELS) - 0.38)
    ax.set_ylim(0, 134)
    ax.set_yticks([0, 20, 40, 60, 80, 100])
    ax.set_ylabel("questions whose two columns are the corpus's", fontsize=9, color=MUTED)
    ax.set_title("the marks that never read the question", fontsize=11, color=INK, loc="left")
    style(ax, axis="y")
    handles = [
        plt.Rectangle((0, 0), 1, 1, color=BASE, alpha=0.25),
        plt.Rectangle((0, 0), 1, 1, color=BASE),
        plt.Rectangle((0, 0), 1, 1, color=WARN, alpha=0.25),
        plt.Rectangle((0, 0), 1, 1, color=WARN),
    ]
    ax.legend(handles, ["dev before", "dev after", "test before", "test after"], loc="upper center", frameon=False, fontsize=7.4, ncol=4, handlelength=1.4, columnspacing=1.0)


def draw_census(ax: plt.Axes) -> None:
    rows = list(enumerate(CENSUS))[::-1]
    for position, (shape, dev_hit, dev_miss, test_hit, test_miss) in rows:
        ax.barh(position + 0.18, dev_hit, height=0.3, color=GOOD, zorder=3)
        ax.barh(position + 0.18, dev_miss, left=dev_hit, height=0.3, color=GOOD, alpha=0.22, zorder=3)
        ax.barh(position - 0.18, test_hit, height=0.3, color=MUTED, zorder=3)
        ax.barh(position - 0.18, test_miss, left=test_hit, height=0.3, color=MUTED, alpha=0.22, zorder=3)
        ax.text(dev_hit + dev_miss + 5, position + 0.18, f"{dev_hit}/{dev_hit + dev_miss}", va="center", fontsize=7.4, color=INK)
        ax.text(test_hit + test_miss + 5, position - 0.18, f"{test_hit}/{test_hit + test_miss}", va="center", fontsize=7.4, color=MUTED)
    ax.set_yticks([position for position, _ in rows])
    ax.set_yticklabels([row[0] for row in CENSUS][::-1], fontsize=8.4, color=INK, family="monospace")
    ax.set_xlim(0, 356)
    ax.set_ylim(-0.7, len(CENSUS) - 0.3)
    ax.set_xlabel("questions — solid: matched a gold;  faded: missed", fontsize=9, color=MUTED)
    ax.set_title("where the grouping gap lives", fontsize=11, color=INK, loc="left")
    style(ax)
    ax.legend(
        handles=[
            plt.Rectangle((0, 0), 1, 1, color=GOOD),
            plt.Rectangle((0, 0), 1, 1, color=MUTED),
        ],
        labels=["dev 563", "test 547"],
        loc="upper right",
        frameon=False,
        fontsize=7.6,
    )


def draw_readings(ax: plt.Axes) -> None:
    rows = list(enumerate(READINGS))[::-1]
    for position, (label, dev_before, dev_after, test_before, test_after) in rows:
        ax.plot([dev_before, dev_after], [position + 0.16] * 2, color=BASE, linewidth=1.4, zorder=2)
        ax.scatter([dev_before], [position + 0.16], s=34, facecolor="white", edgecolor=BASE, zorder=3, linewidth=1.3)
        ax.scatter([dev_after], [position + 0.16], s=42, color=BASE, zorder=4)
        ax.plot([test_before, test_after], [position - 0.16] * 2, color=WARN, linewidth=1.4, zorder=2)
        ax.scatter([test_before], [position - 0.16], s=34, facecolor="white", edgecolor=WARN, zorder=3, linewidth=1.3)
        ax.scatter([test_after], [position - 0.16], s=42, color=WARN, zorder=4)
        ax.text(dev_after + 1.1, position + 0.16, f"{dev_after:.1f}%", va="center", fontsize=8, color=BASE)
        ax.text(test_after + 1.1, position - 0.16, f"{test_after:.1f}%", va="center", fontsize=8, color=WARN)
    ax.set_yticks([position for position, _ in rows])
    ax.set_yticklabels([row[0] for row in READINGS][::-1], fontsize=9, color=INK)
    ax.set_xlim(33, 86)
    ax.set_ylim(-0.7, len(READINGS) - 0.3)
    ax.set_xlabel("share of the questions, hollow before → solid after", fontsize=9, color=MUTED)
    ax.set_title("the readings that moved", fontsize=11, color=INK, loc="left")
    style(ax)


def main() -> None:
    figure, axes = plt.subplots(1, 3, figsize=(16.4, 4.9), gridspec_kw={"width_ratios": [1.0, 1.15, 0.95]})
    draw_channels(axes[0])
    draw_census(axes[1])
    draw_readings(axes[2])
    figure.text(0.008, 0.025, FOOTNOTE, fontsize=7.0, color=MUTED, ha="left", va="bottom", linespacing=1.6)
    figure.subplots_adjust(left=0.075, right=0.985, top=0.88, bottom=0.235, wspace=0.30)
    figure.savefig(HERE / "r303_category.png", dpi=200, facecolor="white")
    print("wrote", HERE / "r303_category.png")


if __name__ == "__main__":
    main()
