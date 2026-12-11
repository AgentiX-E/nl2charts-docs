"""Where this repository stands in four fields, round 335: the SPARQL panel gains its shipped bar.

Each panel is one leaderboard: bar = the published accuracy, the label at the bar's end = the cost the
system publishes per question. Cost is a column rather than an axis because most competitors do not
publish one — an axis would silently drop them, and a chart that shows only the systems with a price is
a chart about disclosure, not about the field.

Text2Cypher carries two blue bars: the arm the product now ships (`llm-link-exemplar-mask-resolve`,
79.22%, the fit included) and the arm it shipped before the fit (77.04%). Two bars rather than one because
the movement is the claim: +2.18pp of execution accuracy at the same bill to the token, on the same 2,348
questions, paired 53 won to 3 lost. Round 327 changed nothing in this panel on purpose: the index it added
makes the wide-evidence reading survivable, and a reading of accuracy is only comparable at a stated width.
Text2Sparql now carries two filled bars for the same reason the Cypher panel does: 53.77% is the
configuration that ships, 46.23% the arm alone it replaced. The bars are two dispatches, so the gap between
them (7.54pp) is not the repair's effect; the effect is paired inside one dispatch at +7.25pp — 481 both
right / 0 only before / 75 only after, for ¥0.11. The hollow bar is a different kind of claim: 11.36% is the benchmark's own published
answers re-scored by the same comparator, an instrument check rather than a score.
"""
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle

OUT = Path(__file__).resolve().parent / "four_fields_335.png"

INK = "#1b1b1b"
MUTED = "#6b6b6b"
GRID = "#dcdcdc"
OURS = "#1f4e79"
FREE = "#c98a00"
TRAINED = "#9a9a9a"
CLOSED = "#5a3a6b"

# (name, score, kind, cost note)
BIRD = [
    ("AskData (2025)", 78.49, CLOSED, "8+ GPT-4o calls, ¥ unpublished"),
    ("CHASE-SQL (2024)", 73.01, TRAINED, "unpublished"),
    ("SOLAR (2025)", 73.20, TRAINED, "fine-tuned, unpublished"),
    ("DeepEye-SQL (2025)", 70.60, FREE, "unpublished"),
    ("Alpha-SQL (2025)", 69.70, FREE, "unpublished"),
    ("OpenSearch-SQL (2025)", 69.30, FREE, "unpublished"),
    ("RSL-SQL (2024)", 65.78, FREE, "unpublished"),
    ("MSL-SQL (2025)", 64.00, FREE, "unpublished"),
    ("this repository", 65.93, OURS, "¥0.0072/question"),
    ("corpus baseline (nvBench)", 58.96, TRAINED, "unpublished"),
]

NVBENCH = [
    ("Step-NL2VIS (trained)", 81.50, TRAINED, "training cost, unpublished"),
    ("corpus prompting baseline", 58.96, CLOSED, "unpublished"),
    ("ours (reasoning)", 32.23, OURS, "≈¥0.0023/question"),
    ("ours (chat)", 26.28, OURS, "≈¥0.0023/question"),
]


# The released CypherBench pool: seven graphs, 2,348 questions, one commit, one dispatch.
# Zero-shot columns are the paper's own Table 5 references on the same questions.
CYPHER = [
    ("CypherGuard (2026)", 88.50, FREE, "training-free, price unpublished"),
    ("this repository (shipped, r329)", 80.88, OURS, "¥0.0069 list · ¥0.0030 billed"),
    ("this repository (before, r326)", 79.22, OURS, "¥0.0067/question"),
    ("CypherSmith (fine-tuned)", 74.80, TRAINED, "training cost, unpublished"),
    ("Cypher-RI 7B (RL-trained)", 69.59, TRAINED, "training cost, unpublished"),
    ("claude-3.5-sonnet (zero-shot)", 61.58, CLOSED, "unpublished"),
    ("gpt-4o (zero-shot)", 60.18, CLOSED, "unpublished"),
    ("qwen2.5-72b (zero-shot)", 41.87, FREE, "self-hosted, unpublished"),
    ("gpt-4o-mini (zero-shot)", 31.43, CLOSED, "unpublished"),
]


SPARQL = [
    ("SCHEMAFORGE (paper)", 64.18, CLOSED, "price unpublished"),
    ("AutoGen (paper)", 54.86, CLOSED, "price unpublished"),
    ("this repository (shipped, r335)", 53.77, OURS, "¥1.33 / 1,034 = ¥0.0013"),
    ("ReAct (paper)", 50.27, CLOSED, "price unpublished"),
    ("this repository (arm alone, r334)", 46.23, OURS, "¥1.31 / 1,034"),
    ("GPT-3.5 10-shot", 45.00, CLOSED, "price unpublished"),
    ("valueNet4SPARQL (tuned)", 42.36, TRAINED, "training cost, unpublished"),
    ("reference row (not ours)", 11.36, OURS, "¥0 — not our arm"),
    ("GPT-3.5 0-shot", 8.00, CLOSED, "price unpublished"),
]


def style(ax: plt.Axes) -> None:
    for side in ("top", "right", "left"):
        ax.spines[side].set_visible(False)
    ax.grid(axis="x", color=GRID, linewidth=0.8, zorder=0)
    ax.tick_params(colors=MUTED, labelsize=7.6)
    ax.tick_params(axis="y", length=0)


