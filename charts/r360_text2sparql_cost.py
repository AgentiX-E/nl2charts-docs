"""Text2SPARQL: accuracy against cost on the dev split, and the test-split rows that publish no bill.

The SPARQL board has had an accuracy table and no second axis since round 349. Only frozen artifacts
are read here: `eval/baseline/spider4sparql-arm.json` in the nl2charts checkout supplies every point
in the left panel (the arm alone, the repaired arm, and the shipped chain), and the right panel lists
the published test-split numbers exactly as the benchmark table records them. No model is called and
no number is invented.

The two panels are not on one axis because they are not on one split: ours is Spider4SPARQL dev
(1,034 questions), the published rows are test. A chart that placed a test row on our dev cost axis
would imply a comparison the corpus does not support.
"""
from __future__ import annotations

import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[2]
ARM = ROOT / "nl2charts/eval/baseline/spider4sparql-arm.json"

INK = "#1f2933"
MUTED = "#7b8794"
OURS = "#c0392b"
GRID = "#dfe3e8"
BAND = "#f4f6f8"


def main() -> None:
    arm = json.loads(ARM.read_text())
    total = arm["asked"]
    points = [
        {
            "label": "arm alone (round 337)",
            "ea": arm["armOnly"]["accuracyPercent"],
            "cost": arm["armOnly"]["yuan"] / total,
        },
        {
            "label": "same prompt + repair turn",
            "ea": arm["previous"]["accuracyPercent"],
            "cost": arm["previous"]["yuan"] / total,
        },
        {
            "label": "shipped prompt + all corrections",
            "ea": arm["accuracyPercent"],
            "cost": (arm["cost"]["measuredYuan"] + arm["targetedEmptyTurn"]["yuan"]) / total,
        },
    ]
    rivals = [
        ("SCHEMAFORGE (arXiv:2508.01815)", 64.18, "published test, agentic"),
        ("AutoGen", 54.86, "published test, agentic"),
        ("ReAct", 50.27, "published test, agentic"),
        ("CoT-Planner", 46.38, "published test, agentic"),
        ("ValueNet4SPARQL", 42.36, "published test, fine-tuned"),
        ("vanilla LLM", 38.91, "published test, prompt-only"),
    ]

    fig, (left, right) = plt.subplots(
        1, 2, figsize=(12.8, 5.6), gridspec_kw={"width_ratios": [1.45, 1.0]}
    )
    fig.patch.set_facecolor("white")
    fig.suptitle(
        "Text2SPARQL (Spider4SPARQL): accuracy vs. cost on dev, and published test-split rows without a published bill",
        fontsize=11.0,
        color=INK,
        y=0.985,
    )

    ax = left
    ax.set_facecolor("white")
    for spine in ("top", "right"):
        ax.spines[spine].set_visible(False)
    for spine in ("left", "bottom"):
        ax.spines[spine].set_color(GRID)
    ax.grid(axis="y", color=GRID, linewidth=0.7)
    ax.set_axisbelow(True)

    xs = [p["cost"] for p in points]
    ys = [p["ea"] for p in points]
    ax.plot(xs, ys, color=OURS, linewidth=1.4, zorder=2)
    ax.scatter(xs, ys, s=64, color=OURS, zorder=3, edgecolor="white", linewidth=1.2)
    for index, point in enumerate(points, start=1):
        ax.annotate(
            str(index),
            (point["cost"], point["ea"]),
            textcoords="offset points",
            xytext=(0, 0),
            ha="center",
            va="center",
            fontsize=7.4,
            color="white",
            zorder=4,
        )
    legend_lines = [
        f"{index}. {p['label']} - {p['ea']:.2f}% EA at ¥{p['cost']:.5f}/q"
        for index, p in enumerate(points, start=1)
    ]
    ax.text(
        0.02,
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
    ax.set_xlim(min(xs) - 0.00018, max(xs) + 0.00028)
    ax.set_ylim(min(ys) - 8, max(ys) + 4.5)
    ax.set_xlabel("cost per question, CNY (dev 1,034 questions, measured bills)", fontsize=8.4, color=MUTED)
    ax.set_ylabel("execution accuracy, %", fontsize=8.4, color=MUTED)
    ax.tick_params(colors=MUTED, labelsize=7.8)
    ax.set_title("this repository (dev split, measured cost)", fontsize=9.2, color=INK, loc="left", pad=8)

    ax = right
    ax.set_facecolor(BAND)
    for spine in ("top", "right", "left", "bottom"):
        ax.spines[spine].set_color(GRID)
    ax.set_yticks(range(len(rivals)))
    ax.set_yticklabels([f"{name}\n{note}" for name, _, note in rivals], fontsize=7.6, color=INK)
    ax.set_ylim(-0.6, len(rivals) - 0.4)
    ax.invert_yaxis()
    ax.tick_params(axis="y", length=0)
    ax.tick_params(axis="x", colors=MUTED, labelsize=7.8)
    ax.grid(axis="x", color=GRID, linewidth=0.7)
    ax.set_axisbelow(True)
    for position, (name, ea, note) in enumerate(rivals):
        ax.barh(position, ea, height=0.55, color="#8a9aa9", alpha=0.85, zorder=2)
        ax.text(ea + 1.0, position, f"{ea:.2f}%", va="center", fontsize=8.0, color=INK)
    ax.set_xlim(0, 78)
    ax.set_xlabel("published execution accuracy, % (test split)", fontsize=8.4, color=MUTED)
    ax.set_title("published test-split systems (no published cost; no x)", fontsize=9.2, color=INK, loc="left", pad=8)

    fig.text(
        0.012,
        0.012,
        "Sources: nl2charts/eval/baseline/spider4sparql-arm.json (left; bills 1.31, 1.50 and 1.72+0.0748 CNY / 1,034); "
        "docs/benchmarks.md SPARQL table (right, test split). Split differs: not a ranking claim.",
        fontsize=6.7,
        color=MUTED,
    )
    fig.tight_layout(rect=(0, 0.025, 1, 0.955))
    out = Path(__file__).resolve().with_suffix(".png")
    fig.savefig(out, dpi=170)
    print(f"wrote {out}")


if __name__ == "__main__":
    main()
