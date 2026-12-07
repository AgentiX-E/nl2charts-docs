"""Round 297: the sixty refusals, what they cost, and what the fitted corpus paid for them.

Left: the adapter's mark over the three readings this line of work has — before the row count, after
it, and after the counted measure stopped requiring a repeating category. The middle panel is the
check the instruction demanded before the rule moved: the same change priced on this repository's own
1,470-row corpus, which is the table the cue table was fitted to and therefore the one a change can
buy accuracy on by spending. Right: the sixty questions the rule had been refusing, split by outcome,
because "sixty recovered" is a claim about a rule and "fifty-four right, six wrong" is a reading.

Numbers measured 2026-12-07 by `pnpm bench:present --split dev` and `pnpm bench:text2vis:profile`,
no model called, ¥0.
"""
from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

HERE = Path(__file__).resolve().parent

QUESTIONS = 750
ARMS = [
    ("adapter · round 297\nquestion + rows + row count", 647, 0),
    ("adapter · round 296\nquestion + rows + row count", 593, 60),
    ("noRows · round 295\nquestion + rows", 269, 324),
]
BLIND = [("blind · round 297", 194), ("blind · round 296", 160)]

# Own corpus, `eval/text2vis/profile.ts`, the same instrument before and after.
OWN = [("before", 664, 27), ("after", 676, 6)]

# The sixty, by outcome. A hit is named by the mark the product chose; a miss by the gold it beat.
OUTCOMES = [
    ("hit · bar", 34),
    ("hit · line", 13),
    ("hit · heatmap", 6),
    ("hit · pie", 1),
    ("miss · gold rect → bar", 2),
    ("miss · gold line → bar", 2),
    ("miss · gold arc → bar (15 slices)", 2),
]

INK = "#1b1b1b"
MUTED = "#6b6b6b"
GRID = "#dcdcdc"
ACCENT = "#b3261e"
BASE = "#1f4e79"
GOOD = "#2e6b3a"


def arms(ax: plt.Axes) -> None:
    for y, (label, hit, refused) in zip((2, 1, 0), ARMS):
        share = 100 * hit / QUESTIONS
        colour = BASE if y == 2 else MUTED
        ax.barh(y, share, 0.52, color=colour, alpha=0.92)
        ax.text(share + 1.4, y + 0.03, f"{share:.1f}%  ({hit}/{QUESTIONS})", va="center", fontsize=9.5, color=INK)
        ax.text(share + 1.4, y - 0.26, f"refused {refused}", va="center", fontsize=8, color=ACCENT)
    ax.text(0.99, 0.96, "blind arm, no question:\n160 → 194 of 750", transform=ax.transAxes, ha="right", va="top", fontsize=8, color=MUTED)
    ax.set_yticks([2, 1, 0])
    ax.set_yticklabels([label for label, _, _ in ARMS], fontsize=8.4)
    ax.set_xlim(0, 108)
    ax.set_ylim(-0.6, 2.6)
    ax.set_xticks([0, 20, 40, 60, 80, 100])
    ax.set_xlabel("mark right (of 750 questions)")
    ax.set_title("A · why the refusals were the next fix", loc="left", fontsize=11, color=INK, weight="bold")
    for spine in ("top", "right"):
        ax.spines[spine].set_visible(False)


def own(ax: plt.Axes) -> None:
    """The fitted corpus, before and after: the price a rule change is allowed to charge."""
    labels = [label for label, _, _ in OWN]
    hits = [hit for _, hit, _ in OWN]
    declined = [d for _, _, d in OWN]
    positions = [1, 0]
    ax.barh(positions, hits, 0.42, color=BASE, alpha=0.9)
    for position, hit, d in zip(positions, hits, declined):
        ax.text(hit + 5, position + 0.10, f"{hit}/1,470  ({100 * hit / 1470:.2f}%)", va="center", fontsize=9, color=INK)
        ax.text(hit + 5, position - 0.16, f"declined {d}", va="center", fontsize=8.5, color=ACCENT)
    ax.set_yticks(positions)
    ax.set_yticklabels(labels, fontsize=10)
    ax.set_xlim(620, 730)
    ax.set_xlabel("mark right · fitted corpus")
    ax.set_title("B · the corpus it was fitted to rose too", loc="left", fontsize=11, color=INK, weight="bold")
    for spine in ("top", "right"):
        ax.spines[spine].set_visible(False)


def outcomes(ax: plt.Axes) -> None:
    names = [name for name, _ in OUTCOMES]
    counts = [count for _, count in OUTCOMES]
    colours = [GOOD if name.startswith("hit") else ACCENT for name in names]
    positions = list(range(len(names)))[::-1]
    ax.barh(positions, counts, 0.58, color=colours, alpha=0.9)
    for position, count in zip(positions, counts):
        ax.text(count + 0.5, position, str(count), va="center", fontsize=9, color=INK)
    ax.set_yticks(positions)
    ax.set_yticklabels(names, fontsize=8.6)
    ax.set_xlim(0, max(counts) * 1.28)
    ax.set_xlabel("questions (60 in total)")
    ax.set_title("C · the sixty, by outcome", loc="left", fontsize=11, color=INK, weight="bold")
    for spine in ("top", "right"):
        ax.spines[spine].set_visible(False)


def main() -> None:
    figure, axes = plt.subplots(1, 3, figsize=(16.4, 5.0), gridspec_kw={"width_ratios": [1.2, 0.85, 1.05]})
    arms(axes[0])
    own(axes[1])
    outcomes(axes[2])
    figure.suptitle(
        "a count is a fact about rows · nvBench 2.0 dev 750 questions + Text2Vis 1,470 rows · 0 calls, ¥0",
        fontsize=10.5,
        color=MUTED,
        x=0.01,
        ha="left",
    )
    figure.tight_layout(rect=(0, 0, 1, 0.94), w_pad=2.8)
    out = HERE / "r297_counted_measure.png"
    figure.savefig(out, dpi=170, facecolor="white")
    print(out)


if __name__ == "__main__":
    main()