def bars(ax: plt.Axes, rows, title: str, score_max: float, note: str) -> None:
    # The score axis ends at `score_max`; the strip to its right carries the price, so the two never
    # share a coordinate and a long price cannot push a bar's number off the bar.
    rows = list(reversed(rows))
    cost_column = score_max * 1.055
    for position, (name, score, colour, cost) in enumerate(rows):
        if score == 0:
            ax.text(0.6, position, "no reading yet", va="center", fontsize=6.8, color=OURS, style="italic")
        elif "reference" in name:
            # An instrument check, not an arm: hollow, so a filled blue bar never means two things.
            ax.barh(position, score, height=0.56, color="white", edgecolor=colour, hatch="///",
                    linewidth=1.2, zorder=3)
        else:
            ax.barh(position, score, height=0.56, color=colour, zorder=3)
        if score != 0:
            ax.text(score + score_max * 0.01, position, f"{score:.2f}", va="center", fontsize=7.6,
                    color=INK if colour is OURS else MUTED)
        ax.text(cost_column, position, cost, va="center", ha="left", fontsize=6.2, color=MUTED, style="italic")
    ax.axvline(score_max, color=GRID, linewidth=0.8, zorder=2)
    ax.set_yticks(range(len(rows)))
    ax.set_yticklabels([row[0] for row in rows], fontsize=7.8, color=INK)
    ax.set_xlim(0, score_max * 1.55)
    ax.set_xticks([0, 20, 40, 60, 80] if score_max < 100 else [0, 20, 40, 60, 80])
    ax.set_ylim(-0.7, len(rows) - 0.4)
    ax.set_title(title, fontsize=10, color=INK, loc="left")
    ax.text(0.0, -0.155, note, fontsize=6.6, color=MUTED, transform=ax.transAxes)
    style(ax)


def empty(ax: plt.Axes, title: str, waiting: str) -> None:
    ax.set_xticks([])
    ax.set_yticks([])
    for side in ("top", "right", "left", "bottom"):
        ax.spines[side].set_visible(False)
    ax.add_patch(Rectangle((0.02, 0.30), 0.96, 0.46, facecolor="#f6f6f6", edgecolor=GRID, linewidth=0.9,
                            transform=ax.transAxes))
    ax.text(0.5, 0.57, "no number yet", ha="center", fontsize=11, color=MUTED, transform=ax.transAxes)
    ax.text(0.5, 0.42, waiting, ha="center", fontsize=7.4, color=MUTED, transform=ax.transAxes)
    ax.set_title(title, fontsize=10, color=INK, loc="left")


def main() -> None:
    figure, axes = plt.subplots(2, 2, figsize=(14.4, 10.0))
    bars(axes[0][0], BIRD, "Text2SQL · BIRD dev · execution accuracy (%)", 90,
         "cost column: what each system publishes per question; a system with no price is not dropped")
    bars(axes[0][1], NVBENCH, "Text2Viz · nvBench 2.0 dev · F1@3 (%)", 90,
         "same corpus, same judge: the baseline answers, the trained system is a different claim")
    bars(axes[1][0], CYPHER, "Text2Cypher · CypherBench · 2,348 questions · execution accuracy (%)", 100,
         "our bar is one dispatch on the released graphs; the zero-shot bars are the paper's own references")
    bars(axes[1][1], SPARQL, "Text2Sparql · Spider4SPARQL · 1,034 questions · EA (%)", 90,
         "hatched = reference row: the benchmark's own answers re-scored, not an arm of ours")
    figure.suptitle("four fields, round 335: the SPARQL arm bought 7.25 paired points with a repair that cannot lose an answer",
                    fontsize=11.5, color=INK, x=0.012, ha="left")
    figure.text(0.012, 0.012,
                "colour: this repository (blue) · training-free competitor (orange) · fine-tuned (grey) · closed service (purple)\n"
                "BIRD: 1,532 scored questions, dev.  nvBench 2.0: 750 dev questions / 2,321 golds; ceiling F1@3 84.96.\n"
                "CypherBench: 2,348 questions over seven graphs. Shipped arm since round 329: EX 80.88, PSJS 0.8816 and executable 99.40 after the round-330 quoting repair (EX did not move; the 79.22 arm is drawn under it).\n"
                "Spider4SPARQL: 556 EA / 53.77% of 1,034 (57.62% of the 965 read) for ¥1.33, of which the repair is ¥0.11; the arm alone reads 478 / 46.23% for ¥1.31.\n"
                "Repair measured on one dispatch, paired per question: 481 both right / 0 only before / 75 only after / 409 neither, exact McNemar p < 0.001. 51 of the 556 answered a question whose gold returns no rows.\n"
                "gold replay 848 rows / 118 blank / 68 unread; 130 pairs name an absent predicate (68 blank); 7 statements stopped at 30s. The reference row moved 10.78 -> 11.36: same prefix rule on both sides.\n\n"
                "The billed column is measured, not estimated: on geography @600,000 the endpoint served 729,177 of 935,000 prompt tokens from its prefix cache (78.0%),\n"
                "so the invoice is ¥1.080 against the ¥2.509 list price the series is quoted in. Width, measured on the same graph: 5,000 -> 600,000 changes nothing\n"
                "(292 vs 290 of 366, paired 21 won / 23 lost, p = 0.88, zero capped columns either way); politics is the mirror (width +6, fit 0).\n"
                "Sources: docs/benchmarks.md tables, measured 2026-12-07 to 2026-12-11; no model called to draw this.",
                fontsize=6.6, color=MUTED, family="monospace", linespacing=1.5)
    figure.subplots_adjust(left=0.155, right=0.985, top=0.915, bottom=0.225, hspace=0.60, wspace=0.62)
    figure.savefig(OUT, dpi=200, facecolor="white")
    print(f"wrote {OUT}")


if __name__ == "__main__":
    main()
