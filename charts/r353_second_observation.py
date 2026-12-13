"""Two passes, one rule: what the second observation of the auxiliary reading bought.

Round 350 computed 639 from one answer file and described the recovered set as a property of the
rule. Round 353 read the *same dispatch's other pass* — a different file, the same 944 questions —
and found the same fifteen recovered and none lost, on a pass where 24 more answers failed to run
(34 against 10) and the board sat 7 points lower (617 against 624).

The chart is deliberately two panels rather than one: the left one is what the two passes disagree
about (the level), the right one is what they agree about (the recovery). Drawing them on one axis
would invite the reading the ledger forbids — that 639 can be compared with 632 as an improvement,
when the two numbers are the same rule on two different files.
"""
from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

INK = "#1f2933"
MUTED = "#7b8794"
OURS = "#c0392b"
PALE = "#e8d5d3"
GRID = "#dfe3e8"

OUT = Path(__file__).resolve().with_suffix(".png")

PASSES = [
    # label, strict (the board), loose (this reading), answers that did not run
    ("first pass\nrepair turn not run\n34 answers did not run", 617, 632, 34),
    ("repaired\nthe shipped answers\n10 answers did not run", 624, 639, 10),
]
RECOVERED = 15
LOST = 0

INK_BG = "#ffffff"


def main() -> None:
    figure, (left, right) = plt.subplots(1, 2, figsize=(12.4, 4.9), gridspec_kw={"width_ratios": [1.55, 1]})
    figure.patch.set_facecolor(INK_BG)

    # Left: the level, which moves with the pass and must not be attributed to the rule.
    positions = [0, 1]
    width = 0.3
    strict = [row[1] for row in PASSES]
    loose = [row[2] for row in PASSES]
    left.bar([p - width / 2 for p in positions], strict, width, color=OURS, label="the board (strict)")
    left.bar([p + width / 2 for p in positions], loose, width, color=PALE, edgecolor=OURS, label="this reading (the rule)")
    for index, (label, s, l, _failed) in enumerate(PASSES):
        left.text(index - width / 2, s + 3, str(s), ha="center", va="bottom", color=INK, fontsize=10, fontweight="bold")
        left.text(index + width / 2, l + 3, str(l), ha="center", va="bottom", color=OURS, fontsize=10, fontweight="bold")
    left.set_xticks(positions)
    left.set_xticklabels([row[0] for row in PASSES], color=MUTED, fontsize=8.8)
    left.set_ylim(600, 660)
    left.set_yticks([600, 610, 620, 630, 640, 650, 660])
    left.set_ylabel("answers equal to the gold, of 944", color=MUTED, fontsize=9.5)
    left.set_title("The level belongs to the pass", color=INK, fontsize=12, loc="left", pad=12)
    left.legend(frameon=False, fontsize=9, loc="upper left")
    left.text(
        0.0,
        -0.26,
        "7 apart, and the difference is the repair turn's answers — not the convention's. Axis starts at 600.",
        transform=left.transAxes,
        color=MUTED,
        fontsize=9,
    )

    # Right: what the two passes agree about.
    right.bar([0], [RECOVERED], 0.5, color=OURS, label="recovered")
    right.bar([0], [-LOST], 0.5, color=PALE, edgecolor=OURS, label="lost")
    right.axhline(0, color=INK, linewidth=1)
    right.text(0, RECOVERED + 0.6, "15", ha="center", va="bottom", color=INK, fontsize=12, fontweight="bold")
    right.text(0, -0.6, "0", ha="center", va="top", color=MUTED, fontsize=12)
    right.set_xticks([0])
    right.set_xticklabels(["both passes,\nthe same fifteen questions"], color=MUTED, fontsize=9.5)
    right.set_ylim(-3, 19)
    right.set_yticks([0, 5, 10, 15])
    right.set_title("The recovery belongs to the rule", color=INK, fontsize=12, loc="left", pad=12)
    right.text(
        0.0,
        -0.26,
        "the same 15 question ids, and none lost, on a file 7 answers weaker",
        transform=right.transAxes,
        color=MUTED,
        fontsize=9,
    )

    for axis in (left, right):
        axis.set_facecolor(INK_BG)
        for side in ("top", "right"):
            axis.spines[side].set_visible(False)
        for side in ("left", "bottom"):
            axis.spines[side].set_color(GRID)
        axis.tick_params(colors=MUTED, labelsize=9)
        axis.grid(axis="y", color=GRID, linewidth=0.8)
        axis.set_axisbelow(True)

    figure.suptitle(
        "Text2Sparql, 944 questions over twenty Spider dev graphs: 639 observed twice",
        color=INK,
        fontsize=13,
        x=0.01,
        ha="left",
        y=0.985,
    )
    figure.tight_layout(rect=(0, 0.02, 1, 0.95))
    figure.savefig(OUT, dpi=160, facecolor=INK_BG)
    print(f"wrote {OUT}")


if __name__ == "__main__":
    main()
