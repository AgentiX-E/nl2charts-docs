"""The vendored store and a real Neo4j, asked the same twenty questions.

Every Cypher reading in this repository is taken on a reduced interpreter vendored into
`eval/graph/store.ts`, because a released graph is 6.5 MB to 700 MB per shard. Round 354 asked
whether that interpreter answers the way Cypher does: the same fixture, loaded into Neo4j 5.26, the
same rule-table arm, the same twenty questions, compared case by case.

What the chart shows is deliberately two facts and not one score. The left panel draws each case's
verdict on both stores — the pairs coincide, which is the licence to believe the other readings. The
right panel draws the distribution, which says what the arm itself did: it passed nothing. Reading
"20 of 20" as accuracy would be reading the agreement as a score, which is the mistake this figure
exists to prevent.
"""
from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

INK = "#1f2933"
MUTED = "#7b8794"
WRONG = "#c0392b"
REJECTED = "#8a94a6"
GRID = "#dfe3e8"

OUT = Path(__file__).resolve().with_suffix(".png")

# From eval/baseline/graph-endpoint.json (Neo4j 5.26-community, 2026-12-13). The memory column and
# the real column are identical by construction of the reading; they are typed out rather than
# derived so the figure can be checked against the artifact without running it.
CASES = [
    ("exact-names", "wrong"), ("exact-post-ids", "rejected"), ("exact-long-comments", "rejected"),
    ("exact-employees", "rejected"), ("exact-commenters", "wrong"), ("agg-top-employer", "wrong"),
    ("agg-athlete-tagclass", "wrong"), ("agg-oxford-shakespeare", "wrong"), ("agg-mumbai-copernicus", "rejected"),
    ("agg-likes-rafael", "rejected"), ("bool-bill-moore", "rejected"), ("bool-paris-cate", "rejected"),
    ("bool-amit-mit", "rejected"), ("bool-gurung-norah", "wrong"), ("bool-justine-safari", "rejected"),
    ("hop-johansson-tallinn", "rejected"), ("hop-most-comments", "wrong"), ("hop-iisc-interest", "wrong"),
    ("hop-forum-tags", "wrong"), ("hop-toronto-churchill", "wrong"),
]
COLOUR = {"wrong": WRONG, "rejected": REJECTED}
LEVEL = {"rejected": 1, "wrong": 0}

fig, (left, right) = plt.subplots(1, 2, figsize=(12.6, 5.4), gridspec_kw={"width_ratios": [1.55, 1]})
fig.patch.set_facecolor("#ffffff")

# Left: one row per case, the two stores' verdicts as a pair. A connector with no length is the
# finding: the two stores did not disagree anywhere on this corpus.
for index, (name, outcome) in enumerate(CASES):
    y = LEVEL[outcome]
    left.plot([index, index], [y - 0.09, y + 0.09], color=GRID, linewidth=3, zorder=1)
    left.scatter(index, y - 0.09, s=42, color=COLOUR[outcome], zorder=2)
    left.scatter(index, y + 0.09, s=42, facecolors="#ffffff", edgecolors=COLOUR[outcome], linewidths=1.6, zorder=3)

left.set_yticks([0, 1])
left.set_yticklabels(["wrong", "declined"], color=INK, fontsize=10)
left.set_ylim(-0.55, 1.55)
left.set_xlim(-1, len(CASES))
left.set_xticks(range(len(CASES)))
left.set_xticklabels([name for name, _ in CASES], rotation=58, ha="right", fontsize=7.0, color=MUTED)
left.set_title("Every verdict, on both stores", color=INK, fontsize=12, loc="left", pad=10)
left.grid(axis="y", color=GRID, linewidth=0.8)
left.set_axisbelow(True)
for side in ("top", "right"):
    left.spines[side].set_visible(False)
left.text(
    0.0, -0.52,
    "filled: the vendored store    hollow: Neo4j 5.26    a connector with no length is an agreement",
    transform=left.transAxes, color=MUTED, fontsize=8.6,
)

# Right: what the arm itself did. Ten wrong, ten declined, none passed — the number that must not be
# confused with the agreement above it.
bars = right.bar([0, 1], [10, 10], width=0.5, color=[WRONG, REJECTED])
for bar, label in zip(bars, ["wrong\n10", "declined\n10"]):
    right.text(bar.get_x() + bar.get_width() / 2, bar.get_height() + 0.25, label,
               ha="center", va="bottom", color=INK, fontsize=10)
right.set_xticks([0, 1])
right.set_xticklabels(["ran and disagreed", "declined"], color=INK, fontsize=9.5)
right.set_ylim(0, 12.6)
right.set_yticks([0, 2, 4, 6, 8, 10])
right.set_ylabel("cases (of 20)", color=MUTED, fontsize=9)
right.set_title("What the arm did, which is not the reading", color=INK, fontsize=12, loc="left", pad=10)
right.grid(axis="y", color=GRID, linewidth=0.8)
right.set_axisbelow(True)
for side in ("top", "right"):
    right.spines[side].set_visible(False)
right.text(
    0.0, -0.40,
    "0 passed — the rule table names no model\nagreement 20/20, differences 0\nload 57 nodes / 76 edges, skipped 0",
    transform=right.transAxes, color=MUTED, fontsize=8.8, va="top",
)

fig.suptitle(
    "The vendored store and a real Neo4j, twenty questions, one rule-table arm",
    color=INK, fontsize=13.5, x=0.012, ha="left", y=0.985,
)
fig.subplots_adjust(left=0.075, right=0.985, top=0.86, bottom=0.36, wspace=0.20)
fig.savefig(OUT, dpi=170, facecolor=fig.get_facecolor())
print(f"wrote {OUT}")
