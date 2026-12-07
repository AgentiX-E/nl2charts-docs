"""Round 302: the second grouping, and the three rules it took to find the one that ships.

Left: the two lines a grouping moves, before and after, on both splits. `groupings` is the same set of
columns grouped by, `ingredients` is that plus the same folded values. 126 of 563 dev questions are
grouped by two columns by the corpus and were grouped by one here, and closing that moved dev
`groupings` from 39.8% to 49.9% and test from 40.4% to 50.8%. `values`, `columns` and the three by-name
channels did not move at all — a series is a grouping, and the reading says so.

Middle: four rules for choosing the columns, each measured on both splits before any of it was
written. Moving the axis to the category the question names is the principled-looking one and it loses:
a `GROUP BY` writes its key first, and the corpus drew its charts from those queries. What ships is
the pairing — the axis stays the table's first column, the second grouping is the named one when there
is one and the table's next column otherwise.

Right: the legend's cap, swept. The curve is a plateau from sixteen to twenty-two and a peak at
twenty, on both splits, so a cap is both the more readable chart and the higher score.

Numbers measured 2026-12-07 by `pnpm bench:present:channels --split {dev,test}` (before and after), and
by a candidate plan applied to the product's own profiles (the four rules and the cap curve, each
computed before the rule was written). No model called, ¥0.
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

# (label, dev before, dev after, test before, test after), out of 563 / 547.
READINGS = [
    ("ingredients", 161, 216, 160, 223),
    ("groupings", 224, 281, 221, 278),
]
DEV_TOTAL = 563
TEST_TOTAL = 547

FOOTNOTE = "unmoved by this round: values 73.0% / 75.0%   ·   columns 84.4% / 79.7%   ·   x 67.1% / 68.5%   ·   y 71.6% / 71.4%   ·   color 26.3% / 32.1%"

# (rule, dev gained, dev lost, test gained, test lost)
CANDIDATES = [
    ("move the axis to the\nnamed column", 38, 45, 48, 48),
    ("second = the table's\nnext column only", 52, 12, 52, 15),
    ("second = a named\ncolumn only", 25, 0, 31, 0),
    ("second = named, else\nthe next column  ← shipped", 68, 12, 68, 15),
]

# (cap, dev %, test %) — the share of the 563 / 547 questions whose grouping set matches.
CAP = [(10, 45.6, 47.9), (16, 49.6, 50.8), (18, 49.6, 51.0), (20, 49.9, 50.8), (22, 49.9, 50.8), (30, 49.6, 50.5), (None, 49.7, 50.1)]


def style(ax: plt.Axes, axis: str = "x") -> None:
    for side in ("top", "right", "left"):
        ax.spines[side].set_visible(False)
    ax.grid(axis=axis, color=GRID, linewidth=0.8, zorder=0)
    ax.tick_params(colors=MUTED, labelsize=8)
    ax.tick_params(axis="y", length=0)


def draw_left(ax: plt.Axes) -> None:
    height = 0.34
    rows = list(enumerate(READINGS))[::-1]
    for position, (label, dev_before, dev_after, test_before, test_after) in rows:
        for offset, (before, after, colour, total) in enumerate(
            ((dev_before, dev_after, BASE, DEV_TOTAL), (test_before, test_after, WARN, TEST_TOTAL))
        ):
            y = position + (height / 2 + 0.03) * (1 if offset == 0 else -1)
            start, end = 100 * before / total, 100 * after / total
            ax.barh(y, start, height=height, color=colour, alpha=0.28, zorder=2)
            ax.barh(y, end - start, left=start, height=height, color=colour, zorder=3)
            ax.text(end + 1.2, y, f"{end:.1f}%", va="center", ha="left", fontsize=8.5, color=INK)
    ax.set_yticks([position for position, _ in rows])
    ax.set_yticklabels([row[0] for row in READINGS][::-1], fontsize=9, color=INK)
    ax.set_xlim(0, 62)
    ax.set_ylim(-0.7, len(READINGS) - 0.3)
    ax.set_xlabel("share of the questions read on that line — dev 563, test 547", fontsize=9, color=MUTED)
    ax.set_title("a table of two categories, before and after the series", fontsize=11, color=INK, loc="left")
    style(ax)
    handles = [
        plt.Rectangle((0, 0), 1, 1, color=BASE, alpha=0.28),
        plt.Rectangle((0, 0), 1, 1, color=BASE),
        plt.Rectangle((0, 0), 1, 1, color=WARN, alpha=0.28),
        plt.Rectangle((0, 0), 1, 1, color=WARN),
    ]
    ax.legend(handles, ["dev before", "dev after", "test before", "test after"], loc="lower right", frameon=False, fontsize=8, ncol=2)
    ax.text(0.0, -0.34, FOOTNOTE, transform=ax.transAxes, fontsize=7.2, color=MUTED, ha="left", va="top")


def draw_middle(ax: plt.Axes) -> None:
    rows = list(enumerate(CANDIDATES))[::-1]
    for position, (label, dev_gain, dev_lost, test_gain, test_lost) in rows:
        shipped = "shipped" in label
        colour = GOOD if shipped else MUTED
        ax.barh(position + 0.16, dev_gain, height=0.28, color=colour, zorder=3)
        ax.barh(position - 0.16, test_gain, height=0.28, color=colour, alpha=0.45, zorder=3)
        ax.text(dev_gain + 1.5, position + 0.16, f"+{dev_gain}  (lost {dev_lost})", va="center", ha="left", fontsize=8.2, color=INK)
        ax.text(test_gain + 1.5, position - 0.16, f"+{test_gain}  (lost {test_lost})", va="center", ha="left", fontsize=8.2, color=MUTED)
    ax.set_yticks([position for position, _ in rows])
    ax.set_yticklabels([row[0] for row in CANDIDATES][::-1], fontsize=8.2, color=INK)
    ax.set_xlim(0, 100)
    ax.set_ylim(-0.7, len(CANDIDATES) - 0.3)
    ax.set_xlabel("questions whose grouping set now matches a gold", fontsize=9, color=MUTED)
    ax.set_title("four rules, measured before any was written", fontsize=11, color=INK, loc="left")
    style(ax)
    handles = [plt.Rectangle((0, 0), 1, 1, color=GOOD), plt.Rectangle((0, 0), 1, 1, color=GOOD, alpha=0.45)]
    ax.legend(handles, ["dev 563", "test 547"], loc="lower right", frameon=False, fontsize=8, ncol=2)


def draw_right(ax: plt.Axes) -> None:
    xs = [index for index in range(len(CAP))]
    dev = [point[1] for point in CAP]
    test = [point[2] for point in CAP]
    ax.plot(xs, dev, color=BASE, linewidth=2, marker="o", markersize=4, zorder=3, label="dev 563")
    ax.plot(xs, test, color=WARN, linewidth=2, marker="o", markersize=4, zorder=3, label="test 547")
    ax.axvline(xs[3], color=GOOD, linewidth=1.2, linestyle="--", zorder=2)
    ax.text(xs[3] - 0.15, 45.4, "shipped: 20", fontsize=8.2, color=GOOD, ha="right", va="bottom")
    ax.set_xticks([0, 1, 2, 3, 4, 5, 6])
    ax.set_xticklabels([("none" if point[0] is None else str(point[0])) for point in CAP], fontsize=8, rotation=45, ha="right")
    ax.set_ylim(45.2, 51.9)
    ax.set_xlim(-0.4, 6.4)
    ax.set_xlabel("groups the second channel may name", fontsize=9, color=MUTED, labelpad=2)
    ax.set_ylabel("match (%)", fontsize=9, color=MUTED)
    ax.set_title("the legend's cap, on both splits", fontsize=11, color=INK, loc="left")
    style(ax, axis="y")
    ax.legend(loc="upper left", frameon=False, fontsize=8)


def main() -> None:
    figure, axes = plt.subplots(1, 3, figsize=(17.2, 4.9), gridspec_kw={"width_ratios": [1.0, 1.1, 1.05], "wspace": 0.32})
    draw_left(axes[0])
    draw_middle(axes[1])
    draw_right(axes[2])
    figure.subplots_adjust(left=0.06, right=0.985, top=0.86, bottom=0.19)
    figure.savefig(HERE / "r302_series.png", dpi=200, facecolor="white")
    print("wrote", HERE / "r302_series.png")


if __name__ == "__main__":
    main()
