"""What the six rungs are worth one at a time, and why a paired count belongs to the artifact.

Left panel: the ladder as the tool prints it. Four of the six rungs have a pooled reading; the two
holes are drawn where they sit, because a ladder that dropped them would price a two-switch step as
one. Each step is labelled in percentage points, in standard errors on the unpaired column, and — when
the reading was published with one — in the paired count that actually decides it.

Right panel: the three paired counts of round 330, in the unit they are decisions in. Won to the
right, lost to the left. The two steps add to the two-rung comparison to the question (46 + 39 = 85 =
106 − 21), which is what makes them a decomposition; the fourth row is the same arm against itself,
38/38, and that net zero is the pool's run-to-run churn measured for the first time at 1.6% in each
direction — the floor under every comparison in the ledger that has no paired count.
"""
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle

OUT = Path(__file__).resolve().parent / "r330_steps.png"

INK = "#1b1b1b"
MUTED = "#6b6b6b"
GRID = "#dcdcdc"
OURS = "#1f4e79"
FIXED = "#2e7d5b"
GAP = "#c98a00"
LOST = "#9a9a9a"

SHORT = ["llm", "link", "exemplar", "mask", "resolve", "retry"]
RUNGS = [
    ("llm", None),
    ("llm-link", 67.97),
    ("llm-link-exemplar", None),
    ("llm-link-exemplar-mask", 77.26),
    ("llm-link-exemplar-mask-resolve", 79.22),
    ("llm-link-exemplar-mask-resolve-retry", 80.88),
]

fig, (left, right) = plt.subplots(1, 2, figsize=(15.6, 6.8), gridspec_kw={"width_ratios": [1.08, 1]})

# ---------------------------------------------------------------- left: the ladder
measured = [(index, rung[1]) for index, rung in enumerate(RUNGS) if rung[1] is not None]
xs = [index for index, _ in measured]
ys = [value for _, value in measured]

left.plot(xs, ys, color=OURS, linewidth=2.4, marker="o", markersize=8, zorder=4, label="pooled EX")
for index, value in measured:
    lowest = index == 1
    left.annotate(
        f"{value:.2f}%",
        xy=(index, value),
        xytext=(0, -17) if lowest else (0, 9),
        textcoords="offset points",
        ha="center",
        fontsize=10.5,
        color=INK,
        fontweight="bold",
    )

# The holes: on the axis, named for the switch they carry, with nothing on the curve.
for index, rung in enumerate(RUNGS):
    if rung[1] is not None:
        continue
    left.axvline(index, color=GRID, linewidth=1.1, linestyle=(0, (4, 4)), zorder=1)
    if rung[0] == "llm-link-exemplar":
        # Not a hole: run 48714114402 refused this arm on all seven graphs before the first call.
        left.text(index, 66.35, "blocked", ha="center", va="bottom", fontsize=8.6, color=GAP, fontweight="bold")
    else:
        left.text(index, 66.35, "no pooled\nreading", ha="center", va="bottom", fontsize=8.2, color=MUTED)

STEPS = [
    # (from, to, points, sigma, paired)
    (3, 4, 1.96, 1.63, "67/21, p = 9.2e-7"),
    (4, 5, 1.66, 1.42, "60/21, p = 1.7e-5"),
]
for from_index, to_index, points, sigma, paired in STEPS:
    low = RUNGS[from_index][1]
    high = RUNGS[to_index][1]
    left.annotate(
        "",
        xy=(to_index, high),
        xytext=(to_index, low),
        arrowprops={"arrowstyle": "-|>", "color": FIXED, "linewidth": 1.9},
    )
    left.text(
        to_index + 0.07,
        (low + high) / 2,
        f"+{points:.2f}pp\n{sigma:.2f}σ unpaired\n{paired} paired",
        fontsize=8.6,
        color=INK,
        ha="left",
        va="center",
        linespacing=1.35,
    )

left.plot([], [], color=FIXED, linewidth=1.9, label="a step, with its count")
left.set_xlim(-0.5, 5.9)
left.set_ylim(66.0, 82.8)
left.set_xticks(range(len(RUNGS)))
left.set_xticklabels(SHORT, fontsize=9.4)
left.set_ylabel("exact match on the 2,348-question pool (%)", fontsize=10)
left.set_title("What each rung is worth, computed from the switch table", fontsize=12.5, color=INK, loc="left", pad=10)
left.grid(axis="y", color=GRID, linewidth=0.7)
left.set_axisbelow(True)
for side in ("top", "right"):
    left.spines[side].set_visible(False)
left.legend(frameon=False, fontsize=9, loc="lower right")

# ---------------------------------------------------------------- right: the counts
rows = [
    ("mask → resolve", 67, 21, "net +46 · p = 9.2e-7", INK),
    ("resolve → retry", 60, 21, "net +39 · p = 1.7e-5", INK),
    ("mask → retry, two steps", 106, 21, "net +85 · p = 7.5e-15", INK),
    ("retry → retry, same arm", 38, 38, "net 0 · churn 1.6%/direction", GAP),
]
positions = list(range(len(rows)))[::-1]  # first row on top

for position, (label, won, lost, note, colour) in zip(positions, rows):
    right.barh(position, won, color=OURS, height=0.46)
    right.barh(position, -lost, color=LOST, height=0.46)
    right.text(won + 2.5, position, f"{won}", va="center", fontsize=10, color=OURS, fontweight="bold")
    right.text(-lost - 2.5, position, f"{lost}", va="center", ha="right", fontsize=10, color=MUTED)

right.axvline(0, color=INK, linewidth=1.1)
right.set_yticks(positions)
right.set_yticklabels(
    [f"{row[0]}\n{row[3]}" for row in rows],
    fontsize=9.2,
    linespacing=1.5,
)
for tick, row in zip(right.get_yticklabels(), rows):
    tick.set_color(row[4])
right.set_xlim(-120, 120)
right.set_xticks([-100, -60, -20, 0, 40, 80, 120])
right.set_xlabel("questions flipped, against the entry each count names", fontsize=10)
right.set_title("A count belongs to the artifact, not to the arm", fontsize=12.5, color=INK, loc="left", pad=10)
right.grid(axis="x", color=GRID, linewidth=0.7)
right.set_axisbelow(True)
for side in ("top", "right"):
    right.spines[side].set_visible(False)
right.tick_params(axis="y", length=0)
right.legend(
    handles=[
        Rectangle((0, 0), 1, 1, color=OURS, label="won"),
        Rectangle((0, 0), 1, 1, color=LOST, label="lost"),
    ],
    frameon=False,
    fontsize=9,
    loc="lower left",
)

fig.suptitle(
    "Round 330 — every mechanism priced, and the noise floor that was assumed for twenty rounds",
    fontsize=15,
    color=INK,
    x=0.012,
    ha="left",
    y=0.985,
)
fig.text(
    0.012,
    0.015,
    "Left: `pnpm bench:graph:ladder` over eval/graph/real-metrics.json. Of the two rungs without a reading, `llm` is unbought and\n"
    "`llm-link-exemplar` is blocked (run 48714114402): an unmasked block cannot cross the schema boundary the released split sets.\n"
    "Right: exact McNemar over the same 2,348 questions, 3 passes, deepseek-chat; the two steps add to the two-rung comparison.",
    fontsize=8.6,
    color=MUTED,
)
fig.tight_layout(rect=(0, 0.04, 1, 0.955))
fig.savefig(OUT, dpi=190)
print(OUT)
