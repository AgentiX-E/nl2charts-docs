"""Where this repository stands in the four fields, with each number's board named.

Two panels are ours to read and two are not. Text2SQL and Text2Viz have published leaderboards this
repository has measured itself on, so a bar here is a bar there. Text2Cypher and Text2SPARQL have
leaderboards this repository has *not* measured itself on — CypherBench's 2,348 test questions and
Spider4SPARQL's 1,034 — so their panels carry the field's published systems and, separately, a box
that says what this repository does read (20/20 on its own twenty questions, interval included).
Drawing our 100% beside an 88.50 bar would be the one comparison this figure exists to prevent.
"""
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

OUT = Path(__file__).resolve().parent / "four_fields_307.png"

INK = "#1b1b1b"
MUTED = "#6b6b6b"
GRID = "#dcdcdc"
OURS = "#1f4e79"
FREE = "#c98a00"
TRAINED = "#9a9a9a"
CLOSED = "#5a3a6b"

BIRD = [
    ("AskData (2025)", 78.49, CLOSED, "8+ GPT-4o calls, price unpublished"),
    ("CHASE-SQL (2024)", 73.01, TRAINED, "—"),
    ("SOLAR (2025)", 73.20, TRAINED, "—"),
    ("DeepEye-SQL (2025)", 70.60, FREE, "—"),
    ("Alpha-SQL (2025)", 69.70, FREE, "—"),
    ("OpenSearch-SQL (2025)", 69.30, FREE, "—"),
    ("RSL-SQL (2024)", 65.78, FREE, "—"),
    ("MSL-SQL (2025)", 64.00, FREE, "—"),
    ("this repository", 65.93, OURS, "¥0.0072/q"),
]

NVBENCH = [
    ("Step-NL2VIS (SFT)", 81.50, TRAINED, "training cost"),
    ("corpus prompting baseline", 58.96, CLOSED, "—"),
    ("this repository (reasoning)", 32.23, OURS, "¥0.0023/q"),
    ("this repository (chat)", 26.28, OURS, "¥0.0023/q"),
]

CYPHER = [
    ("CypherGuard (2026)", 88.50, CLOSED, "gpt-5.4-mini+corr"),
    ("CypherSmith (2026)", 74.80, TRAINED, "data-aug"),
    ("Cypher-RI (2025)", 69.59, TRAINED, "7B RL"),
    ("claude-3.5-sonnet", 61.58, CLOSED, "0-shot"),
    ("gpt-4o", 60.18, CLOSED, "0-shot"),
    ("qwen2.5-72b", 41.87, FREE, "0-shot"),
    ("gpt-4o-mini", 31.43, FREE, "0-shot"),
]

SPARQL = [
    ("SCHEMAFORGE (2025)", 64.18, FREE, "agentic"),
    ("AutoGen (2025)", 54.86, FREE, "—"),
    ("ReAct (2025)", 50.27, FREE, "—"),
    ("CoT-Planner (2025)", 46.38, FREE, "—"),
    ("ValueNet4SPARQL", 42.36, TRAINED, "SFT, 148M"),
    ("vanilla LLM (2025)", 38.91, FREE, "—"),
]


def style(ax: plt.Axes) -> None:
    for side in ("top", "right", "left"):
        ax.spines[side].set_visible(False)
    ax.grid(axis="x", color=GRID, linewidth=0.8, zorder=0)
    ax.tick_params(colors=MUTED, labelsize=7.4)
    ax.tick_params(axis="y", length=0)


def bars(ax: plt.Axes, rows, title: str, note: str, score_max: float = 92) -> None:
    rows = list(reversed(rows))
    cost_column = score_max * 1.12
    for position, (name, score, colour, cost) in enumerate(rows):
        ax.barh(position, score, height=0.58, color=colour, zorder=3)
        ax.text(score + score_max * 0.012, position, f"{score:.2f}", va="center", fontsize=7.4,
                color=INK if colour is OURS else MUTED)
        ax.text(cost_column, position, cost, va="center", ha="left", fontsize=6.2, color=MUTED, style="italic")
    ax.axvline(score_max, color=GRID, linewidth=0.8, zorder=2)
    ax.set_yticks(range(len(rows)))
    ax.set_yticklabels([row[0] for row in rows], fontsize=7.6, color=INK)
    ax.set_xlim(0, score_max * 1.78)
    ax.set_xticks([0, 20, 40, 60, 80])
    ax.set_ylim(-0.75, len(rows) - 0.35)
    ax.set_title(title, fontsize=9.6, color=INK, loc="left")
    ax.text(0.0, -0.235, note, fontsize=6.5, color=MUTED, transform=ax.transAxes, linespacing=1.5)
    style(ax)


def main() -> None:
    figure, axes = plt.subplots(2, 2, figsize=(13.0, 9.0))
    bars(axes[0][0], BIRD, "Text2SQL · BIRD dev · execution accuracy (%), n = 1,532",
         "right column: the price each system publishes per question; a system with none is not dropped",
         score_max=86)
    bars(axes[0][1], NVBENCH, "Text2Viz · nvBench 2.0 dev · F1@3 (%), n = 750",
         "same corpus, same judge: the baseline is a prompted system, Step-NL2VIS is trained",
         score_max=88)

    # The two graph panels. No bar for this repository: it has not measured itself on either board,
    # and a bar here would be read as one. The note says what it does read, on its own board.
    bars(axes[1][0], CYPHER, "Text2Cypher · CypherBench test · EX (%), n = 2,348",
         "published references as reported by arXiv:2610.41755 (seven graphs)\n"
         "this repository: no number here · own board 20/20 [83.9, 100] · ¥0.0020/q",
         score_max=92)
    bars(axes[1][1], SPARQL, "Text2SPARQL · Spider4SPARQL test · EA (%), n = 1,034",
         "GPT-3.5 on the same questions: 8% zero-shot, 45% at ten shots (arXiv:2309.16248)\n"
         "this repository: no number here · own board 20/20 [83.9, 100] · ¥0.0012/q",
         score_max=70)

    figure.suptitle("four fields: a bar is a published number on that board, a column is a published price",
                    fontsize=11.4, color=INK, x=0.012, ha="left")
    figure.text(0.012, 0.012,
                "colour: this repository (blue) · training-free competitor (orange) · fine-tuned (grey) · closed or agentic service (purple)\n"
                "sources: docs/benchmarks.md; CypherBench references from arXiv:2610.41755 Table 5; Spider4SPARQL from arXiv:2309.16248 and arXiv:2508.01815 Table 3.\n"
                "No model was called to draw this.",
                fontsize=6.5, color=MUTED, family="monospace", linespacing=1.5)
    figure.subplots_adjust(left=0.165, right=0.985, top=0.905, bottom=0.155, hspace=0.60, wspace=0.30)
    figure.savefig(OUT, dpi=200, facecolor="white")
    print(f"wrote {OUT}")


if __name__ == "__main__":
    main()
