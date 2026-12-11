"""What the third column could and could not decide, and who wrote the statements it counted.

Left panel: the gate's decision, drawn in the unit it is now stated in. A decline of `d` points on
n = 2,348 questions is `d / sqrt(p(1-p)/n * 2)` standard errors apart, so the same 0.30pp that looked
like a regression in percentage points is 1.24σ — inside the noise. The 95% line is the bar the win
already had to clear; a gate whose two sides answer at different confidences is not strict.

Right panel: the eighteen statements the store rejected on the arm that added the empty-result turn,
grouped by who has to fix them. Four are SQL's doubled quote, which this repository now repairs
(`repairCypherQuoting`); four are a quote that was never escaped at all, which no scanner can read as
one value and which stays a recorded gap; nine are the model's own syntax or semantics; one is the
store not answering.
"""
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle

OUT = Path(__file__).resolve().parent / "r329_fields.png"

INK = "#1b1b1b"
MUTED = "#6b6b6b"
GRID = "#dcdcdc"
OURS = "#1f4e79"
FIXED = "#2e7d5b"
GAP = "#c98a00"
MODEL = "#9a9a9a"

N = 2348
INCUMBENT = 0.9945


def sigmas(decline: float) -> float:
    p = INCUMBENT - decline / 2
    return decline / ((p * (1 - p) * 2 / N) ** 0.5)


fig, (left, right) = plt.subplots(1, 2, figsize=(15.2, 6.4), gridspec_kw={"width_ratios": [1.05, 1]})

declines = [i / 40000 for i in range(1, 801)]
curve = [sigmas(d) for d in declines]
left.plot([d * 100 for d in declines], curve, color=OURS, linewidth=2.2, label="standard errors apart")
left.axhline(1.96, color=INK, linewidth=1.4, linestyle="--")
left.text(2.02, 1.96 + 0.12, "95% — the bar the win must clear", ha="right", va="bottom", color=INK, fontsize=9.5)
left.fill_between([d * 100 for d in declines], [min(s, 1.96) for s in curve], 1.96, color=OURS, alpha=0.07)

points = [
    (0.30, "0.30pp — 1.24σ\nadopted", 0.05, 0.28),
    (0.51, "0.51pp — 2.0σ\nrefused", 0.62, 0.62),
    (1.50, "1.50pp — 4.5σ\nrefused", 1.12, 4.80),
]
for decline, label, text_x, text_y in points:
    sigma = sigmas(decline / 100)
    colour = FIXED if sigma < 1.96 else GAP
    left.plot([decline], [sigma], marker="o", markersize=9, color=colour, zorder=5)
    left.annotate(
        label,
        xy=(decline, sigma),
        xytext=(text_x, text_y),
        textcoords="data",
        fontsize=9.2,
        color=INK,
        ha="left",
        arrowprops={"arrowstyle": "-", "color": MUTED, "linewidth": 0.9},
    )

left.set_xlim(0, 2.0)
left.set_ylim(0, 6.2)
left.set_xlabel("decline in the executable column (percentage points, 2,348 questions)", fontsize=10)
left.set_ylabel("standard errors apart", fontsize=10)
left.set_title(
    "The gate answers at the resolution of its denominator",
    fontsize=12.5,
    color=INK,
    loc="left",
    pad=10,
)
left.grid(axis="y", color=GRID, linewidth=0.7)
left.set_axisbelow(True)
for side in ("top", "right"):
    left.spines[side].set_visible(False)
left.legend(frameon=False, fontsize=9, loc="upper left")

groups = [
    ("SQL's doubled quote\n(ours — now repaired)", 4, FIXED),
    ("a quote never escaped\n(ours — recorded gap)", 4, GAP),
    ("the model's syntax or scope", 5, MODEL),
    ("the model's semantics\n(DISTINCT, UNION)", 4, MODEL),
    ("the store did not answer", 1, "#d64545"),
]
names = [name for name, _, _ in groups][::-1]
counts = [count for _, count, _ in groups][::-1]
colours = [colour for _, _, colour in groups][::-1]
bars = right.barh(names, counts, color=colours, height=0.58)
for bar, count in zip(bars, counts):
    right.text(
        bar.get_width() + 0.09,
        bar.get_y() + bar.get_height() / 2,
        str(count),
        va="center",
        fontsize=11,
        color=INK,
        fontweight="bold",
    )
right.set_xlim(0, 6.4)
right.set_xlabel("statements the store rejected (18 of 2,348)", fontsize=10)
right.set_title(
    "Who wrote the statements the third column counted",
    fontsize=12.5,
    color=INK,
    loc="left",
    pad=10,
)
right.grid(axis="x", color=GRID, linewidth=0.7)
right.set_axisbelow(True)
for side in ("top", "right"):
    right.spines[side].set_visible(False)
right.tick_params(axis="y", labelsize=9.5, length=0)
right.legend(
    handles=[
        Rectangle((0, 0), 1, 1, color=FIXED, label="ours, and fixed this round"),
        Rectangle((0, 0), 1, 1, color=GAP, label="ours, and still a gap"),
        Rectangle((0, 0), 1, 1, color=MODEL, label="the model's"),
    ],
    frameon=False,
    fontsize=9,
    loc="lower right",
)

fig.suptitle(
    "Round 329 — a refusal that was about a column the change could not touch",
    fontsize=15,
    color=INK,
    x=0.012,
    ha="left",
    y=0.985,
)
fig.text(
    0.012,
    0.015,
    "Left: `GUARD_SIGMAS = 1.96` in `eval/graph/promote.ts`; 0.30pp on 2,348 questions is 1.24σ. "
    "Right: the 19 non-executing statements of run 48663745433, 18 of which carry an error record.",
    fontsize=8.6,
    color=MUTED,
)
fig.tight_layout(rect=(0, 0.035, 1, 0.955))
fig.savefig(OUT, dpi=190)
print(OUT)
