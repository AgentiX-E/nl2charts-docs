"""Round 289: what a caller's vocabulary costs, before and after.

Every cell is a probe run against Kuzu 0.11.3 — the "before" column is what round 288's code
produced, the "after" column is what the shipped code produces now (and what the test suite pins).

The four outcomes are deliberately not "pass / fail". The round's finding was that a failure has
four shapes, and only one of them is loud:

  exact        the fixture loaded and every value round-tripped unchanged
  refused      the fixture was rejected before Kuzu saw it, with a message naming the node or the name
  engine error Kuzu answered with a parser or binder sentence about a column
  corrupted    the fixture loaded and the data was silently different

No score appears here. This is the support surface of a fixture, not a quality measurement.
"""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Patch

# (fixture shape, before, after) — order is the order the round found them
CASES = [
    ("ordinary label and properties", "exact", "exact"),
    ("property named order", "engine error", "exact"),
    ("property named id", "engine error", "refused"),
    ("label containing a backtick", "engine error", "refused"),
    ("node declaring two labels", "corrupted", "exact"),
    ("value containing a quote", "engine error", "exact"),
    ("value containing a backslash", "corrupted", "exact"),
    ("label and property in Chinese", "exact", "exact"),
]

COLOUR = {
    "exact": "#1e8449",
    "refused": "#2e6da4",
    "engine error": "#c0392b",
    "corrupted": "#b8860b",
}
GLYPH = {
    "exact": "loaded, exact",
    "refused": "refused, named",
    "engine error": "parser / binder",
    "corrupted": "loaded, changed",
}

fig, ax = plt.subplots(figsize=(8.6, 4.6))
for row, (_, before, after) in enumerate(CASES):
    for column, outcome in enumerate((before, after)):
        ax.add_patch(plt.Rectangle((column, row), 0.94, 0.86, color=COLOUR[outcome]))
        ax.text(
            column + 0.47,
            row + 0.43,
            GLYPH[outcome],
            ha="center",
            va="center",
            color="white",
            fontsize=8.6,
            fontweight="bold",
        )

ax.set_xlim(0, 1.88)
ax.set_ylim(-0.2, len(CASES) - 0.14)
ax.set_xticks([0.47, 1.41])
ax.set_xticklabels(["round 288 (unquoted, SQL escaping)", "round 289 (quoted, Cypher escaping)"], fontsize=9.5)
ax.set_yticks([row + 0.43 for row in range(len(CASES))])
ax.set_yticklabels([case for case, _, _ in CASES], fontsize=9)
ax.tick_params(axis="x", length=0)
ax.tick_params(axis="y", length=0)
for spine in ax.spines.values():
    spine.set_visible(False)
ax.invert_yaxis()

ax.legend(
    handles=[Patch(color=COLOUR[key], label=GLYPH[key]) for key in COLOUR],
    loc="upper center",
    bbox_to_anchor=(0.5, -0.11),
    ncol=4,
    fontsize=8.6,
    frameon=False,
    handlelength=1.1,
    columnspacing=1.4,
)
ax.set_title("Round 289 — a fixture's vocabulary, before and after (¥0, no model called)", fontsize=11, loc="left")
fig.tight_layout()
fig.savefig("r289_fixture_vocabulary.png", dpi=170)
print("wrote r289_fixture_vocabulary.png")
