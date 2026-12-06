"""Round 284: one figure, four domains — Text2SQL, Text2Viz, Text2Cypher, Text2Sparql.

Accuracy and cost on the same axes for every domain. Top row: accuracy bars.
Bottom row: accuracy (x) against cost (y). Product type is encoded by colour:
  blue   = closed / prompted system (no training, code not released)
  gold   = system that trains its own generator or selector
  steel  = open, self-hostable, untrained
  green  = this repository (open, self-hostable, no training)

Text2SQL and Text2Viz numbers are Measured in this repository's harness and frozen
from r282. Text2Cypher and Text2Sparql: as of round 284 this repository HAS graph-query code
(Oxigraph + Kuzu engines, schema-driven generation, ask(), 8 goldens, 170 tests,
all graph modules at 100% of four coverage dimensions) but NO benchmark score: the
W3C SPARQL 1.1 suite and the openCypher TCK have not been run, so the engines are a
controlled subset with named refusals. The figure therefore still draws no green bar
and no green coordinate in those two panels — a capability is not a score. Competitor
numbers are Verified from first-party papers, reference baselines only.
No competitor publishes a bill in any domain, so their cost is a hatched band
labelled "not published", not an invented coordinate.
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

# name, accuracy, type, published cost (CNY/question) or None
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
# CypherBench EX_CB (%) — Verified baseline; no nl2charts row (capability not built).
CYPHER = [
    ("CypherGuard (inference-only)", 88.50, "open", None),
    ("CypherSmith (fine-tuned)", 74.80, "trained", None),
    ("Cypher-RI (RL fine-tuned)", 69.59, "trained", None),
    ("gpt-5.4-mini zero-shot", 63.42, "closed", None),
    ("claude-3.5-sonnet zero-shot", 61.58, "closed", None),
    ("gpt-4o zero-shot", 60.18, "closed", None),
]
# Text2SPARQL F1 (%) — Verified baseline; no nl2charts row (capability not built).
SPARQL = [
    ("DFSL-MQ_FS · LC-QuAD 2.0", 89.10, "closed", None),
    ("DFSL-MQ_FS · QALD-9 Plus", 84.45, "closed", None),
    ("DFSL-MQ_FS · QALD-9 DB", 77.89, "closed", None),
    ("DFSL-MQ_FS · QALD-10", 62.20, "closed", None),
    ("AlasQA · QALD-9-Plus", 39.00, "open", None),
    ("AdaptiveMinds · LC-QuAD", 59.00, "closed", None),
]

fig, axes = plt.subplots(2, 4, figsize=(21.0, 9.4), dpi=170,
                         gridspec_kw={"height_ratios": [1.3, 0.85]})

def bars(ax, rows, title, xlabel, xlim, built):
    ax.set_title(title, fontsize=10.0, loc="left", pad=8)
    y = list(range(len(rows)))
    for i, (name, acc, kind, cost) in enumerate(rows):
        ax.barh(i, acc, color=COLOUR[kind], height=0.58, zorder=2)
        lc = "white" if kind in ("closed", "trained", "ours") else "#222222"
        ax.text(acc - 0.8, i, f"{acc:.2f}", va="center", ha="right",
                fontsize=8.2, color=lc, zorder=4)
    ax.set_yticks(y)
    ax.set_yticklabels([r[0] for r in rows], fontsize=8.2)
    ax.invert_yaxis()
    # A panel whose capability has no score leaves room above the first bar for the note,
    # instead of printing the note over the top bar's own label.
    ax.set_ylim(len(rows) - 0.3, -1.7 if not built else -0.7)
    ax.set_xlim(*xlim)
    ax.set_xlabel(xlabel, fontsize=8.6)
    ax.grid(axis="x", color="#f2f2f2", linewidth=0.7)
    ax.set_axisbelow(True)
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    if not built:
        ax.text(0.5, 0.94,
                "nl2charts: capability SHIPPED (r284) — no benchmark score; W3C/TCK not run",
                transform=ax.transAxes, fontsize=7.4, color="#14603a",
                ha="center", va="top",
                bbox=dict(boxstyle="round,pad=0.25", fc="#eaf5ef", ec="#bcdcc9", lw=0.6))

def scatter(ax, rows, title, xlabel, xlim, built):
    ax.set_title(title, fontsize=9.6, loc="left", pad=7)
    ax.axhspan(0.30, 0.70, facecolor="#f4f4f4", hatch="////", edgecolor="#dddddd",
               linewidth=0.0, zorder=0)
    ax.text(xlim[0] + (xlim[1] - xlim[0]) * 0.02, 0.5,
            "cost not published", fontsize=7.2, color="#888888", va="center")
    # Two points of ours can sit close in accuracy and far apart in cost; stack their labels
    # so the cheaper one is not printed on top of the dearer one.
    ours_seen = 0
    for name, acc, kind, cost in rows:
        if cost is None:
            ax.scatter(acc, 0.5, s=42, facecolor="white", edgecolor="#999999",
                       linewidth=1.0, zorder=3)
        else:
            ax.scatter(acc, cost, s=110, color=COLOUR["ours"], edgecolor="white",
                       linewidth=1.0, zorder=4, marker="o")
            # Always above the point: the axis floor is where a bill lives, and a label
            # below it lands on the axis title.
            ax.annotate(f"{name}\n¥{cost:.4f}/question", (acc, cost),
                        xytext=(6, 14 + 22 * ours_seen), textcoords="offset points", fontsize=7.0,
                        color="#14603a", ha="left", va="bottom")
            ours_seen += 1
    ax.set_xlim(*xlim)
    ax.set_ylim(-0.02, 1.0)
    ax.set_yticks([])
    ax.set_xlabel(xlabel, fontsize=8.6)
    ax.grid(axis="x", color="#f2f2f2", linewidth=0.7)
    ax.set_axisbelow(True)
    for side in ("top", "right", "left"):
        ax.spines[side].set_visible(False)
    if not built:
        ax.text(0.5, 0.92, "no nl2charts point: capability shipped, score not measured",
                transform=ax.transAxes, fontsize=7.4, color="#14603a",
                ha="center", va="top")

bars(axes[0][0], SQL,
     "Text2SQL · BIRD dev EX (%) — 12.56pp to AskData",
     "BIRD dev EX (%)", (0, 86), built=True)
bars(axes[0][1], VIZ,
     "Text2Viz · nvBench 2.0 F1@3 (%) — 28.55pp to GPT-4o Step",
     "nvBench 2.0 F1@3 (%)", (0, 90), built=True)
bars(axes[0][2], CYPHER,
     "Text2Cypher · CypherBench EX_CB (%) — Verified baseline",
     "CypherBench EX_CB (%)", (0, 96), built=False)
bars(axes[0][3], SPARQL,
     "Text2Sparql · F1 (%) — Verified baseline",
     "SPARQL QA F1 (%)", (0, 96), built=False)

scatter(axes[1][0], SQL, "Accuracy vs measured bill", "BIRD dev EX (%)", (0, 86), built=True)
scatter(axes[1][1], VIZ, "Accuracy vs measured bill", "nvBench 2.0 F1@3 (%)", (0, 90), built=True)
scatter(axes[1][2], CYPHER, "Accuracy vs cost (no ours)", "CypherBench EX_CB (%)", (0, 96), built=False)
scatter(axes[1][3], SPARQL, "Accuracy vs cost (no ours)", "SPARQL QA F1 (%)", (0, 96), built=False)

legend = [
    Patch(facecolor=COLOUR["closed"], label="closed / prompted (no training)"),
    Patch(facecolor=COLOUR["trained"], label="trained model"),
    Patch(facecolor=COLOUR["open"], label="open, self-hostable (no training)"),
    Patch(facecolor=COLOUR["ours"], label="nl2charts (this repository)"),
    Line2D([0], [0], marker="o", color="w", markerfacecolor="w",
           markeredgecolor="#999999", label="cost not published — no coordinate invented"),
]
fig.legend(handles=legend, loc="lower center", ncol=5, frameon=False, fontsize=8.6,
           bbox_to_anchor=(0.5, -0.005))
fig.text(0.005, 0.995,
         "Text2SQL/Text2Viz numbers Measured in this repo and frozen from r282. "
         "Text2Cypher/Text2Sparql are Verified competitor baselines; nl2charts now ships the capability but has no "
         "conformance run, so no ours bar/point is drawn. Each number is a system reporting its own run; only ours publishes a bill.",
         fontsize=7.8, color="#555555", va="top")
fig.tight_layout(rect=(0.005, 0.055, 1, 0.972))
fig.savefig("/workspace/charts/r284_four_domain_leaderboard.png", bbox_inches="tight", facecolor="white")
print("written /workspace/charts/r284_four_domain_leaderboard.png")
