"""Round 343: what the 41 extra columns are for, and the base rate that cancelled the dispatch.

Two panels, one claim each:
  left  — the 41 columns the answers carry beyond the gold, and the 12 the gold carries beyond the
          answers, split by the role the column plays in the query that showed it: an expression it
          computed, a variable it sorts by, or a column that appears in the projection and nowhere
          else. Only the plain ones are the shape a prompt sentence can forbid.
  right — the ledger of one habit: the same behaviour that produced 29 wrong answers produced 258 of
          the 630 the board counts correct. A rule aimed at the 29 is a bet against the 258, which is
          why the dispatch priced at ¥2–3 in the previous round was not spent.
"""
import json
import matplotlib

matplotlib.use("Agg")
import matplotlib.patheffects as effects
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle

LEDGER = "/workspace/nl2charts/eval/baseline/spider4sparql-arm.json"
TABLE = "/workspace/nl2charts/eval/baseline/spider4sparql-failures.json"
OUT = "r343_projection_shapes.png"

RED, GREEN, GREY, INK, BLUE, AMBER = "#c0392b", "#1e8449", "#bdc3c7", "#2c3e50", "#2e6da4", "#b9770e"

with open(LEDGER, encoding="utf-8") as handle:
    ledger = json.load(handle)
with open(TABLE, encoding="utf-8") as handle:
    table = json.load(handle)
projection = ledger["ceiling"]["convention"]["projection"]
mine = projection["shapes"]["modelMore"]
theirs = projection["shapes"]["goldMore"]
habit = projection["habit"]
counts = {row["bucket"]: row["count"] for row in table["buckets"]}

# The figure quotes the ledger, so it refuses to draw if the ledger moved underneath it.
assert mine["answers"] == counts["columns-projection:model-more"] == projection["modelMore"] == 29
assert theirs["answers"] == counts["columns-projection:gold-more"] == projection["goldMore"] == 12
assert mine["derived"] + mine["key"] + mine["bare"] == mine["extraColumns"] == 41
assert theirs["derived"] + theirs["key"] + theirs["bare"] == theirs["extraColumns"] == 12
assert habit["wrongCarryingAlias"] == 29 and habit["correctCarryingAlias"] == 258
assert ledger["ceiling"]["correct"] == 630
assert projection["rule"]["inArm"] is True and projection["rule"]["stillInBucket"] == 29
assert projection["questionSide"]["reachable"] is False
assert table["projection"]["modelMore"] == mine and table["projection"]["goldMore"] == theirs

figure, (left, right) = plt.subplots(1, 2, figsize=(13.8, 5.4), gridspec_kw={"width_ratios": [1.28, 1]})

# ---- left: 41 columns, by what the query did with them ------------------------------------------
ax = left
rows = [
    (1.62, "the answer is wider\n29 answers\n41 columns",
     [(mine["derived"], "computed\n14", GREEN), (mine["key"], "sorted by\n11", AMBER), (mine["bare"], "plain\n16", RED)],
     41),
    (0.30, "the gold is wider\n12 answers\n12 columns",
     [(theirs["derived"], "computed\n11", GREEN), (theirs["bare"], "plain\n1", GREY)], 12),
]
for y, label, pieces, _total in rows:
    at = 0
    for width, name, colour in pieces:
        ax.add_patch(Rectangle((at, y), width, 0.60, facecolor=colour, alpha=0.34, edgecolor="white", linewidth=2.0))
        # A segment narrower than four columns cannot hold its own label: the text goes outside it.
        if width >= 4:
            ax.text(at + width / 2, y + 0.30, name, ha="center", va="center", fontsize=9.4,
                    color=colour, fontweight="bold", linespacing=1.3)
        else:
            ax.text(at + width + 0.7, y + 0.30, name.replace("\n", " "), ha="left", va="center",
                    fontsize=9.0, color=colour, fontweight="bold")
        at += width
    ax.text(-0.8, y + 0.30, label, ha="right", va="center", fontsize=8.8, color=INK, linespacing=1.45)
