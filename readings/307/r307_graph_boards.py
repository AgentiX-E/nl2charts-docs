"""The graph boards: nine Cypher arms with the interval each rate supports, and what a question costs.

Left panel. Every Cypher arm on the same twenty questions, in the order the factorial builds up
(`rules` → `rules-llm` → the prompt sentences → `llm` → `llm-repair` → `llm-trim`), each with its 95%
Wilson interval computed over *questions*. The intervals are the point of the picture: they overlap
almost everywhere, so the reader can see why a two-question difference between arms is not a result,
and why the shipped arm's separation had to be established by pairing the same questions rather than
by putting two of these bars side by side.

Right panel. Rate against price per question, both suites, log scale on the money axis. The two
shipped arms sit at 100% and are the cheapest points on the top row; SPARQL's two 100% arms are the
same score at 2.5x apart on the bill, which is a fact about the prompt and not about the answers.
"""
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

OUT = Path(__file__).resolve().parent / "r307_graph_boards.png"

INK = "#1b1b1b"
MUTED = "#6b6b6b"
GRID = "#dcdcdc"
OURS = "#1f4e79"
PLAIN = "#9aa7b4"
SHIPPED = "#c0392b"

# (arm, rate %, low %, high %, label)
CYPHER = [
    ("rules", 0.0, 0.0, 16.1, "rules"),
    ("rules-llm", 35.0, 18.1, 56.7, "rules-llm"),
    ("llm-columns", 68.3, 46.5, 84.3, "llm-columns"),
    ("llm-pattern", 76.7, 54.9, 89.9, "llm-pattern"),
    ("llm-both", 78.3, 56.6, 90.9, "llm-both"),
    ("llm-stated", 78.3, 56.6, 90.9, "llm-stated"),
    ("llm", 83.3, 62.1, 93.9, "llm  (rewrites off)"),
    ("llm-repair", 95.0, 76.4, 99.1, "llm-repair  (+ arrows)"),
    ("llm-trim", 100.0, 83.9, 100.0, "llm-trim  (ships)"),
]

# (suite, arm, rate %, yuan per question, label, shipped)
COST = [
    ("cypher", "rules", 0.0, 0.0, "cypher rules", False),
    ("cypher", "rules-llm", 35.0, 0.000992, "cypher rules-llm", False),
    ("cypher", "llm", 83.3, 0.001982, "cypher llm", False),
    ("cypher", "llm-trim", 100.0, 0.001977, "cypher llm-trim", True),
    ("sparql", "rules", 5.0, 0.0, "sparql rules", False),
    ("sparql", "rules-llm", 70.0, 0.002025, "sparql rules-llm", False),
    ("sparql", "llm", 100.0, 0.003124, "sparql llm (full schema)", False),
    ("sparql", "llm-pruned", 100.0, 0.001243, "sparql llm-pruned", True),
]


def main() -> None:
    figure, (left, right) = plt.subplots(1, 2, figsize=(13.2, 5.6), gridspec_kw={"width_ratios": [1.25, 1]})

    rows = list(reversed(CYPHER))
    for position, (_, rate, low, high, label) in enumerate(rows):
        shipped = label.endswith("(ships)")
        colour = SHIPPED if shipped else (PLAIN if rate < 80 else OURS)
        left.plot([low, high], [position, position], color=colour, linewidth=2.2, alpha=0.35, zorder=2,
                  solid_capstyle="butt")
        left.plot([rate], [position], marker="o", color=colour, markersize=7, zorder=3)
        left.text(high + 1.6, position, f"{rate:.1f}", va="center", fontsize=7.6,
                  color=INK if shipped else MUTED)
    left.set_yticks(range(len(rows)))
    left.set_yticklabels([row[4] for row in rows], fontsize=8.2, color=INK)
    left.set_xlim(-2, 106)
    left.set_xlabel("rate · answered as the human query answered (%)", fontsize=8.4, color=MUTED)
    left.set_title("cypher · twenty questions, 95% Wilson interval over questions", fontsize=10, color=INK, loc="left")
    for spine in ("top", "right", "left"):
        left.spines[spine].set_visible(False)
    left.grid(axis="x", color=GRID, linewidth=0.8, zorder=0)
    left.tick_params(colors=MUTED, labelsize=7.6, length=0)
    left.annotate("the intervals overlap: 16.67 against 20/20 is\nnot a result read off two bars",
                  xy=(70, 7.2), fontsize=7.2, color=MUTED, ha="left",
                  bbox={"boxstyle": "round,pad=0.35", "facecolor": "white", "edgecolor": GRID})

    for suite, _, rate, yuan, label, shipped in COST:
        marker = "D" if shipped else ("o" if suite == "cypher" else "s")
        colour = SHIPPED if shipped else OURS if suite == "cypher" else "#2e7d6f"
        if yuan == 0:
            right.plot([0.0006], [rate], marker=marker, color=MUTED, markersize=6, zorder=3)
            right.text(0.00063, rate + 1.6, label, fontsize=7, color=MUTED)
            continue
        right.plot([yuan], [rate], marker=marker, color=colour, markersize=7, zorder=3)
        offset = -5.2 if label.startswith("sparql") else 2.4
        right.text(yuan, rate + offset, label, fontsize=7, color=INK if shipped else MUTED,
                   ha="center")
    right.set_xscale("log")
    right.set_xlim(0.0005, 0.0075)
    right.set_ylim(-6, 112)
    right.set_xlabel("¥ per question (deepseek-chat price list)", fontsize=8.4, color=MUTED)
    right.set_ylabel("rate (%)", fontsize=8.4, color=MUTED)
    right.set_title("the same two 100% arms are 2.5x apart on the bill", fontsize=10, color=INK, loc="left")
    for spine in ("top", "right"):
        right.spines[spine].set_visible(False)
    right.grid(color=GRID, linewidth=0.8, zorder=0)
    right.tick_params(colors=MUTED, labelsize=7.6)

    figure.suptitle("the graph fields: a saturated board, read with its interval and its price",
                    fontsize=11.5, color=INK, x=0.012, ha="left")
    figure.text(0.012, 0.012,
                "source: eval/graph/metrics.json, written by `pnpm bench:graph:board` from the artifacts of runs\n"
                "47736168126 (cypher arms), 47755581661 (llm-repair), 47755593736 (llm-trim) and 47718834295 (sparql).\n"
                "paired, same 20 questions: llm → llm-repair +7/−0 (p=0.016), llm-repair → llm-trim +3/−0 (p=0.25).\n"
                "No model was called to draw this.",
                fontsize=6.6, color=MUTED, family="monospace", linespacing=1.5)
    figure.subplots_adjust(left=0.155, right=0.985, top=0.895, bottom=0.185, wspace=0.28)
    figure.savefig(OUT, dpi=200, facecolor="white")
    print(f"wrote {OUT}")


if __name__ == "__main__":
    main()
