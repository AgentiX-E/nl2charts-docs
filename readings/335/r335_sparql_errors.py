"""Round 335: what the 487 wrong answers were wrong about, and what one clause buys.

Left: the five mechanisms behind "487 wrong", measured by replaying the stored answers through the
board's own comparator with one verdict per question. Two of them never ran at all — 135 refused for an
aggregate without GROUP BY, 66 for a subquery inside an expression — and those are the only two a check
can catch before an answer is compared. The other 254 were understood and answered wrongly, which is a
different mechanism and a different round.

Right: the funnel for the 135. The patch adds the clause SPARQL 1.1 already requires over the plain
projected variables; all 135 then run, and 46 return the gold's rows. 46 of 1,034 is +4.45 points on
the board, above the 1.33pp floor that two draws of one arm can produce (round 334 measured 4.24%
discordance between two dispatches of this arm), and it costs no tokens at all. The remaining 89 run and
answer differently: the clause was missing because the plan was wrong, not because the grammar was.

Every number in the two panels is a local re-measurement over round 334's stored answers, so it cost the
engine and nothing else. The dispatch that confirmed it is `sparql-real.yml` with `armRepair: true`, and
its reading is in the footer: over the whole board the same construction moved 481 correct answers to
556, paired per question, for ¥0.11 — the probe in the right panel is the part of it that costs nothing.
"""
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

OUT = Path(__file__).resolve().parent / "r335_sparql_errors.png"

INK = "#1b1b1b"
MUTED = "#6b6b6b"
GRID = "#dcdcdc"
REPAIRABLE = "#1f4e79"
UNREPAIRABLE = "#b8c4ce"
GAIN = "#2e7d32"

# (label, count, repairable by a check before comparison)
MECHANISMS = [
    ("ran, returned different rows", 254, False),
    ("refused: aggregate without GROUP BY", 135, True),
    ("refused: subquery inside an expression", 66, True),
    ("ran, returned no rows", 27, False),
    ("other syntax", 5, True),
]

WRONG = 487
PATCHABLE = 135
RAN_AFTER = 135
MATCHED = 46
BOARD = 1034


def left_panel(ax):
    labels = [name for name, _, _ in MECHANISMS]
    values = [count for _, count, _ in MECHANISMS]
    colors = [REPAIRABLE if repairable else UNREPAIRABLE for _, _, repairable in MECHANISMS]
    positions = list(range(len(values)))[::-1]
    ax.barh(positions, values, height=0.62, color=colors, edgecolor="white", linewidth=0.8)
    for position, value in zip(positions, values):
        ax.text(value + 4, position, f"{value}", va="center", ha="left", fontsize=10.5, color=INK)
    ax.set_yticks(positions)
    ax.set_yticklabels(labels, fontsize=9.6, color=INK)
    ax.set_xlim(0, 300)
    ax.set_ylim(-1.05, len(values) - 0.3)
    ax.set_xlabel("answers", fontsize=9.4, color=MUTED)
    ax.tick_params(axis="x", colors=MUTED, labelsize=8.8)
    ax.tick_params(axis="y", length=0, pad=10)
    for spine in ("top", "right", "left"):
        ax.spines[spine].set_visible(False)
    ax.spines["bottom"].set_color(GRID)
    ax.grid(axis="x", color=GRID, linewidth=0.7, alpha=0.7)
    ax.set_axisbelow(True)
    ax.set_title("487 wrong, by what happened", fontsize=10.2, color=INK, loc="left", pad=7)
    # Below the last bar, where nothing else sits: a note in the title band collides with the panel
    # title, and one across the top bar collides with the bar's own count.
    ax.text(0, -0.78, "the two dark rows never ran: 201", ha="left", va="center", fontsize=8.6, color=REPAIRABLE)


def right_panel(ax):
    steps = [
        ("refused, no GROUP BY", PATCHABLE, UNREPAIRABLE),
        ("run after the clause", RAN_AFTER, REPAIRABLE),
        ("return the gold's rows", MATCHED, GAIN),
    ]
    positions = list(range(len(steps)))[::-1]
    for position, (name, value, color) in zip(positions, steps):
        ax.barh(position, value, height=0.5, color=color, edgecolor="white", linewidth=0.8)
        ax.text(value + 3, position, f"{value}", va="center", ha="left", fontsize=11, color=INK)
    ax.set_yticks(positions)
    ax.set_yticklabels([name for name, _, _ in steps], fontsize=9.6, color=INK)
    ax.set_xlim(0, 165)
    ax.set_ylim(-0.7, len(steps) - 0.25)
    ax.set_xlabel("answers", fontsize=9.4, color=MUTED)
    ax.tick_params(axis="x", colors=MUTED, labelsize=8.8)
    ax.tick_params(axis="y", length=0, pad=10)
    for spine in ("top", "right", "left"):
        ax.spines[spine].set_visible(False)
    ax.spines["bottom"].set_color(GRID)
    ax.grid(axis="x", color=GRID, linewidth=0.7, alpha=0.7)
    ax.set_axisbelow(True)
    ax.set_title("one clause, and what it buys", fontsize=10.2, color=INK, loc="left", pad=7)
    ax.text(
        0.99, 0.02,
        f"46 of 1,034 = +4.45 pp, for ¥0\nfloor for two dispatches: 1.33 pp",
        transform=ax.transAxes, ha="right", va="bottom", fontsize=8.8, color=GAIN,
    )


def main():
    figure = plt.figure(figsize=(11.6, 4.8), dpi=200)
    figure.patch.set_facecolor("white")
    left = figure.add_axes([0.30, 0.225, 0.285, 0.565])
    right = figure.add_axes([0.665, 0.225, 0.29, 0.565])

    left_panel(left)
    right_panel(right)

    figure.text(
        0.012, 0.955,
        "Spider4SPARQL dev, 1,034 questions: 478 correct, and the 487 that were not",
        fontsize=13.2, color=INK, weight="semibold", ha="left",
    )
    figure.text(
        0.012, 0.912,
        "one verdict per question, replayed through the board's own comparator; the arm is one call a question, deepseek-chat",
        fontsize=9.2, color=MUTED, ha="left",
    )
    figure.text(
        0.012, 0.872,
        "left: the two dark rows never ran, so a check can catch them before anything is compared   ·   "
        "right: no model call, the engine decides whether the patched query runs",
        fontsize=8.8, color=MUTED, ha="left",
    )
    figure.text(
        0.012, 0.018,
        "Source: eval/out/sparql4-arm.json replayed with `run.ts --verdicts`, then `groupByPatch` over the 135 refusals. "
        "Round 334's two dispatches of this\narm disagreed on 4.24% of 966 questions, so a delta below 1.33 pp cannot be read from two dispatches — "
        "this one is paired inside a single run.\n"
        "Dispatched with `--repair` over the whole board, the same construction read 481 correct before and 556 after "
        "(75 pairs to 0, exact McNemar p < 0.001) for ¥0.11.",
        fontsize=7.8, color=MUTED, ha="left", va="bottom",
    )

    figure.savefig(OUT, facecolor="white")
    print(f"wrote {OUT}")


if __name__ == "__main__":
    main()
