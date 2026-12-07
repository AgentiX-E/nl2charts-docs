"""Round 294: the 2x2 of prompt sentences, and the arm that moved the lever to the plan.

Left: the factorial. Middle: every arm against the 1-sigma band the base arm carries.
Right: the four questions that move, per arm, because the aggregate hides which ones.
"""
from __future__ import annotations

import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

HERE = Path(__file__).resolve().parent
ROUNDS = HERE.parent

# Measured 2026-12-07, run 47736168126 (seven arms, three samples) and 47739554324 (repair v2).
ARMS = [
    # arm, samples, mean, yuan per sample, label
    ("llm", [16, 17, 17], 16.67, 0.0397, "llm (DDL, no sentence)"),
    ("llm-stated", [16, 16, 15], 15.67, 0.0411, "llm-stated (+ where the link is stored)"),
    ("llm-columns", [13, 15, 13], 13.67, 0.0412, "llm-columns (+ project only what is named)"),
    ("llm-both", [16, 15, 16], 15.67, 0.0425, "llm-both (both sentences)"),
    ("llm-pattern", [14, 16, 16], 15.33, 0.0390, "llm-pattern (relationships as patterns)"),
    ("llm-repair", [18, 19, 19], 18.67, 0.0396, "llm-repair (arrows repaired)"),
    ("rules-llm", [7, 7, 7], 7.00, 0.0198, "rules-llm (rule table first)"),
    ("rules", [0], 0.00, 0.0, "rules (no model)"),
]

# Per-case pass counts out of three samples, for the questions the arms disagree on.
CASES = [
    ("bool-justine-safari-post", [0, 0, 0, 0, 0, 3]),
    ("exact-long-comments-alfredo", [0, 0, 1, 0, 2, 3]),
    ("exact-commenters-on-cate-posts", [3, 0, 0, 2, 0, 3]),
    ("bool-paris-cate-interest", [3, 3, 1, 0, 3, 3]),
    ("hop-most-comments-by-place", [3, 3, 0, 3, 3, 3]),
    ("hop-toronto-churchill-comment", [2, 2, 1, 3, 2, 2]),
    ("hop-johansson-knows-tallinn-graduate", [0, 0, 0, 0, 0, 0]),
]
CASE_ARMS = ["llm", "llm-stated", "llm-columns", "llm-both", "llm-pattern", "llm-repair"]
SHORT_ARMS = ["llm", "stated", "columns", "both", "pattern", "repair"]

INK = "#1b1b1b"
MUTED = "#6b6b6b"
GRID = "#dcdcdc"
ACCENT = "#b3261e"
BASE = "#1f4e79"


def factorial(ax: plt.Axes) -> None:
    """The 2x2: rows are the direction sentence, columns the projection sentence."""
    means = np.array([[16.67, 13.67], [15.67, 15.67]])
    ax.imshow(means, cmap="Blues", vmin=12, vmax=18, aspect="auto")
    for row in range(2):
        for col in range(2):
            value = means[row, col]
            colour = "#ffffff" if value >= 15.5 else INK
            ax.text(
                col,
                row - 0.06,
                f"{value:.2f}/20",
                ha="center",
                va="center",
                fontsize=17,
                fontweight="bold",
                color=colour,
            )
            samples = {
                (0, 0): "16, 17, 17",
                (0, 1): "13, 15, 13",
                (1, 0): "16, 16, 15",
                (1, 1): "16, 15, 16",
            }[(row, col)]
            ax.text(col, row + 0.16, samples, ha="center", va="center", fontsize=10, color=colour)
    ax.set_xticks([0, 1], ["projection:\nunstated", "projection:\nasked"], fontsize=9.5)
    ax.set_yticks([0, 1], ["direction:\nunstated", "direction:\nstored"], fontsize=9.5)
    ax.tick_params(length=0, colors=MUTED)
    ax.set_title("A · two sentences, four arms, one sigma = 1.8", loc="left", fontsize=11, color=INK)
    for spine in ax.spines.values():
        spine.set_visible(False)


