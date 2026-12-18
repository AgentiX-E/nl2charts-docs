"""Text2Viz (nvBench 2.0): four frozen arms on accuracy vs. cost, with the benchmark's own references.

Left panel: F1@3 against measured yuan per question for chat-dev, reasoner-dev, chat-test and the
repaired reasoner-test (751/751 measurement, cost = base + scoped patch). Right panel: the corpus
prompting baseline 58.96 and the trained Step-NL2VIS 81.50, neither with a published bill, plus
the 84.96 ceiling line. Values from `readings/397/text2viz-repair-397.json` and `readings/398/`.
"""
from __future__ import annotations

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

INK = "#1f2933"
MUTED = "#7b8794"
OURS = "#c0392b"
GRID = "#dfe3e8"

ARMS = [
    ("chat-dev", 31.96, 2.826358 / 750),
    ("chat-test", 33.02, 2.853508 / 751),
    ("reasoner-dev", 34.92, 19.718296 / 750),
    ("reasoner-test (repaired 751/751)", 36.54, 14.184804 / 751),
]


def main() -> None:
    fig, (left, right) = plt.subplots(1, 2, figsize=(13.0, 5.6), gridspec_kw={"width_ratios": [1.25, 1.0]})
    fig.patch.set_facecolor("white")
    fig.suptitle(
        "Text2Viz (nvBench 2.0): our four arms on accuracy vs. cost, and references without a published bill",
        fontsize=10.8, color=INK, y=0.985,
    )

    ax = left
    for spine in ("top", "right"):
        ax.spines[spine].set_visible(False)
    for spine in ("left", "bottom"):
        ax.spines[spine].set_color(GRID)
    ax.grid(color=GRID, linewidth=0.7)
    ax.set_axisbelow(True)
    xs = [a[2] for a in ARMS]
    ys = [a[1] for a in ARMS]
    ax.scatter(xs, ys, s=80, color=OURS, zorder=3)
    offsets = [(0.0055, -1.2), (0.0065, 0.9), (0.0022, -1.2), (-0.0065, 1.5)]
    for (name, f1, cost), (dx, dy) in zip(ARMS, offsets):
        ax.annotate(
            f"{name}\n{f1:.2f}% · ¥{cost:.4f}/q",
            xy=(cost, f1), xytext=(cost + dx, f1 + dy), fontsize=7.8, color=INK,
            arrowprops={"arrowstyle": "-", "color": MUTED, "lw": 0.8},
        )
    ax.set_xlim(0, 0.031)
    ax.set_ylim(29, 39.5)
    ax.set_xlabel("measured cost per question (CNY, DeepSeek)", fontsize=9, color=INK)
    ax.set_ylabel("nvBench 2.0 F1@3 (%)", fontsize=9, color=INK)
    ax.tick_params(colors=INK, labelsize=8)
    ax.set_title("our four frozen arms (repaired reasoner-test is 751/751)", fontsize=9.5, color=INK)

    ax = right
    for spine in ("top", "right"):
        ax.spines[spine].set_visible(False)
    for spine in ("left", "bottom"):
        ax.spines[spine].set_color(GRID)
    ax.grid(axis="x", color=GRID, linewidth=0.7)
    ax.set_axisbelow(True)
    refs = [
        ("corpus prompting baseline (no bill published)", 58.96, MUTED),
        ("Step-NL2VIS (trained, no bill published)", 81.5, "#3b6ea5"),
    ]
    ys = [0, 1]
    ax.barh(ys, [r[1] for r in refs], color=[r[2] for r in refs], height=0.55)
    for y, (name, val, _) in zip(ys, refs):
        ax.text(val + 1.0, y, f"{val:.2f}%", va="center", fontsize=8, color=INK)
    ax.axvline(84.96, color=OURS, linestyle="--", linewidth=1.0)
    ax.text(84.3, 1.45, "ceiling@3 84.96", ha="right", fontsize=8, color=OURS)
    ax.set_yticks(ys)
    ax.set_yticklabels([r[0] for r in refs], fontsize=8, color=INK)
    ax.set_xlim(0, 92)
    ax.set_xlabel("nvBench 2.0 F1@3 (%)", fontsize=9, color=INK)
    ax.tick_params(axis="x", colors=INK, labelsize=8)
    ax.set_title("references on the same metric, different claims", fontsize=9.5, color=INK)

    fig.tight_layout(rect=(0, 0, 1, 0.95))
    fig.savefig(__file__.replace(".py", ".png"), dpi=150)
    plt.close(fig)


if __name__ == "__main__":
    main()
