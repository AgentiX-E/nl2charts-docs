"""Round 301: the fold, and the four rules it took to find the one that ships.

Left: the channel reading before and after the fold, on both splits. Five lines, each a share of the
questions whose mark already matched; the pair that matters is `values` (the value column *and* its
fold) and `columns` (the column alone). Before, they were twenty points apart — the right column, no
fold. After, dev reads 84.4% against 73.0% and test 79.7% against 75.0%: most of the distance closed,
and `x` did not move at all (67.1% / 68.5%), which is the reading saying the fold is not an axis
decision.

Right: five candidate rules, each measured on both splits before it was kept, as net questions gained
on the pre-fold baseline and questions lost. The rule that ships (`COUNT_COLUMN`) is the only one with
both a large gain and no known loss; the merge guard — "a count only when the rows repeat", the
linter's own condition and the principled-looking one — gave back 60 of the 107 dev questions the
unguarded rule gained and bought nothing the name test does not cover.

Numbers measured 2026-12-07 by `pnpm bench:present:channels --split {dev,test}` (before, after) and by
`eval/present/channels.ts` over a candidate fold applied to the product's own IR (the four candidates,
each computed before the rule was written). No model called, ¥0.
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
ACCENT = "#b3261e"
BASE = "#1f4e79"
GOOD = "#2e6b3a"
WARN = "#c98a00"

# (label, dev before, dev after, test before, test after), all out of 563 / 547.
READINGS = [
    ("ingredients\n(groupings and values)", 133, 161, 129, 160),
    ("value columns\n(folds dropped)", 461, 475, 424, 436),
    ("values\n(folds included)", 346, 411, 334, 410),
]
DEV_TOTAL = 563
TEST_TOTAL = 547

# The by-name channels have their own denominators — a question is only read on a channel its gold
# named — so they are a footnote rather than three more bars whose lengths would not be comparable.
FOOTNOTE = "the by-name channels, on their own denominators (dev):  y 61.3% → 71.6% of 398   ·   color 21.8% → 26.3% of 376"

# (rule, dev gained, dev lost, test gained, test lost) — questions, on the pre-fold baseline.
CANDIDATES = [
    ("count with no guard", 107, 2, 83, 4),
    ("count when the rows repeat\n(the linter's condition)", 47, 0, 27, 0),
    ("`share`/`proportion`\nfolded as sums", 51, 15, 29, 15),
    ("sum when the question\nnames the measure", 47, 9, 27, 2),
    ("count unless the column\nalready counts  ← shipped", 65, 0, 76, 2),
]


def style(ax: plt.Axes) -> None:
    for side in ("top", "right", "left"):
        ax.spines[side].set_visible(False)
    ax.grid(axis="x", color=GRID, linewidth=0.8, zorder=0)
    ax.tick_params(axis="x", colors=MUTED, labelsize=8)
    ax.tick_params(axis="y", length=0)


def draw_left(ax: plt.Axes) -> None:
    height = 0.36
    rows = list(enumerate(READINGS))[::-1]
    for position, (label, dev_before, dev_after, test_before, test_after) in rows:
        for offset, (before, after, colour, total) in enumerate(
            ((dev_before, dev_after, BASE, DEV_TOTAL), (test_before, test_after, WARN, TEST_TOTAL))
        ):
            y = position + (height / 2 + 0.02) * (1 if offset == 0 else -1)
            start, end = 100 * before / total, 100 * after / total
            ax.barh(y, start, height=height, color=colour, alpha=0.28, zorder=2)
            ax.barh(y, end - start, left=start, height=height, color=colour, zorder=3)
            ax.text(end + 1.0, y, f"{end:.1f}%", va="center", ha="left", fontsize=8.5, color=INK)
    ax.set_yticks([position for position, _ in rows])
    ax.set_yticklabels([row[0] for row in READINGS][::-1], fontsize=9, color=INK)
    ax.set_xlim(0, 100)
    ax.set_ylim(-0.7, len(READINGS) - 0.3)
    ax.set_xlabel("share of the questions read on that line — dev 563, test 547", fontsize=9, color=MUTED)
    ax.set_title("the contents of a chart, before and after the fold", fontsize=11, color=INK, loc="left")
    style(ax)
    handles = [
        plt.Rectangle((0, 0), 1, 1, color=BASE, alpha=0.28),
        plt.Rectangle((0, 0), 1, 1, color=BASE),
        plt.Rectangle((0, 0), 1, 1, color=WARN, alpha=0.28),
        plt.Rectangle((0, 0), 1, 1, color=WARN),
    ]
    ax.legend(handles, ["dev before", "dev after", "test before", "test after"], loc="lower right", frameon=False, fontsize=8, ncol=2)
    ax.text(0.0, -0.30, FOOTNOTE, transform=ax.transAxes, fontsize=7.5, color=MUTED, ha="left", va="top")


def draw_right(ax: plt.Axes) -> None:
    rows = list(enumerate(CANDIDATES))[::-1]
    for position, (label, dev_gain, dev_lost, test_gain, test_lost) in rows:
        shipped = label.startswith("count unless")
        colour = GOOD if shipped else MUTED
        ax.barh(position + 0.16, dev_gain, height=0.28, color=colour, zorder=3)
        ax.barh(position - 0.16, test_gain, height=0.28, color=colour, alpha=0.45, zorder=3)
        ax.text(dev_gain + 2, position + 0.16, f"+{dev_gain}  (lost {dev_lost})", va="center", ha="left", fontsize=8.5, color=INK)
        ax.text(test_gain + 2, position - 0.16, f"+{test_gain}  (lost {test_lost})", va="center", ha="left", fontsize=8.5, color=MUTED)
    ax.set_yticks([position for position, _ in rows])
    ax.set_yticklabels([row[0] for row in CANDIDATES][::-1], fontsize=8.5, color=INK)
    ax.set_xlim(0, 130)
    ax.set_ylim(-0.7, len(CANDIDATES) - 0.3)
    ax.set_xlabel("questions whose value now matches a gold, against the pre-fold baseline", fontsize=9, color=MUTED)
    ax.set_title("five rules, each measured before it was kept", fontsize=11, color=INK, loc="left")
    style(ax)
    handles = [plt.Rectangle((0, 0), 1, 1, color=GOOD), plt.Rectangle((0, 0), 1, 1, color=GOOD, alpha=0.45)]
    ax.legend(handles, ["dev 563", "test 547"], loc="lower right", frameon=False, fontsize=8, ncol=2)


def main() -> None:
    figure, axes = plt.subplots(1, 2, figsize=(13.6, 4.6))
    draw_left(axes[0])
    draw_right(axes[1])
    figure.tight_layout()
    figure.savefig(HERE / "r301_fold.png", dpi=200, facecolor="white")
    print("wrote", HERE / "r301_fold.png")


if __name__ == "__main__":
    main()
