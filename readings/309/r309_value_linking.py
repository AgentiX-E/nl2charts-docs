"""Value linking: what a store probe buys, measured before and after paying for it.

Left panel. The replay, which costs nothing: the same twenty questions, three samples each, on
three artifacts. Two cinema artifacts gain exactly three samples — one question, three times — and
the LDBC artifact gains nothing at all, which is the panel's other half: the rewrite does nothing on
a graph where every person is a `Person` with one `fullName`.

Right panel. The same arm by category, dispatched. Multi-hop is where the gain lands (3/5 -> 3.7/5),
because the question it fixes is a multi-hop one; every other category is unchanged, which is what a
rewrite that only touches constants bound to the wrong label should look like.
"""
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

OUT = Path(__file__).resolve().parent / "r309_value_linking.png"

INK = "#1b1b1b"
MUTED = "#6b6b6b"
GRID = "#dcdcdc"
BEFORE = "#9aa7b4"
AFTER = "#1f4e79"
WARN = "#c0392b"

# Replay, in samples passed out of 60 (20 questions x 3 samples), no model calls.
REPLAY = [
    ("cinema\n(new artifact)", 53, 56, "+3 / -0"),
    ("cinema\n(pre-fix artifact)", 49, 52, "+3 / -0"),
    ("cypher\n(LDBC)", 60, 60, "0 rewritten"),
]

CATEGORIES = ["exact", "aggregation", "boolean", "multi-hop"]
TRIM = [5.0, 5.0, 4.67, 3.0]
LINK = [5.0, 5.0, 4.67, 3.67]


def panel_replay(ax: plt.Axes) -> None:
    x = np.arange(len(REPLAY))
    width = 0.34
    before = [row[1] for row in REPLAY]
    after = [row[2] for row in REPLAY]
    ax.bar(x - width / 2, before, width, color=BEFORE, label="before (recorded statement)", zorder=3)
    ax.bar(x + width / 2, after, width, color=AFTER, label="after (value linking)", zorder=3)
    for xpos, value in zip(x - width / 2, before):
        ax.text(xpos, value + 1.0, f"{value}", ha="center", va="bottom", fontsize=8, color=INK)
    for xpos, value in zip(x + width / 2, after):
        ax.text(xpos, value + 1.0, f"{value}", ha="center", va="bottom", fontsize=8, color=INK)
    for xpos, row in zip(x, REPLAY):
        colour = MUTED if row[3].startswith("0") else AFTER
        ax.text(xpos, max(row[1], row[2]) + 7.0, row[3], ha="center", va="bottom", fontsize=8.5, color=colour, fontweight="bold")
    ax.set_xticks(x)
    ax.set_xticklabels([row[0] for row in REPLAY], fontsize=8.5)
    ax.set_ylim(0, 84)
    ax.set_yticks(range(0, 61, 20))
    ax.set_ylabel("samples passed (of 60)")
    ax.set_title("Replay: no model calls, the model's output held fixed", fontsize=10, color=INK)
    ax.grid(axis="y", color=GRID, zorder=0)
    ax.legend(frameon=False, fontsize=8, loc="upper center", ncol=2, bbox_to_anchor=(0.5, -0.16))


def panel_category(ax: plt.Axes) -> None:
    x = np.arange(len(CATEGORIES))
    width = 0.34
    ax.bar(x - width / 2, TRIM, width, color=BEFORE, label="llm-trim (17.7/20)", zorder=3)
    ax.bar(x + width / 2, LINK, width, color=AFTER, label="llm-link (18.3/20)", zorder=3)
    for xpos, value in zip(x - width / 2, TRIM):
        ax.text(xpos, value + 0.06, f"{value:g}", ha="center", va="bottom", fontsize=8, color=INK)
    for xpos, value in zip(x + width / 2, LINK):
        ax.text(xpos, value + 0.06, f"{value:.2f}".rstrip("0").rstrip("."), ha="center", va="bottom", fontsize=8, color=INK)
    ax.set_xticks(x)
    ax.set_xticklabels(CATEGORIES)
    ax.set_ylim(0, 6)
    ax.set_yticks(range(0, 6))
    ax.set_ylabel("mean questions passed (of 5)")
    ax.set_title("Dispatched, by category: the gain lands where the question was", fontsize=10, color=INK)
    ax.grid(axis="y", color=GRID, zorder=0)
    ax.legend(frameon=False, fontsize=8, loc="upper right")
    ax.text(
        0.0,
        -0.20,
        "the one question it fixes is multi-hop (3/5 -> 3.67/5); every other category is unchanged",
        transform=ax.transAxes,
        fontsize=7.5,
        color=MUTED,
        ha="left",
    )


fig, (left, right) = plt.subplots(1, 2, figsize=(11.4, 4.3), dpi=170)
fig.patch.set_facecolor("white")
panel_replay(left)
panel_category(right)
fig.suptitle(
    "A constant belongs to the label the store holds it in — three conditions, and a rewrite that can be falsified for nothing",
    fontsize=11,
    color=INK,
)
fig.tight_layout(rect=(0, 0, 1, 0.94))
fig.savefig(OUT, facecolor=fig.get_facecolor())
print(OUT)
