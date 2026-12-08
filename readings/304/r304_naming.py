"""Round 304: a column's name has two kinds of word in it.

Left: the rule priced three ways, as gains against losses on both splits. The tolerant tier read
*alone* answers yes to `customer_id` and to `customer_name` for a question about the customer's name,
and the earlier column wins: +27 / −15 on dev. Read *second*, after the exact tier has answered, it is
+26 / −1. Same evidence, two rules — which is why the tier is never asked alone, and why the pie takes
it only in the same order.

Middle: the suffix list priced as a set, on both splits. `id`, `code`, `name` is the best of six;
`id` and `code` alone leave a third of the gains behind, and adding `type`, `description` and
`category` — the words that look like they belong — is worse than all three together, because those
words are substantive in a question ("the distribution by type" names `..._type` and means it).

Right: the second-column census, taken after the rule. Every miss whose two grouping sets are the same
size and differ by one column, the corpus's differing column read in the rule's own tiers. 53 of dev's
146 are columns the tiers *can* name and still did not get — the other grouping took them, or the pie's
cap refused them — and 93 need a dictionary of English, which this layer does not have.

Numbers measured 2026-12-08 by `pnpm bench:present:channels --split {dev,test}` (before and after),
`pnpm bench:present:shapes` and `pnpm bench:present:seconds`. The gains and losses are per-question
diffs of the groupings reading over the same 563 / 547 questions, taken before the rule was written; the
suffix variants were each run over both splits. No model called, ¥0.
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

# (rule, dev gain, dev loss, test gain, test loss)
PRICED = [
    ("the tolerant tier alone", 27, 15, 25, 18),
    ("exact, then tolerant", 26, 1, 25, 2),
    ("the pie, same order", 6, 2, 10, 1),
]

# (suffixes set aside, dev groupings, test groupings)
VOCABULARY = [
    ("id, code, name", 325, 323),
    ("id, code", 322, 321),
    ("id, code, name, type", 322, 320),
    ("id, code, name, type,\ndescription, desc, category", 323, 319),
    ("id", 314, 314),
    ("code", 310, 307),
]

# (kind, dev, test)
CENSUS = [
    ("exact", 22, 15),
    ("suffix", 31, 15),
    ("unnamed", 93, 110),
]

FOOTNOTE = (
    "refused:  a synonym table for the 93 unnamed columns — \"track\" for `song`, \"nation\" for `country` — is the only way to reach them, and it is a dictionary fitted to one corpus\n"
    "priced:   the suffix list as a set, on both splits;  the order of the two tiers, which is worth more than either tier (27/−15 read alone, 26/−1 read in order)"
)


def style(ax: plt.Axes, axis: str = "x") -> None:
    for side in ("top", "right", "left"):
        ax.spines[side].set_visible(False)
    ax.grid(axis=axis, color=GRID, linewidth=0.8, zorder=0)
    ax.tick_params(colors=MUTED, labelsize=8)
    ax.tick_params(axis="y", length=0)


def draw_priced(ax: plt.Axes) -> None:
    rows = list(enumerate(PRICED))[::-1]
    height = 0.17
    for position, (label, dev_gain, dev_loss, test_gain, test_loss) in rows:
        for offset, gain, loss, colour, alpha in (
            (0.20, dev_gain, dev_loss, BASE, 1.0),
            (-0.20, test_gain, test_loss, WARN, 1.0),
        ):
            ax.barh(position + offset, gain, height=height, color=colour, alpha=alpha, zorder=3)
            ax.barh(position + offset, -loss, height=height, color=BAD, alpha=alpha * 0.75, zorder=3)
            ax.text(gain + 0.7, position + offset, f"+{gain}", va="center", fontsize=7.6, color=colour)
            ax.text(-loss - 0.7, position + offset, f"−{loss}", va="center", ha="right", fontsize=7.6, color=BAD)
    ax.axvline(0, color=INK, linewidth=0.9, zorder=4)
    ax.set_yticks([position for position, _ in rows])
    ax.set_yticklabels([row[0] for row in PRICED][::-1], fontsize=8.6, color=INK)
    ax.set_xlim(-22, 34)
    ax.set_ylim(-0.62, len(PRICED) - 0.38)
    ax.set_xlabel("questions gained  ←  |  →  lost", fontsize=9, color=MUTED)
    ax.set_title("the rule priced three ways", fontsize=11, color=INK, loc="left")
    style(ax)
    ax.legend(
        handles=[plt.Rectangle((0, 0), 1, 1, color=BASE), plt.Rectangle((0, 0), 1, 1, color=WARN)],
        labels=["dev 563", "test 547"],
        loc="upper left",
        frameon=False,
        fontsize=7.6,
    )


def draw_vocabulary(ax: plt.Axes) -> None:
    rows = list(enumerate(VOCABULARY))[::-1]
    width = 0.34
    for position, (label, dev, test) in rows:
        ax.barh(position + 0.18, dev, height=width, color=BASE, zorder=3)
        ax.barh(position - 0.18, test, height=width, color=WARN, zorder=3)
        best = label.startswith("id, code, name") and "type" not in label
        ax.text(dev + 1.2, position + 0.18, f"{dev}", va="center", fontsize=7.6, color=INK if best else MUTED)
        ax.text(test + 1.2, position - 0.18, f"{test}", va="center", fontsize=7.6, color=INK if best else MUTED)
    ax.set_yticks([position for position, _ in rows])
    ax.set_yticklabels([row[0] for row in VOCABULARY][::-1], fontsize=7.6, color=INK, family="monospace")
    ax.set_xlim(300, 336)
    ax.set_ylim(-0.62, len(VOCABULARY) - 0.38)
    ax.set_xlabel("groupings, out of 563 / 547", fontsize=9, color=MUTED)
    ax.set_title("the suffix list, priced as a set", fontsize=11, color=INK, loc="left")
    style(ax)


def draw_census(ax: plt.Axes) -> None:
    rows = list(enumerate(CENSUS))[::-1]
    for position, (kind, dev, test) in rows:
        ax.barh(position + 0.18, dev, height=0.3, color=GOOD if kind != "unnamed" else MUTED, zorder=3)
        ax.barh(position - 0.18, test, height=0.3, color=GOOD if kind != "unnamed" else MUTED, alpha=0.55, zorder=3)
        ax.text(dev + 2, position + 0.18, f"{dev}/146", va="center", fontsize=7.6, color=INK)
        ax.text(test + 2, position - 0.18, f"{test}/140", va="center", fontsize=7.6, color=MUTED)
    ax.set_yticks([position for position, _ in rows])
    ax.set_yticklabels([row[0] for row in CENSUS][::-1], fontsize=9, color=INK)
    ax.set_xlim(0, 142)
    ax.set_ylim(-0.62, len(CENSUS) - 0.38)
    ax.set_xlabel("one-column misses, by kind", fontsize=9, color=MUTED)
    ax.set_title("what is left in the one-column gap", fontsize=11, color=INK, loc="left")
    style(ax)
    ax.legend(
        handles=[
            plt.Rectangle((0, 0), 1, 1, color=GOOD),
            plt.Rectangle((0, 0), 1, 1, color=MUTED, alpha=0.55),
        ],
        labels=["dev 563", "test 547"],
        loc="lower right",
        frameon=False,
        fontsize=7.6,
    )


def main() -> None:
    figure, axes = plt.subplots(1, 3, figsize=(16.6, 4.9), gridspec_kw={"width_ratios": [1.05, 1.0, 0.9]})
    draw_priced(axes[0])
    draw_vocabulary(axes[1])
    draw_census(axes[2])
    figure.text(0.008, 0.025, FOOTNOTE, fontsize=7.0, color=MUTED, ha="left", va="bottom", linespacing=1.6)
    figure.subplots_adjust(left=0.135, right=0.99, top=0.88, bottom=0.235, wspace=0.62)
    figure.savefig(HERE / "r304_naming.png", dpi=200, facecolor="white")
    print("wrote", HERE / "r304_naming.png")


if __name__ == "__main__":
    main()
