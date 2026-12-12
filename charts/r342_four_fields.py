"""Round 342: the four fields with the two graph panels finally carrying this repository's own bar.

Round 311 drew both graph panels empty on purpose: there was no number on either board's own
denominator, and a bar drawn from a 20-question self-test beside a 2,348-question published row is the
one comparison a figure like this exists to prevent. Both numbers exist now, so both bars are drawn —
and the SPARQL panel's axis label changes with them: 60.93 is the **dev** split (1,034 questions), the
split the published rows are *not* quoted on, so the panel says dev and the note says why the two
numbers are a level apart rather than a placing.

Round 311: the four fields again, on coordinates that survive a reading of the document.

This is the figure from round 307, rebuilt for two reasons that are both defects rather than
taste. First, its BIRD panel drew a *test* number on a *dev* axis for three rivals — the exact
coordinate error `docs/benchmarks.md` repaired in prose four rounds ago while the picture kept
quoting the old rows. Second, the price column was one rate for two tiers on the Text2Viz panel;
the tiers are ¥0.0034 and ¥0.0184 a question, 5.4× apart, and a column that prints the same number
twice cannot be what a reader budgets from.

Every number below is traceable to a table that ships with the repository:

  * BIRD dev — `docs/benchmarks.md`, "the split" column, snapshot 2026-10-29
  * nvBench 2.0 — `docs/benchmarks.md`, the nine-arm table and the tier factorial, 750 dev rows
  * Text2Cypher / Text2SPARQL — `eval/benchmarks.ts` (rival strings) and `eval/graph/metrics.json`
    (our own board, printed by `pnpm bench:graph:board` from the dispatch artifacts)

The two graph panels still carry no bar for this repository. It has not measured itself on
CypherBench's 2,348 test questions or Spider4SPARQL's 1,034, and a 100% bar drawn beside an 88.50
bar is the one comparison this figure exists to prevent. What it does read goes in the note.
"""
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

OUT = Path(__file__).resolve().parents[1] / "charts" / "r342_four_fields.png"

INK = "#1b1b1b"
MUTED = "#6b6b6b"
GRID = "#dcdcdc"
OURS = "#1f4e79"
FREE = "#c98a00"
TRAINED = "#9a9a9a"
CLOSED = "#5a3a6b"

# One coordinate for every row: the split the leaderboard calls dev. The three rows this figure
# changed are marked in the notes rather than in the bars, because a bar cannot carry a footnote.
BIRD = [
    ("AskData (2025)", 78.49, CLOSED, "8+ GPT-4o calls, no bill published"),
    ("DeepEye-SQL (2025)", 74.49, TRAINED, "fine-tuned, 70.60 was its test row"),
    ("XiYan-SQL (2025)", 73.34, TRAINED, "75.63 was its test row"),
    ("CHASE-SQL (2024)", 73.01, TRAINED, "paper's own dev figure"),
    ("Alpha-SQL (2025)", 69.70, TRAINED, "—"),
    ("OpenSearch-SQL (2025)", 69.30, FREE, "multi-agent"),
    ("MSL-SQL (2025)", 66.82, TRAINED, "64.00 was its test row"),
    ("this repository", 65.93, OURS, "¥0.0016 a case"),
    ("RSL-SQL (2024)", 63.56, FREE, "65.78 was its test row"),
]

NVBENCH = [
    ("Step-NL2VIS (SFT+DPO)", 81.50, TRAINED, "training cost"),
    ("GPT-4o-Step (prompted)", 60.78, CLOSED, "no bill published"),
    ("GPT-4o (prompted)", 58.96, CLOSED, "no bill published"),
    ("this repository (reasoning)", 32.23, OURS, "¥0.0184 a question"),
    ("this repository (chat)", 26.28, OURS, "¥0.0034 a question"),
]

CYPHER = [
    ("CypherGuard (2026)", 88.50, CLOSED, "gpt-5.4-mini + correction"),
    ("this repository", 80.88, OURS, "¥17.53 list (¥7.81 billed)"),
    ("CypherSmith (2026)", 74.80, TRAINED, "data augmentation"),
    ("Cypher-RI (2025)", 69.59, TRAINED, "7B, RL"),
    ("claude-3.5-sonnet", 61.58, CLOSED, "zero-shot"),
    ("gpt-4o", 60.18, CLOSED, "zero-shot"),
    ("qwen2.5-72b", 41.87, FREE, "zero-shot"),
    ("gpt-4o-mini", 31.43, FREE, "zero-shot"),
]

