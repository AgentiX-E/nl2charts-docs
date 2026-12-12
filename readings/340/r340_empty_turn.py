"""Round 340: the empty turn's own pairing, and the ten points it gave back.

Two panels, one claim each:
  left  — the four cells of the same-dispatch pairing (608 / 10 / 22 / 326), which is the only
          shape in which "+12" can be checked without re-running anything;
  right — the identity that explains the ten: `correctOverEmpty` 67 -> 57 is exactly `beforeOnly`,
          i.e. every answer the turn took back is a question whose gold returns no rows.

Colours follow the market convention used in this repository's other readings: red is what the
change won, green is what it lost.
"""
import json
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle

LEDGER = "/workspace/nl2charts/eval/baseline/spider4sparql-arm.json"
OUT = "r340_empty_turn.png"

RED, GREEN, GREY, INK = "#c0392b", "#1e8449", "#bdc3c7", "#2c3e50"

with open(LEDGER, encoding="utf-8") as handle:
    ledger = json.load(handle)
paired = ledger["paired"]
cells = (paired["bothRight"], paired["beforeOnly"], paired["afterOnly"], paired["bothWrong"])
assert cells == (608, 10, 22, 326), cells
assert paired["leftCorrect"] + paired["afterOnly"] - paired["beforeOnly"] == ledger["correct"]
assert paired["firstPass"]["correctOverEmpty"] - ledger["correctOverEmpty"] == paired["beforeOnly"]

fig, (left, right) = plt.subplots(1, 2, figsize=(11.2, 4.9), gridspec_kw={"width_ratios": [1, 0.95]})

# ---- left: the four cells -------------------------------------------------------------------
ax = left
ax.set_xlim(0, 2)
ax.set_ylim(0, 2)
ax.set_aspect("equal")
ax.axis("off")
shades = {(0, 0): GREY, (0, 1): GREEN, (1, 0): RED, (1, 1): GREY}
for row in (0, 1):
    for col in (0, 1):
        x, y = col, 1 - row
        ax.add_patch(Rectangle((x, y), 1, 1, facecolor=shades[(row, col)], alpha=0.22, edgecolor="white", linewidth=2))
labels = {(0, 0): "608", (0, 1): "10", (1, 0): "22", (1, 1): "326"}
notes = {(0, 0): "both right", (0, 1): "lost", (1, 0): "won", (1, 1): "both wrong"}
for (row, col), text in labels.items():
    x, y = col + 0.5, 1 - row + 0.5
    colour = GREEN if (row, col) == (0, 1) else RED if (row, col) == (1, 0) else INK
    ax.text(x, y + 0.06, text, ha="center", va="center", fontsize=25, color=colour, fontweight="bold")
    ax.text(x, y - 0.18, notes[(row, col)], ha="center", va="center", fontsize=9.5, color=INK, alpha=0.8)
ax.text(1.0, 2.10, "after the empty turn   ·   630 right / 404 wrong", ha="center", va="bottom", fontsize=9.8, color=INK)
ax.text(-0.07, 1.60, "first pass\nright", ha="right", va="center", fontsize=10.5, color=INK, linespacing=1.3)
ax.text(-0.07, 1.24, "618", ha="right", va="center", fontsize=9.2, color=INK, alpha=0.6)
ax.text(-0.07, 0.60, "first pass\nwrong", ha="right", va="center", fontsize=10.5, color=INK, linespacing=1.3)
ax.text(-0.07, 0.24, "348", ha="right", va="center", fontsize=9.2, color=INK, alpha=0.6)
ax.set_title("same dispatch, one turn apart  ·  966 judged", fontsize=11.5, color=INK, pad=28)

# ---- right: where the ten came from ---------------------------------------------------------
ax = right
ax.set_xlim(0, 10)
ax.set_ylim(0, 10)
ax.axis("off")
ax.text(0.0, 9.72, "where the ten came from", fontsize=12.5, color=INK, fontweight="bold", va="top")
ax.text(0.0, 9.02, "correctOverEmpty  67 → 57  =  beforeOnly", fontsize=11.0, color=GREEN, va="top")
ax.text(0.0, 8.16, "every answer the turn took back is a question whose gold\nreturns no rows, so an empty answer was scored correct there",
        fontsize=9.3, color=INK, va="top", linespacing=1.5)
rows = [("questions with a blank gold", 118, GREY, 118), ("points that were 'correct' on one", 67, "#e59866", 118),
        ("… and on the other", 57, RED, 118), ("answers taken back", 10, GREEN, 118)]
for index, (label, value, colour, span) in enumerate(rows):
    y = 6.55 - index * 1.32
    ax.add_patch(Rectangle((0, y - 0.26), 10.0, 0.52, facecolor="#f4f6f7", edgecolor="none"))
    ax.add_patch(Rectangle((0, y - 0.26), 10.0 * value / span, 0.52, facecolor=colour, alpha=0.55, edgecolor="none"))
    ax.text(0.22, y, label, fontsize=9.6, color=INK, va="center")
    ax.text(9.8, y, f"{value}", fontsize=11.5, color=INK, va="center", ha="right", fontweight="bold")
ax.text(0.0, 1.02, "22 won  ·  10 lost  ·  net +12", fontsize=10.6, color=INK)
ax.text(0.0, 0.38, "exact McNemar p = 0.050 — measured, below the line", fontsize=10.0, color=GREEN)

fig.text(0.012, 0.035,
         "Round 340 · dispatch 48946348339 · the arm takes the turn the product takes "
         "(`options.emptyRetry ?? 'diagnosed'`).\n"
         "A replacement is kept only if it runs and returns a row, so the turn cannot overwrite an answer that "
         "has rows — but a blank gold scores an empty answer\nas correct, and that is what the ten are. "
         "Net +12 at p = 0.050 is recorded as measured and unproven.",
         fontsize=7.9, color=INK, alpha=0.75, linespacing=1.6)

fig.subplots_adjust(left=0.075, right=0.985, top=0.84, bottom=0.175, wspace=0.16)
fig.savefig(OUT, dpi=210)
print("wrote", OUT)
