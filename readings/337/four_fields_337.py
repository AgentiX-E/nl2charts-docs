"""Where this repository stands in four fields, round 337: the SPARQL panel now reads the product.

Each panel is one leaderboard: bar = the published accuracy, the label at the bar's end = the cost the
system publishes per question. Cost is a column rather than an axis because most competitors do not
publish one — an axis would silently drop them, and a chart that shows only the systems with a price is
a chart about disclosure, not about the field.

The SPARQL panel carries four readings of this repository, because the round's claim is a movement and
not a number. 53.77 (light grey) is the reading this round retired: it was produced by a system message
that lived in `eval/`, so no deployment could send it. 45.65 (pale) is the product's own prompt,
unchanged — eight points lower. 52.13 (dark) is the same prompt plus one sentence the harness had and
the product did not, and 49.61 (mid) is that same dispatch before its repair pass, which is where a
caller who does not repair stops. The pairing is inside one dispatch: 513 both right / 0 only before /
26 only after / 426 neither, exact McNemar p = 2.98e-08, for ¥0.16 — a repair can only add, because the
first-pass answer is kept whenever the second call fails to produce something that runs.
"""
import textwrap
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle

OUT = Path(__file__).resolve().parent / "four_fields_337.png"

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
    ("AutoGen (paper)", 54.86, CLOSED, "price unpublished"),
    # The four readings of this arm sit together, in the order they were produced: the retired harness
    # prompt, the product's prompt with the one sentence, the same dispatch before its repair, and the
    # product's prompt before the sentence. Adjacent bars, so the movement is read off the chart.
    ("this repository (harness, retired)", 53.77, RETIRED, "¥1.33 / 1,034 — not shippable"),
    ("this repository (shipped, r337)", 52.13, OURS, "¥1.36 / 1,034 = ¥0.0013"),
    ("ReAct (paper)", 50.27, CLOSED, "price unpublished"),
    ("this repository (before repair)", 49.61, MID, "¥1.20 / 1,034"),
    ("this repository (before the rule)", 45.65, PALE, "¥1.39 / 1,034"),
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
            ax.text(score + score_max * 0.016, position, f"{score:.2f}", va="center", fontsize=7.6,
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
    figure.suptitle("four fields, round 337: the SPARQL board stopped measuring a harness, and the eight points it lost were one sentence",
                    fontsize=11.5, color=INK, x=0.012, ha="left")
    # One paragraph, wrapped here rather than clipped by the canvas: at 6.6pt monospace a 14.4-inch
    # figure holds ~250 characters, and a line that runs past it loses its right end silently.
    notes = (
        "colour: shipped (dark blue) · this repository's other readings (mid / pale blue) · retired reading (light grey) · "
        "training-free competitor (orange) · fine-tuned (dark grey) · closed service (purple)\n"
        "BIRD: 1,532 scored questions, dev.  nvBench 2.0: 750 dev questions / 2,321 golds; ceiling F1@3 84.96.\n"
        "CypherBench: 2,348 questions over seven graphs. Shipped arm: EX 80.88, PSJS 0.8816, executable 99.40 after the "
        "round-330 quoting repair (EX did not move; the 79.22 arm is drawn under it).\n"
        "Spider4SPARQL: 539 EA / 52.13% of 1,034 = 55.85% of the 965 the arm was able to read, for ¥1.36, of which the "
        "repair is ¥0.16.\n"
        "Retired at round 337: 53.77 came from a system message that lived in eval/ — no deployment could send it. The "
        "product's own prompt, unchanged, read 45.65; one sentence took it to 52.13.\n"
        "Where the eight points were: all 1,034 answers were run through the engine; 144 did not parse, and 121 of those "
        "wrote a prefix abbreviation with a bare `#` in the local part (PN_LOCAL_ESC — the `#` opens a comment and eats "
        "the closing brace).\n"
        "Repair, measured inside one dispatch and paired per question: 513 both right / 0 only before / 26 only after / "
        "426 neither, exact McNemar p = 2.98e-08. First pass is +32 over the harness (513 vs 481); validate 0 of 1,033 "
        "names a term its graph does not hold.\n"
        "The residual 17 answers are a population effect, not a regression: the grouping clause now runs before any answer "
        "is executed (normalised 0), so the harness's 136 free repairs never enter the loop and the product's 100 failures "
        "are a harder set (47 repaired, 53 not).\n"
        "Sources: docs/benchmarks.md and eval/baseline/spider4sparql-arm.json; measured 2026-12-07 to 2026-12-12; no model "
        "was called to draw this."
    )
    wrapped: list[str] = []
    for paragraph in notes.split("\n"):
        wrapped.extend(textwrap.wrap(paragraph, width=232, break_long_words=False) or [""])
    figure.text(0.012, 0.012, "\n".join(wrapped), fontsize=6.6, color=MUTED, family="monospace",
                linespacing=1.5, va="bottom")
    figure.subplots_adjust(left=0.165, right=0.985, top=0.928, bottom=0.232, hspace=0.60, wspace=0.66)
    figure.savefig(OUT, dpi=200, facecolor="white")
    print(f"wrote {OUT}")


if __name__ == "__main__":
    main()
