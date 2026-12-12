"""Where this repository stands in four fields, round 340: the SPARQL row is the configuration the product runs.

Same four panels as round 337, same cost-column convention (a price is a column, not an axis, because most
competitors do not publish one and a chart of the ones that do is a chart about disclosure). What changed
is the SPARQL panel: 61.51 is the same prompt measured by a caller that stops after the failure repair,
which is not what the product does — `createGraphAsk` takes an empty turn as well. The shipped row is
60.93, and both bars are drawn so the difference can be read rather than inferred.

The shipped bar is paired against its own first pass on the same dispatch, 59.77: 22 answers fixed against
10 returned, net +12, exact McNemar p = 0.050. The ten are questions whose gold returns no rows, so an
empty answer was scored correct there: the turn trades 22 real answers for 10 self-certified points, and
the field is 1.2 points wide between two dispatches of one arm on this board.
"""
import textwrap
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle

OUT = Path(__file__).resolve().parent / "four_fields_340.png"

INK = "#1b1b1b"
MUTED = "#6b6b6b"
GRID = "#dcdcdc"
OURS = "#1f4e79"
MID = "#4f7b9e"
PALE = "#7fa5c4"
RETIRED = "#c4c4c4"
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
# Zero-shot columns are the paper's own references on the same questions.
CYPHER = [
    ("CypherGuard (2026)", 88.50, FREE, "training-free, price unpublished"),
    ("this repository (shipped, r330)", 80.88, OURS, "¥0.0069 list · ¥0.0030 billed"),
    ("this repository (before the retry, r326)", 79.22, OURS, "¥0.0067/question"),
    ("CypherSmith (fine-tuned)", 74.80, TRAINED, "training cost, unpublished"),
    ("Cypher-RI 7B (RL-trained)", 69.59, TRAINED, "training cost, unpublished"),
    ("claude-3.5-sonnet (zero-shot)", 61.58, CLOSED, "unpublished"),
    ("gpt-4o (zero-shot)", 60.18, CLOSED, "unpublished"),
    ("qwen2.5-72b (zero-shot)", 41.87, FREE, "self-hosted, unpublished"),
    ("gpt-4o-mini (zero-shot)", 31.43, CLOSED, "unpublished"),
]


SPARQL = [
    ("SCHEMAFORGE (paper)", 64.18, CLOSED, "price unpublished"),
    # The same prompt with the failure repair alone: a caller that stops after one turn. Not the product.
    ("this repo (one turn, r339)", 61.51, MID, "¥1.50 / 1,034 · not what ships"),
    # The configuration that ships: both turns the product takes. 630 of 1,034, 65.22% of the 966 read.
    ("this repository (shipped, r340)", 60.93, OURS, "¥1.72 / 1,034 · two turns"),
    ("this repo (same dispatch, no turns)", 59.77, PALE, "the paired bar · 618 / 1,034"),
    ("AutoGen (paper)", 54.86, CLOSED, "price unpublished"),
    ("this repository (harness, retired)", 53.77, RETIRED, "¥1.33 / 1,034 · not shippable"),
    ("this repository (five sentences, r338)", 53.19, PALE, "¥1.36 / 1,034"),
    ("this repository (shipped, r337)", 52.13, PALE, "¥1.36 / 1,034"),
    ("ReAct (paper)", 50.27, CLOSED, "price unpublished"),
    ("this repository (before the rule, r337)", 45.65, PALE, "¥1.39 / 1,034"),
    ("GPT-3.5 10-shot", 45.00, CLOSED, "price unpublished"),
    ("valueNet4SPARQL (tuned)", 42.36, TRAINED, "training cost, unpublished"),
    ("reference row (not ours)", 11.36, OURS, "¥0 — not our arm"),
    ("GPT-3.5 0-shot", 8.00, CLOSED, "price unpublished"),
]


def style(ax: plt.Axes) -> None:
    for side in ("top", "right", "left"):
        ax.spines[side].set_visible(False)
    ax.grid(axis="x", color=GRID, linewidth=0.8, zorder=0)
    ax.tick_params(colors=MUTED, labelsize=7.4)
    ax.tick_params(axis="y", length=0)


def bars(ax: plt.Axes, rows, title: str, score_max: float, note: str) -> None:
    # The score axis ends at `score_max`; the strip to its right carries the price, so the two never
    # share a coordinate and a long price cannot push a bar's number off the bar.
    rows = list(reversed(rows))
    cost_column = score_max * 1.055
    for position, (name, score, colour, cost) in enumerate(rows):
        if score == 0:
            ax.text(0.6, position, "no reading yet", va="center", fontsize=6.6, color=OURS, style="italic")
        elif "reference" in name:
            # An instrument check, not an arm: hollow, so a filled blue bar never means two things.
            ax.barh(position, score, height=0.56, color="white", edgecolor=colour, hatch="///",
                    linewidth=1.2, zorder=3)
        else:
            ax.barh(position, score, height=0.56, color=colour, zorder=3)
        if score != 0:
            ax.text(score + score_max * 0.016, position, f"{score:.2f}", va="center", fontsize=7.4,
                    color=INK if colour is OURS else MUTED)
        ax.text(cost_column, position, cost, va="center", ha="left", fontsize=6.0, color=MUTED, style="italic")
    ax.axvline(score_max, color=GRID, linewidth=0.8, zorder=2)
    ax.set_yticks(range(len(rows)))
    ax.set_yticklabels([row[0] for row in rows], fontsize=7.4, color=INK)
    ax.set_xlim(0, score_max * 1.55)
    ax.set_xticks([0, 20, 40, 60, 80] if score_max < 100 else [0, 20, 40, 60, 80])
    ax.set_ylim(-0.7, len(rows) - 0.18)
    ax.set_title(title, fontsize=10, color=INK, loc="left", pad=9)
    ax.text(0.0, -0.155, note, fontsize=6.4, color=MUTED, transform=ax.transAxes)
    style(ax)


