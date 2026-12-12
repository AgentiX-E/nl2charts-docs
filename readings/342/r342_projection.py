"""Round 342: the 70 answers that differed in width, and the three ceilings they imply.

Two panels, one claim each:
  left  — `columns-differ` decomposed by pairing columns on their values: 29 answers are about other
          rows, 41 are the gold's table with one side's columns missing, and those 41 split into 29
          where the answer is wider (fixable by dropping a column the question never asked for) and 12
          where the gold is wider (fixable only by projecting the gold's own rank key).
  right — four readings of one arm: as quoted, what a question-side rule may adopt, what the
          column-order rule would take, and what the answers would read if conventions were forgiven.
          The field's leader sits below all three ceilings, which is the sentence this figure makes
          readable without a paragraph.
"""
import json
import matplotlib

matplotlib.use("Agg")
import matplotlib.patheffects as effects
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle

LEDGER = "/workspace/nl2charts/eval/baseline/spider4sparql-arm.json"
TABLE = "/workspace/nl2charts/eval/baseline/spider4sparql-failures.json"
OUT = "r342_projection.png"

RED, GREEN, GREY, INK, BLUE = "#c0392b", "#1e8449", "#bdc3c7", "#2c3e50", "#2e6da4"

with open(LEDGER, encoding="utf-8") as handle:
    ledger = json.load(handle)
with open(TABLE, encoding="utf-8") as handle:
    table = json.load(handle)
ceiling = ledger["ceiling"]
projection = ceiling["convention"]["projection"]
counts = {row["bucket"]: row["count"] for row in table["buckets"]}
assert ceiling["correct"] == 630
assert counts["columns-differ"] == 29
assert counts["columns-projection:model-more"] == projection["modelMore"] == 29
assert counts["columns-projection:gold-more"] == projection["goldMore"] == 12
assert ceiling["semanticCorrect"] == 712 and ceiling["questionSideCorrect"] == 659
assert ceiling["answerWrong"] + ceiling["convention"]["columnOrder"] + projection["total"] == 1034 - 630 - ceiling["unreachable"]["total"]

figure, (left, right) = plt.subplots(1, 2, figsize=(13.6, 5.6), gridspec_kw={"width_ratios": [1.45, 1]})

# ---- left: the 70, decomposed ------------------------------------------------------------------
ax = left
ax.set_xlim(0, 70)
ax.set_ylim(0, 3.6)
ax.axis("off")
pieces = [
    (0, 29, RED, "29", "about other rows\n(the content is wrong)"),
    (29, 29, GREEN, "29", "the gold's table plus a column\nthe question never asked for\n(drop it)"),
    (58, 12, BLUE, "12", "the gold's table minus a column\nit projects for its own ORDER BY\n(add it back)"),
]
for start, width, colour, label, note in pieces:
    ax.add_patch(Rectangle((start, 1.62), width, 0.80, facecolor=colour, alpha=0.32, edgecolor="white", linewidth=2.0))
    ax.text(start + width / 2, 2.02, label, ha="center", va="center", fontsize=13.5, color=colour, fontweight="bold")
    ax.text(start + width / 2, 1.40, note, ha="center", va="top", fontsize=8.3, color=INK, alpha=0.85, linespacing=1.45)
ax.annotate("", xy=(29, 2.86), xytext=(0, 2.86), arrowprops={"arrowstyle": "|-|", "color": RED, "lw": 1.0})
ax.text(14.5, 2.94, "no rule reaches these", ha="center", va="bottom", fontsize=9.0, color=RED)
ax.annotate("", xy=(70, 2.86), xytext=(29, 2.86), arrowprops={"arrowstyle": "|-|", "color": GREEN, "lw": 1.0})
ax.text(49.5, 2.94, "the same rows, a different width", ha="center", va="bottom", fontsize=9.0, color=GREEN)
ax.set_title("the 70 answers that differed in width, by what would have to change", fontsize=10.8, color=INK, loc="left", pad=36)
ax.text(0, 0.52, "41 of the 70 hold the gold's rows: 29 + 12 is a disagreement about which columns a table has,\nnot about which rows it contains — and the two sides need opposite fixes.",
        ha="left", va="top", fontsize=8.6, color=INK, alpha=0.8, linespacing=1.5)

# ---- right: four readings and the leader -------------------------------------------------------
ax = right
bars = [
    ("as quoted  ·  all 1,034", ledger["accuracyPercent"], "#7f8c8d", False),
    ("the question-side ceiling is 29 (unreachable)", ceiling["questionSidePercent"], GREEN, True),
    ("the column-order rule takes 41", ceiling["reachablePercent"], BLUE, True),
    ("if conventions were forgiven", ceiling["semanticPercent"], RED, True),
]
for index, (label, value, colour, dashed) in enumerate(bars):
    y = 2.62 - index * 0.78
    ax.add_patch(Rectangle((0, y), value, 0.46, facecolor=colour, alpha=0.26 if dashed else 0.50,
                           edgecolor=colour, linewidth=0.9))
    ax.text(0.8, y + 0.23, label, va="center", ha="left", fontsize=8.6, color=INK if dashed else "white",
            fontweight="bold")
    ax.text(value + 0.7, y + 0.23, f"{value:.2f}%", va="center", ha="left", fontsize=10.8, color=colour,
            fontweight="bold", path_effects=[effects.withStroke(linewidth=3.2, foreground="white")])
ax.vlines(64.18, -0.05, 3.42, color=RED, lw=1.3, ls=(0, (4, 3)), zorder=0.6)
ax.text(63.5, 3.54, "SCHEMAFORGE 64.18", ha="right", va="bottom", fontsize=9.2, color=RED, fontweight="bold")
ax.set_xlim(0, 80)
ax.set_ylim(-0.15, 3.95)
ax.axis("off")
ax.set_title("one arm, four readings", fontsize=10.8, color=INK, loc="left", pad=36)

figure.text(0.012, 0.036,
            "Round 342 · the same 1,034 questions and the same 630 answers; nothing was re-scored and no model was called for this figure. "
            "`sameResult` still compares arity and position, so the 41 projection cases\n"
            "stay wrong on the board. Green is an upper bound and not a plan: round 343 counted the habit behind it at 258 correct answers against "
            "29 wrong, so the rule it\nassumed was cancelled. Blue is the opposite convention — follow the gold generator's projection order. Red is not an "
            "achievable score: it is what the board would read if both conventions were set aside. Sources:\n"
            "eval/baseline/spider4sparql-arm.json and eval/baseline/spider4sparql-failures.json.",
            fontsize=7.5, color=INK, alpha=0.75, linespacing=1.55)

figure.subplots_adjust(left=0.035, right=0.985, top=0.835, bottom=0.215, wspace=0.20)
figure.savefig(OUT, dpi=210)
print("wrote", OUT)
