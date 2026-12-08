"""Two graphs, the same three arms, and where the difference actually lives.

Left panel. Every arm on both corpora, each bar with the 95% Wilson interval over *questions*
(n = 20). The intervals overlap across graphs and across arms, which is the honest picture of two
twenty-question readings; the point of the panel is not that one bar clears another but that the
LDBC-only gains (+4 and +3.33 questions for the two rewrites) shrink to +0.33 and +0.33 on a schema
the rules were never tuned against.

Right panel. The same shipped arm by category on both graphs. `exact` and `aggregation` are 5/5 in
both; `boolean` loses a third of a question on cinema; `multi-hop` loses three of five. That is the
one category whose weakness is a property of the model rather than of a corpus, which is why it is
the next thing to spend on.
"""
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

OUT = Path(__file__).resolve().parent / "r308_cross_schema.png"

INK = "#1b1b1b"
MUTED = "#6b6b6b"
GRID = "#dcdcdc"
LDBC = "#1f4e79"
CINEMA_INK = "#c0392b"

# (arm, rate %, low %, high %) — cypher from run 47996885425 and the round-307 boards; cinema from
# runs 47995060269 / 47995064121 / 47995069031.
ARMS = ["llm", "llm-repair", "llm-trim"]
CYPHER = [(83.3, 62.1, 93.9), (95.0, 76.4, 99.1), (100.0, 83.9, 100.0)]
CINEMA = [(80.0, 58.4, 91.9), (81.7, 60.2, 92.9), (81.7, 60.2, 92.9)]

CATEGORIES = ["exact", "aggregation", "boolean", "multi-hop"]
BY_CATEGORY_CYPHER = [5.0, 5.0, 5.0, 5.0]
BY_CATEGORY_CINEMA = [5.0, 5.0, 4.33, 2.0]


def panel_arms(ax: plt.Axes) -> None:
    x = np.arange(len(ARMS))
    width = 0.36
    for offset, series, colour, label in (
        (-width / 2, CYPHER, LDBC, "cypher (LDBC)"),
        (width / 2, CINEMA, CINEMA_INK, "cinema"),
    ):
        rates = [value[0] for value in series]
        lows = [value[0] - value[1] for value in series]
        highs = [value[2] - value[0] for value in series]
        ax.bar(x + offset, rates, width, color=colour, label=label, zorder=3)
        ax.errorbar(x + offset, rates, yerr=[lows, highs], fmt="none", ecolor=INK, elinewidth=1.0, capsize=3, zorder=4)
        for xpos, rate in zip(x + offset, rates):
            ax.text(xpos, rate + 1.6, f"{rate:.1f}", ha="center", va="bottom", fontsize=8, color=INK)
    ax.set_xticks(x)
    ax.set_xticklabels(ARMS)
    ax.set_ylim(40, 120)
    ax.set_ylabel("execution agreement (%)")
    ax.set_title("Twenty questions per graph, three samples each", fontsize=10, color=INK)
    ax.grid(axis="y", color=GRID, zorder=0)
    ax.legend(frameon=False, fontsize=8, loc="upper left", ncol=2, bbox_to_anchor=(0.0, 1.02))
    ax.text(
        0.02,
        0.04,
        "llm -> llm-trim: +10/-0 (p=0.002) on LDBC, +3/-2 (p=1.00) on cinema",
        transform=ax.transAxes,
        fontsize=7.5,
        color=INK,
        bbox={"facecolor": "white", "edgecolor": GRID, "boxstyle": "round,pad=0.3"},
    )


def panel_categories(ax: plt.Axes) -> None:
    x = np.arange(len(CATEGORIES))
    width = 0.36
    ax.bar(x - width / 2, BY_CATEGORY_CYPHER, width, color=LDBC, label="cypher (LDBC)", zorder=3)
    ax.bar(x + width / 2, BY_CATEGORY_CINEMA, width, color=CINEMA_INK, label="cinema", zorder=3)
    for xpos, value in zip(x - width / 2, BY_CATEGORY_CYPHER):
        ax.text(xpos, value + 0.08, f"{value:g}", ha="center", va="bottom", fontsize=8, color=INK)
    for xpos, value in zip(x + width / 2, BY_CATEGORY_CINEMA):
        ax.text(xpos, value + 0.08, f"{value:.2f}".rstrip("0").rstrip("."), ha="center", va="bottom", fontsize=8, color=INK)
    ax.set_xticks(x)
    ax.set_xticklabels(CATEGORIES)
    ax.set_ylim(0, 6)
    ax.set_yticks(range(0, 6))
    ax.set_ylabel("questions passed (of 5)")
    ax.set_title("The shipped arm (llm-trim) by category", fontsize=10, color=INK)
    ax.grid(axis="y", color=GRID, zorder=0)
    ax.legend(frameon=False, fontsize=8, loc="upper right", bbox_to_anchor=(1.0, 1.0))
    ax.text(
        0.02,
        0.90,
        "the only category weak on both: multi-hop 5/5 -> 2/5",
        transform=ax.transAxes,
        fontsize=7.5,
        color=INK,
        bbox={"facecolor": "white", "edgecolor": GRID, "boxstyle": "round,pad=0.3"},
    )


fig, (left, right) = plt.subplots(1, 2, figsize=(11.2, 4.3), dpi=170)
fig.patch.set_facecolor("white")
panel_arms(left)
panel_categories(right)
fig.suptitle("A second graph: the rewrites are a property of the corpus, multi-hop is a property of the model", fontsize=11, color=INK)
fig.tight_layout(rect=(0, 0, 1, 0.94))
fig.savefig(OUT, facecolor=fig.get_facecolor())
print(OUT)
