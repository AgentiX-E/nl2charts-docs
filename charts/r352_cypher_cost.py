"""Text2Cypher: accuracy against cost, and the four systems that publish no cost.

The Cypher side has had an accuracy table for rounds and no second axis, because the second axis
needs a number the ledger did not carry. `eval/graph/real-metrics.json` carries `spend.yuan` for
every paid reading now, so the frontier can be drawn: the promoted arm's chain, from the pooled
baseline to the dialect-quoting arm, with the cost of each step beside the accuracy it bought.

The competitors are drawn in a separate band and are *not* given an x. Their papers publish an
accuracy and no bill, and a chart that placed them at an invented cost would be the one thing this
repository refuses: a local proxy standing in for a published number.
"""
from __future__ import annotations

import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[2]
LEDGER = ROOT / "nl2charts/eval/graph/real-metrics.json"

INK = "#1f2933"
MUTED = "#7b8794"
OURS = "#c0392b"
PALE = "#e8d5d3"
GRID = "#dfe3e8"
BAND = "#f4f6f8"

# The promotion chain: each reading is the arm the previous one was superseded by.
CHAIN = [
    ("pooled", "llm-link"),
    ("pooled-list", "+ list rendering"),
    ("pooled-mask-326", "+ masked examples"),
    ("pooled-resolve", "+ value resolution"),
    ("pooled-quoting-330", "+ dialect quoting"),
]

# Published accuracy, no published cost. Named with the paper's own number and nothing else.
RIVALS = [
    ("CypherGuard (test, 2,348)", 88.50, "closed, fine-tuned reader", True),
    ("CypherGuard zero-shot base", 63.42, "the same reader without PSJS", True),
    ("Neo4j Text2Cypher (best of two)", 62.51, "vendor, cloud", False),
    ("Neo4j Text2Cypher", 56.33, "vendor, cloud", True),
]


def main() -> None:
    readings = json.loads(LEDGER.read_text())["readings"]
    points = []
    for key, label in CHAIN:
        entry = readings[key]
        points.append(
            {
                "label": label,
                "ex": entry["exPercent"],
                "cost": entry["spend"]["yuan"] / entry["total"],
                "n": entry["total"],
            }
        )

    fig, (left, right) = plt.subplots(
        1, 2, figsize=(12.4, 5.6), gridspec_kw={"width_ratios": [1.55, 1.0]}
    )
    fig.patch.set_facecolor("white")

    ax = left
    ax.set_facecolor("white")
    for spine in ("top", "right"):
        ax.spines[spine].set_visible(False)
    for spine in ("left", "bottom"):
        ax.spines[spine].set_color(GRID)
    ax.grid(axis="y", color=GRID, linewidth=0.7)
    ax.set_axisbelow(True)

    xs = [p["cost"] for p in points]
    ys = [p["ex"] for p in points]
    ax.plot(xs, ys, color=OURS, linewidth=1.4, zorder=2)
    ax.scatter(xs, ys, s=64, color=OURS, zorder=3, edgecolor="white", linewidth=1.2)

    # Every point is labelled above its marker; the first and last are also spelled out, because
    # those two are the numbers a reader quotes.
    # Numbered markers and a legend, rather than a label above every point: two of the five readings
    # cost the same to five decimals and sit within 2pp of each other, and any placement of five
    # three-line labels on a 5x3cm patch is a collision waiting for the next reader's screen.
    for index, point in enumerate(points, start=1):
        ax.annotate(
            str(index),
            (point["cost"], point["ex"]),
            textcoords="offset points",
            xytext=(0, 0),
            ha="center",
            va="center",
            fontsize=7.4,
            color="white",
            zorder=4,
        )

    legend_lines = [
        f"{index}. {point['label']}  —  {point['ex']:.2f}%  at  ¥{point['cost']:.5f}/q"
        for index, point in enumerate(points, start=1)
    ]
    ax.text(
        0.015,
        0.03,
        "\n".join(legend_lines),
        transform=ax.transAxes,
        fontsize=7.3,
        color=INK,
        va="bottom",
        ha="left",
        linespacing=1.55,
        bbox={"facecolor": "white", "edgecolor": GRID, "boxstyle": "round,pad=0.5", "linewidth": 0.7},
    )

    ax.set_xlim(min(xs) - 0.0006, max(xs) + 0.0016)
    ax.set_ylim(min(ys) - 6.5, max(ys) + 4)
    ax.set_xlabel("cost per question, CNY (one majority answer over three samples)", fontsize=8.4, color=MUTED)
    ax.set_ylabel("execution accuracy on CypherBench (2,348 questions), %", fontsize=8.4, color=MUTED)
    ax.set_title(
        "the promoted arm's chain: +12.91pp for ¥0.00244 a question",
        fontsize=10.2,
        color=INK,
        loc="left",
        pad=10,
    )
    ax.tick_params(labelsize=7.8, colors=MUTED)

    # The right panel is a band rather than a column: an x would be a cost nobody published.
    ax = right
    ax.set_facecolor(BAND)
    for spine in ax.spines.values():
        spine.set_visible(False)
    ax.set_xlim(0, 1)
    ax.set_ylim(min(ys) - 9, 100)
    ax.set_xticks([])
    ax.set_yticks([56, 62, 78, 88])
    ax.tick_params(labelsize=7.8, colors=MUTED)

    # Two of the published accuracies are 0.91pp apart, so their labels cannot both sit above their
    # lines. The lower one is written below its line and the pair is separated by the leader that is
    # already there, which reads as two systems rather than one label that wrapped.
    for name, value, note, above in RIVALS:
        ax.plot([0.02, 0.98], [value, value], color=MUTED, linewidth=0.9, linestyle=(0, (4, 3)))
        sign = 1 if above else -1
        ax.text(0.04, value + sign * 1.0, name, fontsize=7.8, color=INK,
                va="bottom" if above else "top")
        ax.text(0.04, value + sign * 3.2, note, fontsize=6.9, color=MUTED,
                va="bottom" if above else "top")
        ax.text(0.96, value + sign * 1.0, f"{value:.2f}%", fontsize=7.8, color=INK, ha="right",
                va="bottom" if above else "top")

    ax.axhline(points[-1]["ex"], color=OURS, linewidth=1.2, alpha=0.75)
    ax.text(0.04, points[-1]["ex"] - 1.2, "this repository, 80.88%", fontsize=7.6, color=OURS, va="top")

    ax.set_title(
        "the four systems that publish an accuracy and no bill",
        fontsize=10.2,
        color=INK,
        loc="left", pad=10,
    )
    ax.text(
        0.04,
        97.4,
        "no x axis: a cost that was never published is not a cost of zero",
        fontsize=7.0,
        color=MUTED,
        style="italic",
        va="top",
    )

    fig.text(
        0.01,
        0.015,
        "Source: eval/graph/real-metrics.json (paid readings, three samples, majority). Rival rows are "
        "published numbers, recorded rather than re-run.",
        fontsize=6.9,
        color=MUTED,
    )
    fig.tight_layout(rect=(0, 0.035, 1, 1))
    out = Path(__file__).with_suffix(".png")
    fig.savefig(out, dpi=190, facecolor="white")
    print(f"wrote {out}")


if __name__ == "__main__":
    main()