def main() -> None:
    figure, axes = plt.subplots(2, 2, figsize=(14.4, 11.6))
    bars(axes[0][0], BIRD, "Text2SQL · BIRD dev · execution accuracy (%)", 90,
         "cost column: what each system publishes per question; a system with no price is not dropped")
    bars(axes[0][1], NVBENCH, "Text2Viz · nvBench 2.0 dev · F1@3 (%)", 90,
         "same corpus, same judge: the baseline answers, the trained system is a different claim")
    bars(axes[1][0], CYPHER, "Text2Cypher · CypherBench · 2,348 questions · execution accuracy (%)", 100,
         "our bar is one dispatch on the released graphs; the zero-shot bars are the paper's own references")
    bars(axes[1][1], SPARQL, "Text2Sparql · Spider4SPARQL · 1,034 questions · EA (%)", 90,
         "hatched = reference row: the benchmark's own answers re-scored, not an arm of ours")
    figure.suptitle("four fields, round 340: the SPARQL row is what the product runs — 60.93, the second turn measured and unproven",
                    fontsize=11.5, color=INK, x=0.012, ha="left")
    # One paragraph, wrapped here rather than clipped by the canvas: at 6.6pt monospace a 14.4-inch
    # figure holds ~250 characters, and a line that runs past it loses its right end silently.
    notes = (
        "colour: shipped (dark blue) · this repository's other readings (mid / pale blue) · retired reading (light grey) · "
        "training-free competitor (orange) · fine-tuned (dark grey) · closed service (purple)\n"
        "BIRD: 1,532 scored questions, dev.  nvBench 2.0: 750 dev questions / 2,321 golds; ceiling F1@3 84.96.\n"
        "CypherBench: 2,348 questions over seven graphs. Shipped arm: EX 80.88, PSJS 0.8816, executable 99.40 after the "
        "round-330 quoting repair (EX did not move; the 79.22 arm is drawn under it).\n"
        "Spider4SPARQL: 630 EA / 60.93% of 1,034 = 65.22% of the 966 the store could read, 0 refusals, 1,369 calls, "
        "¥1.72 measured (¥1.39 first pass + ¥0.33 for 335 correction calls). The lead in that field is SCHEMAFORGE at "
        "64.18 on the paper's own split; the 3.25-point gap is cross-split and is not a head-to-head.\n"
        "Why the row moved from 61.51: `createGraphAsk` takes an empty turn the arm did not (`options.emptyRetry ?? "
        "'diagnosed'`), so 61.51 measured a caller that stops after the failure repair. With 150 such answers asked again, "
        "24 were replaced by a statement that runs and returns a row, 22 wrong -> right against 10 right -> wrong, net +12, "
        "exact McNemar p = 0.050 — measured, below the line, recorded as unproven.\n"
        "The ten are not lost answers: `correctOverEmpty` falls 67 -> 57 across the two turns, and every one of the ten is a "
        "question whose gold returns no rows (118 of 1,034 do). Nine sit on world_1, whose name column is a CHAR(40) that "
        "stores \"Anguilla\" padded, so the gold's own filter matches nothing.\n"
        "The six points between 61.51 and 60.93 are not the turn: the two dispatches' first passes read 622 and 618, and two "
        "dispatches of one arm differ by 4.24% of verdicts here (+-1.2 points). The turn's own account is the +12 above.\n"
        "What the five sentences bought, still legible in the round-339 table: 32 of 52 bare-hash answers (that bucket is now "
        "empty), 55 of 126 returned-nothing, 24 of 78 columns-differ, 13 of 88 values-differ, 9 of 69 row-count-differs. 62 "
        "answers were unreadable under a truncated graph and 6 golds did not run: 68 of 1,034 cannot be improved by a prompt.\n"
        "row-count-differs got no sentence on purpose: the one defensible rule is aimed at 18 of its 69, and 29 of the 550 "
        "answers that were already correct do the same thing, so it would fire on both sides of the board.\n"
        "Cost is measured for this row and derived for the older ones: the arm writes both bills to sparql4-arm-report.json, "
        "which the workflow now uploads with the answers, so the next reading cites the file instead of the job log.\n"
        "What the turn cannot reach: of the 126 answers it kept, most are not \"the store has no such name\" but \"the question "
        "was about another column\" — path and projection, not vocabulary. Of the 74 empty answers in the round-339 table, 63 "
        "name only terms the graph holds; a deterministic literal repair covers 13 of them (1.26 points), below this board's "
        "noise, so it was rejected rather than built.\n"
        "Sources: docs/benchmarks.md and eval/baseline/spider4sparql-arm.json (top level = round 340, `previous` = round 339); "
        "measured 2026-12-07 to 2026-12-12; no model was called to draw this."
    )
    wrapped: list[str] = []
    for paragraph in notes.split("\n"):
        wrapped.extend(textwrap.wrap(paragraph, width=232, break_long_words=False) or [""])
    figure.text(0.012, 0.012, "\n".join(wrapped), fontsize=6.6, color=MUTED, family="monospace",
                linespacing=1.5, va="bottom")
    figure.subplots_adjust(left=0.175, right=0.985, top=0.936, bottom=0.290, hspace=0.58, wspace=0.70)
    figure.savefig(OUT, dpi=200, facecolor="white")
    print(f"wrote {OUT}")


if __name__ == "__main__":
    main()