def bars(ax: plt.Axes) -> None:
    names = [row[4] for row in ARMS]
    means = [row[2] for row in ARMS]
    colours = []
    for arm, _, _, _, _ in ARMS:
        if arm == "llm-repair":
            colours.append(ACCENT)
        elif arm == "llm":
            colours.append(BASE)
        else:
            colours.append("#9aa7b4")
    order = np.argsort(means)
    y = np.arange(len(means))
    ax.barh(y, [means[index] for index in order], color=[colours[index] for index in order], height=0.62)
    for position, index in enumerate(order):
        arm, samples, mean, _, _ = ARMS[index]
        ax.plot([mean] * len(samples), np.linspace(position - 0.18, position + 0.18, len(samples)), "o",
                markersize=3.4, color=INK, alpha=0.75, zorder=3)
        ax.text(mean + 0.35, position, f"{mean:.2f}", va="center", fontsize=9, color=INK)
    ax.axvline(16.67, color=BASE, linewidth=1.0, linestyle=(0, (4, 3)))
    ax.axvspan(16.67 - 1.8, 16.67 + 1.8, color=BASE, alpha=0.07, linewidth=0)
    ax.set_yticks(y, [names[index] for index in order], fontsize=9, color=INK)
    ax.set_xlim(0, 21.5)
    ax.set_xlabel("questions answered as the human did (of 20)", fontsize=9, color=MUTED)
    ax.tick_params(axis="x", labelsize=9, colors=MUTED, length=0)
    ax.tick_params(axis="y", length=0)
    ax.set_title("B · the band is the base arm's own noise; dots are samples", loc="left", fontsize=11, color=INK)
    for spine in ("top", "right", "left"):
        ax.spines[spine].set_visible(False)
    ax.spines["bottom"].set_color(GRID)
    ax.grid(axis="x", color=GRID, linewidth=0.6)
    ax.set_axisbelow(True)


def cases(ax: plt.Axes) -> None:
    data = np.array([row[1] for row in CASES], dtype=float)
    ax.imshow(data, cmap="RdYlGn", vmin=0, vmax=3, aspect="auto")
    for row in range(data.shape[0]):
        for col in range(data.shape[1]):
            value = int(data[row, col])
            ax.text(col, row, f"{value}/3", ha="center", va="center", fontsize=9,
                    color="#ffffff" if value <= 0.5 else INK)
    ax.set_xticks(range(len(SHORT_ARMS)), SHORT_ARMS, rotation=30, ha="right", fontsize=9, color=INK)
    ax.set_yticks(range(len(CASES)), [row[0] for row in CASES], fontsize=8.5, color=INK)
    ax.tick_params(length=0)
    ax.set_title("C · which questions moved, of three samples", loc="left", fontsize=11, color=INK)
    for spine in ax.spines.values():
        spine.set_visible(False)


def main() -> None:
    fig, axes = plt.subplots(
        1, 3, figsize=(18.4, 6.1), gridspec_kw={"width_ratios": [0.82, 1.3, 1.18]}
    )
    factorial(axes[0])
    bars(axes[1])
    cases(axes[2])
    fig.suptitle(
        "Round 294 — the prompt is not the lever; the plan is",
        x=0.006, y=0.995, ha="left", fontsize=14, fontweight="bold", color=INK,
    )
    fig.text(
        0.006, 0.938,
        "20 LDBC questions, 3 samples per arm, 2026-12-07 · llm-repair flips an arrow the schema's "
        "declared ends cannot have, at the same token cost",
        ha="left", fontsize=9.5, color=MUTED,
    )
    fig.tight_layout(rect=(0.055, 0.02, 0.99, 0.9))
    out = HERE / "r294_cypher_factorial.png"
    fig.savefig(out, dpi=170, facecolor="#ffffff")
    (HERE / "r294_cypher_factorial.json").write_text(
        json.dumps(
            {
                "round": 294,
                "dispatch": {"seven_arm": 47736168126, "repair_v2": 47739554324},
                "arms": [
                    {"arm": arm, "samples": samples, "mean": mean, "yuan": yuan}
                    for arm, samples, mean, yuan, _ in ARMS
                ],
                "cases": {name: dict(zip(CASE_ARMS, values)) for name, values in CASES},
            },
            indent=2,
        )
        + "\n"
    )
    print(out)


if __name__ == "__main__":
    main()
