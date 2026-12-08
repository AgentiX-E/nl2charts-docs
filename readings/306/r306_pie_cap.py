"""Round 306: the pie's twelve-slice ceiling, read as a receipt.

Left: what the product answers on the corpus's own pies that are wider than the cap. nvBench 2.0's dev
split draws 165 arc golds, 45 of them wider than twelve slices; test draws 205, 57 wider. The largest
part of each bar is a pie drawn through a **narrower** column than the corpus's — the mark matches and
the content does not, which is exactly what a mark-only reading cannot see. The rest is what the cap
leaves: a bar, a boxplot, a heatmap.

Right: the cap that would have been needed, against the mark hits it buys. Moving the constant is not
free and it is not large: 18 slices buys 6 dev questions and 12 test ones, every one a bar that
becomes a pie, and a pie of fifteen to eighteen slices is the thing the cap exists to prevent. The
curve flattens at 18 on test and at 25 on dev, so the band the corpus's readable pies occupy is
13–18 with a tail of unreadable ones above it.

Numbers measured 2026-12-08 by `pnpm bench:present:overflow` and `pnpm bench:present`, on both splits.
No model called, ¥0.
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

# (split, narrower pie, bar, boxplot, heatmap)
CAPPED = [
    ("dev 45", 29, 12, 4, 0),
    ("test 57", 36, 15, 4, 2),
]

# cap -> (dev gain, test gain) over the shipped 12-slice reading
CURVE = [
    (12, 0, 0),
    (13, 0, 4),
    (14, 2, 7),
    (15, 5, 7),
    (16, 6, 10),
    (17, 6, 12),
    (18, 6, 12),
    (19, 6, 12),
    (20, 7, 12),
    (25, 11, 12),
]

FOOTNOTE = (
    "narrower pie:  the cap refused the corpus's column, the layer sliced a smaller one — mark right, chart wrong (29 of 45 dev, 36 of 57 test)\n"
    "priced already:  a named category through the cap read +12/−2 dev and +7/−3 test in round 303 and was refused;  the constant did not move\n"
)


def style(ax: plt.Axes) -> None:
    for side in ("top", "right", "left"):
        ax.spines[side].set_visible(False)
    ax.grid(axis="x", color=GRID, linewidth=0.8, zorder=0)
    ax.tick_params(colors=MUTED, labelsize=8)
    ax.tick_params(axis="y", length=0)


def draw_capped(ax: plt.Axes) -> None:
    rows = list(enumerate(CAPPED))[::-1]
    for position, (label, narrower, bar, box, heat) in rows:
        left = 0
        for width, colour in ((narrower, BASE), (bar, WARN), (box, "#8a8a8a"), (heat, "#c9c9c9")):
            if width == 0:
                continue
            ax.barh(position, width, left=left, height=0.44, color=colour, zorder=3)
            if width >= 4:
                ax.text(left + width / 2, position, str(width), ha="center", va="center", fontsize=8, color="white")
            left += width
        ax.text(left + 1.0, position, f"{left} capped", va="center", fontsize=7.8, color=MUTED)
    ax.set_yticks([position for position, _ in rows])
    ax.set_yticklabels([row[0] for row in CAPPED][::-1], fontsize=9, color=INK)
    ax.set_xlim(0, 64)
    ax.set_ylim(-0.6, 2.7)
    ax.set_xlabel("questions whose gold pie is wider than twelve slices", fontsize=9, color=MUTED)
    ax.set_title("what the cap answers instead", fontsize=11, color=INK, loc="left")
    style(ax)
    ax.legend(
        handles=[plt.Rectangle((0, 0), 1, 1, color=BASE), plt.Rectangle((0, 0), 1, 1, color=WARN),
                 plt.Rectangle((0, 0), 1, 1, color="#8a8a8a"), plt.Rectangle((0, 0), 1, 1, color="#c9c9c9")],
        labels=["pie, narrower column", "bar", "boxplot", "heatmap"],
        loc="upper left",
        frameon=False,
        fontsize=7.4,
        ncol=2,
    )


def draw_curve(ax: plt.Axes) -> None:
    caps = [row[0] for row in CURVE]
    for index, colour, label in ((1, BASE, "dev"), (2, WARN, "test")):
        values = [row[index] for row in CURVE]
        ax.plot(caps, values, color=colour, linewidth=1.8, marker="o", markersize=4, zorder=3, label=label)
    ax.axvline(12, color=BAD, linewidth=1.0, linestyle="--", zorder=2)
    ax.text(12.2, 11.0, "shipped: 12", fontsize=7.8, color=BAD)
    ax.axvline(18, color=MUTED, linewidth=0.9, linestyle=":", zorder=2)
    ax.text(18.2, 3.2, "18: the band's edge", fontsize=7.8, color=MUTED)
    ax.annotate("+12", xy=(18, 12), xytext=(19.4, 10.2), fontsize=8, color=WARN,
                arrowprops={"arrowstyle": "-", "color": WARN, "linewidth": 0.8})
    ax.annotate("+6", xy=(18, 6), xytext=(14.3, 9.2), fontsize=8, color=BASE,
                arrowprops={"arrowstyle": "-", "color": BASE, "linewidth": 0.8})
    ax.set_xlim(11.5, 25.6)
    ax.set_ylim(-0.6, 13.4)
    ax.set_xlabel("maxSlices", fontsize=9, color=MUTED)
    ax.set_ylabel("mark hits gained over the shipped cap", fontsize=9, color=MUTED)
    ax.set_title("what raising the constant would buy", fontsize=11, color=INK, loc="left")
    style(ax)
    ax.legend(loc="upper left", frameon=False, fontsize=8)


def main() -> None:
    figure, (left, right) = plt.subplots(1, 2, figsize=(11.6, 4.3), gridspec_kw={"width_ratios": [1.0, 1.0]})
    draw_capped(left)
    draw_curve(right)
    figure.text(0.012, 0.015, FOOTNOTE, fontsize=7.0, color=MUTED, family="monospace", linespacing=1.5)
    figure.subplots_adjust(left=0.135, right=0.985, top=0.865, bottom=0.245, wspace=0.32)
    out = HERE / "r306_pie_cap.png"
    figure.savefig(out, dpi=200, facecolor="white")
    print(f"wrote {out}")


if __name__ == "__main__":
    main()
