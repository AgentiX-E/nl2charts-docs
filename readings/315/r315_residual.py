"""Round 315: what the 92 missed questions actually were, and what fixing two classes bought.

Left panel — the census. Round 314's document described these 92 from a sample ("69 of 74 failing
queries contain a capitalised multi-word constant"); the artifact holds 72 failures, 19 refusals and
one unexecutable statement, so the 74 was not a count of anything. The count is 26 in the case class,
and the largest class is the one nobody had named: `structure`, 28.

Right panel — the same graph, the same 270 questions, the same arm, after the two fixes the census
pointed at: a constant written in the store's own spelling, and a relationship's own columns in the
prompt. The bars are questions answered correctly; the classes that closed are the receipt.

Right panel is drawn from the reading the dispatch produced; the script refuses to guess it.
"""
import json
import sys
import textwrap

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

INK = "#111827"
MUTED = "#6b7280"
RED = "#b91c1c"
GREEN = "#15803d"
PALE = "#e5e7eb"

CENSUS = [
    ("structure", 28, MUTED),
    ("case", 26, RED),
    ("distinct", 24, MUTED),
    ("edge-property", 13, RED),
    ("no-statement", 1, MUTED),
]

BEFORE = 178
TOTAL = 270


def main(out: str, after: int, after_detail: str) -> None:
    fig, (left, right) = plt.subplots(1, 2, figsize=(11.2, 4.6), gridspec_kw={"width_ratios": [1.35, 1]})

    names = [row[0] for row in CENSUS][::-1]
    values = [row[1] for row in CENSUS][::-1]
    colours = [row[2] for row in CENSUS][::-1]
    bars = left.barh(names, values, color=colours, height=0.62)
    for bar, value in zip(bars, values):
        left.text(value + 0.5, bar.get_y() + bar.get_height() / 2, str(value), va="center", fontsize=11, color=INK)
    left.set_xlim(0, max(values) * 1.22)
    left.set_xlabel("questions (of the 92 that did not pass)", fontsize=10, color=MUTED)
    left.set_title("the residual, counted\ntwo classes in red are the two the round fixed", fontsize=11, color=INK, loc="left")
    left.tick_params(colors=INK, labelsize=10.5)
    for side in ("top", "right"):
        left.spines[side].set_visible(False)
    left.spines["left"].set_color(PALE)
    left.spines["bottom"].set_color(PALE)
    left.grid(axis="x", color=PALE, linewidth=0.8)
    left.set_axisbelow(True)

    gained = after - BEFORE
    bars2 = right.bar(
        ["round 314\nas measured", "round 315\nafter two fixes"],
        [BEFORE, after],
        color=[MUTED, GREEN],
        width=0.5,
    )
    bars2[0].set_height(BEFORE)
    for bar, value in zip(bars2, [BEFORE, after]):
        right.text(bar.get_x() + bar.get_width() / 2, value + 4, f"{value}/{TOTAL}", ha="center", fontsize=12, color=INK)
        right.text(bar.get_x() + bar.get_width() / 2, value / 2, f"{value / TOTAL * 100:.2f}%", ha="center", fontsize=12, color="white")
    right.set_ylim(0, TOTAL)
    right.set_ylabel("questions answered correctly", fontsize=10, color=MUTED)
    right.set_title(f"the same 270 questions\nthe two fixes: +{gained} ({gained / TOTAL * 100:+.2f}pp)", fontsize=11, color=INK, loc="left")
    right.tick_params(colors=INK, labelsize=10.5)
    for side in ("top", "right"):
        right.spines[side].set_visible(False)
    right.spines["left"].set_color(PALE)
    right.spines["bottom"].set_color(PALE)
    right.grid(axis="y", color=PALE, linewidth=0.8)
    right.set_axisbelow(True)

    # The footnote is a sentence, not a caption: wrapped to the figure's width so nothing is cut
    # off at the edge, which is how the first version lost its last eight words.
    fig.text(0.01, 0.012, "\n".join(textwrap.wrap(after_detail, 128)), fontsize=8.2, color=MUTED, linespacing=1.5)
    fig.tight_layout(rect=(0, 0.075, 1, 1))
    fig.savefig(out, dpi=200)
    print(f"wrote {out}")


if __name__ == "__main__":
    payload = json.load(open(sys.argv[1]))
    main(sys.argv[2], int(payload["after"]), payload["detail"])
