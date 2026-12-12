"""Round 337: the SPARQL board starts measuring the product, and the eight points it found.

Left: one board (`Spider4SPARQL` dev, 1,034 questions, execution accuracy), four readings of this
repository's arm. 53.77 is the row this round retired: it was produced by a system message that lived
in `eval/`, so no deployment could send it. 45.65 is the product's own prompt, unchanged — eight points
lower. 52.13 is the same prompt plus one sentence the harness had and the product did not, and 49.61 is
that same dispatch before its repair pass (a caller who does not repair stops here). The two dashed
lines are the published ledgers this board has to be read against: SCHEMAFORGE 64.18 and AutoGen 54.86,
both on test, both agentic.

Right: where the eight points were. All 1,034 answers were run through the engine; 144 did not parse,
and 121 of those wrote a prefix abbreviation with a bare `#` in the local part — `:has_pet#ref-petid`,
where the `#` begins a comment and the rest of the line is dropped. The harness prompt had the rule
because it wrote prefixed names; the product asks for full IRIs, where the trap cannot occur, and the
moment a model abbreviated anyway the sentence was missing. Bars are counts, not rates.

Every number is read from `docs/benchmarks.md` and `eval/baseline/spider4sparql-arm.json`; no model was
called to draw this.
"""
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

OUT = Path(__file__).resolve().parent / "r337_sparql_product_prompt.png"

INK = "#1b1b1b"
MUTED = "#6b6b6b"
GRID = "#dcdcdc"
OURS = "#1f4e79"
PALE = "#7fa5c4"
RETIRED = "#b9b9b9"
RIVAL = "#c98a00"
BAD = "#a33a3a"

READINGS = [
    ("harness prompt + repair (retired)", 53.77, RETIRED),
    ("product prompt, unchanged", 45.65, PALE),
    ("product prompt + the escape rule (ships)", 52.13, OURS),
    ("… the same dispatch before its repair", 49.61, OURS),
]

fig, (left, right) = plt.subplots(1, 2, figsize=(13.6, 5.6), gridspec_kw={"width_ratios": [1.55, 1]})
fig.patch.set_facecolor("white")

for axis in (left, right):
    axis.set_facecolor("white")
    for side in ("top", "right"):
        axis.spines[side].set_visible(False)
    axis.spines["left"].set_color(GRID)
    axis.spines["bottom"].set_color(GRID)
    axis.tick_params(colors=MUTED, labelsize=9)

ys = list(range(len(READINGS)))[::-1]
for y, (label, value, color) in zip(ys, READINGS, strict=True):
    left.barh(y, value, height=0.52, color=color, edgecolor="none")
    inside = value > 20
    left.text(
        value - 0.9 if inside else value + 0.6, y, f"{value:.2f}%", va="center",
        ha="right" if inside else "left", fontsize=10.5,
        color="white" if inside else INK, fontweight="bold",
    )
left.set_yticks(ys)
left.set_yticklabels([row[0] for row in READINGS], fontsize=10, color=INK)
left.set_xlim(0, 70)
left.set_xlabel("execution accuracy, % of 1,034 questions", fontsize=9.5, color=MUTED)
left.set_title("One board, four readings of the same arm", fontsize=12.5, color=INK, loc="left", pad=12)
left.grid(axis="x", color=GRID, linewidth=0.7, alpha=0.8)
left.set_axisbelow(True)

for score, name, y, side in ((64.18, "SCHEMAFORGE 64.18 · test", -0.52, 1), (54.86, "AutoGen 54.86 · test", -0.86, -1)):
    left.axvline(score, color=RIVAL, linestyle=(0, (4, 3)), linewidth=1.2)
    left.text(score + 0.8 * side, y, name, va="center", ha="left" if side > 0 else "right", fontsize=8, color=RIVAL)
left.set_ylim(-1.1, len(READINGS) - 0.3)

# Right: the anatomy of 144 statements that did not parse, and what the repair did with them.
groups = ["did not\nparse", "cause: bare\n`#` in a prefix", "repaired\nby a call", "kept\nunchanged"]
counts = [144, 121, 47, 53]
colors = [BAD, BAD, OURS, RETIRED]
xs = range(len(groups))
right.bar(xs, counts, width=0.58, color=colors, edgecolor="none")
for x, value in zip(xs, counts, strict=True):
    right.text(x, value + 3, str(value), ha="center", va="bottom", fontsize=10.5, color=INK, fontweight="bold")
right.set_xticks(list(xs))
right.set_xticklabels(groups, fontsize=9, color=INK)
right.set_ylim(0, 170)
right.set_ylabel("answers", fontsize=9.5, color=MUTED)
right.set_title("Where the 144 parse failures came from", fontsize=12.5, color=INK, loc="left", pad=12)
right.grid(axis="y", color=GRID, linewidth=0.7, alpha=0.8)
right.set_axisbelow(True)
right.text(
    0.5, 0.94,
    "121 of 144 = one missing sentence,\nworth +67 answers (45.65 → 52.13)",
    transform=right.transAxes, ha="center", va="top", fontsize=9, color=MUTED, linespacing=1.5,
)

fig.text(
    0.008, 0.012,
    "Source: docs/benchmarks.md · eval/baseline/spider4sparql-arm.json · run 48915185778 (deepseek-chat, ¥1.36 + ¥0.16 repair)",
    fontsize=8, color=MUTED,
)
fig.tight_layout(rect=(0, 0.035, 1, 1))
fig.savefig(OUT, dpi=200, facecolor="white")
print(f"wrote {OUT}")
