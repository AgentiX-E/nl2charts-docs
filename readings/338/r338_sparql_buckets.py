"""Round 338: what the answers that did not answer were, counted by mechanism.

Each bar is one bucket of `eval/text2sparql/failures.ts`, read from the dispatch that produced the
board beside it. The bars are counts, not rates: the point of the chart is that 495 failures are not
495 of one thing, and a percentage would put every bar on the same denominator and hide the sizes.

Three colours, because the buckets answer three different questions: blue is the score (the answer the
board counts), orange is a failure a rule could reach, and the hatched grey is the archive's own
defect — a gold query that will not run, a graph that was not downloaded, a file that stops mid-triple.
The last three are separate on purpose: folding them into the arm's failures is how a benchmark starts
reporting its own download as the model's error.

Every number is read from the JSON in this directory, which is the file the workflow commits beside
the ledger; no model was called to draw this.
"""
import json
from pathlib import Path

import textwrap

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

HERE = Path(__file__).resolve().parent
SOURCE = HERE / "spider4sparql-failures.json"
OUT = HERE / "r338_sparql_buckets.png"

INK = "#1b1b1b"
MUTED = "#6b6b6b"
GRID = "#dcdcdc"
SCORE = "#1f4e79"
FIXABLE = "#c98a00"
ARCHIVE = "#9a9a9a"

# What each family means, in the order the chart draws it.
LABELS = {
    "equal": "the answer is the gold's answer",
    "answer-would-not-run:bare-hash": "a bare `#` in a prefixed name (PN_LOCAL_ESC)",
    "answer-would-not-run:other": "would not parse, for another reason",
    "answer-would-not-run:stopped": "overran the statement budget",
    "answer-returned-nothing": "ran and matched nothing",
    "columns-differ": "right rows, wrong projection",
    "row-count-differs": "a different number of rows",
    "duplicates-differ": "differs only in duplicates (DISTINCT)",
    "values-differ": "answered a different question",
    "no-query": "the reply held no query",
    "gold-would-not-run": "the corpus's own query fails",
    "graph-not-on-disk": "the graph was not downloaded",
    "graph-unreadable": "the graph file will not load",
}


def family(bucket: str) -> str:
    if bucket == "equal":
        return SCORE
    if bucket in ("gold-would-not-run", "graph-not-on-disk", "graph-unreadable"):
        return ARCHIVE
    return FIXABLE


def main() -> None:
    report = json.loads(SOURCE.read_text())
    asked = report["asked"]
    buckets = sorted(report["buckets"], key=lambda item: item["count"])
    equal = next((item["count"] for item in report["buckets"] if item["bucket"] == "equal"), 0)

    figure, ax = plt.subplots(figsize=(12.6, 7.2))
    for position, item in enumerate(buckets):
        bucket, count = item["bucket"], item["count"]
        colour = family(bucket)
        if colour == ARCHIVE:
            ax.barh(position, count, height=0.62, color="white", edgecolor=ARCHIVE, hatch="///",
                    linewidth=1.1, zorder=3)
        else:
            ax.barh(position, count, height=0.62, color=colour, zorder=3)
        ax.text(count + asked * 0.006, position, f"{count}", va="center", fontsize=9,
                color=INK if colour == SCORE else MUTED)
        share = 100 * count / asked
        ax.text(asked * 0.985, position, f"{share:4.1f}%", va="center", ha="right", fontsize=8,
                color=MUTED, style="italic")

    ax.set_yticks(range(len(buckets)))
    ax.set_yticklabels([item["bucket"] for item in buckets], fontsize=9, color=INK, family="monospace")
    ax.set_xlim(0, asked)
    ax.set_xlabel("questions", fontsize=9, color=MUTED)
    ax.set_title(f"Spider4SPARQL dev, {asked:,} questions: {equal} correct, and the other {asked - equal} by mechanism",
                 fontsize=12, color=INK, loc="left", pad=10)

    for side in ("top", "right", "left"):
        ax.spines[side].set_visible(False)
    ax.grid(axis="x", color=GRID, linewidth=0.8, zorder=0)
    ax.tick_params(axis="y", length=0)
    ax.tick_params(axis="x", colors=MUTED, labelsize=8)

    notes = [
        "colour: blue = the score · orange = a mechanism a rule can reach · hatched grey = the archive's own defect",
        f"asked {asked:,} · replayed {report['scored']:,} · {report['blankGolds']} questions whose gold returns no rows; the right-hand column is a share of asked",
        "bucket = exactly one per question, and the counts sum to `asked`: a partition, not a tag set",
        "the equality verdict is `diagnose`, and `sameResult` is `diagnose(...).kind === 'equal'`, so the blue bar is the score",
        "source: the dispatch that wrote the board beside this chart; no model was called to draw it",
    ]
    wrapped = []
    for line in notes:
        wrapped.extend(textwrap.wrap(line, width=150, break_long_words=False) or [""])
    figure.text(0.012, 0.016, "\n".join(wrapped), fontsize=7.6, color=MUTED, family="monospace",
                linespacing=1.6, va="bottom")
    figure.subplots_adjust(left=0.285, right=0.975, top=0.925, bottom=0.20)
    figure.savefig(OUT, dpi=200, facecolor="white")
    print(f"wrote {OUT}")


if __name__ == "__main__":
    main()
