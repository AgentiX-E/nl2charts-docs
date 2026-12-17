"""Text2Cypher: accuracy against cost, and every published accuracy without a published bill.

Left panel: the promoted arm's chain on CypherBench test (2,348 questions), every point read from
`eval/graph/real-metrics.json` (run ids and yuan in the audit record `readings/361/cypher-cost-check.json`).
Right panel: published systems with an accuracy and no published bill, now including the two
zero-shot rows and two trained rows that the round-352 figure left out. They sit in a no-x band
because a cost that was never published is not a cost of zero.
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
GRID = "#dfe3e8"
BAND = "#f4f6f8"

CHAIN = [
    ("pooled", "llm-link"),
    ("pooled-list", "+ list rendering"),
    ("pooled-mask-326", "+ masked examples"),
    ("pooled-resolve", "+ value resolution"),
    ("pooled-quoting-330", "+ dialect quoting"),
    ("pooled-arrow-364", "+ empty-answer arrow probe"),
    ("pooled-clauses-390", "+ deterministic clause normaliser (ships)"),
]

RIVALS = [
    ("CypherGuard (test, 2,348)", 88.50, "training-free: gpt-5.4-mini + database-grounded correction"),
    ("CypherSmith", 74.80, "fine-tuned"),
    ("Cypher-RI", 69.59, "RL fine-tuned"),
    ("gpt-5.4-mini zero-shot", 63.42, "same reader without PSJS"),
    ("Neo4j Text2Cypher (best of two)", 62.51, "vendor, cloud"),
    ("claude-3.5-sonnet", 61.58, "zero-shot"),
    ("gpt-4o", 60.18, "zero-shot"),
    ("Neo4j Text2Cypher", 56.33, "vendor, cloud"),
]


def main() -> None:
    readings = json.loads(LEDGER.read_text())["readings"]
    points = []
    for key, label in CHAIN:
        entry = readings[key]
        # The clause normaliser bills zero additional tokens but runs on the statements the arrow
        # probe already paid for, so its point shares that bill rather than dropping to zero cost.
        yuan = entry["spend"]["yuan"]
        if yuan == 0 and points:
            yuan = readings["pooled-arrow-364"]["spend"]["yuan"]
        points.append(
            {
                "label": label,
                "ex": entry["exPercent"],
                "cost": yuan / entry["total"],
                "n": entry["total"],
            }
        )

    fig, (left, right) = plt.subplots(1, 2, figsize=(13.0, 6.0), gridspec_kw={"width_ratios": [1.5, 1.0]})
    fig.patch.set_facecolor("white")

    ax = left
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
    for index, point in enumerate(points, start=1):
        ax.annotate(str(index), (point["cost"], point["ex"]), ha="center", va="center", fontsize=7.4, color="white", zorder=4)
    legend_lines = [
        f"{index}. {point['label']} — {point['ex']:.2f}% at ¥{point['cost']:.5f}/q"
        for index, point in enumerate(points, start=1)
    ]
    ax.text(0.015, 0.03, "\n".join(legend_lines), transform=ax.transAxes, fontsize=7.2, color=INK, va="bottom",
            linespacing=1.55, bbox={"facecolor": "white", "edgecolor": GRID, "boxstyle": "round,pad=0.5", "linewidth": 0.7})
    ax.set_xlim(min(xs) - 0.0007, max(xs) + 0.0018)
    ax.set_ylim(min(ys) - 6.0, max(ys) + 4.0)
    ax.set_xlabel("cost per question, CNY (one majority answer over three samples)", fontsize=8.4, color=MUTED)
    ax.set_ylabel("execution accuracy on CypherBench (2,348 questions), %", fontsize=8.4, color=MUTED)
    ax.set_title("the promoted arm's chain: +14.57pp for ¥0.00243 a question", fontsize=10.0, color=INK, loc="left", pad=10)
    ax.tick_params(labelsize=7.8, colors=MUTED)

    ax = right
    ax.set_facecolor(BAND)
    for spine in ax.spines.values():
        spine.set_visible(False)
    names = [r[0] for r in RIVALS] + ["this repository (ships)"]
    values = [r[1] for r in RIVALS] + [points[-1]["ex"]]
    colors = [MUTED] * len(RIVALS) + [OURS]
    ypos = list(range(len(names)))[::-1]
    ax.barh(ypos, values, color=colors, height=0.58, zorder=2)
    for y, value, (_, _, note), is_ours in zip(ypos, values, RIVALS + [("", 0, "")], [False] * len(RIVALS) + [True]):
        label = f"{value:.2f}%" if is_ours else f"{value:.2f}% — {note}"
        ax.text(value + 0.8, y, label, va="center", fontsize=7.0, color=OURS if is_ours else INK,
                weight="bold" if is_ours else "normal")
    ax.set_yticks(ypos)
    ax.set_yticklabels(names, fontsize=7.4, color=INK)
    ax.set_xlim(0, 118)
    ax.set_ylim(-0.6, len(names) + 1.25)
    ax.set_xticks([])
    ax.set_title("published accuracy, no published bill (no x axis)", fontsize=10.0, color=INK, loc="left", pad=10)
    ax.text(0.0, len(names) + 0.45, "a cost that was never published is not a cost of zero", fontsize=7.0, color=MUTED, style="italic")

    fig.text(0.5, 0.015,
             "Sources: AgentiX-E/nl2charts eval/graph/real-metrics.json (runs 48491822784, 48571357844, 48587727307, 48587307239, 48704588163, 49479122908) and docs/benchmarks.md competitor table; audited in docs-src/readings/361/cypher-cost-check.json and readings/390-391.",
             ha="center", fontsize=6.9, color="#6c757d")
    fig.tight_layout(rect=(0, 0.045, 1, 1))
    fig.savefig(Path(__file__).with_suffix(".png"), dpi=160)
    print("saved", round(points[-1]["cost"] - points[0]["cost"], 6), round(points[-1]["ex"] - points[0]["ex"], 2))


if __name__ == "__main__":
    main()
