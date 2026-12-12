"""Round 341: what the 1,034 questions are made of, and what the arm could reach.

Two panels, one claim each:
  left  — the board decomposed: 630 right, 41 right-in-another-column-order, 295 wrong on content,
          68 unread. The middle two are the point: a wrong answer is not one kind of thing.
  right — three readings of one arm (60.93 all, 62.55 judgeable, 64.89 at the ceiling) with the
          field's leader drawn across them. The leader is inside the ceiling, which is the sentence
          this figure exists to make readable without a paragraph.
"""
import json
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle

LEDGER = "/workspace/nl2charts/eval/baseline/spider4sparql-arm.json"
OUT = "r341_ceiling.png"

RED, GREEN, GREY, INK, BLUE = "#c0392b", "#1e8449", "#bdc3c7", "#2c3e50", "#2e6da4"

with open(LEDGER, encoding="utf-8") as handle:
    ledger = json.load(handle)
ceiling = ledger["ceiling"]
denom = ledger["denominators"]
assert ceiling["correct"] == 630
assert ceiling["convention"]["columnOrder"] == 41
assert ceiling["answerWrong"] == 295
assert ceiling["unreachable"]["total"] == 68
assert ceiling["correct"] + ceiling["convention"]["columnOrder"] + ceiling["answerWrong"] + ceiling["unreachable"]["total"] == 1034
assert denom["judgeable"]["correct"] == 573 and denom["judgeable"]["scored"] == 916

figure, (left, right) = plt.subplots(1, 2, figsize=(13.4, 5.4), gridspec_kw={"width_ratios": [1.55, 1]})

# ---- left: the board, decomposed ---------------------------------------------------------------
ax = left
ax.set_xlim(0, 1034)
ax.set_ylim(0, 3.4)
ax.axis("off")
pieces = [
    (0, 630, GREEN, "630", "right"),
    (630, 41, BLUE, "41", "right,\nanother\ncolumn order"),
    (671, 295, RED, "295", "wrong on\ncontent"),
    (966, 68, GREY, "68", "unread\nthe archive"),
]
for start, width, colour, label, note in pieces:
    ax.add_patch(Rectangle((start, 1.55), width, 0.78, facecolor=colour, alpha=0.30 if colour == GREY else 0.35,
                           edgecolor="white", linewidth=1.6))
    ax.text(start + width / 2, 1.94, label, ha="center", va="center", fontsize=13 if width > 60 else 10.5,
            color=colour if colour != GREY else INK, fontweight="bold")
    ax.text(start + width / 2, 1.32, note, ha="center", va="top", fontsize=8.4, color=INK, alpha=0.85)
ax.annotate("", xy=(671, 2.62), xytext=(0, 2.62), arrowprops={"arrowstyle": "|-|", "color": INK, "lw": 1.1})
ax.text(335, 2.72, "this build could reach  671 of 1,034 = 64.89%", ha="center", va="bottom", fontsize=10.2, color=INK)
ax.annotate("", xy=(671, 0.72), xytext=(630, 0.72), arrowprops={"arrowstyle": "-", "color": BLUE, "lw": 1.4})
ax.text(634, 0.58, "a convention of\n the comparison", ha="left", va="top", fontsize=8.4, color=BLUE)
ax.set_title("the 1,034 questions, by what stands between the arm and a point", fontsize=10.8, color=INK, loc="left", pad=34)

# ---- right: three readings and the leader ------------------------------------------------------
ax = right
bars = [
    ("as quoted\n  (all 1,034)", ledger["accuracyPercent"], "#7f8c8d"),
    ("judgeable\n  (916)", denom["judgeable"]["accuracyPercent"], "#566573"),
    ("at the ceiling\n  (671 / 1,034)", ceiling["reachablePercent"], GREEN),
]
for index, (label, value, colour) in enumerate(bars):
    y = 2.05 - index * 0.86
    ax.add_patch(Rectangle((0, y), value, 0.50, facecolor=colour, alpha=0.55, edgecolor="none"))
    ax.text(0.7, y + 0.25, label.replace("\n  ", "  ·  "), va="center", ha="left", fontsize=8.8, color="white",
            fontweight="bold")
    ax.text(value + 0.7, y + 0.25, f"{value:.2f}%", va="center", ha="left", fontsize=11, color=INK, fontweight="bold")
ax.vlines(64.18, -0.05, 2.72, color=RED, lw=1.3, ls=(0, (4, 3)))
ax.text(63.6, 2.84, "SCHEMAFORGE 64.18\ntest split, paper", ha="right", va="bottom", fontsize=9.0, color=RED,
        fontweight="bold", linespacing=1.45)
ax.set_xlim(0, 78)
ax.set_ylim(-0.15, 3.30)
ax.axis("off")
ax.set_title("one arm, three readings", fontsize=10.8, color=INK, loc="left", pad=34)

figure.text(0.012, 0.038,
            "Round 341 · the same 1,034 questions and the same answers; nothing was re-scored and no model was called for this figure. "
            "`columns-reordered` is a diagnosis, not a forgiveness:\n"
            "`sameResult` stays positional because the published rows this board is ranked against are positional. The judgeable bar takes out the 118 golds "
            "that return no rows; those are\nanswered at 48.31%, below the row's own rate, so they drag the headline down by 1.62 points rather than inflating it. "
            "The 64.89 bar is what the arm could reach with\nno better model: 630 right, plus the 41 that are the same rows in another column order, "
            "over all 1,034. Sources: eval/baseline/spider4sparql-arm.json.",
            fontsize=7.6, color=INK, alpha=0.75, linespacing=1.55)

figure.subplots_adjust(left=0.035, right=0.985, top=0.845, bottom=0.215, wspace=0.22)
figure.savefig(OUT, dpi=210)
print("wrote", OUT)
