"""Round 317: what the `structure` bucket is made of, one level below the vocabulary.

Left panel — each failing kind on `nba`, split by whether the statement traverses the human query's
edges. An edge is `left -[type]-> right` with every anchor named from a label the statement writes
for that variable anywhere; the nine `structure` questions with no edges on either side are a column
of their own because two statements that start from a single labelled node have no traversal to
compare. The counts sit in columns to the right of the bars rather than inside them: `edge-property`
has two questions in green and one in red, and white text on a two-unit bar is a smudge.

Right panel — the eight `structure` questions that traverse the same edges, return the same number of
columns, and group by a *property* where the human query groups by the *node*. Each is plotted as the
rows it is missing against the rows in the released answer whose first column repeats; the diagonal
is the claim, and seven of the eight sit on it. The one point below it is a question that excludes a
row the question asked for — a deletion, not a collapse. Points are labelled by how many questions
share their coordinate, because three of them land on the same one; the ids are in the document.

Every number is read from the payload. Nothing here was re-run: the panel is a second reading of an
artifact this repository already paid for, so the cost of the round is zero.
"""
import json
import sys
import textwrap

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

INK = "#111827"
MUTED = "#6b7280"
RED = "#b91c1c"
GREEN = "#15803d"
PALE = "#e5e7eb"

# Where the three counts are written in the left panel, as a fraction of the axis width. Fixed rather
# than computed from the bar, so the numbers line up between rows and can be read as a column.
COLUMNS = (0.745, 0.855, 0.965)


def main(out: str, payload: dict) -> None:
    kinds = sorted(payload["kinds"], key=lambda row: row["total"])
    scatter = [row for row in payload["scatter"] if row["mechanism"] == "identity" and row["deficit"] > 0]
    deletions = [row for row in payload["scatter"] if row["mechanism"] == "exclusion" and row["deficit"] > 0]

    fig, (left, right) = plt.subplots(1, 2, figsize=(13.0, 5.9), gridspec_kw={"width_ratios": [1.22, 1]})

    widest = max(row["total"] for row in kinds)
    labels = []
    for index, row in enumerate(kinds):
        y = index
        labels.append(f"`{row['kind']}`\n{row['total']} questions")
        # Drawn left to right in the order the eye should read: nothing to compare, the same edges,
        # something else. The pale segment is not a success — it is the absence of a question.
        left.barh([y], [row["edgeless"]], color=PALE, height=0.5, zorder=2)
        left.barh([y], [row["sameEdges"]], left=[row["edgeless"]], color=GREEN, height=0.5, zorder=2)
        left.barh([y], [row["different"]], left=[row["edgeless"] + row["sameEdges"]], color=RED, height=0.5, zorder=2)
        for column, value, ink in zip(COLUMNS, (row["edgeless"], row["sameEdges"], row["different"]), (MUTED, GREEN, RED)):
            left.text(column, y, str(value), transform=left.get_yaxis_transform(), ha="center", va="center", fontsize=9.4, color=ink)
        # The subset lives under the count it belongs to instead of in the bar: it is not a summand.
        left.text(
            COLUMNS[1],
            y - 0.3,
            f"({row['sameProjection']} same width)",
            transform=left.get_yaxis_transform(),
            ha="center",
            va="center",
            fontsize=7.6,
            color=MUTED,
        )
    # No captions over the count columns: each number is drawn in the colour of the segment it
    # counts, so the mapping is already in the ink and a row of headers only competes with the title.
    left.axvline(widest * 1.06, color=MUTED, linewidth=0.8, zorder=1)
    left.set_yticks(range(len(kinds)))
    left.set_yticklabels(labels, fontsize=9.6, color=INK)
    left.set_ylim(-0.65, len(kinds) - 0.1)
    left.set_xlim(0, widest * 1.46)
    left.set_xlabel(
        "pale = no edges on either side   ·   green = the same edges   ·   red = something else",
        fontsize=9.4,
        color=MUTED,
    )
    left.set_title(
        f"{payload['graph']}: {payload['residual']} of {payload['questions']} questions did not pass\n"
        "did the statement traverse the graph the way the human query did?",
        fontsize=10.4,
        color=INK,
        loc="left",
        pad=16,
    )
    for side in ("top", "right"):
        left.spines[side].set_visible(False)
    left.spines["left"].set_color(PALE)
    left.spines["bottom"].set_color(PALE)
    left.grid(axis="x", color=PALE, linewidth=0.8)
    left.set_axisbelow(True)
    left.tick_params(axis="x", colors=MUTED, labelsize=9.2)

    groups: dict[tuple[float, float], int] = {}
    for row in scatter:
        key = (row["repeats"], row["deficit"])
        groups[key] = groups.get(key, 0) + 1

    limit = max([row["repeats"] for row in scatter] + [row["deficit"] for row in scatter] + [1]) + 1.4
    right.plot([0, limit], [0, limit], color=PALE, linewidth=1.4, zorder=1)
    right.text(
        0.40,
        0.87,
        "the diagonal: one row lost\nper shared name",
        transform=right.transAxes,
        fontsize=8.8,
        color=MUTED,
        ha="center",
        va="center",
    )
    right.scatter([row["repeats"] for row in scatter], [row["deficit"] for row in scatter], s=62, color=GREEN, zorder=3)
    right.scatter(
        [row["repeats"] for row in deletions],
        [row["deficit"] for row in deletions],
        s=62,
        color=RED,
        marker="D",
        zorder=3,
    )
    for (repeats, deficit), count in sorted(groups.items()):
        right.annotate(
            "1 question" if count == 1 else f"{count} questions",
            (repeats, deficit),
            textcoords="offset points",
            xytext=(9, -11),
            ha="left",
            fontsize=7.8,
            color=MUTED,
        )
    for row in deletions:
        right.annotate(
            "deletion",
            (row["repeats"], row["deficit"]),
            textcoords="offset points",
            xytext=(9, 9),
            fontsize=8.2,
            color=RED,
        )
    right.set_xlim(-0.5, limit)
    right.set_ylim(-0.5, limit)
    right.set_xlabel("rows in the released answer whose first column repeats", fontsize=9.4, color=MUTED)
    right.set_ylabel("rows the statement is missing", fontsize=9.4, color=MUTED)
    right.set_title(
        "same edges, same width, one row lost per shared name\n"
        f"{payload['mechanism']['identity']} of the 15 group by a property, not by a node",
        fontsize=10.0,
        color=INK,
        loc="left",
    )
    for side in ("top", "right"):
        right.spines[side].set_visible(False)
    right.spines["left"].set_color(PALE)
    right.spines["bottom"].set_color(PALE)
    right.grid(color=PALE, linewidth=0.8)
    right.set_axisbelow(True)
    right.tick_params(colors=MUTED, labelsize=9.2)

    fig.text(0.012, 0.015, "\n".join(textwrap.wrap(payload["detail"], 136)), fontsize=7.8, color=MUTED, linespacing=1.55)
    fig.subplots_adjust(left=0.132, right=0.985, top=0.845, bottom=0.30, wspace=0.24)
    fig.savefig(out, dpi=200)
    print(f"wrote {out}")


if __name__ == "__main__":
    main(sys.argv[2], json.load(open(sys.argv[1])))
