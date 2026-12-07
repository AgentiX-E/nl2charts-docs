"""Round 300: what a chart is built from, and which part of it is missing.

Left: the channel reading on both splits. The mark reading says which drawing (86.3% of dev), the axis
reading says which column runs along the bottom (62.1%), and both stop before the chart's contents —
the columns it groups by and the values it plots, with the folds that turn a column into a value. Two
lines carry the finding: the same value *column* is right 81.9% of the time and the same *value* 61.5%.
Twenty points of the gap is the fold.

Right: where those twenty points come from. Of the 563 dev questions whose mark matched and whose gold
is not a boxplot, 294 fold on both sides, 35 on neither, and **234 fold in the corpus and not here** —
143 a bare `count`, 34 a `count` among other folds, 57 a `sum` or a `mean`. The product's contract is
that the query folds, so this is a gap rather than a bug: closing it needs the question's own words as
permission and a repeated axis as the guard, and this round prices it instead of guessing at it.

Numbers measured 2026-12-07 by `pnpm bench:present:channels --split {dev,test}`. No model called, ¥0.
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

# (label, dev hits, dev total, test hits, test total)
READINGS = [
    ("ingredients\n(groupings and values)", 133, 563, 129, 547),
    ("groupings", 224, 563, 221, 547),
    ("value columns\n(folds dropped)", 461, 563, 424, 547),
    ("values\n(folds included)", 346, 563, 334, 547),
]

# The fold census, as three rows rather than a stacked bar: one number per row, no legend to cross.
CENSUS_ROWS = [
    ("folds on both sides", 294, GOOD),
    ("corpus folds,\nthis product does not", 234, ACCENT),
    ("neither folds", 35, MUTED),
]




def draw_left(ax: plt.Axes) -> None:
    height = 0.34
    rows = list(enumerate(READINGS))[::-1]
    for position, (label, dev_hit, dev_total, test_hit, test_total) in rows:
        for offset, (hits, total, colour, name) in enumerate(
            ((dev_hit, dev_total, BASE, "dev"), (test_hit, test_total, WARN, "test"))
        ):
            share = 100 * hits / total
            y = position + (height / 2 + 0.02) * (1 if offset == 0 else -1)
            ax.barh(y, share, height=height, color=colour, zorder=3, label=name if position == 0 else None)
            ax.text(share + 1.0, y, f"{share:.1f}%  ({hits}/{total})", va="center", ha="left", fontsize=8.5, color=INK)
    ax.set_yticks([position for position, _ in rows])
    ax.set_yticklabels([row[0] for row in READINGS][::-1], fontsize=9, color=INK)
    ax.tick_params(axis="y", length=0)
    ax.set_xlim(0, 108)
    ax.set_ylim(-0.65, len(READINGS) - 0.35)
    ax.set_xlabel("share of questions whose chart agrees with a gold", fontsize=9, color=MUTED)
    ax.grid(axis="x", color=GRID, linewidth=0.8, zorder=0)
    ax.set_title("the chart's contents, by split", fontsize=11, color=INK, loc="left")
    for side in ("top", "right", "left"):
        ax.spines[side].set_visible(False)
    ax.tick_params(axis="x", colors=MUTED, labelsize=8)
    handles = [plt.Rectangle((0, 0), 1, 1, color=BASE), plt.Rectangle((0, 0), 1, 1, color=WARN)]
    ax.legend(handles, ["dev · 563", "test · 547"], loc="lower right", frameon=False, fontsize=8.5, ncol=2)


def draw_right(ax: plt.Axes) -> None:
    total = 563
    rows = list(enumerate(CENSUS_ROWS))[::-1]
    for position, (label, count, colour) in rows:
        ax.barh(position, count / total * 100, height=0.44, color=colour, zorder=3)
        ax.text(count / total * 100 + 1.2, position, f"{count}  ({100 * count / total:.0f}%)", va="center", ha="left", fontsize=10, color=INK)
    ax.set_yticks([position for position, _ in rows])
    ax.set_yticklabels([row[0] for row in CENSUS_ROWS][::-1], fontsize=9, color=INK)
    ax.tick_params(axis="y", length=0)
    ax.set_xlim(0, 92)
    ax.set_ylim(-0.6, len(CENSUS_ROWS) - 0.4)
    ax.set_xlabel("563 dev questions, mark matched, gold not a boxplot", fontsize=9, color=MUTED)
    ax.grid(axis="x", color=GRID, linewidth=0.8, zorder=0)
    ax.set_title("where the twenty points go", fontsize=11, color=INK, loc="left")
    for side in ("top", "right", "left"):
        ax.spines[side].set_visible(False)
    ax.tick_params(axis="x", colors=MUTED, labelsize=8)
    ax.annotate(
        "143 a bare `count`, 34 a `count` among others,\n57 a `sum` or a `mean` — the fold the question asked for\nand the query did not perform",
        xy=(100 * 234 / total, 1),
        xytext=(100 * 234 / total - 4, 2.06),
        ha="center",
        va="bottom",
        fontsize=8.5,
        color=ACCENT,
        arrowprops={"arrowstyle": "-", "color": ACCENT, "linewidth": 0.9},
    )


def main() -> None:
    figure, axes = plt.subplots(1, 2, figsize=(13.2, 4.6))
    figure.patch.set_facecolor("white")
    draw_left(axes[0])
    draw_right(axes[1])
    figure.suptitle(
        "nl2charts · nvBench 2.0 · the chart's contents, and the fold that is missing",
        fontsize=13,
        color=INK,
        x=0.012,
        ha="left",
        y=0.975,
    )
    figure.text(
        0.012,
        0.028,
        "measured 2026-12-07 by `pnpm bench:present:channels --split {dev,test}` · no model called · ¥0",
        fontsize=8,
        color=MUTED,
    )
    figure.tight_layout(rect=(0, 0.08, 1, 0.94))
    figure.savefig(HERE / "r300_channels.png", dpi=180, facecolor="white")
    print("wrote", HERE / "r300_channels.png")


if __name__ == "__main__":
    main()
