"""Round 318: what one dispatch of the grouping rule can reach, priced before it was spent.

Left panel — the 68 `nba` residuals that carry a statement, by the kind the census files them under.
The dark segment of each bar is the part the regrouping rule rewrites (`RETURN p.name, count(...)`
becomes a `WITH` on `p`); the pale part is everything it declines to touch. The counts sit in
columns to the right of the bars rather than inside them, because `constant` is one question and white
text on a one-unit bar is a smudge.

Right panel — the same 68 narrowed in three steps to the number that can actually move: carry a
statement, get rewritten, walk the human query's edges at the same column count, and be missing
exactly the rows the released answer has repeated names in. Eleven. That is the arithmetic ceiling
for the arm, not a result: the rule can also lose a question it breaks, and only a dispatch says
which.

Every number is read from the payload, which was read from the round-316 artifact and the released
corpus. Nothing here was re-run, so the cost of this reading is zero — the dispatch that prices the
rule is a separate, later purchase.
"""
import json
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

INK = "#111827"
MUTED = "#6b7280"
GREEN = "#15803d"
PALE = "#e5e7eb"

# Where the two counts are written in the left panel, as a fraction of the axis width. Fixed rather
# than computed from the bar, so the numbers line up between rows and can be read as a column.
COLUMNS = (0.815, 0.945)


def main(out: str, payload: dict) -> None:
    kinds = sorted(payload["kinds"], key=lambda row: row["total"])
    funnel = payload["funnel"]

    fig, (left, right) = plt.subplots(1, 2, figsize=(13.2, 5.6), gridspec_kw={"width_ratios": [1.0, 1.18]})

    widest = max(row["total"] for row in kinds)
    for index, row in enumerate(kinds):
        y = index
        rest = row["total"] - row["rewritable"]
        left.barh([y], [row["rewritable"]], color=GREEN, height=0.46, zorder=2)
        left.barh([y], [rest], left=[row["rewritable"]], color=PALE, height=0.46, zorder=2)
        left.text(COLUMNS[0], y, str(row["rewritable"]), transform=left.get_yaxis_transform(),
                  ha="center", va="center", fontsize=9.6, color=GREEN)
        left.text(COLUMNS[1], y, str(row["total"]), transform=left.get_yaxis_transform(),
                  ha="center", va="center", fontsize=9.6, color=INK)
    left.set_yticks(range(len(kinds)))
    left.set_yticklabels([f"`{row['kind']}`" for row in kinds], fontsize=10.2, color=INK)
    left.set_ylim(-0.62, len(kinds) - 0.34)
    left.set_xlim(0, widest * 1.30)
    left.set_xlabel("questions among the 68 residuals", fontsize=9.6, color=MUTED, labelpad=8)
    left.set_title("the rule rewrites 22 of the 68", fontsize=12.4, color=INK, loc="left", pad=14)
    left.text(0.0, 1.005, "dark: rewritten   ·   pale: declined", transform=left.transAxes,
              fontsize=9.0, color=MUTED, ha="left", va="bottom")
    for side in ("top", "right"):
        left.spines[side].set_visible(False)
    left.tick_params(axis="x", colors=MUTED, labelsize=8.8)
    left.tick_params(axis="y", length=0)
    left.grid(axis="x", color=PALE, linewidth=0.8, zorder=0)
    left.set_axisbelow(True)

    top = funnel[0]["count"]
    for index, step in enumerate(funnel):
        y = len(funnel) - 1 - index
        right.barh([y], [step["count"]], color=GREEN if index == len(funnel) - 1 else "#86b894", height=0.52, zorder=2)
        right.text(step["count"] + top * 0.015, y, str(step["count"]), va="center", ha="left",
                   fontsize=10.6, color=INK, fontweight="bold" if index == len(funnel) - 1 else "normal")
        right.text(top * 0.012, y - 0.34, step["label"], va="top", ha="left", fontsize=9.2, color=MUTED)
    right.set_yticks([])
    right.set_ylim(-0.75, len(funnel) - 0.42)
    right.set_xlim(0, top * 1.16)
    right.set_xlabel("questions still in the running", fontsize=9.6, color=MUTED, labelpad=8)
    right.set_title("eleven is the ceiling this artifact can see", fontsize=12.4, color=INK, loc="left", pad=14)
    for side in ("top", "right", "left"):
        right.spines[side].set_visible(False)
    right.tick_params(axis="x", colors=MUTED, labelsize=8.8)
    right.grid(axis="x", color=PALE, linewidth=0.8, zorder=0)
    right.set_axisbelow(True)

    fig.suptitle(
        "nba · the grouping rule's reach, read off an artifact this repository already paid for (¥0)",
        fontsize=13.6, color=INK, x=0.008, ha="left", y=0.985,
    )
    fig.text(
        0.008, 0.020,
        "Runner: deepseek-chat, 3 samples, commit 03d2ffdf · 69 of 270 questions did not pass, and 68 of those carry a statement.\n"
        "The rule splits a projection that groups by a node's property into a WITH on the node plus a RETURN of the property.",
        fontsize=8.8, color=MUTED, ha="left", va="bottom", linespacing=1.5,
    )
    fig.subplots_adjust(left=0.105, right=0.985, top=0.845, bottom=0.205, wspace=0.20)
    fig.savefig(out, dpi=160, facecolor="white")


if __name__ == "__main__":
    main(sys.argv[2], json.load(open(sys.argv[1])))
