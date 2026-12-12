"""Round 346: a board with a six-percent hole, and what filling it did to the number.

The plan for this round said schema-linking. Before spending ¥25 on it, the failure table was
re-read — and the table itself turned out to be measured on 972 of 1,034 questions, because one
graph's file ends inside its last IRI and the parser refused the whole file. An unscored question
belongs to no bucket and appears in no percentage, so the hole was invisible for four rounds.

Left panel. The two readings as stacked bars over the same 1,034 questions. The 340 reading scored
972 and could not score 62; the 346 reading scores all of them. Nothing about the answers changed:
the answer file is the same 523,758 bytes with the same digest, and no model was called to produce
this figure.

Right panel. Where the 47 recovered correct answers came from. 15 are questions the model answered —
ability that the board had been hiding. 32 are questions where the gold returns nothing and the
answer returns nothing, on `wta_1`, whose materialisation holds **no `rdf:type` triple at all**: every
class-scoped question on that graph can only be answered with nothing, and the board's rule scores two
equal results equal. That rule is right and it is not a measurement of the model, which is why the
dissection now prints the blank-gold count beside the total.

The decomposition is the point: **+1.45 points of answers and +3.09 points of measurement**. The
score moved 60.93 → 65.47 and only part of that is the arm getting better, which is the sentence a
reader needs before quoting either number.
"""
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

OUT = Path(__file__).resolve().parents[1] / "charts" / "r346_truncation.png"

INK = "#1b1b1b"
MUTED = "#6b6b6b"
GRID = "#d8d8d8"
OURS = "#b02020"
COOL = "#4a6f8a"
PALE = "#c3c9ce"

TOTAL = 1034


def panel_readings(ax: plt.Axes) -> None:
    rows = [
        ("round 340\n972 of 1,034 scored", [(630, OURS), (342, PALE), (62, COOL)], "60.93%"),
        ("round 346\n1,034 of 1,034 scored", [(677, OURS), (357, PALE), (0, COOL)], "65.47%"),
    ]
    for position, (label, parts, percent) in enumerate(rows):
        left = 0
        for value, colour in parts:
            if value == 0:
                continue
            ax.barh(position, value, left=left, height=0.40, color=colour, zorder=3)
            if value >= 100:
                ax.text(left + value / 2, position, f"{value}", ha="center", va="center",
                        fontsize=7.4, color="white", fontweight="bold")
            left += value
        ax.text(-16, position, label, ha="right", va="center", fontsize=7.2, color=INK, linespacing=1.45)
        ax.text(TOTAL + 12, position, percent, ha="left", va="center", fontsize=8.6, color=OURS, fontweight="bold")
    ax.annotate(
        "", xy=(1034, 0.62), xytext=(972, 0.62),
        arrowprops={"arrowstyle": "<->", "color": COOL, "linewidth": 0.8},
    )
    ax.text(1003, 0.46, "62 never scored", ha="center", va="top", fontsize=6.4, color=COOL)
    ax.set_xlim(0, TOTAL + 95)
    ax.set_ylim(-0.55, 1.15)
    ax.set_yticks([])
    ax.set_xticks([0, 250, 500, 750, 1000])
    ax.tick_params(axis="x", labelsize=6.6, colors=MUTED)
    for spine in ("top", "right", "left"):
        ax.spines[spine].set_visible(False)
    ax.spines["bottom"].set_color(GRID)
    ax.set_title("the same answers, on a board that can be scored whole", fontsize=8.2, color=INK, loc="left", pad=6)


def panel_recovered(ax: plt.Axes) -> None:
    rows = [
        ("answered, and matched", 15, OURS, "+1.45 points\nof answers"),
        ("both sides returned nothing", 32, COOL, "+3.09 points\nof measurement"),
        ("wrong, and now counted", 15, PALE, "invisible before,\nnot a gain"),
    ]
    rows = list(reversed(rows))
    for position, (name, value, colour, note) in enumerate(rows):
        ax.barh(position, value, height=0.42, color=colour, zorder=3)
        ax.text(value / 2, position, f"{value}", ha="center", va="center", fontsize=7.8,
                color="white" if colour is not PALE else INK, fontweight="bold")
        ax.text(-1.2, position, name, ha="right", va="center", fontsize=7.0, color=INK)
        ax.text(46, position, note, ha="left", va="center", fontsize=6.4, color=MUTED, linespacing=1.35)
    ax.set_xlim(0, 62)
    ax.set_ylim(-0.55, len(rows) - 0.42)
    ax.set_yticks([])
    ax.set_xticks([0, 15, 30, 45])
    ax.tick_params(axis="x", labelsize=6.6, colors=MUTED)
    for spine in ("top", "right", "left"):
        ax.spines[spine].set_visible(False)
    ax.spines["bottom"].set_color(GRID)
    ax.set_title("what produced the 47 recovered correct answers", fontsize=8.2, color=INK, loc="left", pad=6)


def main() -> None:
    figure, (left, right) = plt.subplots(
        1, 2, figsize=(10.6, 3.6),
        gridspec_kw={"width_ratios": [1.5, 1.0], "left": 0.135, "right": 0.99, "wspace": 0.62},
    )
    panel_readings(left)
    panel_recovered(right)
    figure.suptitle(
        "Round 346 — six percent of this board was never scored, and filling it moved 60.93 → 65.47",
        fontsize=10.2, color=INK, x=0.012, ha="left", y=1.07,
    )
    handles = [
        plt.Rectangle((0, 0), 1, 1, color=OURS),
        plt.Rectangle((0, 0), 1, 1, color=PALE),
        plt.Rectangle((0, 0), 1, 1, color=COOL),
    ]
    figure.legend(handles, ["correct", "wrong", "never scored"], loc="lower left",
                  bbox_to_anchor=(0.012, -0.045), ncol=3, frameon=False, fontsize=6.6,
                  handlelength=1.0, handleheight=0.7, columnspacing=1.2)
    figure.text(
        0.012, -0.11,
        "Left: the two readings over the same 1,034 questions. The 62 unscored ones were refused because "
        "`wta_1`'s file ends inside its last IRI.\n"
        "Right: the 47 that only became visible in round 346. No model was called for either panel — the "
        "answers are the same file, replayed.",
        fontsize=6.4, color=MUTED, ha="left", va="top", linespacing=1.7,
    )
    figure.savefig(OUT, dpi=220, bbox_inches="tight", facecolor="white")
    print(f"wrote {OUT}")


if __name__ == "__main__":
    main()
