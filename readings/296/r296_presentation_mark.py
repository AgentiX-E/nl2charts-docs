"""Round 296: the presentation layer's first reading against a corpus it was not fitted to.

Left: the three arms, because each one is the ablation of a different fact — a missing argument, and
the question's words. Middle: where the 324 questions the fix recovered went, because "one argument"
is a claim about a mechanism rather than about a score. Right: the gold marks and the chosen marks
side by side, because a mark that appears in one column and never in the other is a capability the
product does not have, whatever its average says.
"""
from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

HERE = Path(__file__).resolve().parent

# Measured 2026-12-07 by `pnpm bench:present --split dev`, no model called. eval/out/present-nvbench2-dev.json
QUESTIONS = 750
ARMS = [
    ("adapter\nquestion + rows + count", 593, 60),
    ("noRows\nquestion + rows", 269, 324),
    ("blind\nrows + count, no question", 160, 60),
]

# The 324 questions where the adapter is right and the pre-fix path is not, by transition.
GAINED = [
    ("refused → bar", 88),
    ("refused → heatmap", 76),
    ("refused → pie", 48),
    ("refused → line", 28),
    ("bar → boxplot", 83),
    ("heatmap → boxplot", 1),
]

# Corpus mark (and the product's name for it): how many questions use it, and what the adapter chose.
MARKS = [
    ("bar → bar", 201, 225),
    ("rect → heatmap", 166, 136),
    ("arc → pie", 165, 137),
    ("line → line", 125, 58),
    ("boxplot → boxplot", 88, 99),
    ("point → scatter", 65, 29),
]

INK = "#1b1b1b"
MUTED = "#6b6b6b"
GRID = "#dcdcdc"
ACCENT = "#b3261e"
BASE = "#1f4e79"


def arms(ax: plt.Axes) -> None:
    """One bar per arm, with the share it refuses printed where the bar ends."""
    for y, (label, hit, refused) in zip((2, 1, 0), ARMS):
        share = 100 * hit / QUESTIONS
        colour = BASE if label.startswith("adapter") else MUTED
        ax.barh(y, share, 0.5, color=colour, alpha=0.9)
        ax.text(share + 1.4, y + 0.02, f"{share:.1f}%  ({hit}/{QUESTIONS})", va="center", fontsize=9.5, color=INK)
        ax.text(share + 1.4, y - 0.24, f"refused {refused}", va="center", fontsize=8, color=ACCENT)
    ax.set_yticks([2, 1, 0])
    ax.set_yticklabels([label for label, _, _ in ARMS], fontsize=8.5)
    ax.set_xlim(0, 108)
    ax.set_xticks([0, 20, 40, 60, 80, 100])
    ax.set_xlabel("mark right (of 750 questions)")
    ax.set_title("A · three arms, three ablations", loc="left", fontsize=11, color=INK, weight="bold")
    ax.set_ylim(-0.6, 2.6)
    for spine in ("top", "right"):
        ax.spines[spine].set_visible(False)


def gained(ax: plt.Axes) -> None:
    """Where the 324 came from. A fix that moves a weight is a different claim from a fix that unlocks."""
    names = [name for name, _ in GAINED]
    counts = [count for _, count in GAINED]
    colours = [BASE if name.startswith("refused") else ACCENT for name in names]
    positions = list(range(len(names)))[::-1]
    ax.barh(positions, counts, 0.55, color=colours, alpha=0.9)
    for position, count in zip(positions, counts):
        ax.text(count + 1.2, position, str(count), va="center", fontsize=9, color=INK)
    ax.set_yticks(positions)
    ax.set_yticklabels(names, fontsize=9)
    ax.set_xlim(0, max(counts) * 1.2)
    ax.set_xlabel("questions recovered")
    ax.set_title("B · the 324, by where they came from", loc="left", fontsize=11, color=INK, weight="bold")
    for spine in ("top", "right"):
        ax.spines[spine].set_visible(False)


def marks(ax: plt.Axes) -> None:
    """Gold against chosen, per mark. Twice as many bars as the gold is over-answering one mark."""
    labels = [label for label, _, _ in MARKS]
    gold = [one for _, one, _ in MARKS]
    chosen = [two for _, _, two in MARKS]
    positions = list(range(len(labels)))[::-1]
    ax.barh([p + 0.19 for p in positions], gold, 0.34, color=MUTED, alpha=0.75, label="gold uses it")
    ax.barh([p - 0.19 for p in positions], chosen, 0.34, color=BASE, alpha=0.9, label="adapter chose it")
    for position, gold_count, chosen_count in zip(positions, gold, chosen):
        ax.text(gold_count + 3, position + 0.19, str(gold_count), va="center", fontsize=8.5, color=INK)
        ax.text(chosen_count + 3, position - 0.19, str(chosen_count), va="center", fontsize=8.5, color=INK)
    ax.set_yticks(positions)
    ax.set_yticklabels(labels, fontsize=9)
    ax.set_xlim(0, 255)
    ax.set_xlabel("questions (one question may carry several gold marks)")
    ax.legend(frameon=False, fontsize=8, loc="lower right")
    ax.set_title("C · every gold mark is now reachable", loc="left", fontsize=11, color=INK, weight="bold")
    for spine in ("top", "right"):
        ax.spines[spine].set_visible(False)


def main() -> None:
    figure, axes = plt.subplots(1, 3, figsize=(15.4, 4.9), gridspec_kw={"width_ratios": [1.0, 0.95, 1.05]})
    arms(axes[0])
    gained(axes[1])
    marks(axes[2])
    figure.suptitle(
        "nvBench 2.0 dev · 750 questions · the adapter's mark, against golds written elsewhere · 0 calls, ¥0",
        fontsize=10.5,
        color=MUTED,
        x=0.01,
        ha="left",
    )
    figure.tight_layout(rect=(0, 0, 1, 0.94), w_pad=2.6)
    out = HERE / "r296_presentation_mark.png"
    figure.savefig(out, dpi=170, facecolor="white")
    print(out)


if __name__ == "__main__":
    main()