ax.annotate("", xy=(16, 2.44), xytext=(0, 2.44), arrowprops={"arrowstyle": "|-|", "color": GREEN, "lw": 1.0})
ax.text(8, 2.50, "computed to filter or rank", ha="center", va="bottom", fontsize=8.4, color=GREEN)
ax.annotate("", xy=(41, 2.44), xytext=(16, 2.44), arrowprops={"arrowstyle": "|-|", "color": RED, "lw": 1.0})
ax.text(28.5, 2.50, "it needed nothing but display", ha="center", va="bottom", fontsize=8.6, color=RED)
ax.set_xlim(0, 44)
ax.set_ylim(-0.15, 3.05)
ax.axis("off")
ax.set_title("what the extra column is for, in the query that showed it", fontsize=10.8, color=INK,
             loc="left", pad=30)
ax.text(0, 0.06,
        "The shipped sentence forbids an identifier the question did not name. 25 of the 41 columns are not\n"
        "identifiers: they are a count or a key the query had to compute. The other direction is the same\n"
        "shape — 11 of the gold's 12 are its own `aggregation_*` alias.",
        ha="left", va="top", fontsize=8.4, color=INK, alpha=0.82, linespacing=1.5)

# ---- right: the habit's ledger ------------------------------------------------------------------
ax = right
ax.add_patch(Rectangle((0, 1.55), habit["correctCarryingAlias"], 0.62, facecolor=BLUE, alpha=0.30,
                       edgecolor=BLUE, linewidth=1.0))
ax.text(habit["correctCarryingAlias"] / 2, 1.86, "correct answers that also compute a column",
        ha="center", va="center", fontsize=9.0, color=INK, fontweight="bold")
ax.text(habit["correctCarryingAlias"] + 8, 1.86, f'{habit["correctCarryingAlias"]}', ha="left", va="center",
        fontsize=15.0, color=BLUE, fontweight="bold",
        path_effects=[effects.withStroke(linewidth=3.4, foreground="white")])

ax.add_patch(Rectangle((0, 0.45), habit["wrongCarryingAlias"], 0.62, facecolor=RED, alpha=0.34,
                       edgecolor=RED, linewidth=1.0))
ax.text(habit["wrongCarryingAlias"] + 8, 0.76, f'{habit["wrongCarryingAlias"]}', ha="left", va="center",
        fontsize=15.0, color=RED, fontweight="bold",
        path_effects=[effects.withStroke(linewidth=3.4, foreground="white")])
ax.text(habit["wrongCarryingAlias"] + 34, 0.76, "lose to a column the question never asked for",
        ha="left", va="center", fontsize=9.0, color=RED, fontweight="bold")
ax.text(0, 1.30, "8.9 : 1 — right nearly nine times for every time it is wrong", ha="left", va="bottom",
        fontsize=9.2, color=INK)
ax.set_xlim(0, 330)
ax.set_ylim(0.15, 2.55)
ax.axis("off")
ax.set_title("the same habit, counted on both sides of the line", fontsize=10.8, color=INK, loc="left", pad=30)
ax.text(0, 0.02,
        "A rule that suppresses the count would take at most 29 and put up to 258 at risk.\n"
        "That is why round 343 spent ¥0 rather than the ¥2–3 the previous plan had priced.",
        ha="left", va="top", fontsize=8.4, color=INK, alpha=0.82, linespacing=1.5)

figure.text(0.012, 0.035,
            "Round 343 · the same 1,034 questions, the same 630 answers, no model called and no pocket opened. Left: the roles are read off the query text "
            "(`alias.ts`-shaped scan: an `AS` in the projection, a variable after the closing brace,\nor neither). Right: 258 of the 630 correct answers project a computed column, "
            "measured by the same scan, so the two bars are one behaviour counted twice. The sentence that would forbid an identifier ships since d4a2c41, and run 48946348339 was built after it. "
            "Sources: eval/baseline/spider4sparql-arm.json, eval/baseline/spider4sparql-failures.json.",
            fontsize=7.4, color=INK, alpha=0.75, linespacing=1.55)

figure.subplots_adjust(left=0.115, right=0.985, top=0.845, bottom=0.225, wspace=0.16)
figure.savefig(OUT, dpi=210)
print("wrote", OUT)
