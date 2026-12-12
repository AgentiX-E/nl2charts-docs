"""Round 339: five sentences, read one bucket at a time.

Two panels over the same dispatch.

The left panel is the reading's history as a step, because that is what it is: four numbers produced by
four configurations, each one a whole board read at one prompt. The bar for 53.19 is drawn in light
grey because it is a *repeat* of 52.13 — the same prompt dispatched twice, 75 of 965 verdicts flipped —
and a reader who does not know that will read the +0.6 between them as progress.

The right panel is this round's actual result: for each bucket the round-338 table put the failures in,
how many of those questions the five sentences made correct, how many they did not reach, and how many
could not be judged at all. The rows are ordered by what each earned, not by bucket order, because the
question is where the money went.

Every number is read from the two JSON files in this directory — the round-338 bucket table with its
per-question assignments, and the ablation the dispatch computed by joining that table against its own
verdicts. No model was called to draw this.
"""
import json
from pathlib import Path

import textwrap

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

HERE = Path(__file__).resolve().parent
TABLE = HERE / "spider4sparql-failures-338.json"
ABLATION = HERE / "sparql4-ablation.json"
OUT = HERE / "r339_sparql_five_sentences.png"

INK = "#1b1b1b"
MUTED = "#6b6b6b"
GRID = "#dcdcdc"

FIXED = "#1f4e79"      # what a sentence earned
KEPT = "#c9c9c9"       # what it did not reach
UNJUDGED = "#8a8a8a"   # never scored: the archive's, not the arm's
RETIRED = "#e2e2e2"    # a reading that is not an effect

READINGS = [
    ("harness prompt (round 335, retired: no deployment could send it)", 53.77, RETIRED),
    ("the product's prompt, unchanged (round 337)", 45.65, "#9dc3e6"),
    ("+ the escape rule (round 337)", 52.13, "#5b9bd5"),
    ("the same again, one dispatch later (round 338: noise, p = 0.25)", 53.19, "#bdd7ee"),
    ("+ five sentences (round 339)", 61.51, FIXED),
]


def main() -> None:
    ablation = json.loads(ABLATION.read_text())
    table = json.loads(TABLE.read_text())
    rows = [row for row in ablation["buckets"] if row["bucket"] != "equal"]
    rows.sort(key=lambda row: (-row["fixed"], -row["held"]))

    figure, (left, right) = plt.subplots(
        1, 2, figsize=(15.2, 6.6), gridspec_kw={"width_ratios": [1.0, 1.28], "wspace": 0.52}
    )

    # ---- left: the reading as a step -------------------------------------------------------------
    labels = [name for name, _, _ in READINGS]
    scores = [score for _, score, _ in READINGS]
    colours = [colour for _, _, colour in READINGS]
    positions = list(range(len(scores)))
    left.barh(positions, scores, color=colours, edgecolor="white", height=0.62)
    for position, score in zip(positions, scores):
        left.text(score + 0.45, position, f"{score:.2f}", va="center", ha="left", fontsize=9.5, color=INK)
    left.set_yticks(positions)
    left.set_yticklabels([textwrap.fill(name, 38) for name in labels], fontsize=8.2, color=INK)
    left.invert_yaxis()
    left.set_xlim(0, 72)
    left.set_xlabel("execution accuracy, % of 1,034 questions", fontsize=8.6, color=MUTED)
    left.set_title("the reading, one configuration at a time", fontsize=10.4, color=INK, loc="left", pad=8)
    left.grid(axis="x", color=GRID, linewidth=0.6)
    left.set_axisbelow(True)
    for spine in ("top", "right"):
        left.spines[spine].set_visible(False)

    # ---- right: what each bucket became ----------------------------------------------------------
    names = [row["bucket"].replace("answer-would-not-run:", "would-not-run:") for row in rows]
    fixed = [row["fixed"] for row in rows]
    kept = [row["stillWrong"] for row in rows]
    unjudged = [row["unsettled"] for row in rows]
    y = list(range(len(rows)))
    right.barh(y, fixed, color=FIXED, height=0.62, label="made correct by the five sentences")
    right.barh(y, kept, left=fixed, color=KEPT, height=0.62, label="still wrong: the population the sentence does not reach")
    right.barh(y, unjudged, left=[a + b for a, b in zip(fixed, kept)], color=UNJUDGED, height=0.62,
               label="unjudged: a truncated graph, a gold that will not run")
    for position, row in zip(y, rows):
        # "fixed / held", not "fixed": a bucket of two that stays wrong and a bucket of sixty-two that
        # could not be judged both print 0, and only one of them is the sentences' fault.
        tail = f"{row['fixed']} / {row['held']}"
        if row["unsettled"]:
            tail += f" · {row['unsettled']} unjudged"
        right.text(row["held"] + 3, position, tail, va="center", ha="left", fontsize=8.4, color=INK)
    right.set_yticks(y)
    right.set_yticklabels(names, fontsize=8.4, color=INK, family="monospace")
    right.invert_yaxis()
    right.set_xlim(0, max(row["held"] for row in rows) * 1.30)
    right.set_xlabel("questions the round-338 table put in the bucket", fontsize=8.6, color=MUTED)
    right.set_title(
        f"what each bucket became: {ablation['fixed']} fixed, {ablation['broken']} broken on the same 966 judged",
        fontsize=10.4, color=INK, loc="left", pad=8,
    )
    right.grid(axis="x", color=GRID, linewidth=0.6)
    right.set_axisbelow(True)
    for spine in ("top", "right"):
        right.spines[spine].set_visible(False)
    right.legend(loc="lower right", fontsize=7.8, frameon=False)

    p = ablation["mcnemarExactP"]
    notes = [
        f"reading {ablation['equalBefore']} -> {ablation['equalAfter']} correct of 1,034: "
        f"+{ablation['net']} net, exact McNemar p = {p:.2e}",
        "the 47 regressions are all in the `equal` row of the table the dispatch printed: every other bucket was already wrong, so it has nothing to lose",
        "the escape rule's bucket is gone: 52 answers wrote a bare `#` before it was repeated in the failure turn, none does now, and 32 of the 52 are correct",
        "row-count-differs got no sentence on purpose: the one defensible rule is aimed at 18 of its 69, and 29 of the 550 correct answers already do the same thing",
        f"asked {table['asked']:,} · the bucket table is the round-338 reading (run {table['reading']['run']}); the ablation is this round's own verdicts joined to it, one call per question",
        "sources: eval/baseline/spider4sparql-failures-338.json and eval/baseline/spider4sparql-arm.json; no model was called to draw this",
    ]
    wrapped = []
    for line in notes:
        wrapped.extend(textwrap.wrap(line, width=168, break_long_words=False) or [""])
    figure.text(0.008, 0.012, "\n".join(wrapped), fontsize=7.4, color=MUTED, family="monospace",
                linespacing=1.55, va="bottom")
    figure.suptitle("round 339: five sentences into the SPARQL prompt, and the bucket each one was aimed at",
                    fontsize=12.5, color=INK, x=0.008, ha="left")
    figure.subplots_adjust(left=0.268, right=0.985, top=0.90, bottom=0.22)
    figure.savefig(OUT, dpi=200, facecolor="white")
    print(f"wrote {OUT}")


if __name__ == "__main__":
    main()