SPARQL = [
    ("SCHEMAFORGE (2025)", 64.18, FREE, "agentic (test split)"),
    ("this repository (dev)", 60.93, OURS, "¥0.0017 a question"),
    ("AutoGen (2025)", 54.86, FREE, "multi-agent"),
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
    labels = []
    for position, (name, score, colour, cost) in enumerate(rows):
        ax.barh(position, score, height=0.58, color=colour, zorder=3)
        ax.text(score + score_max * 0.012, position, f"{score:.2f}", va="center", fontsize=7.4,
                color=INK if colour is OURS else MUTED)
        ax.text(cost_column, position, cost, va="center", ha="left", fontsize=6.2, color=MUTED, style="italic")
        labels.append((name, OURS if colour is OURS else INK))
    ax.axvline(score_max, color=GRID, linewidth=0.8, zorder=2)
    # The name of a row is drawn rather than tick-labelled, so its colour belongs to that row. A
    # tick label's colour has to be set after a draw, and a figure whose colours depend on the order
    # two library calls happen in is a figure that changes when the library does.
    ax.set_yticks([])
    for position, (name, colour) in enumerate(labels):
        ax.text(-0.012, position, name, transform=ax.get_yaxis_transform(), ha="right", va="center",
                fontsize=7.6, color=colour)
    ax.set_xlim(0, score_max * 1.78)
    ax.set_xticks([0, 20, 40, 60, 80])
    ax.set_ylim(-0.75, len(rows) - 0.35)
    ax.set_title(title, fontsize=9.6, color=INK, loc="left")
    ax.text(0.0, -0.245, note, fontsize=6.4, color=MUTED, transform=ax.transAxes, linespacing=1.55)
    style(ax)


def main() -> None:
    figure, axes = plt.subplots(2, 2, figsize=(13.0, 9.0))
    bars(axes[0][0], BIRD, "Text2SQL · BIRD dev · execution accuracy (%), n = 1,532",
         "every bar is the split's dev column; four rows here read a test number in the round-307\n"
         "figure and are marked in the right column. right column: the bill, where one is published",
         score_max=86)
    bars(axes[0][1], NVBENCH, "Text2Viz · nvBench 2.0 dev · F1@3 (%), n = 750",
         "same corpus, same judge, two tiers: the tier is worth +9.25 and costs 5.4× per question\n"
         "the corpus's own prompted baseline is 58.96; a prompted Qwen3-235B reads 77.78 F1@5",
         score_max=88)

    bars(axes[1][0], CYPHER, "Text2Cypher · CypherBench test · EX (%), n = 2,348",
         "published references as reported by arXiv:2610.41755 (seven graphs); the bill is the list\n"
         "price of the arm that read 80.88 — 76.8% of it is prompt tokens, so the bill is context, not calls",
         score_max=92)
    bars(axes[1][1], SPARQL, "Text2SPARQL · Spider4SPARQL dev · EA (%), n = 1,034",
         "the blue bar is dev, where the published rows are test: a level, not a placing. Its 630 answers\n"
         "read 712 if the two comparison conventions are set aside — 64.89 with the column order alone",
         score_max=70)

    figure.suptitle("four fields: a bar is a published number on that board, a column is a published price",
                    fontsize=11.4, color=INK, x=0.012, ha="left")
    figure.text(0.012, 0.012,
                "colour: this repository (blue) · training-free competitor (orange) · fine-tuned (grey) · closed or agentic service (purple)\n"
                "sources: docs/benchmarks.md (BIRD dev snapshot 2026-10-29, nvBench 2.0 nine-arm table and tier factorial); eval/benchmarks.ts (rival strings); eval/graph/metrics.json (own board).\n"
                "our prices: BIRD ¥0.0016/case from eval/spend/per-case.json at eval/price.ts deepseek-chat rates; Text2Viz ¥2.59 and ¥13.80 per 750-question split; Text2Cypher ¥17.53 list for 2,348 questions; Text2SPARQL ¥1.72 for 1,034.\n"
                "No model was called to draw this.",
                fontsize=6.4, color=MUTED, family="monospace", linespacing=1.5)
    figure.subplots_adjust(left=0.175, right=0.985, top=0.905, bottom=0.145, hspace=0.62, wspace=0.30)
    figure.savefig(OUT, dpi=200, facecolor="white")
    print(f"wrote {OUT}")


if __name__ == "__main__":
    main()
