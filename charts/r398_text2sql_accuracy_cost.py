"""Text2SQL (BIRD dev): the shipped arm on accuracy and bill-bearing tokens, with published rivals on accuracy only.

Left panel: the shipped `macsql-prompt` arm on BIRD dev (1,532 questions): 65.93% EX and 317
bill-bearing tokens per case (prompt 3694 - cached 3511 + completion 134), read from
`eval/baseline/bird-freshness.json`. No published rival reports a token bill on this split, so
they sit in the right panel instead of on an x-axis that would be invented.
"""
from __future__ import annotations

import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[2]
FRESH = ROOT / "nl2charts/eval/baseline/bird-freshness.json"

INK = "#1f2933"
MUTED = "#7b8794"
OURS = "#c0392b"
GRID = "#dfe3e8"


def main() -> None:
    fresh = json.loads(FRESH.read_text())
    reading = next(r for r in fresh["readings"] if r["run"] == fresh["canonicalRun"])
    tokens = reading["tokens"]
    bill_tokens = tokens["prompt"] - tokens["cached"] + tokens["completion"]
    ours_ex = reading["correct"] / reading["total"] * 100.0

    rivals = [
        ("AskData (dev, training-free GPT-4o)", 78.49, "training-free, cloud API"),
        ("CHASE-SQL (dev, Gemini-1.5-Pro + FT selector)", 74.9, "partly trained, cloud API"),
        ("DecoSearch (dev, training-free)", 70.53, "training-free"),
        ("OpenSearch-SQL (dev, GPT-4o multi-agent)", 69.3, "training-free, cloud API"),
        ("RSL-SQL (dev, DeepSeek-v2)", 63.56, "training-free, self-hostable"),
        ("this harness, macsql-prompt (dev)", ours_ex, "training-free, self-hostable"),
    ]
    rivals = sorted(rivals, key=lambda r: r[1])

    fig, (left, right) = plt.subplots(1, 2, figsize=(13.2, 5.6), gridspec_kw={"width_ratios": [1.0, 1.7]})
    fig.patch.set_facecolor("white")
    fig.suptitle(
        "Text2SQL (BIRD dev, 1,532 questions): accuracy vs. bill-bearing tokens, and published rivals without a token bill",
        fontsize=10.8, color=INK, y=0.985,
    )

    ax = left
    for spine in ("top", "right"):
        ax.spines[spine].set_visible(False)
    for spine in ("left", "bottom"):
        ax.spines[spine].set_color(GRID)
    ax.grid(color=GRID, linewidth=0.7)
    ax.set_axisbelow(True)
    ax.scatter([bill_tokens], [ours_ex], s=90, color=OURS, zorder=3)
    ax.annotate(
        f"macsql-prompt\n{ours_ex:.2f}% EX\n{bill_tokens} tokens/case",
        xy=(bill_tokens, ours_ex), xytext=(bill_tokens + 55, ours_ex + 4.0),
        fontsize=8.5, color=INK, arrowprops={"arrowstyle": "-", "color": MUTED, "lw": 0.8},
    )
    ax.set_xlim(0, 420)
    ax.set_ylim(58, 82)
    ax.set_xlabel("bill-bearing tokens per case", fontsize=9, color=INK)
    ax.set_ylabel("execution accuracy (dev, %)", fontsize=9, color=INK)
    ax.tick_params(colors=INK, labelsize=8)
    ax.set_title("ours (only published token bill on this split)", fontsize=9.5, color=INK)

    ax = right
    for spine in ("top", "right"):
        ax.spines[spine].set_visible(False)
    for spine in ("left", "bottom"):
        ax.spines[spine].set_color(GRID)
    ax.grid(axis="x", color=GRID, linewidth=0.7)
    ax.set_axisbelow(True)
    ys = list(range(len(rivals)))
    vals = [r[1] for r in rivals]
    colors = [OURS if "this harness" in r[0] else (MUTED if "self-hostable" in r[2] else "#3b6ea5") for r in rivals]
    ax.barh(ys, vals, color=colors, height=0.6)
    for y, (name, val, kind) in zip(ys, rivals):
        ax.text(val + 0.6, y, f"{val:.2f}%  [{kind}]", va="center", fontsize=7.6, color=INK)
    ax.set_yticks(ys)
    ax.set_yticklabels([r[0] for r in rivals], fontsize=7.8, color=INK)
    ax.set_xlim(55, 100)
    ax.set_xlabel("execution accuracy on BIRD dev (%)", fontsize=9, color=INK)
    ax.tick_params(axis="x", colors=INK, labelsize=8)
    ax.set_title("published dev rows: no rival publishes a token bill on this split", fontsize=9.5, color=INK)

    fig.tight_layout(rect=(0, 0, 1, 0.95))
    fig.savefig(Path(__file__).with_suffix(".png"), dpi=150)
    plt.close(fig)


if __name__ == "__main__":
    main()
