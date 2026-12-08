"""Round 305: the axis reads the sentence, once.

Left: the axis reading, four rules on the same 261 dev and 218 test bar and line questions. The axis
was the table's first category for the layer's whole life and four rules that moved it had been priced
and rejected; this one moves it only when the sentence names **exactly one** category, and the
quantifier is what the four lacked. `strict` is the same rule with the second naming tier removed, so
the bar's last two entries price the tier itself: five questions on dev, four on test, one lost on each.

Middle: what moved, in percentage points, on the two splits. `x` is the channel the rule decides;
`groupings` and `ingredients` are the set readings, and they move far less because on most flips the
corpus groups by the same two columns and only the channel assignment differs. `y`, `color`, `columns`
and `values` do not move at all — a rule about one channel is a rule about one channel.

Right: the flips themselves. 55 dev and 66 test questions change their axis, and the corpus's own gold
answers whether the change was right: 23 and 24 gain, 1 and 1 lose, and the rest are questions whose
two golds name both axes, so nothing was at stake. Movement is not improvement; this is the panel that
separates the two.

Numbers measured 2026-12-08 by `pnpm bench:present:axes`, `pnpm bench:present:channels` and
`pnpm bench:present:shapes`, before and after the rule, on both splits. No model called, ¥0.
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

# (rule, dev %, test %)
RULES = [
    ("widest ≤ 12 (rejected)", 60.5, 54.1),
    ("the table's first category (until r305)", 62.1, 59.6),
    ("only-named, strict tier alone", 69.0, 68.3),
    ("only-named, two tiers (shipped)", 70.5, 70.2),
]

# (reading, dev pp, test pp)
MOVED = [
    ("x", 5.3, 6.6),
    ("groupings", 0.53, 0.73),
    ("ingredients", 0.53, 0.73),
    ("y", 0.0, 0.0),
    ("columns", 0.0, 0.0),
    ("values", 0.0, 0.0),
    ("color", 0.0, 0.0),
]

# (split, gained, lost, at stake, nothing) — flips whose outcome the corpus decides
FLIPS = [
    ("dev 261", 23, 1, 55),
    ("test 218", 24, 1, 66),
]

FOOTNOTE = (
    "rejected:  three more axis rules, all of them moving on any name match — the named category +38/−45, the first non-unique column +16/−22, the chart of ones +28/−1\n"
    "priced:    the second naming tier (worth 5 dev and 4 test, costing 1 on each);  the rule as cartesian-only, since a heatmap's two lanes are one decision\n"
)


def style(ax: plt.Axes, axis: str = "x") -> None:
    for side in ("top", "right", "left"):
        ax.spines[side].set_visible(False)
    ax.grid(axis=axis, color=GRID, linewidth=0.8, zorder=0)
    ax.tick_params(colors=MUTED, labelsize=8)
    ax.tick_params(axis="y", length=0)


def draw_rules(ax: plt.Axes) -> None:
    rows = list(enumerate(RULES))
    height = 0.34
    for position, (label, dev, test) in rows:
        ax.barh(position + 0.19, dev, height=height, color=BASE if "shipped" in label else GRID, zorder=3)
        ax.barh(position - 0.19, test, height=height, color=WARN if "shipped" in label else "#ececec", zorder=3)
        ax.text(dev + 0.6, position + 0.19, f"{dev:.1f}", va="center", fontsize=7.8, color=INK if "shipped" in label else MUTED)
        ax.text(test + 0.6, position - 0.19, f"{test:.1f}", va="center", fontsize=7.8, color=INK if "shipped" in label else MUTED)
    ax.set_yticks([position for position, _ in rows])
    ax.set_yticklabels([row[0] for row in RULES], fontsize=8.0, color=INK)
    ax.set_xlim(48, 76)
    ax.set_ylim(-0.62, len(RULES) - 0.38)
    ax.set_xlabel("axis agrees with the corpus, %", fontsize=9, color=MUTED)
    ax.set_title("four rules, one population", fontsize=11, color=INK, loc="left")
    style(ax)
    ax.legend(
        handles=[plt.Rectangle((0, 0), 1, 1, color=BASE), plt.Rectangle((0, 0), 1, 1, color=WARN)],
        labels=["dev 261", "test 218"],
        loc="lower right",
        frameon=False,
        fontsize=7.6,
    )


def draw_moved(ax: plt.Axes) -> None:
    rows = list(enumerate(MOVED))
    height = 0.34
    for position, (label, dev, test) in rows:
        for offset, value, colour in ((0.19, dev, BASE), (-0.19, test, WARN)):
            ax.barh(position + offset, value, height=height, color=colour if value else GRID, zorder=3)
            ax.text(
                value + 0.12 if value else 0.12,
                position + offset,
                f"+{value:.2f}" if value else "0",
                va="center",
                fontsize=7.6,
                color=INK if value else MUTED,
            )
    ax.axvline(0, color=INK, linewidth=0.9, zorder=4)
    ax.set_yticks([position for position, _ in rows])
    ax.set_yticklabels([row[0] for row in MOVED], fontsize=8.4, color=INK, family="monospace")
    ax.set_xlim(0, 8.2)
    ax.set_ylim(-0.62, len(MOVED) - 0.38)
    ax.set_xlabel("reading, in percentage points", fontsize=9, color=MUTED)
    ax.set_title("what the rule moves, and what it does not", fontsize=11, color=INK, loc="left")
    style(ax)


def draw_flips(ax: plt.Axes) -> None:
    rows = list(enumerate(FLIPS))[::-1]
    for position, (label, gained, lost, flips) in rows:
        # The bar is the flip population; the segments say what the corpus decided about each one.
        nothing = flips - gained - lost
        left = 0
        for width, colour, alpha in ((gained, GOOD, 1.0), (lost, BAD, 1.0), (nothing, GRID, 1.0)):
            ax.barh(position, width, left=left, height=0.42, color=colour, alpha=alpha, zorder=3)
            left += width
        ax.text(flips + 1.2, position, f"{flips} flips", va="center", fontsize=7.8, color=MUTED)
    ax.set_yticks([position for position, _ in rows])
    ax.set_yticklabels([row[0] for row in FLIPS][::-1], fontsize=8.8, color=INK)
    ax.set_xlim(0, 78)
    ax.set_ylim(-0.62, len(FLIPS) - 0.38)
    ax.set_xlabel("questions whose axis changed", fontsize=9, color=MUTED)
    ax.set_title("what the flips cost, by the gold", fontsize=11, color=INK, loc="left")
    style(ax)
    ax.legend(
        handles=[
            plt.Rectangle((0, 0), 1, 1, color=GOOD),
            plt.Rectangle((0, 0), 1, 1, color=BAD),
            plt.Rectangle((0, 0), 1, 1, color=GRID),
        ],
        labels=["the corpus drew it", "the corpus did not", "both golds name both axes"],
        loc="lower right",
        frameon=False,
        fontsize=7.4,
    )


def main() -> None:
    figure, axes = plt.subplots(1, 3, figsize=(16.6, 4.9), gridspec_kw={"width_ratios": [1.15, 0.95, 0.95]})
    draw_rules(axes[0])
    draw_moved(axes[1])
    draw_flips(axes[2])
    figure.text(0.008, 0.025, FOOTNOTE, fontsize=7.0, color=MUTED, ha="left", va="bottom", linespacing=1.6)
    figure.subplots_adjust(left=0.155, right=0.99, top=0.88, bottom=0.235, wspace=0.52)
    figure.savefig(HERE / "r305_axis.png", dpi=200, facecolor="white")
    print("wrote", HERE / "r305_axis.png")


if __name__ == "__main__":
    main()
