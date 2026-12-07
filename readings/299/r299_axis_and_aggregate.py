"""Round 299: a bar's axis and a bar's aggregation, both decided by measurement.

Left: the axis reading on both splits. The shipped rule takes the result set's first dimension, the
candidate prefers the widest column with at most twelve values, and the corpus states the axis of
every gold chart — so "which column does this question's chart put on x" is a question the gold
answers without a model. The candidate had only ever been priced by how often it *moved* the answer
(126 of 265 bar questions on dev); on the axes the corpus drew it loses more than it gains, on both
splits, and the item is closed.

Right: the linter's `measure-without-aggregate`. Its premise used to be a proxy — "an unaggregated
measure" — which is true of every chart of an already-grouped result set, the most ordinary shape in
analysis. Restated on the defect it names (two rows drawing in the same bar), the same 1,969 charts go
from 786 warnings to 16, and the sixteen are real overlaps.

Numbers measured 2026-12-07 by `pnpm bench:present:axes --split {dev,test}` and by walking
`eval/text2vis`'s 1,969 parsed tables through `toChartIR` + `lint`. No model called, ¥0.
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

# (label, denominator, shipped hits, candidate hits, better, worse)
SPLITS = [
    ("dev · 750 questions", 261, 162, 151, 27, 38),
    ("test · 751 questions", 215, 127, 115, 21, 33),
]


def axis(ax: plt.Axes) -> None:
    for index, (label, total, shipped, candidate, better, worse) in enumerate(SPLITS):
        base = 2.05 - index * 1.55
        for offset, hits, colour, name in (
            (0.24, shipped, BASE, "shipped"),
            (-0.24, candidate, MUTED, "candidate"),
        ):
            share = 100 * hits / total
            ax.barh(base + offset, share, 0.36, color=colour, alpha=0.92)
            ax.text(
                66,
                base + offset,
                f"{share:.1f}%  ({hits}/{total})   {name}",
                va="center",
                fontsize=9.4,
                color=INK,
            )
        ax.text(
            0.6,
            base + 0.66,
            label,
            ha="left",
            fontsize=9,
            color=MUTED,
        )
        ax.text(
            108,
            base,
            f"the exchange\n+{better} / −{worse}",
            ha="right",
            va="center",
            fontsize=9,
            color=ACCENT,
            linespacing=1.4,
        )
    ax.set_yticks([])
    ax.set_xlim(0, 110)
    ax.set_ylim(-0.35, 2.75)
    ax.set_xticks([0, 20, 40, 60, 80, 100])
    ax.set_xlabel("axis is one the corpus drew · shipped = first dimension, candidate = widest column ≤ 12 values")
    ax.set_title("A · the axis: a candidate that moves 142 answers and loses 11", loc="left", fontsize=11, color=INK, weight="bold")
    for spine in ("top", "right", "left"):
        ax.spines[spine].set_visible(False)


def linting(ax: plt.Axes) -> None:
    groups = [
        ("before · the proxy\n“no aggregate”", 786, 770),
        ("after · the defect\n“two rows, one bar”", 16, 0),
    ]
    for index, (label, total, grouped) in enumerate(groups):
        x = index * 0.9
        false_positive = grouped
        real = total - grouped
        ax.bar(x, false_positive, 0.5, color=ACCENT, alpha=0.85, label="already-grouped result set" if index == 0 else None)
        ax.bar(x, real, 0.5, bottom=false_positive, color=BASE, alpha=0.92, label="two rows in one bar" if index == 0 else None)
        ax.text(x, total + 22, f"{total}", ha="center", fontsize=11, color=INK, weight="bold")
        ax.text(x, total + 74, f"{100 * total / 1969:.1f}% of charts", ha="center", fontsize=8.4, color=MUTED)
    ax.set_xticks([0, 0.9])
    ax.set_xticklabels([label for label, _, _ in groups], fontsize=9)
    ax.set_xlim(-0.45, 1.35)
    ax.set_ylim(0, 980)
    ax.set_ylabel("charts warned (of 1,969)")
    ax.legend(frameon=False, fontsize=8.4, loc="upper right")
    ax.set_title("B · the linter's premise was a proxy", loc="left", fontsize=11, color=INK, weight="bold")
    for spine in ("top", "right"):
        ax.spines[spine].set_visible(False)


def main() -> None:
    figure, axes = plt.subplots(1, 2, figsize=(14.8, 5.0), gridspec_kw={"width_ratios": [1.45, 0.9]})
    axis(axes[0])
    linting(axes[1])
    figure.suptitle(
        "a bar's axis and a bar's aggregation · nvBench 2.0 dev+test + Text2Vis 1,969 charts · 0 calls, ¥0",
        fontsize=10.5,
        color=MUTED,
        x=0.01,
        ha="left",
    )
    figure.tight_layout(rect=(0, 0, 1, 0.94), w_pad=2.8)
    out = HERE / "r299_axis_and_aggregate.png"
    figure.savefig(out, dpi=170, facecolor="white")
    print(out)


if __name__ == "__main__":
    main()
