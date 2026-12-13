"""Round 349: the empty turn, spent on 49 and not on 1,034.

Round 348 priced the empty-result turn at ¥0.07 — 49 calls rather than a 1,034-question re-dispatch —
and could not spend it, because the only way to fire it was the full pass. This round spends it on the
population the census named, and the reading is small enough that it has to be drawn honestly.

Left panel. The plan by class, asked against recovered. The split is the finding: `structure` 2 of 27,
`nameAbsent` 0 of 22. The zero on the right is the same zero the free probe measured on the same rows
through different code — rewriting every unique-candidate name returned nothing, and asking the model
once with a diagnosis returned nothing either.

Middle panel. What the turn cost, against what the census predicted, and what two discordant pairs are
worth: exact McNemar p = 0.5. The +2 is a deterministic level at temperature 0, not an effect, and a
chart that drew it as a gain would be the first step toward a dispatch nobody measured.

Right panel. The 75 predicates only the gold used, by what they were for. All of them are joins: the
answer dropped a hop to another entity, never a class assertion, a literal-valued property or a path.
That closes the prompt-side route that would have said "add a filter" — there is no filter to add.
"""
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle


OUT = Path(__file__).resolve().parents[1] / "charts" / "r349_empty_turn.png"

INK = "#1b1b1b"
MUTED = "#6b6b6b"
GRID = "#d8d8d8"
OURS = "#b02020"
COOL = "#4a6f8a"
PALE = "#c3c9ce"


def panel_classes(ax: plt.Axes) -> None:
    rows = [
        ("structure — names and literals resolve", 27, 2),
        ("name absent — a name the graph does not hold", 22, 0),
    ]
    for position, (name, asked, recovered) in enumerate(reversed(rows)):
        ax.barh(position + 0.14, asked, height=0.26, color=PALE, zorder=3)
        ax.barh(position - 0.14, recovered, height=0.26, color=OURS, zorder=3)
        ax.text(asked + 0.6, position + 0.14, f"{asked} asked", ha="left", va="center", fontsize=7.0, color=INK)
        if recovered == 0:
            # A zero drawn as an absent bar reads as a row nobody ran. A tick on the axis with its
            # count beside it says the class was asked and recovered nobody.
            ax.plot([0, 0], [position - 0.27, position - 0.01], color=OURS, linewidth=2.0, zorder=4)
        else:
            ax.barh(position - 0.14, recovered, height=0.26, color=OURS, zorder=3)
        ax.text(max(recovered, 0) + 0.6, position - 0.14, f"{recovered} recovered",
                ha="left", va="center", fontsize=7.0,
                color=OURS if recovered else INK, fontweight="bold" if recovered else "normal")
        ax.text(-1.2, position, name, ha="right", va="center", fontsize=7.0, color=INK)
    ax.set_xlim(0, 34)
    ax.set_ylim(-0.6, len(rows) - 0.4)
    ax.set_yticks([])
    ax.set_xticks([0, 10, 20, 30])
    ax.tick_params(axis="x", labelsize=6.6, colors=MUTED)
    for spine in ("top", "right", "left"):
        ax.spines[spine].set_visible(False)
    ax.spines["bottom"].set_color(GRID)
    ax.set_title("49 asked, 2 recovered: the name class moved nobody", fontsize=8.2, color=INK, loc="left", pad=6)


