"""Round 284 (leaderboard data frozen from r274; this round shipped graph query and fixed a Kuzu teardown crash): one figure, both domains, accuracy and cost on the same axes.

Text2SQL uses BIRD dev execution accuracy (the split published leaderboards report);
Text2Viz uses nvBench 2.0 dev F1@3. Every competitor publishes an accuracy; almost
none publishes a bill, so a competitor's cost is drawn on a hatched band labelled
"not published" rather than given an invented number. Ours is the only system with
both coordinates measured.

Top row: accuracy bars. Bottom row: accuracy (x) against cost (y), where the band
is the refusal to invent a competitor coordinate and the green point is the one
measured bill this repository publishes.

Colour encodes product type, not rank:
  blue   = closed / prompted system (no training, code not released)
  gold   = system that trains its own generator or selector
  steel  = open, self-hostable, untrained
  green  = this repository (open, self-hostable, no training)
"""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Patch
from matplotlib.lines import Line2D

COLOUR = {
    "closed": "#3b6ea5",
    "trained": "#b8860b",
    "open": "#6c8ebf",
    "ours": "#1e8449",
}

# name, accuracy, type, published cost (¥/question) or None
SQL = [
    ("AskData (2025)", 78.49, "closed", None),
    ("CHASE-SQL (2024)", 76.02, "trained", None),
    ("XiYan-SQL (2025)", 75.63, "trained", None),
    ("OpenSearch-SQL (2025)", 69.30, "open", None),
    ("RSL-SQL (2024)", 65.51, "open", None),
    ("nl2charts (shipped)", 65.93, "ours", 0.013),
]
VIZ = [
    ("Step-Text2Vis (trained)", 81.50, "trained", None),
    ("GPT-4o Step (prompted)", 60.78, "closed", None),
    ("GPT-4o baseline (prompted)", 58.96, "closed", None),
    ("nl2charts reasoner tier", 32.23, "ours", 0.005694),
    ("nl2charts chat tier", 26.28, "ours", 0.000743),
]

fig, axes = plt.subplots(2, 2, figsize=(16.0, 9.2), dpi=170,
                         gridspec_kw={"height_ratios": [1.25, 0.85]})

def bars(ax, rows, title, xlabel, xlim):
    ax.set_title(title, fontsize=11.6, loc="left", pad=10)
    y = list(range(len(rows)))
    for i, (name, acc, kind, cost) in enumerate(rows):
        ax.barh(i, acc, color=COLOUR[kind], height=0.58, zorder=2)
        lc = "white" if kind in ("closed", "trained", "ours") else "#222222"
        ax.text(acc - 0.8, i, f"{acc:.2f}", va="center", ha="right",
                fontsize=8.8, color=lc, zorder=4)
    ax.set_yticks(y)
    ax.set_yticklabels([r[0] for r in rows], fontsize=9.0)
    ax.invert_yaxis()
    ax.set_ylim(len(rows) - 0.3, -0.7)
    ax.set_xlim(*xlim)
    ax.set_xlabel(xlabel, fontsize=9.2)
    ax.grid(axis="x", color="#f2f2f2", linewidth=0.7)
    ax.set_axisbelow(True)
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)

def scatter(ax, rows, title, xlabel, xlim):
    ax.set_title(title, fontsize=10.2, loc="left", pad=8)
    # Hatched band: a competitor has an accuracy coordinate but no published bill.
    ax.axhspan(0.32, 0.68, color="#f4f4f4", hatch="////", edgecolor="#dddddd",
               linewidth=0.0, zorder=0)
    ax.text(xlim[0] + (xlim[1] - xlim[0]) * 0.02, 0.5,
            "competitors: cost not published", fontsize=7.8, color="#888888", va="center")
    ours_seen = 0
    for name, acc, kind, cost in rows:
        if cost is None:
            ax.scatter(acc, 0.5, s=48, facecolor="white", edgecolor="#999999",
                       linewidth=1.0, zorder=3)
        else:
            ax.scatter(acc, cost, s=110, color=COLOUR["ours"], edgecolor="white",
                       linewidth=1.0, zorder=4, marker="o")
            # Always above the point, stacked: a label below the floor lands on the axis
            # title, and the two tiers of ours sit close on accuracy and far apart on cost.
            ax.annotate(f"{name}\n¥{cost:.4f}/question", (acc, cost),
                        xytext=(10, 14 + 24 * ours_seen), textcoords="offset points",
                        fontsize=7.5, color="#14603a", ha="left", va="bottom")
            ours_seen += 1
    ax.set_xlim(*xlim)
    ax.set_ylim(-0.02, 1.0)
    ax.set_yticks([])
    ax.set_xlabel(xlabel, fontsize=9.2)
    ax.grid(axis="x", color="#f2f2f2", linewidth=0.7)
    ax.set_axisbelow(True)
    for side in ("top", "right", "left"):
        ax.spines[side].set_visible(False)

bars(axes[0][0], SQL,
     "Text2SQL · BIRD dev EX (%) — 12.56pp to AskData (top training-free rival)",
     "BIRD dev execution accuracy (%)", (0, 86))
bars(axes[0][1], VIZ,
     "Text2Viz · nvBench 2.0 dev F1@3 (%) — 28.55pp to a prompted GPT-4o",
     "nvBench 2.0 dev F1@3 (%)", (0, 90))
scatter(axes[1][0], SQL,
        "Accuracy vs measured bill",
        "BIRD dev execution accuracy (%)", (0, 86))
scatter(axes[1][1], VIZ,
        "Accuracy vs measured bill",
        "nvBench 2.0 dev F1@3 (%)", (0, 90))

legend = [
    Patch(facecolor=COLOUR["closed"], label="closed / prompted (no training)"),
    Patch(facecolor=COLOUR["trained"], label="trained model"),
    Patch(facecolor=COLOUR["open"], label="open, self-hostable (no training)"),
    Patch(facecolor=COLOUR["ours"], label="nl2charts (this repository)"),
    Line2D([0], [0], marker="o", color="w", markerfacecolor="w",
           markeredgecolor="#999999", label="cost not published — no coordinate invented"),
]
fig.legend(handles=legend, loc="lower center", ncol=5, frameon=False, fontsize=8.8,
           bbox_to_anchor=(0.5, -0.005))
fig.text(0.005, 0.995,
         "Same corpus, not the same judge: each number is a system reporting its own run. "
         "nl2charts is the only row with a measured bill; competitor bars carry no cost coordinate.",
         fontsize=8.0, color="#555555", va="top")
fig.tight_layout(rect=(0.005, 0.055, 1, 0.975))
fig.savefig("/workspace/charts/r284_mixed_leaderboard.png", bbox_inches="tight", facecolor="white")
print("written /workspace/charts/r284_mixed_leaderboard.png")
