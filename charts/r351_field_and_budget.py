"""Round 351: the field's top was already in this document, and the table did not have it.

The round moved the second comparison into the kit, which changes no score. What it *did* change is the
BIRD table: three verified test readings were recorded, and recording them exposed a hole in the table
itself — its highest row was AskData at 78.49 dev, while the same document had been quoting AskData's
**test 83.40** for rounds. A table that understates the field by 4.91pp is not a rounding problem; it
is the difference between "we are 14pp behind" and "we are 18.9pp behind", and the second one is true.

Left panel. BIRD execution accuracy, test unless the label says dev, each system as it reports itself.
Red is this repository. Cool blue is what arrived in round 351. The two annotations matter: the 18.9pp
to the top, and the 0.56pp between the two independent systems above 82 — a plateau, not a fluke, and
a plateau is a target one can aim at with structure rather than with a larger backbone.

Right panel. The devkit budget, before and after: the rule and its five scanners, 2,289 B gzip, 18.3%.
The line is the reviewed ceiling rather than the old one, because a budget that moves without a stated
reason moves again next round.
"""
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle


OUT = Path(__file__).resolve().parents[1] / "charts" / "r351_field_and_budget.png"

INK = "#1b1b1b"
MUTED = "#6b6b6b"
GRID = "#d8d8d8"
OURS = "#b02020"
COOL = "#4a6f8a"
PALE = "#c3c9ce"


def panel_field(ax: plt.Axes) -> None:
    rows = [
        ("this repository", 64.50, "dev, 600 q", OURS),
        ("CHESS", 71.10, "test", PALE),
        ("Distillery", 71.83, "test", PALE),
        ("OmniSQL", 72.06, "test", PALE),
        ("OpenSearch-SQL", 72.28, "test", PALE),
        ("Reasoning-SQL", 72.78, "test", PALE),
        ("CSC-SQL", 73.67, "test", PALE),
        ("XiYan-SQL", 75.63, "test", PALE),
        ("CHASE-SQL", 76.02, "test", PALE),
        ("DataGallery R-VES", 77.64, "test", COOL),
        ("AskData", 78.49, "dev", PALE),
        ("DataGallery", 82.39, "test", COOL),
        ("GrainSQL", 82.95, "test", COOL),
        ("AskData", 83.40, "test", INK),
    ]
    for index, (name, value, split, colour) in enumerate(rows):
        ax.barh(index, value, height=0.62, color=colour, edgecolor="white", linewidth=0.6)
        ax.text(value + 0.55, index, f"{value:.2f}", va="center", fontsize=7.4, color=INK)
        ax.text(-0.9, index, f"{name} ({split})", va="center", ha="right", fontsize=7.4, color=INK)
    ax.set_xlim(0, 118)
    ax.set_ylim(-0.8, len(rows) - 0.2)
    ax.set_yticks([])
    ax.set_xlabel("BIRD execution accuracy (%)", fontsize=8, color=INK)
    ax.tick_params(axis="x", labelsize=7, colors=MUTED)
    for spine in ("top", "right", "left"):
        ax.spines[spine].set_visible(False)
    ax.grid(axis="x", color=GRID, linewidth=0.6)
    ax.set_axisbelow(True)
    # The gap, drawn in the margin so it cannot sit on top of a bar: a bracket from our row to the top.
    ax.annotate(
        "",
        xy=(104, len(rows) - 1),
        xytext=(104, 0),
        arrowprops={"arrowstyle": "<|-|>", "color": OURS, "linewidth": 0.9, "shrinkA": 0, "shrinkB": 0},
    )
    ax.text(106, (len(rows) - 1) / 2, "18.9pp\nto the top", fontsize=7.4, color=OURS, va="center")
    # The plateau: two independent systems within 0.56pp, marked once, in the margin beside its rows.
    ax.plot([100.5, 100.5], [len(rows) - 3, len(rows) - 2], color=COOL, linewidth=0.9)
    ax.text(105.5, len(rows) - 2.6, "0.56pp apart:\na plateau", fontsize=7.2, color=COOL, va="center")
    ax.set_title("The table's own gap: 4.91pp it was not showing", fontsize=9.4, color=INK, loc="left")


def panel_budget(ax: plt.Axes) -> None:
    ax.bar([0], [12500], width=0.5, color=PALE, edgecolor="white")
    ax.bar([1], [14789], width=0.5, color=OURS, edgecolor="white")
    ax.axhline(15200, color=INK, linewidth=1.0, linestyle=(0, (4, 3)))
    ax.text(-0.42, 15650, "reviewed ceiling 15,200", fontsize=7.2, color=INK)
    ax.text(0, 12500 + 380, "12,500", ha="center", fontsize=7.6, color=INK)
    ax.text(1, 14200, "14,789", ha="center", va="center", fontsize=7.6, color="white")
    ax.text(1, 7600, "+2,289 B\n(18.3%)", ha="center", va="center", fontsize=7.4, color="white")
    ax.set_xlim(-0.62, 1.62)
    ax.set_ylim(0, 18200)
    ax.set_xticks([0, 1])
    ax.set_xticklabels(["before", "after, with the rule"], fontsize=7.4, color=MUTED)
    ax.set_ylabel("devkit dist, gzip bytes", fontsize=8, color=INK)
    ax.tick_params(axis="y", labelsize=7, colors=MUTED)
    for spine in ("top", "right", "bottom"):
        ax.spines[spine].set_visible(False)
    ax.grid(axis="y", color=GRID, linewidth=0.6)
    ax.set_axisbelow(True)
    ax.set_title("What one rule costs in the kit, priced once", fontsize=9.4, color=INK, loc="left")


def main() -> None:
    fig, (left, right) = plt.subplots(
        1, 2, figsize=(12.6, 5.4), gridspec_kw={"width_ratios": [2.25, 1.0]}
    )
    fig.patch.set_facecolor("white")
    panel_field(left)
    panel_budget(right)
    fig.text(
        0.008,
        0.015,
        "BIRD rows as each system reports them; this repository's 64.50% is a 600-question dev subset, so the "
        "gap is a statement about the field, not a like-for-like match.  "
        "The three blue rows were recorded in round 351 and not re-run (rule 15).",
        fontsize=6.9,
        color=MUTED,
    )
    fig.tight_layout(rect=(0, 0.035, 1, 1))
    fig.savefig(OUT, dpi=200, facecolor="white")
    print(f"wrote {OUT}")


if __name__ == "__main__":
    main()