def panel_cost(ax: plt.Axes) -> None:
    bars = [("the census's prediction", 0.07, PALE), ("the dispatch's bill", 0.0748, OURS)]
    for position, (name, value, colour) in enumerate(bars):
        ax.barh(position, value, height=0.34, color=colour, zorder=3)
        ax.text(value + 0.0016, position, f"¥{value:.4f}", ha="left", va="center", fontsize=7.6,
                color=INK, fontweight="bold" if colour == OURS else "normal")
        ax.text(-0.0022, position, name, ha="right", va="center", fontsize=7.0, color=INK)
    ax.set_xlim(0, 0.095)
    ax.set_ylim(-0.62, 1.85)
    ax.set_yticks([])
    ax.set_xticks([0, 0.025, 0.05, 0.075])
    ax.set_xticklabels(["0", "0.025", "0.05", "0.075"])
    ax.tick_params(axis="x", labelsize=6.6, colors=MUTED)
    for spine in ("top", "right", "left"):
        ax.spines[spine].set_visible(False)
    ax.spines["bottom"].set_color(GRID)
    ax.text(0, 1.24, "49 calls · ¥0.00153 each", fontsize=6.9, color=MUTED, ha="left", va="center")
    ax.text(0, 1.56, "+2 right, 0 lost · p = 0.5", fontsize=7.4, color=OURS, ha="left", va="center",
            fontweight="bold")
    ax.set_title("the bill came within 7% of the price, and bought a level", fontsize=8.2, color=INK,
                 loc="left", pad=6)


def panel_shapes(ax: plt.Axes) -> None:
    rows = [("join", 75), ("class", 0), ("literal", 0), ("path", 0)]
    for position, (name, value) in enumerate(reversed(rows)):
        if value == 0:
            ax.plot([0, 0], [position - 0.16, position + 0.16], color=PALE, linewidth=2.0, zorder=3)
        else:
            ax.barh(position, value, height=0.40, color=COOL, zorder=3)
        ax.text(value + 1.4, position, str(value), ha="left", va="center", fontsize=7.4,
                color=INK, fontweight="bold" if value else "normal")
        ax.text(-1.6, position, name, ha="right", va="center", fontsize=7.0, color=INK)
    ax.set_xlim(0, 96)
    ax.set_ylim(-0.6, len(rows) - 0.4)
    ax.set_yticks([])
    ax.set_xticks([0, 25, 50, 75])
    ax.tick_params(axis="x", labelsize=6.6, colors=MUTED)
    for spine in ("top", "right", "left"):
        ax.spines[spine].set_visible(False)
    ax.spines["bottom"].set_color(GRID)
    ax.set_title("75 missing predicates: every one is a hop", fontsize=8.2, color=INK, loc="left", pad=6)


def main() -> None:
    figure, (left, middle, right) = plt.subplots(
        1, 3, figsize=(12.6, 3.6),
        gridspec_kw={"width_ratios": [1.15, 1.0, 1.0], "left": 0.16, "right": 0.985, "wspace": 0.62},
    )
    panel_classes(left)
    panel_cost(middle)
    panel_shapes(right)
    figure.suptitle(
        "Round 349 — the empty turn spent on 49 answers: 2 recovered, ¥0.0748, and the missing predicate is always a hop",
        fontsize=10.0, color=INK, x=0.012, ha="left", y=1.06,
    )
    handles = [
        Rectangle((0, 0), 1, 1, color=PALE),
        Rectangle((0, 0), 1, 1, color=OURS),
        Rectangle((0, 0), 1, 1, color=COOL),
    ]
    figure.legend(handles, ["asked", "recovered / the bill", "a missing predicate, by what the gold used it for"],
                  loc="lower left", bbox_to_anchor=(0.012, -0.055), ncol=3, frameon=False,
                  fontsize=6.6, handlelength=1.0, handleheight=0.7, columnspacing=1.2)
    figure.text(
        0.012, -0.122,
        "+2 right and 0 lost is exact McNemar p = 0.5: a level at temperature 0, not a demonstrated effect. "
        "The 22 name-absent answers recovered zero — the same zero `--probe-names` measured on the same rows through "
        "different code. The two that moved (332, 345) are structure answers. Two questions (440, 441) have golds "
        "naming `matches#loser_rank`, which `wta_1.ttl` does not hold: an archive defect, not an arm failure.",
        fontsize=6.9, color=MUTED, ha="left",
    )
    figure.savefig(OUT, dpi=200, bbox_inches="tight", facecolor="white")
    print(f"wrote {OUT}")


if __name__ == "__main__":
    main()
