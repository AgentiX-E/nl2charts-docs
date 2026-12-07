"""Round 295: the two rewrites that closed the last question, and the two diagnoses they overturned.

Left: every sample per arm, because three samples of a ceiling look flat and the point is that they
are flat at twenty. Middle: the whole corpus, per question, so the one that moves is visible.
Right: the two queries for that question, character for character, because the claim is mechanical
and a mechanical claim should be shown rather than summarised.
"""
from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

HERE = Path(__file__).resolve().parent

# Measured 2026-12-07, runs 47755581661 (llm-repair) and 47755593736 (llm-trim), three samples each.
ARMS = [
    ("llm-repair", [19, 19, 19], 19.00),
    ("llm-trim", [20, 20, 20], 20.00),
]

# Per-case pass counts out of three samples. Only one question differs between the arms.
CASES = [
    ("exact-names-glasgow-napoleon", [3, 3]),
    ("exact-post-ids-lei-zhang-zulu", [3, 3]),
    ("exact-long-comments-alfredo", [3, 3]),
    ("exact-employees-nova-air-bravo", [3, 3]),
    ("exact-commenters-on-cate-posts", [3, 3]),
    ("agg-top-employer-not-university", [3, 3]),
    ("agg-athlete-tagclass-forums", [3, 3]),
    ("agg-oxford-shakespeare-interest", [3, 3]),
    ("agg-mumbai-copernicus-posts", [3, 3]),
    ("agg-likes-on-rafael-comments", [3, 3]),
    ("bool-bill-moore-liked-post", [3, 3]),
    ("bool-paris-cate-interest", [3, 3]),
    ("bool-amit-knows-mit-student", [3, 3]),
    ("bool-gurung-moderates-norah-forum", [3, 3]),
    ("bool-justine-safari-post", [3, 3]),
    ("hop-johansson-knows-tallinn-graduate", [0, 3]),
    ("hop-most-comments-by-place", [3, 3]),
    ("hop-top-interest-at-iisc", [3, 3]),
    ("hop-member-forum-tags", [3, 3]),
    ("hop-toronto-churchill-comment", [3, 3]),
]
SHORT_ARMS = ["repair", "trim"]

INK = "#1b1b1b"
MUTED = "#6b6b6b"
GRID = "#dcdcdc"
ACCENT = "#b3261e"
BASE = "#1f4e79"

REPAIR_QUERY = (
    "… WHERE p1.`lastName` = 'Johansson'\n"
    "  AND o.`type` = 'university'\n"
    "  AND pl.`name` = 'Tallinn'\n"
    "RETURN DISTINCT p1.`pid`,\n"
    "                p1.`firstName`, p1.`lastName`"
)
TRIM_QUERY = (
    "… WHERE p1.`lastName` = 'Johansson'\n"
    "  AND o.`type` = 'university'\n"
    "  AND pl.`name` = 'Tallinn'\n"
    "RETURN DISTINCT p1.`firstName`,\n"
    "                p1.`lastName`"
)


def samples(ax: plt.Axes) -> None:
    """Every sample, per arm: a ceiling is three readings at twenty, not an average at twenty."""
    for y, (arm, passes, mean) in zip((1, 0), ARMS):
        colour = BASE if arm == "llm-repair" else ACCENT
        ax.barh(y, mean, 0.46, color=colour, alpha=0.85)
        ax.text(
            mean + 0.4,
            y,
            f"{mean:.2f}   ({', '.join(str(value) for value in passes)})",
            va="center",
            fontsize=9,
            color=INK,
        )
    ax.set_yticks([1, 0])
    ax.set_yticklabels(["llm-repair\narrows only", "llm-trim\n+ column rule"], fontsize=9)
    ax.set_xlim(0, 24.5)
    ax.set_xticks([0, 5, 10, 15, 20])
    ax.set_xlabel("questions passed (of 20) · mean of 3 samples")
    ax.axvline(20, color=GRID, lw=1, ls="--")
    ax.text(20, 1.42, "ceiling", fontsize=8, color=MUTED, ha="center")
    ax.set_title("A · every sample, per arm", loc="left", fontsize=11, color=INK, weight="bold")
    ax.set_ylim(-0.5, 1.5)
    for spine in ("top", "right"):
        ax.spines[spine].set_visible(False)


def corpus(ax: plt.Axes) -> None:
    """The corpus, per question. One row differs, and it is the row this round is about."""
    grid = np.array([row for _, row in CASES])
    ax.imshow(grid, cmap="Blues", vmin=0, vmax=3, aspect="auto")
    for row in range(grid.shape[0]):
        for col in range(grid.shape[1]):
            value = grid[row, col]
            ax.text(
                col,
                row,
                str(value),
                ha="center",
                va="center",
                fontsize=9,
                color="#ffffff" if value >= 2 else ACCENT,
                weight="bold" if value == 0 else "normal",
            )
    ax.set_xticks(range(len(SHORT_ARMS)))
    ax.set_xticklabels(SHORT_ARMS, fontsize=9)
    ax.set_yticks(range(len(CASES)))
    ax.set_yticklabels([name for name, _ in CASES], fontsize=6.4)
    ax.set_title("B · the whole corpus, passes out of 3", loc="left", fontsize=11, color=INK, weight="bold")
    for spine in ax.spines.values():
        spine.set_visible(False)


def queries(ax: plt.Axes) -> None:
    """The two statements, side by side. The only difference is the column that was dropped."""
    ax.axis("off")
    ax.text(0.0, 1.0, "C · the same statement, minus one column", fontsize=10, color=INK, weight="bold",
            transform=ax.transAxes, va="top")
    ax.text(0.0, 0.86, "llm-repair — failed 3/3", fontsize=9, color=BASE, weight="bold",
            transform=ax.transAxes)
    ax.text(0.0, 0.78, REPAIR_QUERY, fontsize=7.4, family="monospace", color=INK, va="top",
            transform=ax.transAxes, linespacing=1.6)
    ax.text(0.0, 0.40, "llm-trim — passed 3/3", fontsize=9, color=ACCENT, weight="bold",
            transform=ax.transAxes)
    ax.text(0.0, 0.32, TRIM_QUERY, fontsize=7.4, family="monospace", color=INK, va="top",
            transform=ax.transAxes, linespacing=1.6)
    ax.text(
        0.0,
        0.02,
        "Same prompt bytes, same tokens, no second call:\nthe plan was rewritten, not re-asked.",
        fontsize=8,
        color=MUTED,
        transform=ax.transAxes,
        linespacing=1.5,
    )


def main() -> None:
    figure, axes = plt.subplots(1, 3, figsize=(16.6, 5.8), gridspec_kw={"width_ratios": [0.95, 1.35, 1.5]})
    samples(axes[0])
    corpus(axes[1])
    queries(axes[2])
    figure.suptitle(
        "Round 295 · twenty of twenty on the Cypher corpus, and the two diagnoses the artifacts overturned",
        fontsize=12.5,
        color=INK,
        x=0.01,
        ha="left",
        weight="bold",
    )
    figure.tight_layout(rect=(0, 0, 1, 0.95), w_pad=2.4)
    out = HERE / "r295_identifier_and_label.png"
    figure.savefig(out, dpi=170, facecolor="#ffffff")
    print(f"wrote {out}")


if __name__ == "__main__":
    main()
